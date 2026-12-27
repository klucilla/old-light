"""Draws the light files for the site from the real frames.

    uv run python -m witness.build

plate.webp   17 May 2023, 07:35 UTC: the photo from two days earlier, as dark stars on a clear plate
sky.webp     19 May 2023, 07:45 UTC: the photo taken before the announcement
close-*.webp the same two photos around the star, at full resolution
*-home.webp  smaller versions for the home page

That night's photo was taken through one filter, green, so it has no colour of its own. The colour comes
from ZTF's older reference images of the same place in three filters. Brightness always comes from the night itself.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, maximum_filter

from witness import irsa, key, photos

OUT = Path(__file__).parents[3] / "site/public/data/witness"
M101 = 210.802267, 54.348950  # the centre of the galaxy
WIDE = photos.Grid(*M101, 1.2, 2450, 2200, 1775, 1200)  # more room to the east, where the page has its text
CLOSE = photos.Grid(key.RA, key.DEC, 1.0, 256, 256, 128, 128)
NIGHTS = {"plate": "20230517316343", "sky": "20230519322986"}


def stretch(flux: np.ndarray, knee: float, top: float) -> np.ndarray:
    """Keeps faint arms visible without burning the bright core."""
    return np.clip(np.arcsinh(np.maximum(flux, 0) / knee) / np.arcsinh(top / knee), 0, 1)


def colour(grid: photos.Grid) -> np.ndarray:
    """How red, green and blue each spot is, from the reference images. The average of the three is 1."""
    soft = 2.2 / grid.step
    bands = [np.nan_to_num(photos.load(irsa.reference(792, 7, 2, b), grid)) for b in ("zi", "zr", "zg")]
    bands = [gaussian_filter(b, soft) * k + 1.2 for b, k in zip(bands, (0.62, 0.78, 1.25))]  # galaxy light comes out near white
    rgb = np.clip(np.stack(bands, -1), 0.4, None)
    rgb /= rgb.mean(-1, keepdims=True)
    rgb = 1 + (rgb - 1) * 1.15
    # The new star is not in the older images, so it has no colour from them: keep it white
    x, y = grid.pixel(key.RA, key.DEC)
    j, i = np.mgrid[0 : grid.h, 0 : grid.w]
    star = np.exp(-((np.hypot(i - x, j - y) * grid.step / 3.5) ** 4))[..., None]
    return np.clip(rgb * (1 - star) + star, 0.45, 1.7)


def feather(frame: np.ndarray, width: int) -> np.ndarray:
    """Fades to plain sky at the edge of the detector, so the edge does not look like something in the sky."""
    inside = np.pad(np.isfinite(frame), 1)  # the border of the picture counts as an edge too
    return np.clip(distance_transform_edt(inside)[1:-1, 1:-1] / width, 0, 1)


def picture(name: str, grid: photos.Grid, knee: float, top: float, edge: int, smooth: bool) -> Image.Image:
    frame = photos.load(irsa.science(NIGHTS[name], 792, 7, 2), grid)
    light = gaussian_filter(np.nan_to_num(frame), 0.45)
    if smooth:  # empty stretches lose their grain. Stars and their surroundings are left alone
        near = gaussian_filter(maximum_filter(np.clip((light - 5) / 6, 0, 1), 11), 2)
        light = light * near + gaussian_filter(light, 1.5) * (1 - near)
    light = stretch(light - 0.6, knee, top)
    if edge:
        light *= feather(frame, edge)
    if name == "plate":
        return Image.fromarray((255 * (1 - 0.93 * light)).round().astype("u1"))
    rgb = np.clip(light[..., None] * colour(grid), 0, 1)
    return Image.fromarray((255 * rgb).round().astype("u1"))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in NIGHTS:
        wide = picture(name, WIDE, 3, 420, 90, smooth=True)
        wide.save(OUT / f"{name}.webp", quality=84, method=6)
        wide.resize((WIDE.w * 2 // 5, WIDE.h * 2 // 5), Image.LANCZOS).save(OUT / f"{name}-home.webp", quality=78, method=6)
        picture(name, CLOSE, 5, 900, 0, smooth=False).save(OUT / f"close-{name}.webp", quality=88, method=6)
    places = {
        "wide": {"w": WIDE.w, "h": WIDE.h, "step": WIDE.step, "centre": [WIDE.cx, WIDE.cy], "star": [round(v, 1) for v in WIDE.pixel(key.RA, key.DEC)]},
        "close": {"w": CLOSE.w, "h": CLOSE.h, "step": CLOSE.step, "star": [CLOSE.cx, CLOSE.cy]},
    }
    print(json.dumps(places))
    for f in sorted(OUT.iterdir()):
        print(f.name, f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
