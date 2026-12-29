"""Builds the photos of the stories in daily/archive/ that are not stars that moved. Run on the PC, by hand.

    uv run --locked python -X utf8 -m planets.gallery [story ...]

`daily/gallery.json` says, for each photo, where it comes from, which piece of it we show and what we did to it.
The words are in the story.json of each story. A photo is downloaded once and stays in `cache/gallery/`.
"""

import hashlib
import io
import json
import sys
import time
import urllib.request

from PIL import Image, ImageDraw

from planets import daily, scenes
from planets.archive import ROOT

RECIPES = ROOT / "daily" / "gallery.json"
SHELF = ROOT / "daily" / "archive"
CACHE = ROOT / "cache" / "gallery"
AGENT = {"User-Agent": "OldLight/1.0 (+https://oldlight.refute.science)"}
SIDE = 1000  # pixels: the widest photo that we keep


def download(url: str) -> bytes:
    """One request at a time, with a pause."""
    file = CACHE / (hashlib.sha256(url.encode()).hexdigest()[:16] + ".bin")
    if not file.exists():
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=180) as answer:
            body = answer.read()
        Image.open(io.BytesIO(body)).verify()
        CACHE.mkdir(parents=True, exist_ok=True)
        file.write_bytes(body)
        time.sleep(2)
    return file.read_bytes()


def cut(photo: Image.Image, recipe: dict) -> Image.Image:
    """`box`, `clear` and `ring` are in pixels of a photo that is `of` pixels wide. What falls outside the photo is black.

    clear: letters of the original that we cover. The first four numbers are the piece, the other two a place whose color we use.
    round: x, y and radius of a disk in a sheet of many. What is around it, such as letters, becomes black.
    ring: x, y and radius of a ring of ours.
    """
    photo = photo.convert("RGB")
    k = photo.width / recipe.get("of", photo.width)
    draw = ImageDraw.Draw(photo)
    for *piece, x, y in recipe.get("clear", []):
        draw.rectangle([round(v * k) for v in piece], fill=photo.getpixel((round(x * k), round(y * k))))
    if "round" in recipe:
        x, y, r = (v * k for v in recipe["round"])
        disk = Image.new("L", photo.size)
        ImageDraw.Draw(disk).ellipse([x - r, y - r, x + r, y + r], fill=255)
        photo = Image.composite(photo, Image.new("RGB", photo.size), disk)
    box = [round(v * k) for v in recipe.get("box", (0, 0, photo.width / k, photo.height / k))]
    w, h = box[2] - box[0], box[3] - box[1]
    size = (SIDE, round(SIDE * h / w))
    out = photo.crop(box).resize(size, Image.LANCZOS)
    if "ring" in recipe:
        x, y, r = (v * k for v in recipe["ring"])
        out = scenes.ring(out, (x - box[0]) * SIDE / w, (y - box[1]) * SIDE / w, r * SIDE / w)
    return out


def picture(recipe: dict) -> Image.Image:
    if "plate" in recipe:  # a glass plate of the Digitized Sky Survey: the place, in degrees
        photo, taken = daily.old_plate(*recipe["plate"])
        assert taken == recipe["taken"], f"the plate is of {taken}"
        return scenes.ring(photo, scenes.W / 2, scenes.H / 2, recipe["ring"], (196, 60, 30)) if "ring" in recipe else photo
    return cut(Image.open(io.BytesIO(download(recipe["url"]))), recipe)


def main() -> None:
    recipes = json.loads(RECIPES.read_text(encoding="utf-8"))
    for name in sys.argv[1:] or recipes:
        (SHELF / name).mkdir(parents=True, exist_ok=True)
        for when, recipe in recipes[name].items():
            (SHELF / name / f"{when}.webp").write_bytes(scenes.webp(picture(recipe)))
        print(name)


if __name__ == "__main__":
    main()
