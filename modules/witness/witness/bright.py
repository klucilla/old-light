"""Hunt 4, the rule of hunts/bright-supernovas.md: the rule and the program of hunt 3, on the brightest supernovas that it left.

    uv run python -m witness.bright count     # which supernovas, by the columns alone, and how many are left. It asks for nothing
    uv run python -m witness.bright list      # the first record of each one, from the TNS, one page at a time
    uv run python -m witness.bright control   # the answer key, then windows A, B and C. Commit the list before this
    uv run python -m witness.bright absent    # asks again for the files that the archive said it does not have
    uv run python -m witness.bright cut       # one cut for all. Commit it before the next step
    uv run python -m witness.bright second    # the second reading: who leaves it, and its own cut. Commit both files before the next step
    uv run python -m witness.bright search    # the window before T0
    uv run python -m witness.bright judge     # one line per supernova in each of the two readings, by the rule
    uv run python -m witness.bright progress  # how much is done. It shows no brightness

Any step can be stopped, even by a power cut, and started again: it goes on from the last whole line. To stop it cleanly, make
an empty file cache/hunt/stop. It asks IRSA for one thing at a time and holds itself to processors 14 and 15.

The measurement is in hunt.py, and what is done twice is in hunt3.py. Here are only the list, the files, and shorter runs.
"""
import csv
import ctypes
import hashlib
import http.client
import json
import math
import sys
import time
import urllib.error
import warnings
from collections import Counter
from pathlib import Path

from astropy.time import Time

from witness import hunt, hunt3, tns

HUNTS = hunt3.HUNTS
NAMES, NUMBERS, ENDED = HUNTS / "bright-supernovas-names.csv", HUNTS / "bright-supernovas.json", HUNTS / "bright-supernovas-runs.csv"
PLACES, SECOND_CUT, SECOND = HUNTS / "bright-supernovas-second-places.csv", HUNTS / "bright-supernovas-second-cut.json", HUNTS / "bright-supernovas-second-results.csv"
BESIDE = 3.0  # arcseconds from the place in the list. The second reading leaves out a place with another announced object this near
CACHE = tns.HOME / "cache" / "bright"
BRIGHT, PIECE = 17.0, 20  # peak magnitude, supernovas per run
CORES = 14, 15
PAUSES = 1, 2, 5, 10, 20, 30, 60  # minutes, when the TNS does not answer

def take_over() -> None:
    """Hunt 3 works with these files from here on, and starts this program when it needs a new run."""
    hunt3.PROGRAM = "witness.bright"
    hunt3.RULE, hunt3.LIST = HUNTS / "bright-supernovas.md", HUNTS / "bright-supernovas-list.csv"
    hunt3.PHOTOS, hunt3.AGAIN = HUNTS / "bright-supernovas-photos.csv", HUNTS / "bright-supernovas-again.csv"
    hunt3.CUT, hunt3.RESULTS = HUNTS / "bright-supernovas-cut.json", HUNTS / "bright-supernovas-results.csv"
    hunt3.LOOSE_ENDS = HUNTS / "bright-supernovas-loose-ends.csv"  # never written: this hunt has none
    hunt3.RAW = tns.HOME / "raw" / "bright"
    hunt3.loose_ends = lambda: []


def names_in(file: str) -> set[str]:
    with (HUNTS / file).open(encoding="utf8") as f:
        return {r["name"] for r in csv.DictReader(f)}


def passing(data: bytes) -> list[dict]:
    """Items 1 to 5 of the rule of hunt 3, brightest first. A name with two rows stays once, with its brighter row."""
    first, last = (float(Time(day).jd) - 2458000 for day in hunt3.PEAKS)
    rows = {}
    for r in csv.DictReader(line for line in data.decode("utf8").splitlines() if line.strip()):
        if not r["IAUID"].startswith("SN") or not r["type"].startswith("SN") or "impostor" in r["type"].lower() or any(r[k] in ("", "-") for k in ("redshift", "peakt", "peakmag")):
            continue
        ra, dec = tns.degrees(r["RA"], r["Dec"])
        if float(r["redshift"]) > 0 and dec >= tns.SOUTH and first <= float(r["peakt"]) < last + 1:
            name = r["IAUID"].removeprefix("SN").strip()
            row = {"name": name, "ztf_name": r["ZTFID"], "type": r["type"], "redshift": float(r["redshift"]), "ra": ra, "dec": dec, "peak_mag": float(r["peakmag"])}
            if name not in rows or row["peak_mag"] < rows[name]["peak_mag"]:
                rows[name] = row
    return sorted(rows.values(), key=lambda r: (r["peak_mag"], r["name"]))


def count() -> None:
    data = hunt3.BTS.read_bytes()
    if not hashlib.sha256(data).hexdigest().startswith(hunt3.BTS_SUM):
        raise SystemExit("This is not the BTS list that the rule names")
    rows = passing(data)
    names = {r["name"] for r in rows}
    with (HUNTS / "nearby-supernovas-2-list.csv").open(encoding="utf8") as f:
        third = {r["name"]: r["group"] for r in csv.DictReader(f)}
    searched = names_in("nearby-supernovas-list.csv") | {n for n, group in third.items() if group == "searched"}
    opened = hunt3.OUT | {"2021wlw", "2020cyj"}  # their ZTF photos were measured, outside the numbers of the hunts
    left = [r for r in rows if r["name"] not in searched | opened | third.keys()]
    group = [r for r in left if r["peak_mag"] < BRIGHT]
    hunt3.write(NAMES, group)
    numbers = {"never_looked": len(left), "this_hunt": len(group), "pass_the_columns": len(names), "searched_before": len(names & searched), "photos_opened_for_other_reasons": len(names & opened - searched),
               "left_at_the_tns_step": len(names & third.keys() - searched), "peak_below": BRIGHT, "bts_read": "2026-12-28", "bts_sha256": hashlib.sha256(data).hexdigest()}
    NUMBERS.write_text(json.dumps(numbers, indent=1) + "\n", encoding="utf8", newline="\n")
    print(numbers)


def whole_page(name: str) -> str:
    """The TNS page of a supernova. It waits while the site does not answer, and never keeps a page without a discovery report."""
    for minutes in (*PAUSES, None):
        try:
            html = tns.page(name, f"{tns.SITE}/object/{name}")
            if any("discovery_date" in r and "time_received" in r for r in tns.cells(html)):
                return html
            (tns.CACHE / f"{name}.html").unlink()
            trouble = "a page without a report"
        except urllib.error.HTTPError as error:
            if error.code < 500 and error.code != 429:  # it said no. Asking again would be rude
                raise
            trouble = str(error)
        except (OSError, http.client.HTTPException) as error:
            trouble = str(error)
        if minutes is None:
            raise SystemExit(f"The TNS does not give the page of SN {name}: {trouble}. Run this step again")
        print(time.strftime("%H:%M"), name, trouble, "next try in", minutes, "minutes", flush=True)
        time.sleep(60 * minutes)


def make_list() -> None:
    table = []
    with NAMES.open(encoding="utf8") as f:
        names = list(csv.DictReader(f))
    for n, s in enumerate(names, 1):
        html = whole_page(s["name"])
        found, day = tns.detections(html), tns.discovered(html)
        table.append(s | {"discovered": day, "t0": found[0][0], "t0_from": found[0][1], "group": hunt3.group(found, day)})
        if n % 25 == 0:
            print(time.strftime("%H:%M"), n, "of", len(names), flush=True)
    hunt3.write(hunt3.LIST, table)
    print(dict(Counter(r["group"] for r in table)))


def ended() -> set[str]:
    return {r["run"] for r in hunt.read(ENDED)}


def cut_short() -> set[str]:
    """Runs that measured photos and never said that they had ended: the computer stopped. All they measured is measured again."""
    return {r["run"] for r in hunt.read(hunt3.PHOTOS)} - ended()


def say_ended() -> None:
    hunt.mend(ENDED)
    new = not ENDED.exists() or not ENDED.stat().st_size
    with ENDED.open("a", encoding="utf8", newline="") as f:
        f.write(("run,ended_utc\n" if new else "") + f"{hunt3.RUN},{time.strftime('%Y-%m-%d %H:%M', time.gmtime())}\n")


def answer_key() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    while True:
        hunt3.wait_for_the_archive()
        try:
            return hunt.answer_key(path=CACHE / "key.csv")
        except hunt.NoAnswer:
            print("the answer key has photos without an answer", flush=True)


def windows_of(step: str) -> list[str]:
    return ["hunt"] if step == "search" else hunt3.CONTROL


def piece(step: str, n: int) -> int:
    """One run: the first measurement of PIECE supernovas. Gives back how many photos are left without an answer."""
    left = hunt.run(windows_of(step), hunt3.targets_of(step)[n * PIECE : (n + 1) * PIECE], hunt3.PHOTOS, fields=hunt3.FIELDS, run_id=hunt3.RUN)
    say_ended()
    return left


def measure(step: str) -> None:
    """The brightest first. A piece that gives no answer five times with the archive up stays for the end, and does not stop the others."""
    stuck = []
    pieces = -(-len(hunt3.targets_of(step)) // PIECE)
    for n in range(pieces):
        print(time.strftime("%d %H:%M"), step, "piece", n + 1, "of", pieces, flush=True)
        idle = 0
        while True:
            hunt3.wait_for_the_archive()
            before = hunt3.lines()
            code = hunt3.another_run("piece", step, str(n))
            if code == 0:
                break
            if code != hunt3.MORE:
                raise SystemExit("A measurement stopped with an error")
            idle = idle + 1 if hunt3.lines() == before else 0
            if idle == 5:
                stuck.append(n + 1)
                break
    if stuck:
        raise SystemExit(f"Some photos give no answer, in pieces {stuck}. Run this step again")
    hunt3.repeat(step)


def beside(s: dict, alerts: dict) -> list[dict]:
    """The other objects of the ZTF alerts at the place of a supernova, and if each was announced before its hunt window.

    `alerts` is the answer of ALeRCE. The dates are compared here and never written, and the one of the supernova itself is not read.
    """
    if alerts.get("has_next"):
        raise SystemExit(f"The alerts of SN {s['name']} do not fit in one page")
    opens, found = s["mjd0"] + hunt.WINDOWS["hunt"][0], []
    for a in alerts.get("items", []):
        east = ((float(a["meanra"]) - s["ra"] + 180) % 360 - 180) * math.cos(math.radians(s["dec"]))
        away = 3600 * math.hypot(east, float(a["meandec"]) - s["dec"])
        if a["oid"] != s["ztf_name"] and away <= BESIDE:
            found.append({"other": a["oid"], "arcsec": round(away, 2), "before_the_window": "yes" if float(a["firstmjd"]) < opens else "no"})
    return sorted(found, key=lambda f: (f["arcsec"], f["other"]))


def places() -> list[dict]:
    """One line for each supernova and each other object. Only files that are already here: it asks for nothing."""
    table = []
    for s in hunt3.supernovas():
        found = beside(s, json.loads(hunt3.disk(hunt.CACHE / f"alerts-{s['name']}.json") or b"{}"))
        reading = "out" if any(f["before_the_window"] == "yes" for f in found) else "in"
        table += [{"name": s["name"], "second_reading": reading} | f for f in found or [{"other": "", "arcsec": "", "before_the_window": ""}]]
    return table


def left_out(table: list[dict]) -> frozenset[str]:
    return frozenset(r["name"] for r in table if r["second_reading"] == "out")


def second_cut() -> None:
    table = places()
    hunt3.write(PLACES, table)
    out = left_out(table)
    answer = {"left_out": sorted(out)} | hunt3.choose_cut(out, SECOND_CUT)
    answer["expected_false_hits_of_both_readings"] = round(answer["expected_false_hits"] + json.loads(hunt3.disk(hunt3.CUT))["expected_false_hits"], 2)
    SECOND_CUT.write_text(json.dumps(answer, indent=1) + "\n", encoding="utf8", newline="\n")


def outcome(first: str, second: str) -> str:
    """The first reading is the official one. What only the second one shows is a lead, however strong."""
    if first not in ("seen", "lead", "not checked") and second in ("seen", "lead"):
        return "lead"
    return first


def judge_second() -> None:
    """The same photos and the same formula as the first reading, with fewer supernovas and another cut."""
    chosen, table = json.loads(hunt3.disk(SECOND_CUT)), []
    first = {r["name"]: r["verdict"] for r in hunt.read(hunt3.RESULTS)}
    out, restless = left_out(hunt.read(PLACES)), set(chosen["restless_spots"])
    good, _ = hunt3.settle(hunt.read(hunt3.PHOTOS), hunt.read(hunt3.AGAIN))
    targets, windows = hunt3.supernovas(), [*hunt3.CONTROL, "hunt"]
    inside = [s for s in targets if s["name"] not in out | restless]
    lacking = set(hunt3.missing(inside, windows))
    for r in hunt.judged(inside, good, chosen["cut"], windows):
        table.append(r | ({"verdict": "not checked"} if r["name"] in lacking else {}))
    table += [dict.fromkeys(table[0], "") | {"name": s["name"], "t0": s["t0"], "verdict": "not in this reading" if s["name"] in out else "restless spot"} for s in targets if s["name"] in out | restless]
    hunt3.write(SECOND, [r | {"first_reading": first[r["name"]], "outcome": outcome(first[r["name"]], r["verdict"])} for r in table])
    print("second reading:", dict(Counter(r["verdict"] for r in table)))


def ready_to_open() -> None:
    """The hunt window opens once, and only with the rule and the two cuts in a commit."""
    hunt3.committed(hunt3.RULE, hunt3.LIST, hunt3.CUT, PLACES, SECOND_CUT)


def hold() -> None:
    """Only processors 14 and 15, for this program and for every run it starts."""
    if sys.platform == "win32":
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        if not k.SetProcessAffinityMask(k.GetCurrentProcess(), sum(1 << c for c in CORES)):
            raise ctypes.WinError(ctypes.get_last_error())


def main(args: list[str]) -> None:
    take_over()
    hunt.ASKING.hands, hunt.ASKING.tries = 1, 4  # one connection: the daily robot has the other
    hunt3.POWER_CUTS = cut_short() if args[:1] != ["piece"] else set()
    match args:
        case ["count"]:
            count()
        case ["list"]:
            hunt3.committed(hunt3.RULE, NAMES, NUMBERS)
            make_list()
        case ["control"]:
            hunt3.committed(hunt3.RULE, hunt3.LIST)
            answer_key()
            measure("control")
        case ["search"]:
            ready_to_open()
            measure("search")
        case ["piece", "control" | "search" as step, n]:
            ready_to_open() if step == "search" else hunt3.committed(hunt3.RULE, hunt3.LIST)
            raise SystemExit(hunt3.MORE if piece(step, int(n)) else 0)
        case ["again", "control" | "search" as step]:
            ready_to_open() if step == "search" else hunt3.committed(hunt3.RULE, hunt3.LIST)
            raise SystemExit(hunt3.MORE if hunt3.second_look(hunt3.targets_of(step)) else 0)
        case ["absent"]:
            hunt3.absent()
        case ["cut"]:
            hunt3.committed(hunt3.RULE, hunt3.LIST)
            hunt3.twice("cut", hunt3.CUT)
        case ["cut", "once"]:
            hunt3.choose_cut()
        case ["second"]:
            hunt3.committed(hunt3.RULE, hunt3.LIST, hunt3.CUT)
            hunt3.twice("second", PLACES, SECOND_CUT)
        case ["second", "once"]:
            second_cut()
        case ["judge"]:
            ready_to_open()
            hunt3.twice("judge", hunt3.RESULTS, SECOND)
        case ["judge", "once"]:
            hunt3.judge()
            judge_second()
        case ["progress"]:
            hunt3.progress()
        case _:
            print(__doc__)


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    hold()
    main(sys.argv[1:])
