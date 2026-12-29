"""The two pictures of the card of our dot on the page "What we have found": one photo of the night, and the 144 added up along its path.

    uv run --group build python -m asteroids.find

They come from the files the site already has, so anybody can make them again. North is up and east is on the left.
"""

import numpy as np
from PIL import Image

from . import fetch, shipped
from .build import H, W, X, Y

OUT = shipped.FOLDER.parent / "findings" / "moving-dot"
WEST, NORTH = 28.0, 1.0  # arcseconds an hour, from claims/asteroids-20200114.yaml
SCALE = 1.01  # arcseconds in a pixel of the camera
SIDE, SIZE = 60, 640  # pixels of the photo, about one arcsecond each, and pixels of the picture
BLACK, WHITE = -3.0, 11.0  # in units of the noise of each picture, the same for both


def followed(p, vx: float, vy: float, count: int) -> np.ndarray:
    """The first `count` photos, each one slid back along the path to the middle of the night, in units of their noise."""
    total, seen = np.zeros((H, W)), np.zeros((H, W))
    for k in range(count):
        sx, sy = round(vx * p.hours[k] + p.dx[k]), round(vy * p.hours[k] + p.dy[k])
        ys, xs = np.mgrid[0:H, 0:W]
        inside = (ys + sy >= 0) & (ys + sy < H) & (xs + sx >= 0) & (xs + sx < W)
        total[inside] += p.signal[k][ys[inside] + sy, xs[inside] + sx]
        seen += inside
    return total / np.sqrt(np.maximum(seen, 1))


def picture(a: np.ndarray, x: int, y: int) -> Image.Image:
    half = SIDE // 2
    piece = a[y - half : y + half + 1, x - half : x + half + 1]
    grey = np.clip((piece - BLACK) / (WHITE - BLACK), 0, 1) * 255
    return Image.fromarray(grey.astype("u1")).resize((SIZE, SIZE), Image.Resampling.BICUBIC)


def main() -> None:
    m = shipped.meta()
    p = shipped.photos(shipped.raw(), m)
    # The speed, to a pixel an hour, and the place are searched again here, near the ones in the claim. The known asteroids are left out
    best = (0.0, 0, 0, 0.0, 0.0)
    for vx in np.arange(WEST - 3, WEST + 3.1, 1.0):
        for vy in np.arange(-NORTH - 2, -NORTH + 2.1, 1.0):
            a = followed(p, vx, vy, len(p.hours))
            for o in m["known"]:
                yy, xx = np.mgrid[0:H, 0:W]
                a[np.hypot(xx - o["x"], yy - o["y"]) < 14] = 0
            a[: SIDE // 2 + 1] = a[-SIDE // 2 - 1 :] = 0
            y, x = np.unravel_index(a.argmax(), a.shape)
            best = max(best, (float(a[y, x]), int(x), int(y), float(vx), float(vy)))
    snr, x, y, vx, vy = best
    one = followed(p, vx, vy, 1)
    print(f"signal {snr:.1f} in the sum of {len(p.hours)} at x {x}, y {y}, {vx} west and {-vy} north a hour. In one photo: {one[y - 1 : y + 2, x - 1 : x + 2].max():.1f}")
    # The patch is 872 pixels wide around the place in `fetch`, west to the right and south down
    east, north = (872 // 2 - X - x) * SCALE / 3600, (872 // 2 - Y - y) * SCALE / 3600
    dec = fetch.DEC + north
    print(f"that is near RA {fetch.RA + east / np.cos(np.radians(dec)):.3f}, Dec {dec:.3f}")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, a in (("before", one), ("after", followed(p, vx, vy, len(p.hours)))):
        picture(a, x, y).save(OUT / f"{name}.webp", quality=88, method=6)
        print(name, (OUT / f"{name}.webp").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
