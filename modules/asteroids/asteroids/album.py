"""The stories told with photos that already have a name: comets, and the asteroids that somebody visited.

Each file of `daily/album/` is a `story.json` with two more things for each photo: `raw`, where the whole photo is,
and `box`, the piece we show (left, top, right, bottom, all as shares of the photo). This program downloads the three
photos, cuts them, and leaves the story ready in `daily/archive/`. A moving picture has `frame`: which one to use.

    uv run --locked python -X utf8 -m asteroids.album              # all of them
    uv run --locked python -X utf8 -m asteroids.album ring-lake    # only this one

The stories that begin with a plate and end with a drawing of the Solar System are in shelf.py.
"""

import hashlib
import io
import json
import sys
from pathlib import Path

from PIL import Image

from . import daily, drawings

HERE = daily.HERE / "daily"
PLANS, ARCHIVE, CACHE = HERE / "album", HERE / "archive", daily.HERE / "cache" / "album"
WIDE, SMALL = 960, 600  # a cut narrower than SMALL is enlarged, so that the page does not do it
OURS = ("raw", "box", "frame")  # what only this program reads


def download(url: str) -> bytes:
    kept = CACHE / hashlib.sha256(url.encode()).hexdigest()[:20]
    if not kept.is_file():
        CACHE.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(daily.get(url, {}))
    return kept.read_bytes()


def cut(photo: Image.Image, box: list[float], frame: int = 0) -> Image.Image:
    photo.seek(frame)
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise ValueError(f"the box {box} is not inside the photo")
    w, h = photo.size
    piece = photo.convert("RGB").crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
    width = min(WIDE, max(SMALL, piece.width))
    return piece.resize((width, round(piece.height * width / piece.width)), Image.LANCZOS)


def story(plan: dict) -> dict:
    """What the page reads: the plan, without where each photo came from."""
    return plan | {"photos": [{k: v for k, v in p.items() if k not in OURS} | {"file": f"{p['when']}.webp"} for p in plan["photos"]]}


def plans() -> list[str]:
    return sorted(f.stem for f in PLANS.glob("*.json"))


def make(name: str, get=download) -> None:
    plan = json.loads((PLANS / f"{name}.json").read_text("utf8"))
    ready = {}
    for p in plan["photos"]:  # all three first: a photo that fails leaves the old story as it was
        with Image.open(io.BytesIO(get(p["raw"]))) as photo:
            ready[p["when"]] = drawings.webp(cut(photo, p["box"], p.get("frame", 0)))
    out = ARCHIVE / name
    out.mkdir(parents=True, exist_ok=True)
    for when, body in ready.items():
        (out / f"{when}.webp").write_bytes(body)
    (out / "story.json").write_text(json.dumps(story(plan), ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")
    print(name, *(f"{when} {len(body) // 1000} kB" for when, body in ready.items()), flush=True)


def main() -> None:
    Image.MAX_IMAGE_PIXELS = 200_000_000
    for name in sys.argv[1:] or plans():
        make(name)


if __name__ == "__main__":
    main()
