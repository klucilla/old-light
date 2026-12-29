"""Builds the photos of the stories in daily/archive/. Run on the PC, by hand.

    uv run --locked python -X utf8 -m witness.shelf [story ...]

`daily/photos.json` says, for each photo, the file it comes from, the piece of it that we show, and the ring that we drew,
if there is one. The words are in the story.json of each story. A photo is downloaded once and stays in `raw/shelf/`.
"""

import io
import json
import math
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent.parent
RECIPES = HERE / "daily" / "photos.json"
SHELF = HERE / "daily" / "archive"
RAW = HERE / "raw" / "shelf"
WIDE, LIGHT = 1000, 120_000  # pixels and bytes: the most that a photo of a story may have
SMALL = 480  # a piece with fewer pixels than this is enlarged to it
AGENT = {"User-Agent": "OldLight/1.0 (+https://oldlight.refute.science)"}

Image.MAX_IMAGE_PIXELS = 200_000_000  # one of the photos of ESO has 181 million


def original(url: str) -> Path:
    """One photo at a time, with a pause. ESO and Hubble both have a potw2227a.jpg, so each site has its own folder."""
    file = RAW / urlsplit(url).netloc / url.rsplit("/", 1)[1]
    if not file.exists():
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=180) as answer:
            body = answer.read()
        Image.open(io.BytesIO(body)).verify()
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(body)
        time.sleep(2)
    return file


def cut(photo: Image.Image, recipe: dict) -> Image.Image:
    """`box` is the piece, in pixels of the original. `ring` is the middle and the radius of a ring of ours, in the same pixels,
    and `rings` is a list of them.
    `turn` turns the piece around its middle, in degrees against the clock, so that two photos of one place stand the same way."""
    x0, y0, x1, y1 = recipe.get("box", (0, 0, *photo.size))
    if not (0 <= x0 < x1 <= photo.width and 0 <= y0 < y1 <= photo.height):
        raise ValueError(f"the piece {x0, y0, x1, y1} leaves the photo, of {photo.size}")
    wide = min(max(x1 - x0, SMALL), WIDE)
    k = wide / (x1 - x0)
    a, mx, my = math.radians(recipe.get("turn", 0)), (x0 + x1) / 2, (y0 + y1) / 2

    def turned(x: float, y: float, a: float) -> tuple[float, float]:
        return mx + (x - mx) * math.cos(a) + (y - my) * math.sin(a), my - (x - mx) * math.sin(a) + (y - my) * math.cos(a)

    corners = [turned(x, y, -a) for x in (x0, x1) for y in (y0, y1)]
    if not all(0 <= x <= photo.width and 0 <= y <= photo.height for x, y in corners):
        raise ValueError(f"the turned piece leaves the photo, of {photo.size}")
    if a:
        photo = photo.rotate(math.degrees(a), Image.BICUBIC, center=(mx, my))
    out = photo.crop((x0, y0, x1, y1)).convert("RGB").resize((wide, round((y1 - y0) * k)), Image.LANCZOS)
    for x, y, r in recipe.get("rings", [recipe["ring"]] if "ring" in recipe else []):
        x, y = turned(x, y, a)
        x, y, r = (x - x0) * k, (y - y0) * k, r * k
        ImageDraw.Draw(out).ellipse((x - r, y - r, x + r, y + r), outline=(255, 196, 92), width=max(3, wide // 200))
    return out


def webp(photo: Image.Image) -> bytes:
    """The best quality that fits. A photo full of detail is made smaller before it is made ugly."""
    while photo.width >= 400:
        for quality in range(90, 60, -5):
            out = io.BytesIO()
            photo.save(out, "WEBP", quality=quality, method=6)
            if out.tell() <= LIGHT:
                return out.getvalue()
        photo = photo.resize((round(photo.width * 0.9), round(photo.height * 0.9)), Image.LANCZOS)
    raise ValueError("the photo does not fit")


def main() -> None:
    recipes = json.loads(RECIPES.read_text(encoding="utf-8"))
    for name in sys.argv[1:] or recipes:
        (SHELF / name).mkdir(parents=True, exist_ok=True)
        for when, recipe in recipes[name].items():
            with Image.open(original(recipe["url"])) as photo:
                (SHELF / name / f"{when}.webp").write_bytes(webp(cut(photo, recipe)))
        print(name)


if __name__ == "__main__":
    main()
