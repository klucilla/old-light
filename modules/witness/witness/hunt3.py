"""Hunt 3, the rule of hunts/nearby-supernovas-2.md: nearby supernovas that another telescope recorded first.

    uv run python -m witness.hunt3 list      # the 250 and their first record, from the TNS, one page at a time
    uv run python -m witness.hunt3 key       # the answer key: SN 2023ixf
    uv run python -m witness.hunt3 control   # windows A, B and C, then every number that decides, again, in runs of their own
    uv run python -m witness.hunt3 cut       # the cut that the false alarms allow. Commit it before the next step
    uv run python -m witness.hunt3 search    # the window before T0, then every number that decides, again
    uv run python -m witness.hunt3 judge     # one line per supernova, by the rule
    uv run python -m witness.hunt3 absent    # asks again for the files that the archive said it does not have
    uv run python -m witness.hunt3 progress  # how much is done. It shows no brightness

Any step can be stopped, even by a power cut, and started again: it goes on from the last whole line.

A run never measures the same photo twice (change 2 of the rule): `control` and `search` start a new run for each turn, and
`cut` and `judge` start two and compare them.

It asks the archive for two things at a time. When the archive goes down it waits, longer each time, and goes on by itself.
To stop it cleanly, make an empty file cache/hunt/stop. Delete the file before starting again.
"""
import csv
import hashlib
import http.client
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from astropy.time import Time

from witness import hunt, tns
from witness.disk import disk, through

HUNTS = Path(__file__).parents[1] / "hunts"
RULE, LIST = HUNTS / "nearby-supernovas-2.md", HUNTS / "nearby-supernovas-2-list.csv"
PHOTOS, AGAIN = HUNTS / "nearby-supernovas-2-photos.csv", HUNTS / "nearby-supernovas-2-again.csv"
CUT, RESULTS, LOOSE_ENDS = HUNTS / "nearby-supernovas-2-cut.json", HUNTS / "nearby-supernovas-2-results.csv", HUNTS / "nearby-supernovas-2-loose-ends.csv"
FIELDS, TWICE = [*hunt.FIELDS, "sum", "run"], ["turn", *hunt.FIELDS, "sum", "run"]
RUN = f"{time.strftime('%Y%m%dT%H%M%S')}-{os.getpid()}"  # which run of the program measured a line
RAW = tns.HOME / "raw" / "hunt3"
LIGHT = f"{hunt.SCI}/2023/0519/322986/ztf_20230519322986_000792_zg_c07_o_q2_diffimgpsf.fits"  # the answer key, a small file
MORE = 3  # what a run answers when another turn may be needed
FILM_LIGHT, FILM_LIMIT = ("2021-08-18 13:45", "2021-08-20 01:45"), 20.1  # SN 2021wlw: when the film has light, and what a ZTF photo must see to deny it
CONTROL, FIRST_CUT, DOUBT = ["A", "B", "C"], 5.0, 4.0  # a signal of DOUBT or more is measured again
BTS, BTS_SUM = tns.HOME / "cache" / "tess" / "bts.csv", "df2891059cd2"
HOW_MANY, PEAKS = 250, ("2019-06-15", "2025-06-30")
POWER_CUTS = {"20261228T115627-51492"}  # the run that was measuring when the power went out on 28 December 2026: all of it is measured again
PROGRAM = "witness.hunt3"  # what a new run starts. Hunt 4 puts its own name here
LONG_BEFORE = 100  # days from the first record to the discovery. Change 1 of the rule
OUT = {"2023ixf", "2021ok", "2023bry"}


def nearest() -> list[dict[str, str]]:
    """Items 1 to 7 of the rule: only the columns of the BTS list."""
    data = BTS.read_bytes()
    if not hashlib.sha256(data).hexdigest().startswith(BTS_SUM):
        raise SystemExit("This is not the BTS list that the rule names")
    with (HUNTS / "nearby-supernovas-list.csv").open(encoding="utf8") as f:
        out = OUT | {r["name"] for r in csv.DictReader(f)}
    first, last = (float(Time(day).jd) - 2458000 for day in PEAKS)
    rows = []
    for r in csv.DictReader(line for line in data.decode("utf8").splitlines() if line.strip()):
        name, numbers = r["IAUID"].removeprefix("SN").strip(), [r["redshift"], r["peakt"]]
        if not r["IAUID"].startswith("SN") or not r["type"].startswith("SN") or "impostor" in r["type"].lower() or name in out or any(v in ("", "-") for v in numbers):
            continue
        z, peak = map(float, numbers)
        ra, dec = tns.degrees(r["RA"], r["Dec"])
        if z > 0 and dec >= tns.SOUTH and first <= peak < last + 1:
            rows.append((z, name, r, ra, dec))
    rows.sort(key=lambda x: x[:2])
    return [{"name": name, "ztf_name": r["ZTFID"], "type": r["type"], "redshift": z, "ra": ra, "dec": dec} for z, name, r, ra, dec in rows[:HOW_MANY]]


def group(found: list[tuple[str, str]], discovered: str) -> str:
    """Whether the supernova is searched, by its records on the TNS page, oldest first."""
    if not tns.FIRST_DAY <= discovered[:10] <= tns.LAST_DAY:
        return "outside the dates"
    t0 = Time(found[0][0]).mjd
    if Time(discovered).mjd - t0 > LONG_BEFORE:
        return "first record long before the discovery"
    return "ZTF was first" if any("ZTF" in who for t, who in found if Time(t).mjd - t0 <= 1 / 1440) else "searched"


def make_list() -> None:
    rows = []
    for n, s in enumerate(nearest(), 1):
        html = tns.page(s["name"], f"{tns.SITE}/object/{s['name']}")
        found, day = tns.detections(html), tns.discovered(html)
        rows.append(s | {"discovered": day, "t0": found[0][0], "t0_from": found[0][1], "group": group(found, day)})
        if n % 25 == 0:
            print(n, "of", HOW_MANY, flush=True)
    with LIST.open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f, rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    print({g: sum(r["group"] == g for r in rows) for g in sorted({r["group"] for r in rows})})


def supernovas() -> list[dict]:
    return [s for s in hunt.supernovas(LIST) if s["group"] == "searched"]


def loose_ends() -> list[dict]:
    """The two signals that hunt 2 did not settle. They never count in the numbers of the list."""
    with (HUNTS / "tess-films-list.csv").open(encoding="utf8") as f:
        return [{"name": r["name"], "ra": float(r["ra"]), "dec": float(r["dec"]), "t0": r["t0_utc"], "mjd0": float(Time(r["t0_utc"]).mjd)} for r in csv.DictReader(f) if r["name"] in ("2021wlw", "2020cyj")]


def committed(*paths: Path) -> None:
    for path in paths:
        known = subprocess.run(["git", "ls-files", "--error-unmatch", path.name], cwd=HUNTS, capture_output=True).returncode == 0
        if not known or subprocess.run(["git", "diff", "--quiet", "HEAD", "--", path.name], cwd=HUNTS).returncode:
            raise SystemExit(f"{path.name} is not in a commit yet")


def key_of(r: dict) -> tuple[str, str, str]:
    return r["name"], r["window"], r["pid"]


def same(a: dict, b: dict) -> bool:
    return all(str(a.get(k) or "") == str(b.get(k) or "") for k in ("status", "flux", "noise", "away", "sum"))


def settle(first: list[dict], again: list[dict]) -> tuple[list[dict], dict[tuple, int]]:
    """The table to use, and the next turn that each photo still needs because its measurements differ.

    Turn 1 is the first table. Turns 1 and 2 have to agree, or both are thrown away and turns 3 and 4 have to. If those
    differ too, the photo has no answer, and its supernova is "not checked".
    """
    turns = defaultdict(dict)
    for r in again:
        turns[key_of(r)][int(r["turn"])] = r
    good, needs = [], {}
    for r in first:
        t = {1: r} | turns[key_of(r)]
        if 2 not in t or same(t[1], t[2]):
            good.append(r)
        elif 3 not in t or 4 not in t:
            needs[key_of(r)] = 3 if 3 not in t else 4
        elif same(t[3], t[4]):
            good.append({k: v for k, v in t[3].items() if k != "turn"})
    return good, needs


def hopeless(first: list[dict], again: list[dict]) -> set[str]:
    """Supernovas with a photo that gave no pair of equal measurements in four. The rule calls them "not checked"."""
    good, needs = settle(first, again)
    return {key_of(r)[0] for r in first} & {k[0] for k in {key_of(r) for r in first} - {key_of(r) for r in good} - set(needs)}


def doubts(rows: list[dict]) -> set[tuple]:
    """What the rule measures twice: every signal of DOUBT or more, and windows A and hunt of every supernova with a hit."""
    marked = hunt.signals([dict(r) for r in rows])
    found = {r["name"] for w in (*CONTROL, "hunt") for r in hunt.hits(marked, w, FIRST_CUT)}
    return {key_of(r) for r in marked if r["snr"] >= DOUBT} | {key_of(r) for r in rows if r["name"] in found and r["window"] in ("A", "hunt")}


def owed(first: list[dict], good: list[dict], again: list[dict]) -> set[tuple]:
    """Photos that still need their second measurement: the doubts, and every photo of the run that the power cut ended."""
    return (doubts(good) | {key_of(r) for r in first if r.get("run") in POWER_CUTS}) - {key_of(r) for r in again}


def from_the_disk(url: str) -> bytes | None:
    data = hunt.ask(url)
    return through(data, RAW) if data else data


def second_look(targets: list[dict]) -> bool:
    """One turn, for a run of its own: downloads and measures again what still needs it. False when nothing does."""
    hunt.mend(AGAIN)
    place = {s["name"]: s for s in targets}
    lock = threading.Lock()
    first, again = hunt.read(PHOTOS), hunt.read(AGAIN)
    good, needs = settle(first, again)
    jobs = [(k, 2) for k in owed(first, good, again)] + list(needs.items())
    jobs = [(k, turn) for k, turn in jobs if k[0] in place]
    print(len(jobs), "photos to measure again", flush=True)
    if not jobs:
        return False
    new, trouble = not AGAIN.exists() or not AGAIN.stat().st_size, []
    with AGAIN.open("a", encoding="utf8", newline="") as f, ThreadPoolExecutor(hunt.ASKING.hands) as pool:
        out = csv.DictWriter(f, TWICE, lineterminator="\n", extrasaction="ignore")
        if new:
            out.writeheader()

        def work(job: tuple) -> None:
            (name, window, pid), turn = job
            s = place[name]
            if hunt.ASKING.paused():
                trouble.append((name, window, "not asked"))
                return
            try:
                ra, dec = hunt.position(name, s["ra"], s["dec"])
                p = next(p for p in hunt.photos(name, ra, dec, s["mjd0"], window) if p["pid"] == pid)
                row = hunt.one(name, window, p, ra, dec, s["mjd0"], get=from_the_disk)
                hunt.ASKING.answered(True)
            except (hunt.NoAnswer, OSError) as error:
                hunt.ASKING.answered(False)
                trouble.append((name, window, str(error)[:120]))
                return
            with lock:
                out.writerow(row | {"turn": turn, "run": RUN})
                f.flush()
                os.fsync(f.fileno())

        list(pool.map(work, jobs))
    print("without answer:", len(trouble), trouble[:3], flush=True)
    return True


def another_run(*args: str) -> int:
    """A new run of this program, on the same processors."""
    return subprocess.run([sys.executable, "-X", "utf8", "-m", PROGRAM, *args], cwd=tns.HOME).returncode


def wait_for_the_archive() -> None:
    """One light question, about a photo of the answer key. While it fails, wait 1, 2, 5, 10, 20, 30 and 60 minutes, then an hour each time."""
    pauses = iter([1, 2, 5, 10, 20, 30])
    while True:
        if hunt.ASKING.stop.exists():
            raise SystemExit("Stopped by hand. Everything measured so far is in the tables")
        try:
            with urllib.request.urlopen(urllib.request.Request(LIGHT, headers=hunt.AGENT), timeout=60) as r:
                if r.read():
                    hunt.ASKING.failed = 0
                    return
        except (OSError, http.client.HTTPException):
            pass
        minutes = next(pauses, 60)
        print(time.strftime("%H:%M"), "the archive is down, next question in", minutes, "minutes", flush=True)
        for _ in range(minutes * 12):
            if hunt.ASKING.stop.exists():
                break
            time.sleep(5)


def lines() -> int:
    return len(hunt.read(PHOTOS)) + len(hunt.read(AGAIN))


def measure(step: str, windows: list[str]) -> None:
    """The first measurement here, and each of the others in a run of its own, until nothing that decides is left with one."""
    idle, left = 0, True
    while left:
        wait_for_the_archive()
        before = lines()
        left = hunt.run(windows, targets_of(step), PHOTOS, fields=FIELDS, run_id=RUN)
        idle = idle + 1 if left and lines() == before else 0
        if idle == 5:  # the archive is up and these photos still give no answer
            raise SystemExit("Some photos give no answer. Run this step again")
    repeat(step)


def repeat(step: str) -> None:
    """The second, third and fourth measurements, each turn in a run of its own."""
    idle = 0
    while True:  # a zero level that changes can bring a new doubt
        wait_for_the_archive()
        before = lines()
        if (code := another_run("again", step)) == 0:
            return
        if code != MORE:
            raise SystemExit("A repeated measurement stopped with an error")
        idle = idle + 1 if lines() == before else 0
        if idle == 5:
            raise SystemExit("Some photos give no second measurement. Run this step again")


def absent() -> None:
    """Asks once more for each file that the archive said it does not have. A photo that is there after all leaves the table and is measured by the next run."""
    hunt.mend(PHOTOS)
    rows, place = hunt.read(PHOTOS), {s["name"]: s for s in [*supernovas(), *loose_ends()]}
    back = set()
    asked = [r for r in rows if r["status"] == "no difference image"]
    for r in asked:
        spot = hunt.position(r["name"], place[r["name"]]["ra"], place[r["name"]]["dec"])
        p = next(p for p in hunt.photos(r["name"], *spot, place[r["name"]]["mjd0"], r["window"]) if p["pid"] == r["pid"])
        if hunt.difference(p, *spot) and hunt.ask(f"{hunt.address(p)}_diffimgpsf.fits"):
            back.add(key_of(r))
    print(len(asked), "files asked for again,", len(back), "are there after all:", sorted(back))
    if back:
        part = PHOTOS.with_suffix(".part")
        with part.open("w", encoding="utf8", newline="") as f:
            out = csv.DictWriter(f, FIELDS, lineterminator="\n")
            out.writeheader()
            out.writerows(r for r in rows if key_of(r) not in back)
        part.replace(PHOTOS)


def twice(step: str, *files: Path) -> None:
    """Two runs have to write the same files, byte by byte."""
    seen = []
    for _ in range(2):
        if another_run(step, "once"):
            raise SystemExit(f"{step} did not finish")
        seen.append([disk(f) if f.exists() else None for f in files])
    if seen[0] != seen[1]:
        raise SystemExit(f"Two runs of {step} gave different answers. Neither can be used")
    print("Two separate runs gave the same answer")


def separate(first: list[dict], again: list[dict]) -> None:
    """Change 2 of the rule: no run measured the same photo twice."""
    seen = set()
    for r in [*first, *again]:
        if (mark := (key_of(r), r["run"])) in seen or not r["run"]:
            raise SystemExit(f"{mark} was measured twice by the same run")
        seen.add(mark)


def targets_of(step: str) -> list[dict]:
    restless = json.loads(disk(CUT))["restless_spots"] if step == "search" else []
    return [*(s for s in supernovas() if s["name"] not in restless), *loose_ends()]


def missing(targets: list[dict], windows: list[str]) -> list[str]:
    """Names that still lack a photo, or a second measurement."""
    first, again = hunt.read(PHOTOS), hunt.read(AGAIN)
    good, needs = settle(first, again)
    got, once = {key_of(r) for r in good}, owed(first, good, again)
    out = {k[0] for k in [*needs, *once]}
    for s in targets:
        ra, dec = hunt.position(s["name"], s["ra"], s["dec"])
        if any((s["name"], w, p["pid"]) not in got for w in windows for p in hunt.photos(s["name"], ra, dec, s["mjd0"], w)):
            out.add(s["name"])
    return sorted(out & {s["name"] for s in targets})


def alarms(rows: list[dict], names: list[str], size: dict[str, int]) -> dict:
    """The rule of the false alarms. `rows` comes from `signals`, `size` says how many photos each hunt window has.

    B alone says which spots can't be searched. C alone sets the cut.
    """
    restless = sorted({r["name"] for r in hunt.hits(rows, "B", FIRST_CUT)} & set(names))
    left = set(names) - set(restless)
    rows = [r for r in rows if r["name"] in left]
    c, to_search, cut = sum(r["window"] == "C" for r in rows), sum(size[n] for n in left), FIRST_CUT
    while (false := len(hunt.hits(rows, "C", cut))) * to_search / max(c, 1) >= 1:
        cut += 0.5
    spots = [p for r in rows for p in json.loads(r["spots"])]
    return {"cut": cut, "photos_in_c": c, "hits_in_c": false, "photos_to_search": to_search, "expected_false_hits": round(false * to_search / max(c, 1), 2),
            "hits_in_c_at_5": len(hunt.hits(rows, "C", FIRST_CUT)), "empty_spots": len(spots), "hits_in_empty_spots": sum(z >= cut and e <= hunt.NEAR for z, e in spots),
            "supernovas": len(names), "restless_spots": restless}


def choose_cut(out: frozenset[str] = frozenset(), path: Path | None = None) -> dict:
    """`out` are supernovas that stay out of this calculation, for the second reading of hunt 4."""
    if any(r["window"] == "hunt" for r in hunt.read(PHOTOS)):
        raise SystemExit("The hunt window is already open. The cut had to come first")
    separate(hunt.read(PHOTOS), hunt.read(AGAIN))
    unsure = hopeless(hunt.read(PHOTOS), hunt.read(AGAIN))
    searched = [s for s in supernovas() if s["name"] not in out]
    targets = [s for s in searched if s["name"] not in unsure]
    if lacking := missing(targets, CONTROL):
        raise SystemExit(f"The control is not complete: {lacking}")
    size = {s["name"]: len(hunt.photos(s["name"], *hunt.position(s["name"], s["ra"], s["dec"]), s["mjd0"], "hunt")) for s in targets}
    names = [s["name"] for s in targets]
    good, _ = settle(hunt.read(PHOTOS), hunt.read(AGAIN))
    answer = alarms(hunt.signals([r for r in good if r["name"] in size]), names, size) | {"not_checked": sorted(unsure & {s["name"] for s in searched})}
    (path or CUT).write_text(json.dumps(answer, indent=1) + "\n", encoding="utf8", newline="\n")
    print(answer)
    return answer


def write(path: Path, table: list[dict]) -> None:
    if not table:
        print("nothing to write in", path.name)
        return
    with path.open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f, table[0], lineterminator="\n")
        out.writeheader()
        out.writerows(table)


def film_verdict(photos: list[dict]) -> str:
    """The table of the rule for SN 2021wlw. Each photo has `utc`, `hit` and `could_see`."""
    inside = [p for p in photos if FILM_LIGHT[0] <= p["utc"] <= FILM_LIGHT[1]]
    if any(p["hit"] for p in inside):
        return "the light in the film is real"
    if any(p["could_see"] >= FILM_LIMIT for p in inside):
        return "the light in the film is not the supernova"
    return "not settled"


def judge() -> None:
    chosen = json.loads(disk(CUT))
    separate(hunt.read(PHOTOS), hunt.read(AGAIN))
    cut, restless, windows = chosen["cut"], set(chosen["restless_spots"]), [*CONTROL, "hunt"]
    good, _ = settle(hunt.read(PHOTOS), hunt.read(AGAIN))
    targets = supernovas()
    calm = [s for s in targets if s["name"] not in restless]
    lacking = set(missing(calm, windows))
    table = [r | ({"verdict": "not checked"} if r["name"] in lacking else {}) for r in hunt.judged(calm, good, cut, windows)]
    table += [dict.fromkeys(table[0], "") | {"name": s["name"], "t0": s["t0"], "verdict": "restless spot"} for s in targets if s["name"] in restless]
    write(RESULTS, table)
    print(dict(Counter(r["verdict"] for r in table)))
    ends = [s["name"] for s in loose_ends()]
    marked = hunt.signals([dict(r) for r in good if r["name"] in ends])
    before = {key_of(r) for r in hunt.hits(marked, "hunt", cut)}
    photos = [{"name": r["name"], "utc": Time(float(r["mjd"]), format="mjd").iso[:16], "days": r["days"], "band": r["band"], "exposure": r["exposure"], "signal": round(r["snr"], 1), "away": r["away"], "hit": key_of(r) in before,
               "could_see": round(float(hunt.ZERO - 2.5 * np.log10(5 * float(r["noise"]) * r["restless"])), 1)} for r in sorted(marked, key=lambda r: (r["name"], float(r["mjd"]))) if r["window"] == "hunt"]
    write(LOOSE_ENDS, photos)
    shaky, lacking = {r["name"] for r in hunt.hits(marked, "B", FIRST_CUT)}, missing(loose_ends(), windows)
    for line in hunt.judged(loose_ends(), good, cut, windows):
        name = line["name"]
        print(line, "RESTLESS SPOT" if name in shaky else "", "NOT COMPLETE" if name in lacking else "")
        if name == "2021wlw":
            print("SN 2021wlw:", film_verdict([p for p in photos if p["name"] == name]))


def progress() -> None:
    print("photos measured:", dict(Counter(r["window"] for r in hunt.read(PHOTOS))), "again:", len(hunt.read(AGAIN)))


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    hunt.ASKING.hands, hunt.ASKING.tries = 2, 4  # the owner's order of 28 December 2026: no more than two connections
    match sys.argv[1:]:
        case ["list"]:
            make_list()
        case ["key"]:
            hunt.answer_key()
        case ["control"]:
            committed(RULE, LIST)
            measure("control", CONTROL)
        case ["search"]:
            committed(RULE, LIST, CUT)
            measure("search", ["hunt"])
        case ["again", "control" | "search" as step]:
            committed(RULE, LIST, *([CUT] if step == "search" else []))
            raise SystemExit(MORE if second_look(targets_of(step)) else 0)
        case ["absent"]:
            absent()
        case ["cut"]:
            committed(RULE, LIST)
            twice("cut", CUT)
        case ["cut", "once"]:
            choose_cut()
        case ["judge"]:
            twice("judge", RESULTS, LOOSE_ENDS)
        case ["judge", "once"]:
            judge()
        case ["progress"]:
            progress()
        case _:
            print(__doc__)
