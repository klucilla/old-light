"""Packs the photos of an asteroid for the page "Adopt an asteroid": small squares around the place where NASA/JPL puts it.

    uv run --group build python -m asteroids.adoption looked   # the ten of hunts/adopt-10.md, which we have already looked at. To try the page out

It never says how bright the middle of a sum is. For the real queue, the first to look has to be the visitor.
"""

import datetime
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .adopt import WORK, Cut, cut, shifted
from .fetch import CACHE

SITE = CACHE.parents[2] / "site" / "public" / "data" / "adopt"
HALF = 48  # arcseconds from the middle to the edge of the square: 97 pixels a side
SCALE = 12.0  # levels a unit of noise. 128 is empty sky and 0 is a hole
EXAMPLE = "2018 RM2"  # the short example that shows what a dot looks like
DAY0 = datetime.date(1858, 11, 17)


def pack(r: dict) -> dict:
    """Writes the photos of one asteroid, one after the other, and gives back its line of the queue."""
    with ThreadPoolExecutor(3) as pool:
        got = list(pool.map(lambda x: cut(x, x["ra"], x["dec"]), r["photos"]))
    y, x = np.mgrid[HALF : -HALF - 1 : -1, HALF : -HALF - 1 : -1]  # north up, east to the left
    planes, weights, days = [], [], []
    for photo, one in zip(r["photos"], got):
        if one is None:
            continue
        c = Cut(photo, *one)
        light, hole = c.at(*shifted(photo["ra"], photo["dec"], x, y))
        if hole.mean() > 0.5 or not c.noise > 0:  # the archive has only the edge of this one
            continue
        # A photo whose noise was taken for too low would rule the sum. Its real scatter is measured outside the circle, never in it
        around = light[~hole & (np.hypot(x, y) > 10)]
        noise = c.noise * max(1.0, 1.4826 * float(np.median(np.abs(around - np.median(around)))) / c.noise)
        planes.append(np.where(hole, 0, np.clip(np.round(light / noise * SCALE) + 128, 1, 255)).astype(np.uint8))
        weights.append(round(float(c.model / noise), 2))
        days.append((DAY0 + datetime.timedelta(days=photo["jd"] - 2400000.5)).isoformat())
    name = r["pdes"].replace(" ", "-").lower()
    SITE.mkdir(parents=True, exist_ok=True)
    (SITE / f"{name}.bin").write_bytes(np.array(planes).tobytes())
    print(f"{r['pdes']}: {len(planes)} photos packed", flush=True)
    return {"id": name, "name": r["pdes"], "H": float(r["H"]), "found": r["first_obs"], "weights": weights, "days": days}


def looked() -> None:
    all_ten = [pack(r) for r in json.loads((WORK / "chosen.json").read_text("utf8"))["kept"]]
    out = {
        "side": 2 * HALF + 1,
        "scale": SCALE,
        "looked": True,  # the page says so on the screen
        "example": next(p for p in all_ten if p["name"] == EXAMPLE),
        "pieces": [p for p in all_ten if p["name"] != EXAMPLE],
    }
    (SITE / "queue.json").write_text(json.dumps(out, separators=(",", ":"), allow_nan=False), "utf8")


if __name__ == "__main__":
    {"looked": looked}[sys.argv[1]]()
