"""The steps of the hunt in the TESS films, in the order of hunts/tess-films.md.

    uv run python -m witness.tess_hunt judge-first     # SN 2020cxd: the judging squares, once, and its cut
    uv run python -m witness.tess_hunt open 2020cxd    # its last hours, only after the cut has its own commit
"""
import csv
import json
import sys

import numpy as np
from astropy.time import Time

from . import tess

HUNTS = tess.HOME / "hunts"
FIRST, FIRST_CUT, LIST_CUT = "2020cxd", HUNTS / "tess-films-first-cut.json", HUNTS / "tess-films-cut.json"
MAGNITUDES = (17.5, 18.5, 19.0, 19.5, 20.0)


def supernovas() -> dict[str, dict]:
    with (HUNTS / "tess-films-list.csv").open(encoding="utf8") as f:
        return {r["name"]: r | {"ra": float(r["ra"]), "dec": float(r["dec"]), "sector": int(r["sector"])} for r in csv.DictReader(f)}


def squares(ra: float, dec: float) -> list[tuple[float, float]]:
    """The square of the supernova, number 1, and the eight around it, up to 1 degree away."""
    around = [(ra + i / np.cos(np.radians(dec + j)), dec + j) for j in (-0.7, 0, 0.7) for i in (-0.7, 0, 0.7) if i or j]
    return [(ra, dec), *around]


def end_of_film(f: tess.Film) -> tess.End:
    last = float(f.t[-1])
    return tess.End(f, last, last, tess.pause(f.t, last))


def first_orbit(f: tess.Film) -> tess.End | None:
    stop = tess.pause(f.t, f.t[-1])
    return tess.End(f, stop, float(f.t[-1]), stop) if stop else None


def passes(r: dict, cut: float) -> np.ndarray:
    return (r["score"] >= cut) & r["fine"]


def judge_first() -> None:
    if FIRST_CUT.exists():
        raise SystemExit("the judging squares were already measured: the rule allows it once")
    sn, neighbors = supernovas()[FIRST], []
    for k, (ra, dec) in enumerate(squares(sn["ra"], sn["dec"]), 1):
        if k % 2 == 0:
            f = tess.film(ra, dec, sn["sector"])
            neighbors.append(end_of_film(f).look(tess.spots(f)))
    every = {k: np.concatenate([r[k] for r in neighbors]) for k in ("score", "fine")}
    cut = next(c for c in np.arange(5, 200, 0.5) if passes(every, c).mean() < 0.01)
    f = tess.film(sn["ra"], sn["dec"], sn["sector"])
    before = first_orbit(f).look(tess.place(f))
    out = {"cut": float(cut), "judging_spots": len(every["score"]), "that_pass": int(passes(every, cut).sum()),
           "highest_score_there": round(float(every["score"].max()), 2),
           "same_place_in_the_first_orbit": round(float(before["score"][0]), 2), "it_would_pass": bool(passes(before, cut)[0])}
    FIRST_CUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf8")
    print(out)


def magnitude(f: tess.Film, shape: np.ndarray, light: float) -> float:
    inside = tess.star(shape, f.x - round(f.x), f.y - round(f.y))[4:7, 4:7].sum()
    return tess.ZERO - 2.5 * np.log10(max(light, 1e-9) / inside)


def open_one(name: str) -> dict:
    sn = supernovas()[name]
    cut_file = FIRST_CUT if name == FIRST else LIST_CUT
    f = tess.film(sn["ra"], sn["dec"], sn["sector"])
    e = tess.last_hours(f, float(Time(sn["t0_utc"].replace(" ", "T")).mjd) - 1 / 24, cut_file)
    cut, shape = json.loads(cut_file.read_text())["cut"], tess.point_shape(f, sn["sector"])
    r, near = e.look(tess.place(f)), e.look(tess.spots(f))
    found = {m: round(float(np.mean((s >= cut) & fine)), 2) for m in MAGNITUDES for s, fine in [e.planted(shape, m)]}
    return {"name": name, "film_ends": Time(e.end, format="mjd").iso[:19], "score": round(float(r["score"][0]), 2), "last_bin": round(float(r["last"][0]), 2),
            "other_tests": bool(r["fine"][0]), "hit": bool(passes(r, cut)[0]), "magnitude": round(magnitude(f, shape, float(r["light"][0])), 2),
            "neighbors_that_pass": f"{int(passes(near, cut).sum())} of {len(near['score'])}", "planted_found": found, "searched": found[18.5] >= 0.5}


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["judge-first"]:
            judge_first()
        case ["open", name]:
            print(json.dumps(open_one(name), indent=2))
        case _:
            print(__doc__)
