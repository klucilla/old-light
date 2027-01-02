"""The search in APPLAUSE, and its two proofs: the answer key and the false alarm. The rule is in hunts/2026-12-applause.md.

It runs from stars/applause.py. There is no way yet to ask for the 477 stars: that comes only after both proofs pass.
Every answer stays in the folder, and the verdict is made again from the files each time.
"""
import csv
import hashlib
import math
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import daily, hunt
from .applause import LISTS, NEAR, PAUSE, WIDE, Desk, Slow, Stop, listed, ours, pixel, places

RANGE = (1.375, 2.225)  # the colour term of a plate that counts, from the count of 2 January 2027
SLICE, LAST = 5000, 96408  # plates in one question, and the largest number that we know: the table ends after it
COVER, BLOCK = 10, 20  # stars in a question about the plates that cover them, and stars between two looks at the count
GOOD, OPEN, NIGHTS = 20, 6, 4  # good points of a star, odd plates opened for an event, and nights of a disappearance
DEEPER, SWIFT = 1.0, 100.0  # how much deeper than the fade a plate must go, and the motion (mas a year) above which a star cannot be missing
FIELD, GAP, PEERS = 1800, 600, 10  # arcseconds around the star, and to the nearest one that tells the ring, and the stars like it
MARKS, STEP, MARGIN = 240, 15_000, 360  # measurements that tell how a plate is numbered, the most that one question reads, and arcseconds to spare around the field
MOST, KEY, FEWEST = 200, 30, 15  # stars asked for the key, stars it needs, and below this it says nothing
ENOUGH = ((600, 0), (950, 1))  # ordinary stars, and how many false leads they may have


@dataclass(frozen=True)
class Cut:
    scopes: int = 1  # telescopes that an explosion needs
    times: float = 2.0  # how many times farther than the typical star of the field
    plates: int = 2


CUTS = (Cut(), Cut(2), Cut(2, 3.0), Cut(2, 3.0, 3))  # the order in which the rule makes it tighter


def num(text: str) -> float:
    return float(text) if text else math.nan


def at(s: dict, year: float) -> tuple[float, float]:
    """Where the star was. Gaia DR3 gives the place of 2016."""
    t = (year - 2016) / 3.6e6
    return s["ra"] + s["pmra"] * t / math.cos(math.radians(s["dec"])), s["dec"] + s["pmdec"] * t


def predicted(s: dict, term: float) -> float:
    return s["rp"] + term * (s["bp"] - s["rp"])


def chosen(which: str) -> tuple[list[dict], str]:
    """A list that was saved before any curve, and a short name for what is in it."""
    body = (LISTS / f"{which}.csv").read_bytes().replace(b"\r\n", b"\n")
    stars = [r | {k: float(r[k]) for k in ("ra", "dec", "pmra", "pmdec", "bp", "rp")} for r in csv.DictReader(body.decode("utf8").splitlines())]
    targets = listed()
    for s in stars:
        if ours(s, targets):
            raise Stop("the list has one of the 477 stars, and their curves stay closed until the proofs pass")
        s["pm"] = math.hypot(s["pmra"], s["pmdec"])
    return stars, hashlib.sha256(body).hexdigest()[:8]


# ---------------------------------------------------------------- the questions

def archive(desk: Desk) -> dict[int, dict]:
    """Every plate that counts, from the three small tables of the archive. Each question costs the same however few plates it has, so the slices are large."""
    asks = {"plate": "SELECT plate_id, numexp, prism, grating, observatory, telescope, site_longitude FROM applause_dr4.plate WHERE ",
            "exposure": "SELECT plate_id, jd_mid, year_mid FROM applause_dr4.exposure WHERE ",
            "process": "SELECT process_id, plate_id, color_term, faint_limit, num_sources FROM applause_dr4.process WHERE calibrated = 1 AND "}
    tables: dict[str, list[dict]] = {k: [] for k in asks}
    for k in range(1, 10 * LAST, SLICE):
        for name, sql in asks.items():
            rows = desk.few(f"all-{name}", k, range(k, k + SLICE), lambda p: f"{sql}plate_id BETWEEN {p[0]} AND {p[-1]}")
            if name == "plate" and not rows:
                break  # no plate has these numbers
            tables[name] += rows
        if not rows and k > LAST:
            break
    when, solved, out = {}, {}, {}
    for r in tables["exposure"]:
        if r["jd_mid"] and r["year_mid"]:
            when.setdefault(int(r["plate_id"]), []).append((float(r["jd_mid"]), float(r["year_mid"])))
    for r in tables["process"]:
        if r["color_term"] and r["faint_limit"]:
            solved.setdefault(int(r["plate_id"]), []).append(r)
    for r in tables["plate"]:
        p = int(r["plate_id"])
        if r["numexp"] == "1" and not r["prism"].strip() and not r["grating"].strip() and p in when and p in solved:
            term = statistics.median(float(x["color_term"]) for x in solved[p])
            if RANGE[0] <= term < RANGE[1]:
                jd, year = (statistics.median(x[i] for x in when[p]) for i in (0, 1))
                out[p] = {"jd": jd + (num(r["site_longitude"]) if r["site_longitude"] else 0) / 360, "year": year, "term": term, "scope": f"{r['observatory']} / {r['telescope']}",  # from noon to noon at the telescope
                          "limit": statistics.median(float(x["faint_limit"]) for x in solved[p]), "sizes": {int(x["process_id"]): int(float(x["num_sources"] or 0)) for x in solved[p]}}
    return out


def curves(desk: Desk, name: str, k: int, part: list[dict]) -> list[list[dict]]:
    """Everything that was measured around each star, good or bad, on any plate."""
    for s in part:
        s["ra50"], s["dec50"] = at(s, 1950)
        s["reach"] = WIDE + s["pm"] * 60 / 1000
    sql = lambda p: ("SELECT plate_id, process_id, ra_icrs, dec_icrs, annular_bin, sextractor_flags, model_prediction, natmag, color_term, phot_range_flags FROM applause_dr4.source_calib WHERE "
                     + places([{"ra": s["ra50"] % 360, "dec": s["dec50"], "reach": s["reach"]} for s in p]))
    rows = []
    for i in range(0, len(part), 2):
        rows += desk.few(f"{name}-curve", k + i, part[i:i + 2], sql)
    return [[r for r in rows if daily.apart(s["ra50"], s["dec50"], float(r["ra_icrs"]), float(r["dec_icrs"])) <= s["reach"] + 0.1] for s in part]


def covering(desk: Desk, name: str, stars: list[dict]) -> dict[str, set[int]]:
    """The plates that cover each place, whether the star is there or not."""
    out = {}
    for i in range(0, len(stars), COVER):
        part = stars[i:i + COVER]
        mine = {s["id"]: pixel(*at(s, 1950)) for s in part}
        tag = hashlib.sha256(" ".join(mine).encode()).hexdigest()[:12]
        rows = desk.few(f"{name}-cover-{tag}", 0, part, lambda p: f"SELECT DISTINCT plate_id, healpix1024 FROM applause_dr4.solution_healpix WHERE healpix1024 IN ({', '.join(map(str, sorted({mine[s['id']] for s in p})))})")
        for s, h in mine.items():
            out[s] = {int(r["plate_id"]) for r in rows if int(r["healpix1024"]) == h}
    return out


def band(desk: Desk, ra: float, dec: float, process: int, many: int, targets: list[dict]) -> tuple[int, int]:
    """Where the numbers of the field are. A plate is numbered in strips, from one side to the other, so the field is one piece of about a tenth. A few single measurements, spread over all the numbers, show the way.
    If a plate has no such order, the piece comes out as large as the plate, and nothing is lost."""
    first, marks = 40_000_000_000_000 + process * 10_000_000, sorted({1 + round(i * (many - 1) / (MARKS - 1)) for i in range(MARKS)})
    rows = desk.few(f"map-{process}", 0, marks, lambda p: f"SELECT source_id, ra_icrs, dec_icrs FROM applause_dr4.source_calib WHERE source_id IN ({', '.join(str(first + n) for n in p)})",
                    lambda rows: [r for r in rows if r["ra_icrs"] and r["dec_icrs"] and not ours({"ra": float(r["ra_icrs"]), "dec": float(r["dec_icrs"])}, targets)], least=MARKS // 4)
    n = np.array([int(r["source_id"]) - first for r in rows])
    a, d, d0 = np.radians([float(r["ra_icrs"]) - ra for r in rows]), np.radians([float(r["dec_icrs"]) for r in rows]), math.radians(dec)
    deep = np.sin(d0) * np.sin(d) + np.cos(d0) * np.cos(d) * np.cos(a)
    if len(n) < 20 or deep.min() < 0.2:
        return 0, many + 2
    x, y = np.cos(d) * np.sin(a) / deep, (np.cos(d0) * np.sin(d) - np.sin(d0) * np.cos(d) * np.cos(a)) / deep
    order = np.argsort(np.argsort(n))
    far = lambda turn: x * math.cos(turn) + y * math.sin(turn)
    turn = max((math.radians(t / 2) for t in range(720)), key=lambda t: np.corrcoef(order, np.argsort(np.argsort(far(t))))[0, 1])
    along, reach = far(turn) * 648000 / math.pi, FIELD + MARGIN
    below, above = n[n < n[along >= -reach].min(initial=many + 2)], n[n > n[along <= reach].max(initial=-1)]
    return int(below.max(initial=0)), int(above.min(initial=many + 2))


def field(desk: Desk, s: dict, plate: int, process: int, plates: dict, targets: list[dict]) -> list[dict] | None:
    """Every star within 30 arcminutes, on one plate. The numbers of the measurements of a plate follow each other, so this reads a piece of one plate and not the sky. None when it is too heavy."""
    ra, dec = at(s, plates[plate]["year"])
    first, many = 40_000_000_000_000 + process * 10_000_000, plates[plate]["sizes"][process]
    side = FIELD / 3600
    where = f"dec_icrs BETWEEN {dec - side:.5f} AND {dec + side:.5f}"
    if abs(dec) + side < 89:
        a, b = ((ra + sign * side / math.cos(math.radians(abs(dec) + side))) % 360 for sign in (-1, 1))
        where += f" AND ra_icrs BETWEEN {a:.5f} AND {b:.5f}" if a < b else f" AND (ra_icrs >= {a:.5f} OR ra_icrs <= {b:.5f})"
    near = [t for t in targets if abs(t["dec"] - dec) < 2 * side]
    ok = lambda rows: [r for r in rows if daily.apart(ra, dec, float(r["ra_icrs"]), float(r["dec_icrs"])) <= FIELD and not ours({"ra": float(r["ra_icrs"]), "dec": float(r["dec_icrs"])}, near)]
    sql = lambda p: ("SELECT source_id, ra_icrs, dec_icrs, annular_bin, sextractor_flags, natmag, cat_natmag, phot_range_flags FROM applause_dr4.source_calib WHERE "
                     f"source_id BETWEEN {first + p[0]} AND {first + p[-1]} AND model_prediction >= 0.8 AND {where}")

    def read(lo: int, hi: int) -> list[dict]:
        n = max(1, math.ceil((hi - lo) / STEP))
        cuts = [lo + (hi - lo) * i // n for i in range(n + 1)]
        return [r for a, b in zip(cuts, cuts[1:]) for r in desk.few(f"field-{process}-{s['id']}", a, range(a, b), sql, ok, least=STEP // 8)]

    if not many:
        return None
    try:
        lo, hi = band(desk, ra, dec, process, many, targets)
        rows, more = read(lo, hi), max(1, (hi - lo) // 12)
        while lo > 0 and any(int(r["source_id"]) - first < lo + more // 2 for r in rows):  # a star too near the end of the piece: there may be others after it
            lo, rows = max(0, lo - more), read(max(0, lo - more), lo) + rows
        while hi < many + 2 and any(int(r["source_id"]) - first >= hi - more // 2 for r in rows):
            rows, hi = rows + read(hi, min(many + 2, hi + more)), min(many + 2, hi + more)
        return rows
    except Slow:
        return None


# ---------------------------------------------------------------- the curve

def state(r: dict) -> str:
    """Good, burnt or bad. Blended is 2, saturated 4, cut 8, and above it the measurement is damaged. A neighbour that touches only a little, 1, passes."""
    flags, reach = int(r["sextractor_flags"] or 0), int(r["phot_range_flags"] or 0)
    if "model_prediction" in r and not float(r["model_prediction"] or 0) >= 0.8 or int(r["annular_bin"] or 9) >= 9 or flags & ~5 or not r["natmag"] or reach == 2:
        return "bad"
    return "burnt" if flags & 4 or reach == 1 else "good"


def points(s: dict, rows: list[dict], cover: set[int], plates: dict[int, dict]) -> tuple[hunt.Plates, dict[str, dict]]:
    """One point for each plate. Magnitudes are away from what Gaia predicts. `limit` is half a magnitude less deep, because `hunt` asks for only half."""
    by: dict[int, list[dict]] = {}
    for r in rows:
        by.setdefault(int(r["plate_id"]), []).append(r)
    out, about = [], {}
    for p in sorted((set(by) | cover) & set(plates)):
        q = plates[p]
        place = at(s, q["year"])
        off = [(daily.apart(*place, float(r["ra_icrs"]), float(r["dec_icrs"])), r) for r in by.get(p, [])]
        near, limit = [(d, r) for d, r in off if d <= WIDE], q["limit"] - predicted(s, q["term"])
        mag, kind, process, seen = math.nan, "missing", min(q["sizes"]), math.nan
        if near:
            best: dict[str, tuple] = {}  # one for each scan, the nearest
            for d, r in near:
                if d <= NEAR and (r["process_id"] not in best or d < best[r["process_id"]][0]):
                    best[r["process_id"]] = (d, r)
            use = [r for _, r in best.values() if state(r) == "good"] or [r for _, r in best.values() if state(r) == "burnt"]
            if not use:
                continue  # something is there, and it does not count: the plate says nothing
            kind = state(use[0])
            mag = statistics.median(float(r["natmag"]) - predicted(s, num(r["color_term"]) if r["color_term"] else q["term"]) for r in use)
            process, seen = min(int(r["process_id"]) for r in use), statistics.median(float(r["natmag"]) for r in use)
        elif p not in cover or s["pm"] > SWIFT:
            continue
        out.append((q["jd"], mag, limit - (DEEPER - hunt.MARGIN), kind == "good", kind == "burnt", q["scope"], str(p)))
        about[str(p)] = {"process": process if process in q["sizes"] else min(q["sizes"]), "seen": seen, "limit": q["limit"]}
    out.sort(key=lambda r: (r[0], r[6]))
    types = (float, float, float, bool, bool, str, str)
    table = lambda rows: hunt.agree(hunt.Plates(*(np.array([r[i] for r in rows], dtype=t) for i, t in enumerate(types))))
    plain = table([(r[0], about[r[6]]["seen"], about[r[6]]["limit"] - (DEEPER - hunt.MARGIN), *r[3:]) for r in out])  # the same with the brightness as it was measured, and nothing from Gaia
    usual = float(np.median(plain.mag[plain.good])) if plain.good.any() else math.nan
    for i, name in enumerate(plain.plate):
        about[name]["plain"] = float(plain.limit[i] if np.isnan(plain.mag[i]) else plain.mag[i]) - usual
    return table(out), about


# ---------------------------------------------------------------- the two steps

def ring(s: dict, rows: list[dict] | None, year: float) -> bool:
    """Can this plate say that the star is missing? The three nearest stars tell if the place is in the outer ring."""
    near = sorted((daily.apart(*at(s, year), float(r["ra_icrs"]), float(r["dec_icrs"])), int(r["annular_bin"] or 9)) for r in rows or [])[:3]
    return len(near) == 3 and near[0][0] <= GAP and all(b < 9 for _, b in near)


def beside(s: dict, year: float, bright: float, far: float, rows: list[dict] | None, cut: Cut) -> dict:
    """The star against every star of its brightness on the same plate. `far` is how far it is from its usual."""
    place = at(s, year)
    others = [abs(float(r["natmag"]) - float(r["cat_natmag"])) for r in rows or [] if state(r) == "good" and r["cat_natmag"] and abs(float(r["natmag"]) - bright) <= 1 and daily.apart(*place, float(r["ra_icrs"]), float(r["dec_icrs"])) > WIDE]
    typical, top = (statistics.median(others), max(others)) if others else (math.nan, math.nan)
    return {"like": len(others), "far": round(far, 2), "typical": round(typical, 2), "top": round(top, 2), "passed": len(others) >= PEERS and far >= cut.times * typical and far >= typical + 1 and far > top}


def judge(s: dict, p: hunt.Plates, about: dict, plates: dict, opened: dict[str, list | None], cut: Cut = CUTS[0]) -> dict:
    """The two steps on one star. `needs` is the next plate to open, when the answer still depends on it. A field costs minutes, so a plate is only opened if it can still make the event pass."""
    out = {"good": int(p.good.sum()), "events": 0, "lead": None, "needs": None}
    if out["good"] < GOOD:
        return out
    year = lambda i: plates[int(p.plate[i])]["year"]
    blind = np.array([bool(np.isnan(p.mag[i])) and p.plate[i] in opened and not ring(s, opened[p.plate[i]], year(i)) for i in range(len(p.jd))], dtype=bool)
    lost = p.jd[blind]
    p = hunt.Plates(*(getattr(p, f)[~blind] for f in hunt.Plates.__dataclass_fields__))
    (usual, step), states = hunt.normal(p), hunt.states(p)
    found = [e for e in hunt.events(p) if e.nights >= 2 and (e.kind == "disappearance" or len(set(p.series[np.isin(p.plate, e.plates)])) >= cut.scopes)]
    out["events"] = len(found)

    def walk(e: hunt.Event, dream: bool) -> dict | str | None:
        """A lead, the plate that has to be opened first, or nothing. In the dream every plate that was not opened yet would pass."""
        fade = e.kind == "disappearance"
        odd = sorted((i for i in range(len(p.jd)) if p.plate[i] in set(e.plates) and states[i] == (-1 if fade else 1)), key=lambda i: (-about[p.plate[i]]["limit"], p.jd[i]))
        room, nights, scopes, passed = OPEN - int(((lost >= e.start) & (lost <= e.end)).sum()), set(), set(), []
        for i in odd:
            if room <= 0:
                break
            night = math.floor(p.jd[i])
            if night in nights:
                continue
            gone, plain = bool(np.isnan(p.mag[i])), about[p.plate[i]]["plain"] * (1 if fade else -1) >= step  # the colour alone cannot make a change
            closed = p.plate[i] not in opened and (gone or plain and len(passed) < cut.plates)
            if closed and not dream:
                return str(p.plate[i])
            room -= 1
            nights.add(night)
            scopes.add(p.series[i])
            deep = about[p.plate[i]]["limit"]
            bright = deep - (p.limit[i] + DEEPER - hunt.MARGIN) + usual if gone else about[p.plate[i]]["seen"]  # where it is missing, the brightness that it would have there
            seen = beside(s, year(i), bright, abs(float(p.limit[i] if gone else p.mag[i]) - usual), opened.get(p.plate[i]), cut) | {"plate": str(p.plate[i]), "year": round(year(i), 2), "missing": gone}
            if plain and (closed or seen["passed"]):
                passed.append(seen)
            if len(passed) >= cut.plates and (not fade or len(nights) >= NIGHTS and len(scopes) >= hunt.SERIES):
                return {"kind": "fade" if fade else "flash", "year": round(year(i), 2), "size": e.size, "nights": e.nights, "plates": [x["plate"] for x in passed], "looks": passed}
        return None

    for e in sorted(found, key=lambda e: (-e.size, e.start)):
        if walk(e, True) and (said := walk(e, False)):
            return out | ({"needs": said} if isinstance(said, str) else {"lead": said})
    return out


# ---------------------------------------------------------------- the proofs

NAMES = ["id", "name", "measured", "good", "events", "opened", "lead", "year", "size", "nights", "plates"]


def verdict(which: str, rows: list[dict], end: bool) -> str:
    """What the rule says about the stars looked at so far. Empty while it still has to go on."""
    tried, leads = [r for r in rows if r["good"] >= GOOD], sum(bool(r["lead"]) for r in rows)
    if which == "key":
        if len(tried) < KEY and not end:
            return ""
        if len(tried) < FEWEST:
            return f"the key cannot say anything: only {len(tried)} stars have {GOOD} good points"
        return f"{'PASSED' if leads * 3 >= len(tried) else 'FAILED'}: {leads} of {len(tried)} known stars came back, and the rule asks for one in three"
    said = f"{leads} false leads in {len(tried)} ordinary stars"
    if leads > ENOUGH[-1][1]:
        return f"FAILED: {said}"
    if any(len(tried) >= n and leads <= most for n, most in ENOUGH):
        return f"PASSED: {said}"
    return f"not enough stars in the list: {said}" if end else ""


def proof(out: Path, key: str | None, which: str, level: int = 0, only: int = 0) -> str:
    """`only` is a trial: it stops at so many stars with enough good points, and opens one field of each, whatever the curve says."""
    stars, tag = chosen(which)
    desk, targets, cut, skip = Desk(out, key), listed(), CUTS[level], 0
    if which == "ordinary" and level:  # only stars that no cut has used
        before = [out / f"ordinary-{n}.csv" for n in range(level)]
        if not all(f.exists() for f in before):
            raise Stop("a tighter cut comes only after the one before it")
        skip = sum(len(list(csv.DictReader(f.open(encoding="utf8")))) for f in before)
    block = 2 if only else BLOCK
    todo = stars[skip:MOST] if which == "key" else stars[skip:]
    plates, name, rows, said, silent = archive(desk), f"{which}-{tag}", [], "", False
    rich = lambda s, r: points(s, r, set(), plates)[0].good.sum() >= GOOD  # the plates without the star cannot add a good point
    try:
        if which == "key" and not only:  # the curves first: with too few stars the key says nothing, and no field is worth opening
            many = 0
            for k in range(0, len(todo), 2):
                part = todo[k:k + 2]
                many += sum(rich(s, r) for s, r in zip(part, curves(desk, name, k, part)))
                if many >= KEY:
                    todo = todo[:k + 2]
                    break
            silent = many < FEWEST
        for k in range(0, len(todo), block):
            part = todo[k:k + block]
            lines = curves(desk, name, skip + k, part)
            enough = [s for s, r in zip(part, lines) if not silent and rich(s, r)]
            cover = covering(desk, name, enough)
            for s, r in zip(part, lines):
                p, about = points(s, r, cover.get(s["id"], set()), plates)
                opened: dict[str, list | None] = {}
                if only and p.good.sum() >= GOOD:  # how heavy is a field?
                    i = str(p.plate[p.good][0])
                    field(desk, s, int(i), about[i]["process"], plates, targets)
                while (j := judge(s, p, about, plates, opened, cut))["needs"] and not silent:
                    opened[j["needs"]] = field(desk, s, int(j["needs"]), about[j["needs"]]["process"], plates, targets)
                x = j["lead"] or {}
                rows.append({"id": s["id"], "name": s.get("name", ""), "measured": len({int(q["plate_id"]) for q in r} & set(plates)), "good": j["good"], "events": j["events"], "opened": len(opened), "lead": x.get("kind", ""), "year": x.get("year", ""),
                             "size": x.get("size", ""), "nights": x.get("nights", ""), "plates": " ".join(x.get("plates", []))})
                if only and sum(r["good"] >= GOOD for r in rows) >= only:
                    said = "only a trial"
                if said := said or verdict(which, rows, False):
                    break
            if said:
                break
        said = said or verdict(which, rows, True)
    except Stop as e:
        tried = [r for r in rows if r["good"] >= GOOD]
        raise Stop(f"{e}. So far {len(rows)} stars are ready, {len(tried)} with {GOOD} good points, {sum(r['opened'] for r in rows)} fields, {sum(bool(r['lead']) for r in rows)} leads. {desk.asked} questions now") from None
    finally:
        if not only:
            for end in ("", "-part"):
                (out / f"{which}-{level}{end}.csv").unlink(missing_ok=True)
            with (out / f"{which}-{level}{'' if said else '-part'}.csv").open("w", encoding="utf8", newline="") as f:
                w = csv.DictWriter(f, NAMES, lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
    tried = [r for r in rows if r["good"] >= GOOD]
    return "\n".join([f"{which}, cut {level}: {said}", f"{len(rows)} stars asked, {len(tried)} with {GOOD} good points, {sum(r['events'] > 0 for r in tried)} with an event on the curve, {sum(r['opened'] for r in rows)} fields opened",
                      "leads: " + (", ".join(f"{k} {n}" for k, n in Counter(r["lead"] for r in rows if r["lead"]).items()) or "none"), f"{len(plates)} plates of the archive count. {desk.asked} questions now, the slowest {desk.slow:.0f} s without the pause of {PAUSE:.0f} s"])
