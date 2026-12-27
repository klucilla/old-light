"""The whole sky that night: every ZTF photo in the 24 hours before the announcement, and the stars you can see by eye.

    uv run python -m witness.sky

Stars: Bright Star Catalogue, 5th edition (Hoffleit and Warren 1991), from HEASARC.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyvo
from scipy.spatial import ConvexHull

from witness import find, irsa, key
from witness.build import OUT

SAVED = Path(__file__).parents[1] / "cache/ztf_window.csv"
# The Big Dipper, from the tip of the handle, by number in the catalogue. M101 sits just above the handle
DIPPER = [5191, 5054, 4905, 4660, 4554, 4295, 4301, 4660]


def every_photo() -> list[dict[str, str]]:
    if not SAVED.exists():
        rows = irsa.exposures(key.FIRST_LIGHT, key.ANNOUNCED)
        SAVED.parent.mkdir(exist_ok=True)
        with SAVED.open("w", newline="") as f:
            w = csv.DictWriter(f, rows[0].keys())
            w.writeheader()
            w.writerows(rows)
    with SAVED.open(newline="") as f:
        return list(csv.DictReader(f))


def outline(rows: list[dict[str, str]]) -> list[float]:
    """The four corners of one exposure: the smallest rectangle around its 64 pieces, whichever way the camera was turned."""
    points = [(float(r[f"ra{i}"]), float(r[f"dec{i}"])) for r in rows for i in (1, 2, 3, 4)]
    # The middle, as a direction, so that it also works across zero hours and near the pole
    a, d = np.radians(np.array(points)).T
    x, y, z = (np.cos(d) * np.cos(a)).mean(), (np.cos(d) * np.sin(a)).mean(), np.sin(d).mean()
    middle = np.degrees(np.arctan2(y, x)), np.degrees(np.arctan2(z, np.hypot(x, y)))
    flat = np.array([find.tangent(*p, *middle) for p in points])
    hull = flat[ConvexHull(flat).vertices]
    best = None
    for side in np.roll(hull, -1, axis=0) - hull:
        u = side / np.hypot(*side)
        turn = np.array([u, [-u[1], u[0]]])
        low, high = (hull @ turn.T).min(0), (hull @ turn.T).max(0)
        if best is None or np.prod(high - low) < best[0]:
            best = np.prod(high - low), np.array([low, [high[0], low[1]], high, [low[0], high[1]]]) @ turn
    return [round(v, 2) for corner in best[1] for v in back(*corner, *middle)]


def back(x: float, y: float, ra0: float, dec0: float) -> tuple[float, float]:
    """The other way round from `find.tangent`."""
    d = np.radians(dec0)
    ra = ra0 + np.degrees(np.arctan2(x, np.cos(d) - y * np.sin(d)))
    dec = np.degrees(np.arcsin((np.sin(d) + y * np.cos(d)) / np.sqrt(1 + x * x + y * y)))
    return float(ra % 360), float(dec)


def main() -> None:
    rows = every_photo()
    found = find.witnesses(rows, key.RA, key.DEC, key.FIRST_LIGHT, key.ANNOUNCED)
    assert len(found) == 1, found
    groups = defaultdict(list)
    for r in rows:
        groups[r["expid"]].append(r)
    order = sorted(groups.values(), key=lambda g: float(g[0]["obsjd"]))
    midnight = 2460083.5  # 19 May 2023, 00:00 UTC
    photos = [[round((float(g[0]["obsjd"]) - midnight) * 1440, 2), int(g[0]["fid"]), *outline(g)] for g in order]
    holds = [i for i, p in enumerate(photos) if find.covers(list(zip(p[2::2], p[3::2])), key.RA, key.DEC)]
    witness = next(i for i, g in enumerate(order) if g[0]["expid"] == found[0]["expid"])
    assert holds == [witness], holds  # what the scene shows and what the search says must agree
    piece = find.around([(float(found[0][f"ra{i}"]), float(found[0][f"dec{i}"])) for i in (1, 2, 3, 4)])

    heasarc = pyvo.dal.TAPService("https://heasarc.gsfc.nasa.gov/xamin/vo/tap")
    stars = heasarc.run_sync("SELECT hr, ra, dec, vmag, bv_color FROM bsc5p WHERE vmag < 5", maxrec=5000).to_table()
    at = {int(s["hr"]): (float(s["ra"]), float(s["dec"])) for s in stars}
    data = {
        "photos": photos,  # minutes after midnight UTC, filter (1 green, 2 red, 3 infrared), four corners
        "witness": witness,
        "piece": [round(v, 3) for p in piece for v in p],
        "stars": [[round(float(s["ra"]), 2), round(float(s["dec"]), 2), round(float(s["vmag"]), 1), round(float(np.ma.filled(s["bv_color"], 0.5)), 1)] for s in stars],
        "dipper": [round(v, 2) for hr in DIPPER for v in at[hr]],
    }
    path = OUT / "sky.json"
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf8", newline="\n")
    print(len(photos), "photos, witness is number", witness + 1, "at", photos[witness], len(stars), "stars", path.stat().st_size // 1024, "KB")
    print("first", photos[0], "last", photos[-1])


if __name__ == "__main__":
    main()
