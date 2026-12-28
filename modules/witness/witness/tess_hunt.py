"""The steps of the hunt in the TESS films, in the order of hunts/tess-films.md.

    uv run python -m witness.tess_hunt judge-first     # SN 2020cxd: the judging squares, once, and its cut
    uv run python -m witness.tess_hunt open 2020cxd    # its last hours, only after the cut has its own commit
    uv run python -m witness.tess_hunt light 2020cxd   # its light in steps of 6 hours, once it is open
    uv run python -m witness.tess_hunt fetch           # the films of the whole list
    uv run python -m witness.tess_hunt practice        # controls of the odd places of the list
    uv run python -m witness.tess_hunt judge           # controls of the even places, once, and the cut of the list
    uv run python -m witness.tess_hunt open-bright     # the last hours of those up to magnitude 18, only after the cut has its own commit
    uv run python -m witness.tess_hunt open-faint      # and of the others
"""
import csv
import json
import subprocess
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


def end_of_film(f: tess.Film, stop: float = np.inf) -> tess.End:
    last = float(f.t[f.t <= stop][-1])
    return tess.End(f, last, last, tess.pause(f.t, f.t[-1]))


def an_hour_before(sn: dict) -> float:
    return float(Time(sn["t0_utc"].replace(" ", "T")).mjd) - 1 / 24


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
    FIRST_CUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf8", newline="\n")
    print(out)


def magnitude(f: tess.Film, shape: np.ndarray, light: float) -> float:
    inside = tess.star(shape, f.x - round(f.x), f.y - round(f.y))[4:7, 4:7].sum()
    return tess.ZERO - 2.5 * np.log10(max(light, 1e-9) / inside)


def open_one(name: str) -> dict:
    sn = supernovas()[name]
    cut_file = FIRST_CUT if name == FIRST else LIST_CUT
    f = tess.film(sn["ra"], sn["dec"], sn["sector"])
    e = tess.last_hours(f, an_hour_before(sn), cut_file)
    cut, shape = json.loads(cut_file.read_text())["cut"], tess.point_shape(f, sn["sector"])
    r, near = e.look(tess.place(f)), e.look(tess.spots(f))
    found = {m: round(float(np.mean((s >= cut) & fine)), 2) for m in MAGNITUDES for s, fine in [e.planted(shape, m)]}
    return {"name": name, "film_ends": Time(e.end, format="mjd").iso[:19], "score": round(float(r["score"][0]), 2), "last_bin": round(float(r["last"][0]), 2),
            "other_tests": bool(r["fine"][0]), "hit": bool(passes(r, cut)[0]), "magnitude": round(magnitude(f, shape, float(r["light"][0])), 2),
            "neighbors_that_pass": f"{int(passes(near, cut).sum())} of {len(near['score'])}", "planted_found": found, "searched": found[18.5] >= 0.5}


def usable(f: tess.Film, e: tess.End) -> bool:
    """Enough quiet days, enough last bins, and the 5 by 5 pixels of the place on the detector."""
    x, y = tess.place(f)[0]
    return bool(e.ready and 2 <= x < tess.SIZE - 2 and 2 <= y < tess.SIZE - 2 and np.isfinite(e.reference[y - 2:y + 3, x - 2:x + 3]).all())


def open_list(bright: bool) -> None:
    """One line per supernova of the group. Refuses to start if the cut is not in a commit."""
    if subprocess.run(["git", "ls-files", "--error-unmatch", LIST_CUT.name], cwd=HUNTS, capture_output=True).returncode or subprocess.run(["git", "diff", "--quiet", "HEAD", "--", LIST_CUT.name], cwd=HUNTS).returncode:
        raise SystemExit("the cut of the list is not in a commit yet")
    cut = json.loads(LIST_CUT.read_text())["cut"]
    for name, sn in supernovas().items():
        kept = tess.CACHE / "opened" / f"{name}.json"
        if name == FIRST or (float(sn["peak_mag"]) <= 18) != bright or kept.exists():
            continue
        f = tess.film(sn["ra"], sn["dec"], sn["sector"])
        ready = usable(f, tess.last_hours(f, an_hour_before(sn), LIST_CUT))
        row = open_one(name) if ready else {"name": name, "searched": False, "hit": False}
        before = json.loads((tess.CACHE / "controls" / f"{name}.json").read_text())
        row |= {"cut": cut, "first_orbit": before.get("before"), "first_orbit_passes": bool(before.get("before", 0) >= cut and before.get("before_fine")), "ready": ready}
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(row))
        print(name, "searched" if row["searched"] else "blind", "HIT" if row["hit"] else "", row.get("score", ""), flush=True)


def light(name: str) -> None:
    """Every 6 hours, counted back from the end of the film: hours before T0, sky, light at the place, and z."""
    sn = supernovas()[name]
    f = tess.film(sn["ra"], sn["dec"], sn["sector"])
    e = tess.last_hours(f, an_hour_before(sn), FIRST_CUT if name == FIRST else LIST_CUT)
    t0, at, near = an_hour_before(sn) + 1 / 24, tess.place(f), tess.spots(f)
    old, old_near = tess.boxes(e.old_clean, at)[:, 0], tess.boxes(e.old_clean, near)
    with (HUNTS / f"tess-films-{name}-light.csv").open("w", encoding="utf8", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["middle_utc", "hours_before_t0", "sky_e_per_s", "light_e_per_s", "z", "in_reference"])
        for k in sorted(e.frames, reverse=True):
            if k < 0:
                continue
            image = np.nanmean(f.flux[e.frames[k]], 0)
            d, middle = e.clean(image), e.end - (k + 0.5) * tess.BIN
            u = (tess.boxes(d, near) - np.median(old_near, 0)) / tess.spread(old_near)
            here = float(tess.boxes(d, at)[0] - np.median(old))
            z = (here / tess.spread(old) - np.median(u)) / max(1.0, float(tess.spread(u)))
            w.writerow([Time(middle, format="mjd").iso[:16], round((t0 - middle) * 24, 1), round(float(np.nanmedian(image)), 1), round(here, 2), round(float(z), 1), "yes" if k in e.old else ""])


def controls(half: int) -> list[dict]:
    """Neighbors, first orbit and planted stars of every other supernova of the list. Nothing here opens the last hours at the place."""
    rows = []
    for number, (name, sn) in enumerate(supernovas().items(), 1):
        if number % 2 != half or name == FIRST:
            continue
        kept = tess.CACHE / "controls" / f"{name}.json"
        if not kept.exists():
            f = tess.film(sn["ra"], sn["dec"], sn["sector"])
            e, before, row = end_of_film(f, an_hour_before(sn)), first_orbit(f), {"name": name, "ready": False}
            if usable(f, e):
                shape, r = tess.point_shape(f, sn["sector"]), e.look(tess.spots(f))
                row |= {"ready": True, "reference_days": e.days, "bins": len(e.last), "score": r["score"].tolist(), "fine": r["fine"].tolist(),
                        "planted": {m: [v.tolist() for v in e.planted(shape, m)] for m in MAGNITUDES}}
            if before is not None and before.ready:
                r = before.look(tess.place(f))
                row |= {"before": float(r["score"][0]), "before_fine": bool(r["fine"][0])}
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_text(json.dumps(row))
        rows.append(json.loads(kept.read_text()))
    return rows


def summary(rows: list[dict], cut: float) -> dict:
    ready = [r for r in rows if r["ready"]]
    score, fine = (np.concatenate([np.array(r[k]) for r in ready]) for k in ("score", "fine"))
    before = [r for r in rows if "before" in r]
    whole = len(supernovas()) - 1
    found = {str(m): [float(np.mean((np.array(r["planted"][str(m)][0]) >= cut) & np.array(r["planted"][str(m)][1]))) for r in ready] for m in MAGNITUDES}
    own = int(sum(r["before"] >= cut and r["before_fine"] for r in before))
    return {"cut": float(cut), "films": len(rows), "ready": len(ready), "neighbors": len(score), "neighbors_that_pass": int(((score >= cut) & fine).sum()),
            "false_hits_expected_from_neighbors": round(float(((score >= cut) & fine).mean() * whole), 2),
            "first_orbits": len(before), "first_orbits_that_pass": own, "false_hits_expected_from_first_orbits": round(own / max(len(before), 1) * whole, 2),
            "films_that_show_half_of_the_planted_stars": {m: int(sum(v >= 0.5 for v in x)) for m, x in found.items()}}


def fetch() -> None:
    for name, sn in supernovas().items():
        try:
            f = tess.film(sn["ra"], sn["dec"], sn["sector"])
            tess.point_shape(f, sn["sector"])
        except Exception as error:  # one bad film must not stop the others: the next run asks again
            print(name, repr(error)[:120], flush=True)


def judge() -> None:
    if LIST_CUT.exists():
        raise SystemExit("the judging half was already measured: the rule allows it once")
    rows, lowest = controls(0), json.loads(FIRST_CUT.read_text())["cut"]
    every = (summary(rows, c) for c in np.arange(lowest, 500, 0.5))
    out = next(s for s in every if max(s["false_hits_expected_from_neighbors"], s["false_hits_expected_from_first_orbits"]) < 1)
    LIST_CUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf8", newline="\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["light", name]:
            light(name)
        case ["fetch"]:
            fetch()
        case ["practice"]:
            print(json.dumps(summary(controls(1), json.loads(FIRST_CUT.read_text())["cut"]), indent=2))
        case ["judge"]:
            judge()
        case ["open-bright"]:
            open_list(True)
        case ["open-faint"]:
            open_list(False)
        case ["judge-first"]:
            judge_first()
        case ["open", name]:
            print(json.dumps(open_one(name), indent=2))
        case _:
            print(__doc__)
