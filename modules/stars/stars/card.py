"""The two pictures of a card of the page "What we have found": the same piece of sky on two plates.

uv run --group build python -X utf8 -m stars.card 1986G smudge-on-a-plate
"""
import sys

import numpy as np
from astropy.time import Time

from . import before
from .early import listed
from .early_check import CASES, MIDDLE, centre
from .early_run import jobs, places

SIDE = 640


def pair(name: str, half: float) -> list[tuple[str, str, np.ndarray]]:
    """The older plate and the plate with the image, cut around the image and put on one scale of grey."""
    from scipy import ndimage

    case, (ra, dec, exact) = CASES[name], places()[name]
    sn = next(s for s in listed() if s.name == name)
    sn.ra, sn.dec = round(ra, 5), round(dec, 5)
    todo = {j[2]["plate"]: j for j in jobs(sn, 30, exact)}
    _, _, plate, others, _, reach, _ = todo[case["plate"]]
    old = todo[case["show"][0]][2]
    r = before.compare(plate, others, sn.ra, sn.dec, reach, sn.mag)
    x, y = centre(r["map"], *(MIDDLE + r["place"]))[0]
    a, b = (before.cutout(p, sn.ra, sn.dec).astype(float) for p in (old, plate))
    # The stars say where the same place is on the older plate
    move, stars, scatter = before.shift(before.images(a), before.images(b))
    print("aligned by", stars, "stars, within", round(float(scatter), 1), "pixels. Middle at", round(float(x), 1), round(float(y), 1), "of", case["plate"])
    step = (np.arange(SIDE) + 0.5) / SIDE * 2 * half - half
    cut = lambda z, cx, cy: ndimage.map_coordinates(z, np.meshgrid(cy - step, cx + step, indexing="ij"), order=3, mode="nearest")
    # One plate is harder than the other. A line through the values of the same places, around the image but not on it, puts it on the scale of the other
    wide = np.arange(-2 * half, 2 * half, 2.0)
    away = np.hypot(*np.meshgrid(wide, wide)) > 15
    same = lambda z, cx, cy: ndimage.map_coordinates(ndimage.gaussian_filter(z, 3), np.meshgrid(cy + wide, cx + wide, indexing="ij"), order=1)[away]
    u, v = same(a, x + move[0], y + move[1]), same(b, x, y)
    burnt = (u < np.percentile(u, 95)) & (v < np.percentile(v, 95))  # the middles of the stars are at the end of the scale
    u, v = u[burnt], v[burnt]
    gain, gu, gv = np.std(v) / np.std(u), np.median(u), np.median(v)
    print("scale between the plates:", round(float(gain), 2), "and they agree by", round(float(np.corrcoef(u, v)[0, 1]), 2))
    one, two = (cut(a, x + move[0], y + move[1]) - gu) * gain + gv, cut(b, x, y)
    low, high = np.percentile(np.r_[one, two], [2, 97])
    day = lambda p: Time(p["jd"], format="jd").isot[:16]
    return [(day(p), p["plate"], np.uint8(250 - np.clip((z - low) / (high - low), 0, 1) * 235)) for p, z in ((old, one), (plate, two))]


def main() -> None:
    from pathlib import Path

    from PIL import Image

    name, card = sys.argv[1:3]
    folder = Path(__file__).resolve().parents[3] / "site/public/data/findings" / card
    folder.mkdir(parents=True, exist_ok=True)
    for file, (day, number, z) in zip(("before.webp", "after.webp"), pair(name, float(sys.argv[3]) if len(sys.argv) > 3 else 62)):
        Image.fromarray(z).convert("RGB").save(folder / file, quality=88, method=6)
        print(file, number, day, (folder / file).stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
