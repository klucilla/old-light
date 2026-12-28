"""Draws the three asteroids of the third proof, from lists only. No photo is opened here.

    python -m asteroids.draw count     how many photos asteroids like these have, with another seed: no names are shown or kept for the proof
    python -m asteroids.draw third     the draw itself. Writes cache/adopt/third-proof.json and hunts/third-proof-draw.csv

The rule is in hunts/2025-dd1.md, "The third and last proof".
"""

import csv
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from astropy.coordinates import SkyCoord

from .adopt import BAD, HUNTS, WORK, ask, body, centres, horizons, path, photos_of
from .alone import DAY, WITHIN
from .exposures import FILTERS, table

SEED = 1803
UNTIL = "2025-02-18"  # the day of the first report of 2025 DD1: the same years as its photos
BAND = 5.0, 10.0  # degrees from the middle line of the Milky Way
FORECAST = 5.0, 15.0  # signal
JPL = 0.03  # arcseconds, 3 sigma
NIGHT = 2  # photos of one night
PHOTOS = 30  # measured of each asteroid
USED = {"51515", "43492", "47261"}


def band(ra, dec) -> np.ndarray:
    return np.abs(SkyCoord(ra, dec, unit="deg").galactic.b.deg)


def decides(x: dict, t: dict) -> bool:
    """The archive's list has another photo that step 4 can use."""
    k = int(np.flatnonzero(t["filefracday"] == int(x["filefracday"]))[0])
    gap = np.abs(t["obsjd"] - t["obsjd"][k])
    same = (t["field"] == x["field"]) & (t["filter"] == FILTERS[x["filtercode"]]) & (t["infobits"] < BAD)
    return bool((same & (gap >= DAY) & (gap <= WITHIN) & (t["maglimit"] >= t["maglimit"][k])).any())


def pool() -> list[str]:
    d = json.loads(ask("https://ssd-api.jpl.nasa.gov/sbdb_query.api", {"fields": "pdes,H,condition_code", "sb-ns": "n", "sb-kind": "a", "sb-class": "MBA",
                       "sb-cdata": json.dumps({"AND": ["H|RG|15|16", "condition_code|EQ|0"]})}))  # fmt: skip
    return sorted({row[0] for row in d["data"]} - USED, key=int)


def allowed(name: str, t: dict, middle: np.ndarray) -> list[dict]:
    """Every photo of one asteroid that the rule allows, in the order of time."""
    r = {"pdes": name, "first_obs": UNTIL, "paths": "paths-third"}
    p = path(r)
    if not len(p):
        return []
    near = np.clip(np.searchsorted((p[1:, 0] + p[:-1, 0]) / 2, t["obsjd"]), 0, len(p) - 1)
    b = band(p[:, 1], p[:, 2])[near]
    some = (b > BAND[0] - 1) & (b < BAND[1] + 1)  # generous: the place at the very moment decides below
    if not some.any():
        return []
    photos = photos_of(r, {k: v[some] for k, v in t.items()}, middle[some], 10**9)
    photos = [x for x in photos if FORECAST[0] <= x["expected"] <= FORECAST[1] and BAND[0] <= band(x["ra"], x["dec"]) <= BAND[1] and decides(x, t)]
    if not photos:
        return []
    error = horizons(np.array([x["jd"] for x in photos]), COMMAND=body(name))[:, 5]
    kept, nights = [], {}
    for x in sorted((x for x, e in zip(photos, error) if e <= JPL), key=lambda x: x["jd"]):
        night = x["filefracday"][:8]
        nights[night] = nights.get(night, 0) + 1
        if nights[night] <= NIGHT:
            kept.append(x)
    return kept


def count(n: int = 90) -> None:
    names = pool()
    random.Random(7).shuffle(names)
    t = table()
    middle = centres(t)
    with ThreadPoolExecutor(3) as work:
        for k, photos in enumerate(work.map(lambda name: allowed(name, t, middle), names[:n]), 1):
            print(k, len(photos), len({x["filefracday"][:8] for x in photos}), len({x["field"] for x in photos}), flush=True)


def third() -> None:
    file = WORK / "third-proof.json"
    if file.exists():
        sys.exit("the three were already drawn")  # JPL's list changes with time, and a second draw could give others
    drawn = WORK / "third-pool.json"
    if not drawn.exists():  # a draw that was interrupted goes on with the same list
        drawn.write_text(json.dumps(pool()), "utf8")
    names = json.loads(drawn.read_text("utf8"))
    random.Random(SEED).shuffle(names)
    t, kept, seen = table(), [], []
    middle = centres(t)
    print(len(names), "in the draw", flush=True)
    with ThreadPoolExecutor(3) as work:
        for n, (name, photos) in enumerate(zip(names, work.map(lambda name: allowed(name, t, middle), names)), 1):
            seen.append((n, name, len(photos)))
            print(*seen[-1], flush=True)
            if len(photos) >= PHOTOS:
                kept.append({"pdes": name, "photos": photos[:PHOTOS]})
            if len(kept) == 3:
                work.shutdown(wait=False, cancel_futures=True)
                break
    with (HUNTS / "third-proof-draw.csv").open("w", newline="", encoding="utf8") as out:
        csv.writer(out, lineterminator="\n").writerows([("order", "asteroid", "photos_the_rule_allows"), *seen])
    file.write_text(json.dumps(kept), "utf8")


if __name__ == "__main__":
    {"count": count, "third": third}[sys.argv[1]]()
