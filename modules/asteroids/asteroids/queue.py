"""How many asteroids fit the rule of hunts/adopt-10.md? It reads only lists: no photo is opened. The rule is in hunts/adopt-queue.md.

uv run --group build python -m asteroids.queue count     # near-Earth asteroids. One question at a time to JPL, resumes where it stopped
uv run --group build python -m asteroids.queue belt      # the same for 500 asteroids of the main belt, drawn by lot
uv run --group build python -m asteroids.queue report    # writes hunts/adopt-queue.csv
"""

import csv
import json
import random
import sys
import time

from .adopt import (
    FIRST_SEEN,
    HUNTS,
    ORBIT_CODES,
    PHOTOS,
    TOTAL,
    WORK,
    ask,
    candidates,
    centres,
    photos_of,
    table,
)

BELT, SEED = 500, 1803  # asteroids of the main belt in the sample, and the seed of the lot
FILES = {"near Earth": ("queue-names.json", "queue.jsonl"), "main belt": ("queue-belt-names.json", "queue-belt.jsonl")}


def belt() -> list[dict]:
    """Main belt asteroids under the same conditions as `candidates`, and a sample of them."""
    limits = {"AND": [f"first_obs|GE|{FIRST_SEEN}-01", f"condition_code|LE|{ORBIT_CODES[-1]}"]}
    fields = "pdes,name,H,first_obs,condition_code"
    d = json.loads(ask("https://ssd-api.jpl.nasa.gov/sbdb_query.api", {"fields": fields, "sb-kind": "a", "sb-class": "IMB,MBA,OMB", "sb-cdata": json.dumps(limits)}))
    rows = [dict(zip(d["fields"], r)) for r in d["data"]]
    rows = [r for r in rows if len(r["first_obs"] or "") == 10 and r["pdes"][:4].isdigit() and r["pdes"][4:5] == " " and r["pdes"][:4] >= r["first_obs"][:4]]
    print(len(rows), "asteroids of the main belt in the draw", flush=True)
    return random.Random(SEED).sample(sorted(rows, key=lambda r: r["pdes"]), BELT)


def finished(kind: str) -> dict[str, dict]:
    file = WORK / FILES[kind][1]
    return {r["pdes"]: r for r in map(json.loads, file.read_text("utf8").splitlines())} if file.exists() else {}


def count(kind: str, draw) -> None:
    names_file, done_file = (WORK / name for name in FILES[kind])
    if not names_file.exists():
        names_file.write_text(json.dumps(draw()), "utf8")
    names, done, t = json.loads(names_file.read_text("utf8")), finished(kind), table()
    middle, begin = centres(t), time.time()
    with done_file.open("a", encoding="utf8") as out:
        for r in names:
            if r["pdes"] in done:
                continue
            photos = photos_of(r, t, middle)
            nights = sorted({x["filefracday"][:8] for x in photos})
            total = sum(x["expected"] ** 2 for x in photos) ** 0.5
            row = {"pdes": r["pdes"], "H": r["H"], "first_obs": r["first_obs"], "photos": len(photos), "nights": len(nights), "expected": round(total, 1),
                   "since": nights[0] if nights else "", "until": nights[-1] if nights else ""}  # fmt: skip
            out.write(json.dumps(row) + "\n")
            out.flush()
            done[r["pdes"]] = row
            if len(done) % 100 == 0:
                print(f"{len(done)} of {len(names)}, {sum(map(fits, done.values()))} fit, {time.time() - begin:.0f} s", flush=True)
    report()


def fits(r: dict) -> bool:
    return r["photos"] >= PHOTOS and r["expected"] >= TOTAL


def report() -> None:
    """Every asteroid asked goes to the table, also the ones that do not fit."""
    rows = []
    for kind in FILES:
        done = finished(kind).values()
        rows += [{"kind": kind, **r, "fits": "yes" if fits(r) else "no"} for r in sorted(done, key=lambda r: (not fits(r), -r["expected"], r["pdes"]))]
        print(f"{kind}: {len(done)} asked, {sum(r['photos'] > 0 for r in done)} with a photo that counts, {sum(map(fits, done))} fit the rule")
    with (HUNTS / "adopt-queue.csv").open("w", newline="", encoding="utf8") as out:
        w = csv.DictWriter(out, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    {"count": lambda: count("near Earth", candidates), "belt": lambda: count("main belt", belt), "report": report}[sys.argv[1]]()
