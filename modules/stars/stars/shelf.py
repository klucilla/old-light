"""The photos of the archive stories that come from the big telescopes: each one downloaded, turned, cut and saved light.

uv run python -m stars.shelf [name ...]

The words of each story are written by hand in `daily/archive/<name>/story.json`. The bright stars of the daily robot are in `daily.py`.
"""

import re
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

from . import api, before

HERE = Path(__file__).parents[1]
RAW, OUT = HERE / "raw" / "shelf", HERE / "daily" / "archive"
AGENT = "old-light/0.1 (+https://oldlight.refute.science/)"
LIMIT, SIZE = 118_000, 1000
HUBBLE, ESO = "https://cdn.esahubble.org/archives/images/large/{}.jpg", "https://cdn.eso.org/images/large/{}.jpg"
SUN = "https://sdo.gsfc.nasa.gov/assets/img/browse/{}"

# name: before, after, now. Each one is (what, the box to keep in parts of the photo: left, top, right, bottom)
WHOLE = (0, 0, 1, 1)
DISK = (0.03, 0.02, 0.97, 0.96)  # leaves out the line of text of the file
CENTRE = (0.09, 0.1, 0.89, 0.9)
HEAD = (0, 0, 1, 0.86)  # less neck, so that the head is in the middle of a wide cut and of a tall one
STORIES = {
    "flash-in-the-dust": [(HUBBLE.format(n), WHOLE) for n in ("heic0304b", "heic0304c", "heic0304e")],
    "smiling-sun": [(SUN.format(n), DISK) for n in ("2022/10/24/20221024_120805_1024_0193.jpg", "2022/10/26/20221026_120805_1024_0193.jpg", "2022/10/28/20221028_120829_1024_0193.jpg")],
    "horse-in-the-sky": [
        # plate, right ascension, declination, arcminutes across, degrees to turn to the left, pixels of blur against the grain.
        # North is at the left in the photo of the VLT, and the centre was set by the bright star above the head
        (("b02312", 85.2536, -2.4485, 6.6, 90, 2.5), HEAD),
        (ESO.format("eso0202a"), HEAD),
        (HUBBLE.format("heic1307a"), HEAD),
    ],
    "stars-that-race": [(ESO.format(n), CENTRE) for n in ("eso2119b", "eso2119c", "eso2119e")],
    "star-that-blew-up": [(("a00195", 83.633, 22.0145, 6.4, 0, 1), WHOLE), (HUBBLE.format("heic2607b"), WHOLE), (HUBBLE.format("heic2607a"), WHOLE)],
}


def photo(url: str) -> Image.Image:
    file = RAW / re.sub(r"[^\w.]+", "-", url.split("//")[1])
    if not file.is_file():
        time.sleep(1)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
            body = r.read()
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(body)
    return Image.open(file).convert("RGB")


def plate(name: str, ra: float, dec: float, wide: float, turn: int, blur: float) -> Image.Image:
    """A piece of a Harvard plate as the eye sees the sky: light on dark, north up before the turn."""
    from scipy.ndimage import gaussian_filter

    a = gaussian_filter(before.cutout({"plate": name, "solution": 0}, ra, dec), blur)
    r, c = a.shape[0] // 2, round(wide * 60 / before.PIXEL / 2)
    a = a[r - c : r + c, r - c : r + c][::-1]
    low, high = np.nanpercentile(a, [0.5, 99])
    grey = Image.fromarray((255 * np.clip((a - low) / (high - low), 0, 1)).astype("uint8"))
    return grey.rotate(turn).resize((SIZE, SIZE), Image.LANCZOS).convert("RGB")


def make(name: str) -> None:
    api.AGENT = AGENT
    for when, (what, box) in zip(("before", "after", "now"), STORIES[name], strict=True):
        im = photo(what) if isinstance(what, str) else plate(*what)
        im = im.crop([round(v * s) for v, s in zip(box, im.size * 2)])
        im.thumbnail((SIZE, 1200), Image.LANCZOS)
        file = OUT / name / f"{when}.webp"
        file.parent.mkdir(parents=True, exist_ok=True)
        for quality in range(90, 20, -6):
            im.save(file, "WEBP", quality=quality, method=6)
            if file.stat().st_size <= LIMIT:
                break
        print(name, when, im.size, file.stat().st_size // 1000, "kB, quality", quality, flush=True)


if __name__ == "__main__":
    Image.MAX_IMAGE_PIXELS = None
    for story in sys.argv[1:] or STORIES:
        make(story)
