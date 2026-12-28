"""Measures an asteroid twice, from the start, and keeps the table only if the two are the same to the last digit.

    uv run --group build python -m asteroids.twice "2025 DD1"

Each run is a program of its own, on a processor of its own. The second downloads every photo again, and at the end the photos of the first are read
again from the disk. All the sums have to agree.
Writes hunts/<name>-positions.csv and hunts/<name>-sums.csv, the files that were read and their sums.
"""

import csv
import ctypes
import hashlib
import json
import os
import subprocess
import sys

from .adopt import CUTS, HUNTS, SBDB, WORK, ask
from .alone import main, slug
from .disk import SUMS, disk

AGAIN = "cuts-again"  # the photos of the second run, deleted when the two agree
PROCESSORS = 23, 26  # two cores that are not the same one, among the four this session has. A matter of this computer, not of the measure


def run(name: str, turn: int) -> None:
    if sys.platform == "win32":
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        if not k.SetProcessAffinityMask(k.GetCurrentProcess(), 1 << PROCESSORS[turn]):
            raise ctypes.WinError(ctypes.get_last_error())
    folder = WORK / "twice" / str(turn)
    folder.mkdir(parents=True, exist_ok=True)
    main(name, folder)
    (folder / f"{slug(name)}-sums.json").write_text(json.dumps(SUMS, indent=1, sort_keys=True), "utf8")


def differences(name: str) -> list[str]:
    """What is not the same in the two runs: lines of the table, and files."""
    tables = [(WORK / "twice" / str(k) / f"{slug(name)}-positions.csv").read_text("utf8").splitlines() for k in (0, 1)]
    sums = [json.loads((WORK / "twice" / str(k) / f"{slug(name)}-sums.json").read_text("utf8")) for k in (0, 1)]
    out = [f"line {n} of the table\n  {a}\n  {b}" for n, (a, b) in enumerate(zip(*tables), 1) if a != b]
    if len(tables[0]) != len(tables[1]):
        out.append(f"the tables have {len(tables[0])} and {len(tables[1])} lines")
    return out + [f"file {f}: {sums[0].get(f)} and {sums[1].get(f)}" for f in sorted(sums[0].keys() | sums[1].keys()) if sums[0].get(f) != sums[1].get(f)]


def reread(sums: dict[str, str]) -> list[str]:
    """The photos of the first run, read again from the disk."""
    return [f"file {f} is not what it was in the first run" for f, total in sums.items() if hashlib.sha256(disk(CUTS / f)).hexdigest() != total]


def orbit(name: str) -> tuple:
    """Which orbit JPL gives today. The two runs need the same one."""
    o = json.loads(ask(SBDB, {"sstr": name}))["orbit"]
    return o["orbit_id"], o["soln_date"]


def twice(name: str) -> bool:
    before = orbit(name)
    for turn in (0, 1):
        for old in (WORK / "twice" / str(turn)).glob(f"{slug(name)}-*"):
            old.unlink()
        print(f"--- {name}, run {turn + 1}", flush=True)
        subprocess.run([sys.executable, "-u", "-X", "utf8", "-W", "ignore", "-m", "asteroids.twice", name, str(turn)], check=True,
                       env={**os.environ, "CUTS": AGAIN if turn else CUTS.name})  # fmt: skip
    if orbit(name) != before:  # looked at before the tables are compared, and whatever they say
        print(f"{name}: JPL changed the orbit during the two runs. Both are done again", flush=True)
        return twice(name)
    sums = json.loads((WORK / "twice" / "0" / f"{slug(name)}-sums.json").read_text("utf8"))
    wrong = differences(name) + reread(sums)
    if wrong:
        print(f"{name}: THE TWO RUNS ARE NOT THE SAME. Nothing is kept", *wrong, sep="\n", flush=True)
        return False
    (HUNTS / f"{slug(name)}-positions.csv").write_bytes((WORK / "twice" / "0" / f"{slug(name)}-positions.csv").read_bytes())
    with (HUNTS / f"{slug(name)}-sums.csv").open("w", newline="", encoding="utf8") as out:
        csv.writer(out, lineterminator="\n").writerows([("file", "sha256"), *sorted(sums.items())])
    for f in sums:
        (WORK / AGAIN / f).unlink()
    print(f"{name}: the two runs are the same, table and {len(sums)} files, each downloaded twice", flush=True)
    return True


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[2] in ("0", "1"):
        run(sys.argv[1], int(sys.argv[2]))
    else:
        sys.exit(0 if all(twice(n) for n in sys.argv[1:]) else 1)
