"""The second run of the answer key of the second measure, which may take days. The rule is in hunts/daily-adopted.md, "the second run may take days".

    uv run --locked python -X utf8 -m asteroids.proof ask        asks once for each photo that is missing. Until 11 January 2027
    uv run --locked python -X utf8 -m asteroids.proof measure    with the 36 here: do the two measures match? Asks the archive for nothing

Only 2018 RM2, which is public: it is the example of the page. Nothing of the queue goes through here. `ask` may be stopped and started again: a photo
that was asked for today is not asked for again, and the ones that came stay. It ends with 0 when there is an answer for the 36, 3 when some are missing and 4 when the two measures do not match.
"""

import csv
import datetime as dt
import hashlib
import sys
import time

from . import adopt, search
from .disk import disk

NAME = "2018-rm2"
LIST = search.HERE / "hunts" / "daily-adopted-example.csv"
KEPT = search.HERE / "cache" / "proof-2"
TABLE = search.HERE / "hunts" / "daily-adopted-proof.csv"
FIELDS = ("photo", "asked", "seconds", "result", "bytes", "sha256")
RULE_AT = "2026-12-29T21:29:40Z"  # when the rule was committed. A photo that came before does not count
LAST = dt.date(2027, 1, 11)
IN_A_ROW = 3  # photos with no answer, one after the other: the day is over
CAME, NONE, SILENT = "came", "the archive says that it has no such photo", "no answer"


def slow(night: str) -> int:
    """The fast nights first. The last three were slow in both runs of 29 December 2026, and the ones before them only in the measure of the owner."""
    return 2 if night in ("20180815", "20180829", "20180901") else 1 if night > "20180829" else 0


def table() -> list[dict]:
    if not TABLE.exists():
        return []
    with TABLE.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def note(row: dict) -> None:
    new = not TABLE.exists()
    with TABLE.open("a", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow(row)


def here(rows: list[dict]) -> dict[str, dict]:
    """The photos that came, whose file is on the disk with the sum of the table, and the ones that the archive says it does not have."""
    good = {}
    for r in rows:
        if r["result"] == NONE and r["asked"] >= RULE_AT:
            good[r["photo"]] = r
        file = KEPT / f"{r['photo']}.fits"
        if r["result"] == CAME and r["asked"] >= RULE_AT and file.exists() and hashlib.sha256(disk(file)).hexdigest() == r["sha256"]:
            good[r["photo"]] = r
    return good


def count(good: dict[str, dict]) -> str:
    came = sum(r["result"] == CAME for r in good.values())
    return f"{came} photos are here, and {len(good) - came} that the archive does not have"


def one(url: str, clock=time.monotonic) -> tuple[bytes, str]:
    """One photo, or in few words why it did not come."""
    try:
        data = search.download(url, clock=clock)
        return (data, CAME) if data else (b"", NONE)
    except search.Silent:
        return b"", SILENT


def ask(now=lambda: dt.datetime.now(dt.UTC), get=one, clock=time.monotonic) -> int:
    day = now().astimezone().date()
    if day > LAST:
        print("the last day was 11 January 2027")
        return 3
    listed, rows = search.wanted(NAME, LIST), table()
    KEPT.mkdir(parents=True, exist_ok=True)
    today = [r for r in rows if dt.datetime.fromisoformat(r["asked"]).astimezone().date() == day]
    good, tries = here(rows), {r["photo"]: sum(x["photo"] == r["photo"] for x in rows) for r in rows}
    missing = [x for x in listed if x["filefracday"] not in good and x["filefracday"] not in {r["photo"] for r in today}]
    # the ones that did not come before go after the others of the same kind, so that they never hold them
    missing.sort(key=lambda x: (slow(x["filefracday"][:8]), tries.get(x["filefracday"], 0), x["filefracday"]))
    silent = [r["result"] == SILENT for r in today][-IN_A_ROW:]
    for x in missing:
        if len(silent) == IN_A_ROW and all(silent):
            print(f"{IN_A_ROW} photos in a row with no answer: the day is over")
            break
        name, at, begin = x["filefracday"], now(), clock()
        data, result = get(adopt.address(x, x["ra"], x["dec"]))
        took = clock() - begin
        if data:
            part = KEPT / f"{name}.part"
            part.write_bytes(data)
            part.replace(KEPT / f"{name}.fits")
        row = {"photo": name, "asked": f"{at:%Y-%m-%dT%H:%M:%SZ}", "seconds": f"{took:.1f}", "result": result, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest() if data else ""}
        note(row)
        if result != SILENT:
            good[name] = row
        silent = [*silent, result == SILENT][-IN_A_ROW:]
        print(f"{at.astimezone():%H:%M:%S} {name}: {result}, {took:.0f} s", flush=True)
    print(f"{count(good)}, of {len(listed)}")
    return 0 if len(good) == len(listed) else 3


def measure() -> int:
    q, listed = search.queue(), search.wanted(NAME, LIST)
    line, good = q["example"], here(table())
    if len(good) < len(listed):
        print(f"{count(good)}, of {len(listed)}. There is nothing to measure yet")
        return 3
    files = {adopt.address(x, x["ra"], x["dec"]): KEPT / f"{x['filefracday']}.fits" for x in listed if good[x["filefracday"]]["result"] == CAME}
    first = search.measure(search.piece(line, q))[0]
    days, p = search.packed(line, listed, q, lambda url: disk(files[url]) if url in files else b"")
    second = search.measure(p)[0] if p else None
    for what, m in (("the files of the site", first), ("the photos downloaded again", second)):
        if m:
            print(f"{what}: signal {m['signal']:.4f}, halves {m['first']:.4f} and {m['second']:.4f}, {m['x']:+.1f} west and {m['y']:+.1f} south, drift {m['vx']:+.1f} and {m['vy']:+.1f}")
    different = search.compared(line, first, days, second)
    print(f"{len(days)} photos count, asked for from {min(r['asked'] for r in good.values())} to {max(r['asked'] for r in good.values())}")
    print(f"DID NOT MATCH: {different}" if different else "PASSED: the two measures match" if first["passes"] else "DID NOT PASS: the known asteroid is in neither")
    return 0 if first["passes"] and not different else 4


if __name__ == "__main__":
    if sys.argv[1:] not in (["ask"], ["measure"]):
        sys.exit(__doc__)
    sys.exit(ask() if sys.argv[1] == "ask" else measure())
