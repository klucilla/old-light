"""Hunt 3, the rule of hunts/nearby-supernovas-2.md: nearby supernovas that another telescope recorded first.

    uv run python -m witness.hunt3 list      # the 250 and their first record, from the TNS, one page at a time
    uv run python -m witness.hunt3 key       # the answer key: SN 2023ixf
    uv run python -m witness.hunt3 control   # windows A, B and C, then every number that decides, again
    uv run python -m witness.hunt3 cut       # the cut that the false alarms allow. Commit it before the next step
    uv run python -m witness.hunt3 search    # the window before T0, then every number that decides, again
    uv run python -m witness.hunt3 judge     # one line per supernova, by the rule
    uv run python -m witness.hunt3 progress  # how much is done. It shows no brightness

Any step can be stopped, even by a power cut, and started again: it goes on from the last whole line.
"""
import csv
import hashlib
import json
import os
import subprocess
import sys
import threading
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from astropy.time import Time

from witness import hunt, tns

HUNTS = Path(__file__).parents[1] / "hunts"
RULE, LIST = HUNTS / "nearby-supernovas-2.md", HUNTS / "nearby-supernovas-2-list.csv"
PHOTOS, AGAIN = HUNTS / "nearby-supernovas-2-photos.csv", HUNTS / "nearby-supernovas-2-again.csv"
CUT, RESULTS, LOOSE_ENDS = HUNTS / "nearby-supernovas-2-cut.json", HUNTS / "nearby-supernovas-2-results.csv", HUNTS / "nearby-supernovas-2-loose-ends.csv"
FIELDS, TWICE = [*hunt.FIELDS, "sum"], ["turn", *hunt.FIELDS, "sum"]
FILM_LIGHT, FILM_LIMIT = ("2021-08-18 13:45", "2021-08-20 01:45"), 20.1  # SN 2021wlw: when the film has light, and what a ZTF photo must see to deny it
CONTROL, FIRST_CUT, DOUBT = ["A", "B", "C"], 5.0, 4.0  # a signal of DOUBT or more is measured again
BTS, BTS_SUM = tns.HOME / "cache" / "tess" / "bts.csv", "df2891059cd2"
HOW_MANY, PEAKS = 250, ("2019-06-15", "2025-06-30")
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


def second_look(targets: list[dict], hands: int = 6) -> None:
    """Downloads and measures again, from zero, until nothing that decides is left with one measurement."""
    hunt.mend(AGAIN)
    place = {s["name"]: s for s in targets}
    lock = threading.Lock()
    for _ in range(6):  # a zero level that changes can bring a new doubt
        first, again = hunt.read(PHOTOS), hunt.read(AGAIN)
        good, needs = settle(first, again)
        have = {key_of(r) for r in again}
        jobs = [(k, 2) for k in doubts(good) if k not in have] + list(needs.items())
        jobs = [(k, turn) for k, turn in jobs if k[0] in place]
        print(len(jobs), "photos to measure again", flush=True)
        if not jobs:
            return
        new, trouble = not AGAIN.exists() or not AGAIN.stat().st_size, []
        with AGAIN.open("a", encoding="utf8", newline="") as f, ThreadPoolExecutor(hands) as pool:
            out = csv.DictWriter(f, TWICE, lineterminator="\n", extrasaction="ignore")
            if new:
                out.writeheader()

            def work(job: tuple) -> None:
                (name, window, pid), turn = job
                s = place[name]
                try:
                    ra, dec = hunt.position(name, s["ra"], s["dec"])
                    p = next(p for p in hunt.photos(name, ra, dec, s["mjd0"], window) if p["pid"] == pid)
                    row = hunt.one(name, window, p, ra, dec, s["mjd0"])
                except (hunt.NoAnswer, OSError) as error:
                    trouble.append((name, window, str(error)[:120]))
                    return
                with lock:
                    out.writerow(row | {"turn": turn})
                    f.flush()
                    os.fsync(f.fileno())

            list(pool.map(work, jobs))
        if trouble:
            raise SystemExit(f"{len(trouble)} without answer, run this step again: {trouble[:3]}")


def missing(targets: list[dict], windows: list[str]) -> list[str]:
    """Names that still lack a photo, or a second measurement."""
    good, needs = settle(hunt.read(PHOTOS), hunt.read(AGAIN))
    got, once = {key_of(r) for r in good}, doubts(good) - {key_of(r) for r in hunt.read(AGAIN)}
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


def choose_cut() -> None:
    if any(r["window"] == "hunt" for r in hunt.read(PHOTOS)):
        raise SystemExit("The hunt window is already open. The cut had to come first")
    unsure = hopeless(hunt.read(PHOTOS), hunt.read(AGAIN))
    targets = [s for s in supernovas() if s["name"] not in unsure]
    if lacking := missing(targets, CONTROL):
        raise SystemExit(f"The control is not complete: {lacking}")
    size = {s["name"]: len(hunt.photos(s["name"], *hunt.position(s["name"], s["ra"], s["dec"]), s["mjd0"], "hunt")) for s in targets}
    names = [s["name"] for s in targets]
    good, _ = settle(hunt.read(PHOTOS), hunt.read(AGAIN))
    answer = alarms(hunt.signals([r for r in good if r["name"] in size]), names, size) | {"not_checked": sorted(unsure & {s["name"] for s in supernovas()})}
    CUT.write_text(json.dumps(answer, indent=1) + "\n", encoding="utf8", newline="\n")
    print(answer)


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
    chosen = json.loads(CUT.read_text(encoding="utf8"))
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
    match sys.argv[1:]:
        case ["list"]:
            make_list()
        case ["key"]:
            hunt.answer_key()
        case ["control"]:
            committed(RULE, LIST)
            hunt.run(CONTROL, [*supernovas(), *loose_ends()], PHOTOS, fields=FIELDS)
            second_look([*supernovas(), *loose_ends()])
        case ["cut"]:
            committed(RULE, LIST)
            choose_cut()
        case ["search"]:
            committed(RULE, LIST, CUT)
            restless = json.loads(CUT.read_text(encoding="utf8"))["restless_spots"]
            targets = [*(s for s in supernovas() if s["name"] not in restless), *loose_ends()]
            hunt.run(["hunt"], targets, PHOTOS, fields=FIELDS)
            second_look(targets)
        case ["judge"]:
            judge()
        case ["progress"]:
            progress()
        case _:
            print(__doc__)
