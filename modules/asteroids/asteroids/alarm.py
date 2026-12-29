"""How often the search of the day is wrong, measured on the ten asteroids of hunts/adopt-10.md, which are already public. The rule is in hunts/daily-adopted.md.

    uv run --locked python -X utf8 -m asteroids.alarm     # writes hunts/daily-adopted.csv

It opens no photo of the queue.
"""

import csv
import dataclasses
import time

import numpy as np

from .adopt import HUNTS, WORK
from .adoption import SCALE, SIDE, day_of, pack, ten
from .search import measure, noise, piece
from .stack import Photos

APART, FROM, UNTIL = 8, 16, 40  # arcseconds: the empty places
SLID, FAR, SEED = 100, 30, 1804
LOUDER = 1.0, 1.25, 1.64  # the ten as they are, and with more noise: the queue has sums up to 1.43, and the ten begin at 0.87
PLACES = np.array([(x, y) for y in range(-UNTIL, UNTIL + 1, APART) for x in range(-UNTIL, UNTIL + 1, APART) if np.hypot(x, y) >= FROM])


def slid(p: Photos, rng) -> Photos:
    far = rng.integers(-FAR, FAR + 1, (2, len(p)))
    return dataclasses.replace(p, dx=far[0], dy=far[1])


def with_fake(p: Photos, x: float, y: float, sigma: np.ndarray) -> Photos:
    """A dot as bright as predicted. In a photo that already gathered the light of a star, a star is wider by the square root of 2."""
    r = p.signal.shape[-1] // 2
    Y, X = np.mgrid[-r : r + 1, -r : r + 1]
    dot = np.exp(-((X - x) ** 2 + (Y - y) ** 2) / 4 / sigma[:, None, None] ** 2)
    return dataclasses.replace(p, signal=p.signal + p.weight * dot.astype("f4"))


def one(r: dict, louder: float) -> dict:
    line = pack(r, "try", WORK / "try")["line"]
    begin = time.perf_counter()
    p = piece(line, {"side": SIDE, "scale": SCALE}, WORK / "try")
    p = dataclasses.replace(p, signal=p.signal * np.float32(louder))
    ours = measure(p)[0]
    took = time.perf_counter() - begin
    seeing = {day_of(x): x["seeing"] for x in r["photos"]}  # one of that night: the squares keep only the day
    sigma = np.array([max(seeing[d], 1.5) / 2.355 / 1.0125 for d in line["days"]])
    rng = np.random.default_rng(SEED)
    empty, negative = measure(p, PLACES), measure(dataclasses.replace(p, signal=-p.signal), PLACES)
    loose = [measure(slid(p, rng))[0] for _ in range(SLID)]
    fakes = []
    for x, y in PLACES[::4]:
        far, turn = 3 * np.sqrt(rng.random()), 2 * np.pi * rng.random()
        fakes.append(measure(with_fake(p, x + far * np.cos(turn), y + far * np.sin(turn), sigma), [(x, y)])[0])
    say = lambda name, got: {f"{name}_false": sum(g["passes"] for g in got), name: len(got), f"{name}_highest": round(max(g["signal"] for g in got), 1)}  # noqa: E731
    return {"louder": louder, "asteroid": r["pdes"], "photos": len(p), "signal": round(ours["signal"], 2), "first_half": round(ours["first"], 2), "second_half": round(ours["second"], 2), "passes": "yes" if ours["passes"] else "no", "noise_outside": round(noise(p), 2),
            **say("empty_places", empty), **say("negative", negative), **say("slid", loose), "fakes_found": sum(f["passes"] for f in fakes), "fakes": len(fakes), "seconds": round(took, 2)}  # fmt: skip


def main() -> None:
    rows = [one(r, louder) for louder in LOUDER for r in ten()]
    with (HUNTS / "daily-adopted.csv").open("w", newline="", encoding="utf8") as out:
        w = csv.DictWriter(out, [k for k in rows[0] if k != "seconds"], lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    for louder in LOUDER:
        these = [r for r in rows if r["louder"] == louder]
        total = {k: sum(r[k] for r in these) for k in these[0] if k in ("fakes", "fakes_found") or k.startswith(("empty", "negative", "slid"))}
        print(f"{louder} times: {sum(r['passes'] == 'yes' for r in these)} of {len(these)} come back, fakes {total['fakes_found']} of {total['fakes']},",
              ", ".join(f"{k} {total[k + '_false']} of {total[k]}" for k in ("empty_places", "negative", "slid")))  # fmt: skip


if __name__ == "__main__":
    main()
