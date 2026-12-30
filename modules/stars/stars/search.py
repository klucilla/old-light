"""The daily search: a star that changed this week, is not in VSX, and did something on the old plates of Harvard.

    uv run --locked python -X utf8 -m stars.search --day 2026-12-30 --state <folder> --out <empty folder>
    uv run --locked python -X utf8 -m stars.search --again <id of a lead> --state <folder> --out <empty folder>

The rule, written before the first plate, is hunts/daily-changed.md, and the contract with the robot is docs/daily-search.md.
Ends with 0 (it searched), 3 (nothing new to search) or 1 (the last line says why).
"""
import argparse
import datetime as dt
import http.client
import json
import math
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import api, daily, flash, hunt

FINK = "https://api.ztf.fink-portal.org/api/v1/"
CLASSES, SLICE = ("Unknown", "Star"), 20000  # alerts in one question. The service gives up when it is asked for many more
SHORT, FEW = 0.02, 20  # how much of a night may be missing: a part of what Fink counts, or so many alerts
PARTS, LAP = 6, dt.timedelta(minutes=1)  # a full answer is asked again in so many parts, and two of them share a minute
# A night starts at 00:00:01, and never at 00:00:00, even if Fink corrects https://github.com/astrolabsoftware/fink-object-api/issues/226. It may change only after this test:
# the night of 29 December 2026, class "Unknown", from 00:00:00 and from 00:00:01. The two numbers have to be the same. On 30 December 2026 they were 0 and 1,890.
SECOND = dt.timedelta(seconds=1)
COLUMNS = "i:objectId,i:ra,i:dec,i:jd,i:fid,i:magpsf,i:isdiffpos,i:magnr,i:distnr,i:ndethist,i:drb"
ON_STAR, REAL, REACH, CHANGE, ALERTS = 1.5, 0.8, 15.5, 0.3, 5  # arcseconds, score, magnitude, magnitudes from the usual, alerts in its life
AGAIN, WEEK = 0.2, 8  # magnitudes and days: the second alert that says it was no accident
LISTED, LIST_SIZE = 5, 300  # arcseconds around a place in VSX, and places in one question
KNOWN_STAR = (10602, 239.87567, 25.92017)  # T Coronae Borealis: number in VSX, and place
SAME, PLATES, WRONG = 3, 40, 1.0  # arcseconds in Harvard's catalogue, plates with the star, and magnitudes brighter that mean another star
GOOD, A_DAY, MOST_LEADS = 20, 25, 5
TIME = 1000  # seconds. The robot stops everything at 1200
SPOIL = 1 << 8 | 1 << 9 | 1 << 10  # AFLAGS: more than one exposure on the glass, or a date that is not sure
MISSING = 99.0  # the star is on one plate and not on the other, which goes that deep
RULE = "modules/stars/hunts/daily-changed.md"


@dataclass(frozen=True)
class Cut:
    """What makes a lead. The three numbers that the rule allows to tighten."""
    cameras: int = 1
    grew: float = 2.0
    plates: int = 2


CUT = Cut()


class Nothing(Exception):
    """Everything answered, and there is no star to look at."""


class Short(Exception):
    """A piece of the night did not come."""


# ---------------------------------------------------------------- the alerts

def night(day: dt.date) -> list[dict]:
    """Every alert of one day, in UTC. An answer that is full does not count as whole: the service may leave photos out in the middle of it,
    as it did with three of 6 December 2026. So that piece of the day is asked again in parts, until each answer has room to spare."""
    out = {}
    for kind in CLASSES:
        midnight = dt.datetime.combine(day, dt.time())
        todo = [(midnight, midnight + dt.timedelta(1))]
        while todo:
            start, stop = todo.pop()
            rows = json.loads(daily.get(FINK + "latests", {"class": kind, "columns": COLUMNS, "n": SLICE, "startdate": str(after(start)), "stopdate": f"{stop:%Y-%m-%d %H:%M:%S}"}, timeout=170, tries=4))
            out |= {(r["i:objectId"], r["i:jd"]): r | {"kind": kind} for r in rows}
            if len(rows) < SLICE:
                continue
            if stop - start < 2 * LAP:
                raise Short(f"Fink has more alerts between {start:%H:%M:%S} and {stop:%H:%M:%S} than one answer can bring")
            part = (stop - start) / PARTS
            todo += [(start + n * part - (n > 0) * LAP, start + (n + 1) * part) for n in range(PARTS)]
    return list(out.values())


def after(start: dt.datetime) -> dt.datetime:
    """The start of a question. At a round fraction of a day the service leaves out what comes next: from 00:00:00, everything until 02:24,
    one tenth of a day, and that was the whole night of 29 December 2026. From 02:24:00, 04:48:00 and 12:00:00 it does the same, and one second later it does not."""
    start = start.replace(microsecond=0)
    return start + SECOND if (start - dt.datetime.combine(start, dt.time())).seconds % 216 == 0 else start  # 216 seconds are 0.0025 of a day


def counted(day: dt.date, what: str, tries: int = 1) -> int | None:
    """A number that the service itself gives about one day, in UTC. None when it has nothing written about that day."""
    rows = json.loads(daily.get(FINK + "statistics", {"date": f"{day:%Y%m%d}"}, timeout=15, tries=tries))
    return int(rows[0][what]) if rows else None


def whole(day: dt.date, alerts: list[dict]) -> bool:
    """Did the whole night come? The service counts its own alerts of the first class, and has no count for the other.
    False when it does not say how many, so nobody could check. A night with too many missing stops the search."""
    try:
        count = counted(day, f"class:{CLASSES[0]}", tries=3)
    except Exception:  # noqa: BLE001 without the count the search goes on, and says so
        count = None
    if count is None:
        return False
    came = sum(r["kind"] == CLASSES[0] for r in alerts)
    if count - came > max(FEW, SHORT * count):
        raise Short(f"Fink counts {count} alerts on {day.day} {day:%B}, and {came} came to us. The night stays open, and the next run of the day asks again")
    return True


def reason(day: dt.date, had: dict) -> str:
    """Why there was nothing to search on that day, in one line. A service that is down only makes the line shorter."""
    changed, seen, count = had["changed"], had["seen"], lambda n, what: f"{n} {what}{'' if n == 1 else 's'}"
    if not had["alerts"]:
        stars = "no alert of that night has come to us yet. The next run of the day asks again"
    elif not changed:
        stars = "no star that the plates can show changed"
    else:
        stars = f"none of the {count(changed, 'star')} that changed was new: {seen} we had met before, and {changed - seen} in VSX, the list of known variable stars"
    name = f"{day.day} {day:%B}"
    try:
        here = counted(day, "basic:exposures")
        if here is None:
            return f"Fink, which brings the photos of ZTF, has nothing from {name} yet. ZTF may have taken none, or they may come later" if not had["alerts"] else stars
        try:
            before = counted(day - dt.timedelta(1), "basic:exposures")
        except Exception:  # noqa: BLE001 the comparison is only a help
            before = None
        return f"ZTF took {count(here, 'photo')} on {name}{'' if before is None else f' ({before} the night before)'}, and {stars}"
    except Exception:  # noqa: BLE001 the reason never stops the search
        return stars


def unchecked(had: dict | None) -> str:
    """What the last line adds when the service did not say how many alerts the night has. A night of the older program was not checked either."""
    return "" if had and (had.get("whole") or not had["alerts"]) else ". Fink did not say how many alerts it has, so we could not check that all came"


def away(r: dict) -> float | None:
    """Magnitudes between the star in this alert and its usual self, in the photo that ZTF compares with. Below zero is brighter."""
    if not r["i:magnr"] or r["i:magnr"] < 0 or r["i:magpsf"] is None or not 0 <= (9 if r["i:distnr"] is None else r["i:distnr"]) <= ON_STAR:
        return None
    sign = 1 if r["i:isdiffpos"] in ("t", "1", 1, True) else -1
    light = 10 ** (-0.4 * r["i:magnr"]) + sign * 10 ** (-0.4 * r["i:magpsf"])
    return -2.5 * math.log10(light) - r["i:magnr"] if light > 0 else 9.0


def moved(alerts: list[dict]) -> list[dict]:
    """The stars within reach of a plate that are away from their usual light, those that change most first."""
    best = {}
    for r in alerts:
        step = away(r)
        if step is None or abs(step) < CHANGE or min(r["i:magnr"], r["i:magnr"] + step) > REACH or (r["i:drb"] or 0) < REAL or (r["i:ndethist"] or 0) < ALERTS:
            continue
        s = {"oid": r["i:objectId"], "ra": round(r["i:ra"], 5), "dec": round(r["i:dec"], 5), "usual": round(r["i:magnr"], 2), "step": round(step, 2), "jd": r["i:jd"], "band": r["i:fid"]}
        if s["oid"] not in best or (abs(s["step"]), s["jd"]) > (abs(best[s["oid"]]["step"]), best[s["oid"]]["jd"]):
            best[s["oid"]] = s
    return sorted(best.values(), key=lambda s: (-abs(s["step"]), s["oid"]))


def second(star: dict, alerts: list[dict]) -> dict | None:
    """A second alert of the week, on another night or in another colour, on the same side."""
    for r in alerts:
        step = away(r)
        other = r["i:fid"] != star["band"] or math.floor(r["i:jd"]) != math.floor(star["jd"])
        if step is not None and other and -WEEK <= r["i:jd"] - star["jd"] <= 1 and step * star["step"] > 0 and abs(step) >= AGAIN and (r["i:drb"] or 0) >= REAL:
            return r
    return None


def history(oid: str) -> list[dict]:
    return json.loads(daily.get(FINK + "objects", {"objectId": oid, "columns": COLUMNS}, timeout=60, tries=3))


# ---------------------------------------------------------------- the lists

def listed(stars: list[dict]) -> dict[str, dict]:
    """Those that VSX has, with the kind and the two extremes. A star asked only to a spare copy keeps the edition of VSX that it had."""
    out, copies, day = {}, [*daily.VIZIER, daily.NASA, daily.SPARE], ""
    for i in range(0, len(stars), LIST_SIZE):
        part = stars[i:i + LIST_SIZE]
        ask = f"-source=B/vsx/vsx\n-out.max=unlimited\n-out=_q,OID,Name,Type,max,f_min,min\n-c.rs={LISTED}\n-c=<<====end\n" + "\n".join(f"{s['ra']:.5f} {s['dec']:+.5f}" for s in part) + "\n====end\n"
        while True:
            base = copies[0]
            try:
                if base == daily.NASA:
                    day = day or daily.nasa_edition()
                    found = nasa(part)
                else:
                    text = post(base, ask.encode())
                    found = vsx(daily.edition(text) if base == daily.SPARE else text, len(part))
                    day = daily.edition_of(text)
                break
            except (OSError, LookupError, http.client.HTTPException):  # one that failed is not asked again in this run
                copies.pop(0)
                if not copies:
                    raise
                day = ""
        if base not in daily.VIZIER:
            for s in part:
                s |= {"third_copy": int(day.replace("-", "")), "copy": base}
        out |= {part[n - 1]["oid"]: r for n, r in found}
    if len(stars) >= 100 and len(out) < len(stars) / 3:  # it has 95 in 100 of them on a normal night
        raise LookupError("VSX has too few of the stars, so the copy that answered is not whole")
    return out


def nasa(part: list[dict]) -> list[tuple[int, dict]]:
    """The same question to the copy of NASA, which gives one list for all the places. T Coronae Borealis goes along: without it, the answer does not count."""
    places = [(s["ra"], s["dec"]) for s in part] + [KNOWN_STAR[1:]]
    rows = daily.nasa(" OR ".join(f"CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {a:.5f}, {d:.5f}, {(LISTED + 1) / 3600:.6f})) = 1" for a, d in places))
    if KNOWN_STAR[0] not in {int(r["OID"]) for r in rows}:
        raise LookupError("the copy of NASA did not find a star that everybody knows")
    out = []
    for n, (a, d) in enumerate(places[:-1], 1):
        near = min(((daily.apart(a, d, float(r["RAJ2000"]), float(r["DEJ2000"])), i) for i, r in enumerate(rows)), default=(LISTED + 1, 0))
        if near[0] <= LISTED:
            r = rows[near[1]]
            out.append((n, {"name": r["Name"], "type": r["Type"], "max": r["max"], "min": "" if r["f_min"] else r["min"]}))
    return out


def post(url: str, body: bytes) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, body, {"User-Agent": daily.AGENT}), timeout=150) as r:
        text = r.read().decode("utf-8", "replace")
    time.sleep(1)
    return text


def vsx(text: str, asked: int) -> list[tuple[int, dict]]:
    """The answer of VizieR, which has one block for each place. One that is cut short must not make a known star look new."""
    alone = asked == 1 and re.search(r"\n#Column\tmin\t[^\n]*\n\Z", text)  # one place, with nothing there: the answer ends with the names of the columns
    if "#Name: B/vsx" not in text or text.count("\n#Table\t") != asked or not (alone or text.endswith(("#Title:\n", "\n\n"))):
        raise LookupError("VizieR did not answer about VSX, or not to the end")
    rows = [line.split("\t") for line in text.splitlines() if line and line[0] != "#"]
    return [(int(r[0]), {"name": r[2].strip(), "type": r[3].strip(), "max": r[4].strip(), "min": "" if r[5].strip() else r[6].strip()}) for r in rows if len(r) > 6 and r[0].strip().isdigit()]


def place(star: dict, near: list[dict]) -> tuple[dict | None, str]:
    """The star in Harvard's catalogue, or why it cannot be looked at."""
    off = lambda e: daily.apart(star["ra"], star["dec"], float(e["ra_deg"]), float(e["dec_deg"]))
    e = min(near, key=off, default=None)
    if e is None or off(e) > SAME or not e["stdmag"] or float(e["stdmag"]) > 90:
        return None, "not in the catalogue of the plates"
    if int(e["num_matches"] or 0) < PLATES:
        return None, "too few plates show it"
    if float(e["stdmag"]) < star["usual"] - WRONG:
        return None, "the plates have a brighter star there"
    if not hunt.alone(e, near):
        return None, "touches another star on the plates"
    return e, ""


def ordinary(entry: dict, reach: float = 900) -> list[dict]:
    """Stars like this one nearby, the nearest first."""
    near = api.catalog(round(float(entry["ra_deg"]), 5), round(float(entry["dec_deg"]), 5), reach)
    mag, off = float(entry["stdmag"]), lambda e: daily.apart(float(entry["ra_deg"]), float(entry["dec_deg"]), float(e["ra_deg"]), float(e["dec_deg"]))
    like = [e for e in near if e["ref_number"] != entry["ref_number"] and e["stdmag"] and abs(float(e["stdmag"]) - mag) < 1 and int(e["num_matches"] or 0) >= PLATES and hunt.alone(e, near)]
    return sorted(like, key=off)


# ---------------------------------------------------------------- the plates

def beside(bright: np.ndarray, faint: np.ndarray) -> dict:
    """The star on the plate where it is brighter, against the plate where it is fainter. How much more did it change than the field?"""
    if len(bright) < 3 or len(faint) < 3:
        return {"answer": "too few images"}
    gap = np.hypot(bright[:, None, 0] - faint[None, :, 0], bright[:, None, 1] - faint[None, :, 1])
    twin, partner = gap.min(1) < flash.MATCH, gap.argmin(1)
    me = int(np.argmin(np.hypot(bright[:, 0], bright[:, 1])))
    rest = np.arange(len(bright)) != me
    others, clear = twin & rest, (bright[:, 4] > 10) & rest
    if others.sum() < 5 or not clear.any() or twin[clear].mean() < 0.6:
        return {"answer": "the field does not fit"}
    if np.hypot(*bright[me, :2]) > max(5, bright[me, 3] / 4):
        return {"answer": "not on the star"}
    grew = bright[:, 2] / faint[partner, 2]
    usual = float(np.median(grew[others]))
    if twin[me]:
        mine = float(grew[me] / usual)
    else:  # it is missing on the other plate. Only stars as faint as this one can say if the plate goes that deep
        like = rest & (bright[:, 2] > 0.4 * bright[me, 2]) & (bright[:, 2] < 1.2 * bright[me, 2])
        if like.sum() < 3 or twin[like].mean() < 0.8:
            return {"answer": "the plate does not go that deep"}
        mine = MISSING
    top = float(np.max(grew[others & clear], initial=0) / usual)
    return {"answer": "", "grew": round(mine, 1), "next": round(top, 1), "off": round(float(np.hypot(*bright[me, :2])), 1), "wide": round(float(bright[me, 3]), 1), "shared": int(others.sum())}


def look(entry: dict, rows: list[dict], p: hunt.Plates, event: hunt.Event, cut: Cut) -> list[dict]:
    """The odd plates of an event, each next to a normal one of the same camera."""
    name = lambda r: f"{r['series']}{int(r['plate_number']):05d}"
    times = Counter(name(r) for r in rows if r["date_jd"])
    row = {name(r): r for r in rows if r["date_jd"] and times[name(r)] == 1 and int(r["solution_number"]) == 0 and not int(r["aflags"] or 0) & SPOIL}
    state = hunt.states(p)
    chosen, nights = [], set()
    odd = [i for i in range(len(p.jd)) if p.plate[i] in set(event.plates) and p.plate[i] in row and state[i] == (1 if event.kind != "disappearance" else -1)]
    for i in sorted(odd, key=lambda i: (-p.limit[i] if np.isfinite(p.limit[i]) else 0, p.jd[i])):
        if math.floor(p.jd[i]) not in nights and len(chosen) < 4:
            chosen.append(i)
            nights.add(math.floor(p.jd[i]))
    out = []
    for i in chosen:
        same = [j for j in range(len(p.jd)) if p.series[j] == p.series[i] and state[j] == 0 and p.plate[j] in row and np.isfinite(p.limit[j])]
        if not same:
            continue
        j = min(same, key=lambda j: (abs(p.limit[j] - p.limit[i]) if np.isfinite(p.limit[i]) else 9) + abs(p.jd[j] - p.jd[i]) / 3650)
        a, b = flash.field(entry, row[p.plate[i]]), flash.field(entry, row[p.plate[j]])
        seen = beside(a, b) if event.kind != "disappearance" else beside(b, a)
        out.append({"plate": str(p.plate[i]), "against": str(p.plate[j]), "jd": float(p.jd[i]), "jd_against": float(p.jd[j]),
                    "mag": float(p.mag[i]), "mag_against": float(p.mag[j]), "limit": float(p.limit[i]), "limit_against": float(p.limit[j])} | seen
                   | {"passed": not seen["answer"] and seen["grew"] > cut.grew and seen["grew"] > seen["next"]})
    return out


def judge(entry: dict, cut: Cut = CUT) -> dict:
    """The two steps of the rule on one star. `good` below 20 means that the plates cannot say."""
    rows = api.lightcurve(entry)
    p = hunt.read(rows)
    out = {"good": int(p.good.sum()), "events": 0, "opened": 0, "lead": None}
    if out["good"] < GOOD:
        return out
    usual, _ = hunt.normal(p)
    found = [e for e in hunt.events(p) if e.nights >= 2 and (e.kind != "weak" or cut.cameras < 2)]
    if not found:
        return out
    others = [q for n in ordinary(entry)[:4] if (q := hunt.read(api.lightcurve(n))).good.sum() >= GOOD]
    found = [e for e in found if not (others and hunt.shared(e, others))]
    out["events"] = len(found)
    for e in sorted(found, key=lambda e: (-e.size, e.start))[:6]:
        seen = look(entry, rows, p, e, cut)
        out["opened"] += len(seen)
        passed = [s for s in seen if s["passed"]]
        if len(passed) >= cut.plates:
            out["lead"] = {"kind": "fade" if e.kind == "disappearance" else "flash", "start": e.start, "end": e.end, "nights": e.nights, "size": e.size, "usual": round(usual, 1),
                           "plates": [s["plate"] for s in passed], "opened": len(seen), "grew": min(s["grew"] for s in passed),
                           "looks": seen, "missing": e.missing, "good": out["good"], "events": out["events"], "first": float(p.jd[p.good][0]), "last": float(p.jd[p.good][-1]), "others": len(others)}
            break
    return out


# ---------------------------------------------------------------- the day

def year(jd: float) -> int:
    return daily.jd_day(jd).year


def lead(star: dict, seen: dict) -> dict:
    when = year(seen["start"])
    did = {"flash": ({"en": "shining more than usual", "pt": "brilhando mais que o normal"}), "fade": {"en": "almost gone", "pt": "quase sumida"}}[seen["kind"]]
    return {
        "id": star["oid"].lower(),
        "what": {"en": f"A star that changed this week is {did['en']} in {len(seen['plates'])} old photos, from {when}.", "pt": f"Uma estrela que mudou nesta semana aparece {did['pt']} em {len(seen['plates'])} fotos antigas, de {when}."},
        "numbers": numbers(star, seen),
        "links": [f"https://ztf.fink-portal.org/{star['oid']}", *(f"https://starglass.cfa.harvard.edu/plate/{p}" for p in seen["plates"])],
    }


def numbers(star: dict, seen: dict) -> dict:
    out = {"change_this_week": star["step"], "usual_on_plates": seen["usual"], "change_on_plates": seen["size"] if seen["kind"] == "fade" else -seen["size"], "nights": seen["nights"],
           "first_year": year(seen["start"]), "plates_passed": len(seen["plates"]), "plates_opened": seen["opened"], "ra": star["ra"], "dec": star["dec"]}
    if star.get("third_copy"):  # NASA or South Africa. Year, month and day. A star that entered VSX after it would look new here
        out["vsx_only_third_copy_edition"] = star["third_copy"]
    return out | ({"times_the_field": seen["grew"]} if seen["grew"] < MISSING else {})  # a star that is missing on a plate has no such number


def fresh(state: dict, day: dt.date) -> tuple[list[dict], Counter, dict]:
    """The new stars of the night, added to the queue, why the others are out, and what the night had."""
    out, known = Counter(), set(state["known"])
    waiting = {s["oid"]: s for s in state["waiting"]}
    alerts = night(day)
    checked = whole(day, alerts)
    changed = moved(alerts)
    new = [s for s in changed if s["oid"] not in known and s["oid"] not in waiting]
    had = {"alerts": len(alerts), "changed": len(changed), "seen": len(changed) - len(new), "whole": checked}
    found = listed(new)
    known |= set(found)
    for s in (s for s in new if s["oid"] not in found):
        entry, why = place(s, api.catalog(s["ra"], s["dec"], 120))
        if entry is None:
            out[why] += 1
            known.add(s["oid"])
        elif not second(s, history(s["oid"])):
            out["no second alert this week"] += 1  # not kept: it may change again
        else:
            waiting[s["oid"]] = s | {"entry": {k: entry[k] for k in ("ref_text", "ref_number", "gsc_bin_index", "ra_deg", "dec_deg", "stdmag", "num_matches")}}
    state["known"] = sorted(known)
    return sorted(waiting.values(), key=lambda s: (-abs(s["step"]), s["oid"])), out, had


def run(day: dt.date, folder: Path, to: Path) -> str:
    file = folder / "search.json"
    state = json.loads(file.read_text(encoding="utf8")) if file.exists() else {"known": [], "waiting": [], "leads": {}, "last": {}}
    to.mkdir(parents=True, exist_ok=True)
    data = day - dt.timedelta(1)
    if state["last"].get("day") == str(day) and (state["last"]["answer"] or "night" in state["last"]):  # the same day again: the same answer
        answer, had = state["last"]["answer"], state["last"].get("night")
    else:
        clock = daily.Clock(TIME)
        queue, out, had = fresh(state, data)
        left, looked, leads = [], 0, []

        def one(s: dict):
            if clock.left() < 90:
                return s, None
            try:
                return s, judge(s["entry"])
            except (OSError, RuntimeError, ValueError, LookupError):
                return s, None

        with ThreadPoolExecutor(2) as pool:
            for s, seen in pool.map(one, queue[:A_DAY]):
                if seen is None:
                    out["the plates did not come"] += 1
                    left.append(s)
                    continue
                state["known"].append(s["oid"])
                if seen["good"] < GOOD:
                    out["too few good plates"] += 1
                    continue
                looked += 1
                if seen["lead"]:
                    leads.append(lead(s, seen["lead"]))
                    state["leads"][leads[-1]["id"]] = s
        if len(leads) > MOST_LEADS:
            raise RuntimeError(f"{len(leads)} leads in one day: something broke")
        if queue and len(left) == len(queue[:A_DAY]):
            raise OSError("Harvard did not send the plates of any star")
        state["known"].sort()
        state["waiting"] = left + queue[A_DAY:]
        answer = {"looked": looked, "of": {"en": "stars that changed this week", "pt": "estrelas que mudaram nesta semana"}, "rule": RULE, "data": str(data),
                  "left_out": [{"n": n, "why": why} for why, n in sorted(out.items())], "leads": leads} if queue or out else None
        if answer or had["alerts"]:  # a night without one alert may still come, so the next run of the day asks again
            state["last"] = {"day": str(day), "answer": answer, "night": had}
        folder.mkdir(parents=True, exist_ok=True)
        part = file.with_suffix(".part")
        part.write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
        part.replace(file)
    if not answer:
        raise Nothing(reason(data, had) + unchecked(had))
    (to / "search.json").write_text(json.dumps(answer, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    return f"{answer['looked']} stars looked at, {len(answer['leads'])} leads{unchecked(had)}"


def facts(star: dict, alerts: list[dict], entry: dict | None, near: list[dict], seen: dict | None) -> list[dict]:
    """Each number behind a lead, for whoever tries to knock it down: only what was measured, and no verdict."""
    out: list[dict] = []

    def say(name: str, value: float | None, unit: str, source: str) -> None:
        if value is not None and math.isfinite(value):
            out.append({"name": name, "value": round(float(value), 2), "unit": unit, "source": source})

    ztf, glass = f"ZTF alerts of {star['oid']}, through Fink", "Harvard's measurements of the plates (DASCH), with each camera moved to agree with the others"
    color, when = lambda band: {1: "green", 2: "red"}.get(band, "infrared"), lambda jd: 2000 + (jd - 2451544.5) / 365.25
    this = next(r for r in alerts if r["i:jd"] == star["jd"])
    say(f"usual brightness of the star today, in {color(star['band'])} light", star["usual"], "magnitude", ztf)
    say("change in the alert of this week, where below zero is brighter", star["step"], "magnitudes", ztf)
    say("times that ZTF saw a change at this place, in its whole life", this["i:ndethist"], "times", ztf)
    say("alerts of this star in the 8 days up to that one", sum(-WEEK <= r["i:jd"] - star["jd"] <= 0 for r in alerts), "alerts", ztf)
    say("score of that alert, where 1 is a real change and 0 is a flaw of the photo", this["i:drb"], "score", ztf)
    say("from the change to the star, in the photo that ZTF compares with", this["i:distnr"], "arcseconds", ztf)
    if other := second(star, alerts):
        say(f"second alert of the week, in {color(other['i:fid'])} light: change, where below zero is brighter", away(other), "magnitudes", ztf)
        say("second alert of the week: time from the first", other["i:jd"] - star["jd"], "days", ztf)
    say("VSX was asked only to a spare copy, which may be old, so the VSX of today still has to be looked at: the edition it had", star.get("third_copy"), "year, month and day", star.get("copy", daily.SPARE))
    if entry:
        say("from the star of ZTF to the star of Harvard's catalogue", daily.apart(star["ra"], star["dec"], float(entry["ra_deg"]), float(entry["dec_deg"])), "arcseconds", "the two catalogues")
        say("brightness of the star in the catalogue used for the plates, in blue light", float(entry["stdmag"]), "magnitude", f"Harvard's catalogue, {entry['ref_text']}")
        off = lambda e: daily.apart(float(entry["ra_deg"]), float(entry["dec_deg"]), float(e["ra_deg"]), float(e["dec_deg"]))
        if other := min((e for e in near if e["ref_number"] != entry["ref_number"] and e["stdmag"] and float(e["stdmag"]) < 90), key=off, default=None):
            say("from the star to the nearest other star of the catalogue, looking up to 120 arcseconds away", off(other), "arcseconds", "Harvard's catalogue")
            say("brightness of that other star, in blue light", float(other["stdmag"]), "magnitude", "Harvard's catalogue")
    if not seen:
        return out
    say("good measurements of the star on the plates", seen["good"], "plates", glass)
    say("the first of them", when(seen["first"]), "year", glass)
    say("the last of them", when(seen["last"]), "year", glass)
    say("usual brightness of the star on the plates, in blue light", seen["usual"], "magnitude", glass)
    say("times that the star left its usual brightness on two or more nights", seen["events"], "times", "stars/hunt.py")
    say("this time: the first plate", when(seen["start"]), "year", glass)
    say("this time: from the first plate to the last", seen["end"] - seen["start"], "days", glass)
    say("this time: nights with a plate away from the usual", seen["nights"], "nights", glass)
    say("this time: plates where the star does not show up", seen["missing"], "plates", glass)
    say("this time: change from the usual, where below zero is brighter", seen["size"] if seen["kind"] == "fade" else -seen["size"], "magnitudes", glass)
    say("ordinary stars nearby whose brightness on the same plates was compared", seen["others"], "stars", "stars/hunt.py")
    for k, s in enumerate(seen["looks"], 1):
        for which, plate, jd, mag, limit in ((f"photo {k}", s["plate"], s["jd"], s["mag"], s["limit"]), (f"normal photo beside photo {k}", s["against"], s["jd_against"], s["mag_against"], s["limit_against"])):
            source = f"plate {plate}, https://starglass.cfa.harvard.edu/plate/{plate}, moved to agree with the other cameras"
            say(f"{which}: when it was taken", when(jd), "year", source.split(", moved")[0])
            say(f"{which}: brightness of the star", mag, "magnitude", source) if math.isfinite(mag) else say(f"{which}: images of the star in the measurements", 0, "images", source)
            say(f"{which}: faintest star that it shows there", limit, "magnitude", source)
        pair = f"plates {s['plate']} and {s['against']}, measured by stars/search.py"
        if not s["answer"]:
            if s["grew"] < MISSING:
                say(f"photo {k}: times that the star changed more than the typical star of the field", s["grew"], "times", pair)
            say(f"photo {k}: the most that any other clear star of the field changed the same way, against the typical one", s["next"], "times", pair)
            say(f"photo {k}: stars that are on it and on the normal photo", s["shared"], "stars", pair)
            say(f"photo {k}: from the place of the star to its image, on the one of the two where it is brighter", s["off"], "arcseconds", pair)
            say(f"photo {k}: width of that image", s["wide"], "arcseconds", pair)
    say("photos opened that could not be compared with a normal one", sum(bool(s["answer"]) for s in seen["looks"]), "photos", "stars/search.py")
    return out


def about(star: dict, entry: dict | None) -> list[str]:
    """How a paper may write the name of the star. It is in no list of variable stars, so it has only names made of its place."""
    name = (entry or star.get("entry") or {}).get("ref_text", "").replace("_", " ").strip()
    return [star["oid"], *([name, name.split()[-1]] if " " in name else [name] if name else [])]


def again(name: str, folder: Path, to: Path) -> str:
    """Everything of one lead is downloaded and measured once more, from nothing: the alerts, the list of known stars and the plates."""
    old = json.loads((folder / "search.json").read_text(encoding="utf8"))["leads"].get(name)
    if old is None:
        raise LookupError(f"{name} is not a lead of this search")
    alerts, night_of = history(old["oid"]), lambda jd: math.floor(jd + 0.5)  # the day in UTC
    star = next(iter(moved([r for r in alerts if night_of(r["i:jd"]) == night_of(old["jd"])])), None)
    if star is None:
        raise LookupError("Fink did not send the alert of this lead")
    kept, seen = api.CACHE, None
    to.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=to) as empty:
        api.CACHE = Path(empty)
        try:
            near = api.catalog(star["ra"], star["dec"], 120)
            entry, why = place(star, near)
            if entry:
                seen = judge(entry)["lead"]
        finally:
            api.CACHE = kept
    if not why:
        why = "the plates do not show it again" if not seen else "it is in VSX now" if listed([star]) else "" if second(star, alerts) else "no second alert this week"
    body = {"id": name, "passes": not why, "numbers": numbers(star, seen) if seen else {"change_this_week": star["step"], "ra": star["ra"], "dec": star["dec"]},
            "data": facts(star, alerts, entry, near, seen), "about": about(old | star, entry)} | ({"why": why} if why else {})
    (to / "again.json").write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    return f"{name}: {why or 'the same clue'}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--day", type=dt.date.fromisoformat)
    parser.add_argument("--again")
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    api.AGENT, api.TRIES, api.WAIT, api.PAUSE = daily.AGENT, 3, 60, 0.3
    try:
        if a.again:
            print(again(a.again, a.state, a.out))
        elif a.day:
            print(run(a.day, a.state, a.out))
        else:
            parser.error("--day or --again")
    except Nothing as e:
        print(f"Nothing new: {e}")
        return 3
    except Exception as e:  # the robot shows the last line, and after an error it reads this one last
        print(f"It did not work: {'' if isinstance(e, Short) else type(e).__name__ + ', '}{e}".replace("\n", " "), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
