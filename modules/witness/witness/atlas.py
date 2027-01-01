"""The eight supernovas in the photos of ATLAS, another telescope. The rule is in hunts/atlas-eight.md. Twelve places more, with the same rule: hunts/atlas-twelve.md.

    python -X utf8 -m witness.atlas ask --out <folder>                # only on GitHub: brings the sixteen answers
    python -X utf8 -m witness.atlas south --out <folder>              # only on GitHub: can ATLAS serve when the alerts of ZTF stop?
    python -X utf8 -m witness.atlas table <folder 1> <folder 2>       # compares two separate rounds, writes atlas-eight.csv
    python -X utf8 -m witness.atlas judge [--visits]                  # applies the rule to that file, read from the disk
    python -X utf8 -m witness.atlas twelve --out <folder>             # only on GitHub: brings the 24 answers of the twelve places
    python -X utf8 -m witness.atlas collect --out <folder>            # only on GitHub: brings what "twelve" asked and left in the line. It never makes a request
    python -X utf8 -m witness.atlas table <1> <2> --twelve <file>     # the same comparison, to a file that is not for the repository
    python -X utf8 -m witness.atlas judge --twelve <file> --sealed <file>  # needs the sealed part of the rule, and checks that it is the one of the rule

The key comes only from the variable ATLAS. It goes to one address, is never printed and is in no file. An answer that is an error
is never shown either: only a word of ours. The name of the account, which comes in every answer, is left out.
"""
import argparse
import csv
import hashlib
import http.client
import io
import json
import math
import os
import re
import statistics
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from witness.disk import disk
from witness.zfps import OURS, PLACES

TABLE = Path(__file__).resolve().parents[1] / "hunts" / "atlas-eight.csv"
SITE = "https://fallingstar-data.com"
QUEUE = f"{SITE}/forcedphot/queue/"
AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
SPAN, YEAR = 30.0, 365.0  # days to each side of our first photo, and how much earlier the control is
PAUSE, LOOK, LONGEST = 3, 30, 160 * 60  # seconds: between two requests, between two looks at the line, and the whole run
PATIENCE, MOST, UNSEEN, PAGES = 20, 3, 5, 30  # failures in a row, requests for one place in a run counting every one, and looks at the line without a request that got in, and pages of the line
ONE_ROUND = timedelta(hours=1)  # the requests of one round are made within minutes

FIRST = {name: photos[0][1] for name, photos in OURS.items()} | {"SN 2024jz": 60311.55956}  # of SN 2024jz, the first that passed our cut
RECORD = {"SN 2024ahv": 60325.85154, "SN 2021qvv": 59388.25699, "SN 2021smj": 59402.28600, "SN 2022ubg": 59832.54,
          "SN 2021bhd": 59242.58800, "SN 2020xqj": 59140.69100, "SN 2022acfz": 59913.47551, "SN 2024jz": 60312.65}
PAGE = {"SN 2022ubg": 59835.53825, "SN 2024jz": 60314.64131}  # the later time of the TNS page, when a note has an older one
NOT_BLIND = {"SN 2022ubg": "not blind", "SN 2024jz": "not blind", "SN 2021bhd": "not blind for 24 January 2021"}
NEW_REFERENCES = (58417.0, 58882.0)  # ATLAS changed its reference photos, by its own page of questions

COLUMNS = ["MJD", "m", "dm", "uJy", "duJy", "F", "err", "chi/N", "RA", "Dec", "x", "y", "maj", "min", "phi", "apfit", "mag5sig", "PA_DEG", "Sky", "Obs"]
NEEDED = {"MJD", "uJy", "duJy", "F", "err", "x", "y", "maj", "min", "apfit", "mag5sig", "Sky", "Obs"}
OUR_SCALE = 10 ** -0.44  # from the scale where the magnitude is 25 to microjansky
CLOSE = {"o": "rig", "c": "gri"}  # our filters, from the closest to each one of ATLAS
SEES, WEAK, REST = 5.0, 3.0, 3.0
PHOTOS, GAP, ZEROS, CONTROLS, AFTER = 3, 0.15, 4, 10, 2
EARLY, BEFORE_RECORD = 10.0, 0.05

# The test for docs/after-ztf.md, chosen on 30 December 2026 before any request. The supernovas are the six southernmost, below -30 degrees, that the
# public list of the ASAS-SN Sky Patrol V3 had with a kind, magnitude 19 or brighter at the discovery, a discoverer that is not ATLAS, and 9 days or more between the discovery and LAST: place, MJD of the discovery.
# Changed still before any request: AT 2026aqny left, because only 4 days had passed since its discovery, and the next one of the list, AT 2026alxu, came in.
LAST = 61404.5  # no request ends later than this, 30 December 2026 at 12:00 UTC, so it is the same request on any day
SOUTH = {"AT 2026amms": (178.85198, -50.3021, 61381.0600), "AT 2026apjr": (199.16841, -45.89874, 61395.0700), "AT 2026amyp": (338.55993, -41.23468, 61385.4488),
         "SN 2026alzj": (183.89546, -35.62976, 61379.0600), "SN 2026albk": (48.11613, -35.59054, 61373.4739),
         "AT 2026alxu": (45.22804, -32.59123, 61379.4822)}
# The six stars of 28 December that ZTF saw changing and ASAS-SN measured in the same hours: place, MJD of the alert, change in magnitudes, below zero is brighter.
CHANGED = {"ZTF18acmrfpz": (108.22270, -4.15901, 61402.37863, -0.91), "ZTF18achctoi": (91.14692, 21.75444, 61402.35134, 0.51), "ZTF18adaihgh": (115.97013, -17.78472, 61402.37720, -0.47),
           "ZTF18adawpem": (115.40832, -24.70973, 61402.37672, 0.43), "ZTF19aadledt": (120.67524, -9.42887, 61402.44183, 0.32), "ZTF19aakqkjr": (120.38129, -22.04411, 61402.37672, -0.32)}
CHANGED_AGAIN = 61391.823  # 17 December 2026, 19:45 UTC: new reference photos, in the middle of the days of most of the six in the south
SAME_HOURS, CHANGE = 0.125, 0.3  # days to each side of the alert, and the change that Stars asks for

# The twelve places of hunts/atlas-twelve.md: where, and the MJD of the first known record.
TWELVE = {"P01": (248.055458, 44.402861, 60683.63795), "P02": (253.490000, -9.702833, 59650.61169), "P03": (55.391042, -2.780556, 60295.35742),
          "P04": (146.395500, 7.172306, 60284.57185), "P05": (251.215875, 52.767056, 60309.63751), "P06": (119.383417, 59.085528, 60561.21454),
          "P07": (28.186958, -3.398917, 60259.87605), "P08": (146.583833, 3.071250, 60302.84800), "P09": (10.884375, 14.342750, 59509.41600),
          "P10": (30.490542, 44.808917, 58816.33399), "P11": (67.358042, 16.570639, 59063.60600), "P12": (349.662875, 15.959194, 60504.53104)}
SINCE, UNTIL, SEARCHED = 60.0, 30.0, 30.0  # days before and after the record that we ask for, and how long before it we searched our own photos
SEALED = "ed85ac06ecfce491fa9538a084163d7622b02db54624eecc336f812667910894"  # SHA-256 of the part of the rule that stays closed until the owner decides

Photo = tuple[str, float, str, float, float]  # exposure, MJD, filter, our brightness and our error, as in OURS
Request = tuple[str, str]  # the supernova, and "main" or "control". In the other test, "south" or "star"


class Stop(Exception):
    """A word of ours, safe to print."""


def wanted() -> dict[Request, dict]:
    out = {}
    for name, (ra, dec) in PLACES.items():
        for window, back in (("main", 0.0), ("control", YEAR)):
            middle = FIRST[name] - back
            out[name, window] = {"ra": ra, "dec": dec, "mjd_min": round(middle - SPAN, 5), "mjd_max": round(middle + SPAN, 5), "use_reduced": False,
                                 "send_email": False, "comment": f"old-light atlas-eight {name} {window}"}
    return out


def wanted_south() -> dict[Request, dict]:
    """The supernovas on the difference photos. The stars on the photos themselves, because ATLAS changed its reference photos on 17 December 2026."""
    out = {}
    for name, (ra, dec, when) in SOUTH.items():
        out[name, "south"] = {"ra": ra, "dec": dec, "mjd_min": round(when - 30, 5), "mjd_max": round(min(when + 10, LAST), 5), "use_reduced": False}
    for name, (ra, dec, when, _) in CHANGED.items():
        out[name, "star"] = {"ra": ra, "dec": dec, "mjd_min": round(when - 60, 5), "mjd_max": round(min(when + 5, LAST), 5), "use_reduced": True}
    return {r: w | {"send_email": False, "comment": f"old-light after-ztf {r[0]} {r[1]}"} for r, w in out.items()}


def wanted_twelve() -> dict[Request, dict]:
    return {(name, window): {"ra": ra, "dec": dec, "mjd_min": round(record - back - SINCE, 5), "mjd_max": round(record - back + UNTIL, 5), "use_reduced": False,
                             "send_email": False, "comment": f"old-light atlas-twelve {name} {window}"}
            for name, (ra, dec, record) in TWELVE.items() for window, back in (("main", 0.0), ("control", YEAR))}


# ---- the requests

class Still(urllib.request.HTTPRedirectHandler):
    """The key goes to the address we wrote and nowhere else."""

    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(Still)


def fits(task: dict, want: dict) -> bool:
    """Is it the request that we made? If ATLAS rounded a number or left the comment out, it is not known as ours, and nobody may ask again because of that."""
    try:
        return task["comment"] == want["comment"] and bool(task.get("use_reduced")) == want["use_reduced"] and int(task["id"]) > 0 and all(abs(task[k] - want[k]) < 1e-6 for k in ("ra", "dec", "mjd_min", "mjd_max"))
    except (KeyError, TypeError, ValueError):
        return False


class Atlas:
    def __init__(self, key: str, wants: dict[Request, dict] | None = None):
        self.key, self.wants, self.end, self.failures = key, wants or wanted(), time.monotonic() + LONGEST, 0

    def wait(self, seconds: float) -> None:
        if time.monotonic() + seconds > self.end:
            raise Stop("no time left. The requests stay in the line of ATLAS, and the next run finds them")
        time.sleep(seconds)

    def call(self, url: str, body: dict | None = None, method: str | None = None) -> tuple[int, bytes]:
        """One answer that is good, or gone (404). It waits when ATLAS asks to, and never repeats a new request by itself."""
        url = url.replace("http://", "https://", 1) if url.startswith("http://") else url
        if not url.startswith(f"{SITE}/"):
            raise Stop("an address outside ATLAS")
        headers = {"Authorization": f"Token {self.key}", "Accept": "application/json", "User-Agent": AGENT}
        data = None
        if body is not None:
            data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
        while True:
            pause = 0.0
            try:
                with OPENER.open(urllib.request.Request(url, data, headers, method=method), timeout=60) as r:
                    answer = r.status, r.read()
                self.failures = 0
                return answer
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return 404, b""
                if e.code in (401, 403):
                    raise Stop("ATLAS did not take the key") from None
                if e.code != 429 and e.code < 500:
                    raise Stop("ATLAS did not take the request") from None
                told = (e.headers.get("Retry-After") or "").strip()
                pause = float(told) if told.isdigit() else 30.0
                again = e.code == 429 or body is None
            except (OSError, ValueError, http.client.HTTPException):  # no connection, or a broken answer
                pause, again = 30.0, body is None
            self.failures += 1
            if self.failures >= PATIENCE:
                raise Stop("ATLAS is not answering")
            self.wait(pause)
            if not again:  # it may have got in, so the line has to be read before another try
                return 0, b""

    def mine(self) -> dict[Request, dict]:
        """Our own requests that are in the line now. The others of the same account are not touched."""
        out, url, wants = {}, f"{QUEUE}?format=json&pagesize=100", self.wants
        names = {w["comment"]: r for r, w in wants.items()}
        for _ in range(PAGES):
            if not url:
                break
            try:
                page = json.loads(self.call(url)[1])
                tasks, url = page["results"], page.get("next")
            except (ValueError, KeyError, TypeError):
                raise Stop("the line of ATLAS came in another form") from None
            for t in tasks:
                request = names.get(t.get("comment"))
                if request and fits(t, wants[request]):
                    out.setdefault(request, t)
        if url:
            raise Stop("the line of ATLAS has no end")
        return out

    def new(self, want: dict) -> bool:
        """Makes one request. False if no answer came back, and then the line has to be read before another try."""
        status, body = self.call(QUEUE, want)
        if not status:
            return False
        try:
            task = json.loads(body)
        except ValueError:
            task = None
        if status != 201 or not isinstance(task, dict) or not fits(task, want):
            raise Stop("ATLAS took a request and did not give it back as we made it, so we would not know it in the line. Nothing more was asked")
        return True

    def remove(self, task: dict) -> bool:
        return self.call(f"{QUEUE}{int(task['id'])}/", method="DELETE")[0] in (204, 404)


def ask(out: Path, key: str, wants: dict[Request, dict] | None = None) -> dict[Request, dict]:
    """Asks what is not in the line yet, waits, saves everything, and only then deletes the requests there."""
    out.mkdir(parents=True, exist_ok=True)
    wants = wants or wanted()
    atlas, made, unseen, saved = Atlas(key, wants), Counter(), Counter(), {}
    inside = set()  # got in, and did not fail there
    while len(saved) < len(wants):
        line = atlas.mine()
        for request, want in wants.items():
            if request in saved:
                continue
            task = line.get(request)
            if task is None and request in inside:  # never asked again: the line may be late
                unseen[request] += 1
                if unseen[request] > UNSEEN:
                    raise Stop("a request that got in is not in the line of ATLAS")
            elif task is None:
                if made[request] >= MOST:
                    raise Stop(f"{MOST} requests for one place, and no answer. Nothing more was asked")
                atlas.wait(PAUSE)
                made[request] += 1
                if atlas.new(want):
                    inside.add(request)
            elif task.get("finishtimestamp"):
                text = answer(atlas, task)
                if text is None:
                    if not atlas.remove(task):
                        raise Stop("ATLAS could not measure one of the places")
                    inside.discard(request)
                    continue
                (out / file(request)).write_text(text, encoding="utf-8", newline="\n")
                saved[request] = task
        print(f"{len(saved)} of {len(wants)} answers", flush=True)
        if len(saved) < len(wants):
            atlas.wait(LOOK)
    finish(atlas, out, saved)
    return saved


def collect(out: Path, key: str, wants: dict[Request, dict]) -> dict[Request, dict]:
    """Brings the answers of a round that was asked before and did not fit in one run. It never makes a request, and deletes nothing before all are saved."""
    out.mkdir(parents=True, exist_ok=True)
    atlas, saved, unseen = Atlas(key, wants), {}, 0
    while len(saved) < len(wants):
        line = atlas.mine()
        gone = [r for r in wants if r not in line and r not in saved]
        asked = {r: datetime.fromisoformat(t["timestamp"]) for r, t in line.items()}
        print(f"{len(line)} of {len(wants)} requests in the line" + (f", asked from {min(asked.values()):%Y-%m-%d %H:%M} to {max(asked.values()):%Y-%m-%d %H:%M}" if asked else ""), flush=True)
        if late := [r for r, t in asked.items() if t - min(asked.values()) > ONE_ROUND]:
            print(*(f"asked later: {' '.join(r)}, {asked[r]:%Y-%m-%d %H:%M}" for r in late), sep="\n")
            raise Stop("these are requests of two rounds. Nothing was asked, and nothing was deleted")
        unseen = unseen + 1 if gone else 0  # one look may miss a request, when the pages of the line move
        if unseen > UNSEEN:
            print("not in the line:", ", ".join(" ".join(r) for r in gone))
            raise Stop("a request is gone. Nothing was asked, and nothing was deleted")
        for request, task in line.items():
            if request not in saved and task.get("finishtimestamp"):
                text = answer(atlas, task)
                if text is None:
                    raise Stop(f"ATLAS could not measure {' '.join(request)}. Nothing was asked, and nothing was deleted")
                (out / file(request)).write_text(text, encoding="utf-8", newline="\n")
                saved[request] = task
        print(f"{len(saved)} of {len(wants)} answers", flush=True)
        if len(saved) < len(wants):
            atlas.wait(LOOK)
    finish(atlas, out, saved)
    return saved


def finish(atlas: Atlas, out: Path, saved: dict[Request, dict]) -> None:
    """Everything is saved: writes the list of the requests and deletes them there."""
    with (out / "requests.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["name", "window", "request", "asked", "finished"])
        w.writerows([*r, int(t["id"]), t.get("timestamp"), t["finishtimestamp"]] for r, t in saved.items())
    left = sum(not atlas.remove(t) for t in saved.values())
    for _ in range(3):  # a request that went in twice
        left += sum(not atlas.remove(t) for t in atlas.mine().values())
    print(f"{left} requests could not be deleted there" if left else "all requests deleted there")


def answer(atlas: Atlas, task: dict) -> str | None:
    """The table, an empty text when ATLAS has no photo there, or None when it failed."""
    if error := task.get("error_msg"):
        return "" if error.strip().lower().startswith("no data returned") else None
    if not task.get("result_url"):
        return None
    status, body = atlas.call(task["result_url"])
    text = body.decode("utf-8", "replace").replace("\r\n", "\n")
    if status != 200:
        return None
    read(text)
    return text


def file(request: Request) -> str:
    return f"{request[0].split()[-1]}-{request[1]}.txt"


# ---- the table

def read(text: str) -> list[dict]:
    """The lines of one answer, by the names of the columns. One that is cut short is not an answer."""
    if not text:
        return []
    lines = text.split("\n")
    names = lines[0].lstrip("#").split()
    if not lines[0].startswith("###") or NEEDED - set(names) or lines[-1]:  # only the shape is said, never what is in it
        raise Stop(f"an answer of ATLAS came in another form: {len(lines)} lines, {len(names)} names, {len(NEEDED - set(names))} missing, {'no ' if lines[-1] else ''}end of line")
    rows = [line.split() for line in lines[1:-1] if line.strip()]
    if bad := next((r for r in rows if len(r) != len(names)), None):
        raise Stop(f"an answer of ATLAS came in another form: {len(bad)} values for {len(names)} names")
    return [{k: v for k, v in zip(names, r) if k in COLUMNS} for r in rows]


def table(one: Path, two: Path, to: Path = TABLE, wants: dict[Request, dict] | None = None) -> list[Request]:
    """Writes everything that came. The places where the two rounds differ are marked and returned."""
    wants = wants or wanted()
    ids = [{r["request"] for r in csv.DictReader(io.StringIO(disk(f / "requests.csv").decode()))} for f in (one, two)]
    if any(len(i) != len(wants) for i in ids) or ids[0] & ids[1]:
        raise Stop("these are not two separate rounds")
    differ, out = [], []
    for request in wants:
        first, second = (read(disk(f / file(request)).decode()) for f in (one, two))
        order = [sorted(rows, key=lambda r: (float(r["MJD"]), r["Obs"])) for rows in (first, second)]
        if order[0] != order[1]:
            differ.append(request)
        for r in order[0] or order[1]:  # when only one round has photos, they stay in the table, marked
            out.append({"name": request[0], "window": request[1], "same": "no" if request in differ else "yes"} | r)
    with to.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["name", "window", "same", *COLUMNS], lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(out)
    return differ


# ---- the rule

def good(r: dict) -> bool:
    v = {k: float(r[k]) for k in NEEDED - {"F", "Obs"}}
    return (r["F"] in CLOSE and all(math.isfinite(x) for x in v.values()) and 0 < v["duJy"] < 10000 and v["err"] == 0 and 100 < v["x"] < 10460 and 100 < v["y"] < 10460
            and 1.6 < v["maj"] < 5 and 1.6 < v["min"] < 5 and -1 < v["apfit"] < -0.1 and v["mag5sig"] > 17 and v["Sky"] > 17)


def average(photos: list[tuple[float, float]]) -> tuple[float, float]:
    middle = statistics.median(f for f, _ in photos)
    kept = [(f, e) for f, e in photos if abs(f - middle) <= 3 * e] or photos
    total = sum(1 / e ** 2 for _, e in kept)
    error = 1 / math.sqrt(total)
    if len(kept) > 1:
        error = max(error, statistics.stdev(f for f, _ in kept) / math.sqrt(len(kept)))
    return sum(f / e ** 2 for f, e in kept) / total, error


def visits(rows: list[dict]) -> list[dict]:
    """The runs of photos of one telescope in one filter. Those with fewer than three good photos decide nothing and are left out."""
    groups, seen = {}, set()
    for r in sorted((r for r in rows if good(r)), key=lambda r: float(r["MJD"])):
        if r["Obs"] in seen:
            continue
        seen.add(r["Obs"])
        runs = groups.setdefault((r["Obs"][:3], r["F"]), [])
        if not runs or float(r["MJD"]) - float(runs[-1][-1]["MJD"]) >= GAP:
            runs.append([])
        runs[-1].append(r)
    out = []
    for (telescope, band), runs in groups.items():
        for run in runs:
            if len(run) < PHOTOS:
                continue
            photos = [(float(r["uJy"]), float(r["duJy"])) for r in run]
            flux, error = average(photos)
            rest = average(sorted(photos)[:-1])
            out.append({"telescope": telescope, "band": band, "start": float(run[0]["MJD"]), "end": float(run[-1]["MJD"]), "photos": len(run), "flux": flux, "error": error, "rest": rest})
    return sorted(out, key=lambda v: v["start"])


def settle(main: list[dict], control: list[dict], first: float) -> tuple[list[dict], list[dict], float]:
    """Takes the zero away and puts the real noise in. Visits in a filter with no zero decide nothing and are left out."""
    quiet = [v for v in main if first - SPAN <= v["start"] and v["end"] <= first - EARLY]
    pulls, zeros, back = [], {}, {}
    for band in CLOSE:
        for group, to in ((control, back), (quiet, zeros)):
            some = [v for v in group if v["band"] == band]
            if len(some) >= ZEROS:
                to[band] = statistics.median(v["flux"] for v in some)
                pulls += [abs(v["flux"] - to[band]) / v["error"] for v in some]
    noise = max(1.0, 1.4826 * statistics.median(pulls)) if pulls else 1.0

    def put(v: dict, zero: float, more: float) -> dict:
        error, rest = noise * math.hypot(v["error"], more), noise * math.hypot(v["rest"][1], more)
        return v | {"flux": v["flux"] - zero, "error": error, "signal": (v["flux"] - zero) / error, "rest": (v["rest"][0] - zero) / rest}

    ready = [put(v, zeros[v["band"]], 0.0) if v["band"] in zeros else put(v, 0.0, abs(back[v["band"]])) for v in main if v["band"] in zeros or v["band"] in back]
    return ready, [put(v, back[v["band"]], 0.0) for v in control if v["band"] in back], noise


def sees(v: dict) -> bool:
    return v["signal"] >= SEES and v["rest"] >= REST


def expected(ours: list[Photo], v: dict) -> float | None:
    """What the star has to have there at least, in microjansky, if it did not fade since our last night before the visit. None when no photo of ours before it has the star."""
    before = [p for p in ours if p[1] < v["end"]]
    if not before:
        return None
    last = max(p[1] for p in before)
    night = [p for p in before if last - p[1] < 0.5]
    band = next(b for b in CLOSE[v["band"]] if any(p[2] == b for p in night))
    least = min(flux - error for _, _, b, flux, error in night if b == band) * OUR_SCALE
    return least * 10 ** (-0.4 * (1.0 if v["band"] == "c" and band in "ri" else 0.5))


def fading(ours: list[Photo], v: dict) -> tuple[float, float] | None:
    """Days from our last photo before the visit to the visit, and the magnitudes a day that the star would have to lose to be below its limit, 5 times the noise. It decides nothing."""
    hope = expected(ours, v)
    if hope is None:
        return None
    days = v["start"] - max(p[1] for p in ours if p[1] < v["end"])
    return (days, max(0.0, 2.5 * math.log10(hope / (SEES * v["error"])) / days)) if days > 0 else None


def misses(ours: list[Photo], v: dict) -> bool:
    hope = expected(ours, v)
    return hope is not None and v["signal"] < WEAK and hope >= SEES * v["error"] and hope - v["flux"] >= 3 * v["error"]


def one_reference(control: list[dict], start: float, end: float) -> list[dict]:
    """When ATLAS changed its reference photos inside the control, only the longer side of it stays."""
    for change in NEW_REFERENCES:
        if start < change < end:
            control = [v for v in control if (v["end"] < change if change - start >= end - change else v["start"] >= change)]
    return control


def decide(name: str, rows: list[dict], record: float | None = None) -> dict:
    first = FIRST[name]
    return weigh(rows, first, record or RECORD[name], OURS[name], (first - YEAR - SPAN, first - YEAR + SPAN))


def weigh(rows: list[dict], first: float, record: float, ours: list[Photo], days: tuple[float, float]) -> dict:
    """The rule, for a place with its first photo, its record, our photos of the star and the days of the control."""
    if any(r["same"] != "yes" for r in rows):
        return {"answer": "no answer", "why": "the two rounds differ", "between": [], "before": [], "false": 0, "controls": 0, "noise": 1.0, "main": [], "control": []}
    main, control = (visits([r for r in rows if r["window"] == w]) for w in ("main", "control"))
    main, control, noise = settle(main, one_reference(control, *days), first)
    between = [v for v in main if v["end"] > first and v["end"] < record - BEFORE_RECORD]
    after = [v for v in main if v["end"] >= record - BEFORE_RECORD]
    false = sum(abs(v["signal"]) >= SEES for v in control)
    yes, no = any(sees(v) for v in between), any(misses(ours, v) for v in between)
    lines = [(false > 0, "can't tell", "the control sees something too"), (len(control) < CONTROLS, "can't tell", "the control has too few visits"),
             (sum(sees(v) for v in after) < AFTER, "can't tell", "ATLAS does not show the star later either"), (not between, "can't tell", "no visit between our photo and the first record"),
             (yes and no, "can't tell", "one visit sees it and another one misses it"), (yes, "saw it", ""), (no, "should have seen it, and did not", ""), (True, "can't tell", "not deep enough")]
    _, answer_, why = next(line for line in lines if line[0])
    return {"answer": answer_, "why": why, "between": between, "before": [v for v in main if v["end"] <= first and sees(v)], "false": false, "controls": len(control), "noise": noise, "main": main, "control": control}


def too_weak(out: dict[str, dict]) -> bool:
    """If the controls of two places see something, nothing that the cut saw counts."""
    if weak := sum(d["false"] > 0 for d in out.values()) > 1:
        for d in out.values():
            if d["answer"] == "saw it":
                d["answer"], d["why"] = "can't tell", "the control sees something in more than one place"
    return weak


def judge(source: Path = TABLE) -> dict[str, dict]:
    rows = list(csv.DictReader(io.StringIO(disk(source).decode("utf-8"))))
    out = {name: decide(name, [r for r in rows if r["name"] == name]) for name in PLACES}
    too_weak(out)
    for name, page in PAGE.items():
        out[name]["page"] = decide(name, [r for r in rows if r["name"] == name], page)["answer"]
    return out


# ---- the twelve places

def judge_twelve(source: Path, sealed: Path) -> dict[str, dict]:
    body = disk(sealed)
    if hashlib.sha256(body).hexdigest() != SEALED:
        raise Stop("this is not the sealed file of the rule")
    closed, rows = json.loads(body), list(csv.DictReader(io.StringIO(disk(source).decode("utf-8"))))
    out = {}
    for name, (_, _, record) in TWELVE.items():
        ours = [tuple(p) for p in closed["places"].get(name, {}).get("photos", [])]
        first = min((p[1] for p in ours), default=record - SEARCHED)
        mine = [r for r in rows if r["name"] == name]
        out[name] = weigh(mine, first, record, ours, (record - YEAR - SINCE, record - YEAR + UNTIL)) | {"ours": ours}
        out[name]["nothing"] = [n | nothing(n, mine, out[name]) for n in closed["nothing"] if n["label"] == name]
    if too_weak(out):
        for n in (n for d in out.values() for n in d["nothing"] if n["answer"].startswith("the light is there")):
            n["answer"], n["why"] = "can't tell", "the control sees something in more than one place"
    return out


def nothing(note: dict, rows: list[dict], d: dict) -> dict:
    """The same visit in which ATLAS wrote that it saw nothing, measured again at our place."""
    def near(start: float, end: float) -> bool:
        return start - GAP < note["mjd"] < end + GAP

    photos = [r for r in rows if r["window"] == "main" and r["Obs"][:2] == note["telescope"] and r["F"] == note["band"] and near(float(r["MJD"]), float(r["MJD"]))]
    there = [v for v in d["main"] if v["telescope"][:2] == note["telescope"] and v["band"] == note["band"] and near(v["start"], v["end"])]
    fine = sum(good(r) for r in photos)
    out = {"photos": len(photos), "good": fine, "visit": None, "why": ""}
    if d["answer"] == "no answer":
        return out | {"answer": "no answer", "why": d["why"]}
    if not there:
        return out | ({"answer": "no good photo there", "why": f"{fine} good of {len(photos)}"} if fine < PHOTOS else {"answer": "can't tell", "why": "no zero for that filter, or the good photos are of two visits"})
    v = min(there, key=lambda v: abs((v["start"] + v["end"]) / 2 - note["mjd"]))
    out["visit"] = v
    if d["false"]:
        return out | {"answer": "can't tell", "why": "the control sees something too"}
    if sees(v):
        faint = v["flux"] < 10 ** (0.4 * (23.9 - note["limit"]))
        return out | {"answer": "the light is there, " + ("fainter than their limit" if faint else "brighter than their limit")}
    if misses(d["ours"], v):
        return out | {"answer": "good photo, deep enough, and the light is not there"}
    if expected(d["ours"], v) is None:
        return out | {"answer": "nothing there, and we have no photo of the star before it"}
    return out | {"answer": "can't tell", "why": "not deep enough"}


# ---- could it serve when the alerts of ZTF stop?

def south(out: Path, key: str) -> None:
    """Keeps only what answers that. What ATLAS measured before a discovery is not kept or shown: looking there is a hunt, and a hunt needs its own rule first."""
    with tempfile.TemporaryDirectory() as folder:
        saved = ask(Path(folder), key, wanted_south())
        rows = [south_line(r, read((Path(folder) / file(r)).read_text(encoding="utf-8")), t) for r, t in saved.items()]
    out.mkdir(parents=True, exist_ok=True)
    with (out / "south.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["name", "what", "photos", "good", "visits", "telescopes", "limit_c", "limit_o", "last_photo", "waited", "ran", "known", "atlas", "agrees"], lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(rows)


def south_line(request: Request, rows: list[dict], task: dict) -> dict:
    name, what = request
    fine, some = [r for r in rows if good(r)], visits(rows)
    out = {"name": name, "what": what, "photos": len(rows), "good": len(fine), "visits": len(some), "telescopes": " ".join(sorted({r["Obs"][:3] for r in rows})),
           "last_photo": max((r["MJD"] for r in rows), key=float, default=""), "waited": round(task.get("waittime") or 0), "ran": round(task.get("runtime") or 0)}
    for band in CLOSE:
        if limits := [float(r["mag5sig"]) for r in fine if r["F"] == band]:
            out[f"limit_{band}"] = round(statistics.median(limits), 2)
    if what == "south":  # the known example: visits that see the star after the discovery
        when = SOUTH[name][2]
        main, _, _ = settle(some, [], when)
        later = [v for v in main if v["start"] > when]
        old, new = ([v for v in later if (v["start"] < CHANGED_AGAIN) == o] for o in (True, False))
        said = ", ".join(f"seen in {sum(sees(v) for v in some)} of {len(some)} with the {w} reference" for some, w in ((old, "old"), (new, "new")) if some)
        return out | {"known": "in the sky", "atlas": said, "agrees": "yes" if any(sees(v) for v in later) else "no" if later else ""}
    when, step = CHANGED[name][2:]
    steps = {}
    for band in CLOSE:
        flux = [v["flux"] for v in some if v["band"] == band and v["flux"] > 0]
        now = [v["flux"] for v in some if v["band"] == band and v["flux"] > 0 and v["start"] - SAME_HOURS <= when <= v["end"] + SAME_HOURS]
        if now and len(flux) >= 10:
            steps[band] = -2.5 * math.log10(statistics.median(now) / statistics.median(flux))
    told = " ".join(f"{b} {s:+.2f}" for b, s in steps.items())
    return out | {"known": f"{step:+.2f}", "atlas": told, "agrees": "" if not steps else "yes" if any(s * step > 0 and abs(s) >= CHANGE for s in steps.values()) else "no"}


def show(v: dict, ours: list[Photo] | None = None) -> str:
    least = expected(ours, v) if ours else None
    hope = "" if least is None else f", expected {least:.0f}"
    if ours and (gone := fading(ours, v)):
        hope += f", {gone[0]:.2f} days after our last photo, below its limit only if it lost {gone[1]:.2f} magnitudes a day"
    return f"    {v['start']:.4f} to {v['end']:.4f} {v['telescope']} {v['band']} {v['photos']} photos: {v['flux']:.1f} ± {v['error']:.1f} uJy, {v['signal']:.1f} times the noise, {v['rest']:.1f} without the brightest{hope}"


def main() -> None:
    p = argparse.ArgumentParser()
    does = p.add_subparsers(dest="does", required=True)
    does.add_parser("ask").add_argument("--out", type=Path, required=True)
    does.add_parser("south").add_argument("--out", type=Path, required=True)
    does.add_parser("twelve").add_argument("--out", type=Path, required=True)
    does.add_parser("collect").add_argument("--out", type=Path, required=True)
    t = does.add_parser("table")
    t.add_argument("one", type=Path)
    t.add_argument("two", type=Path)
    t.add_argument("--twelve", type=Path)
    j = does.add_parser("judge")
    j.add_argument("--visits", action="store_true")
    j.add_argument("--twelve", type=Path)
    j.add_argument("--sealed", type=Path)
    a = p.parse_args()
    if a.does == "judge" and bool(a.twelve) != bool(a.sealed):
        p.error("--twelve and --sealed go together")
    try:
        if a.does in ("ask", "south", "twelve", "collect"):
            key = os.environ.get("ATLAS", "").strip()
            if not re.fullmatch(r"[A-Za-z0-9]{20,100}", key):
                raise Stop("there is no key in ATLAS, or it has another form")
            if a.does == "south":
                south(a.out, key)
            elif a.does == "collect":
                collect(a.out, key, wanted_twelve())
            else:
                ask(a.out, key, wanted_twelve() if a.does == "twelve" else None)
        elif a.does == "table":
            differ = table(a.one, a.two, a.twelve, wanted_twelve()) if a.twelve else table(a.one, a.two)
            print("the two rounds differ in:" if differ else "the two rounds are the same", *(f"{n} {w}" for n, w in differ))
        else:
            for name, d in (judge_twelve(a.twelve, a.sealed) if a.twelve else judge()).items():
                print(f"{name}: {d['answer']}{' (' + d['why'] + ')' if d['why'] else ''}{', ' + NOT_BLIND[name] if name in NOT_BLIND else ''}{', up to the time of the page: ' + d['page'] if 'page' in d else ''}"
                      f". Control: {d['controls']} visits, {d['false']} false. Noise x{d['noise']:.2f}")
                if d["between"]:
                    print(*(show(v, d["ours"] if a.twelve else OURS[name]) for v in d["between"]), sep="\n")
                for v in d["before"]:
                    print("  BEFORE OUR PHOTO" + show(v))
                for n in d.get("nothing", []):
                    print(f"  ATLAS wrote nothing at {n['mjd']:.4f}, limit {n['limit']}: {n['answer']}{' (' + n['why'] + ')' if n['why'] else ''}. {n['good']} good photos of {n['photos']}")
                    if n["visit"]:
                        print(show(n["visit"], d["ours"]))
                if a.visits:
                    for w in ("main", "control"):
                        print(f"  {w}", *(show(v) for v in d[w]), sep="\n")
    except Stop as e:
        sys.exit(str(e))
    except Exception as e:  # noqa: BLE001 the text of an error could carry an address or an answer
        if a.does not in ("ask", "south", "twelve", "collect"):
            raise
        sys.exit(f"stopped: {type(e).__name__}")


if __name__ == "__main__":
    main()
