"""The stories told with photos that already have a name: other moons, the Moon, the Earth, Mars from orbit.

Each file of `daily/album/` is a `story.json` with two more things for each photo: `raw`, where the whole photo
is, and `crop`, the piece we show (middle across, middle down, width, all as shares of the photo). This program
downloads the three photos, cuts them, and leaves the story ready in `daily/archive/`. A photo of the Moon that
only exists with letters printed on it comes from the raw file instead: `rows` says which lines of it to read.

    python -m worlds.album            all of them
    python -m worlds.album lost-sea   only this one
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

from worlds import picture

HERE = Path(__file__).parents[1] / "daily"
SMALL = 600  # a cut narrower than this is enlarged, so that the page does not do it


LINE = 5064  # pixels in a line of the LRO narrow camera, 2 bytes each. The file starts with one record of text


def lines(one: dict, get=picture.get) -> np.ndarray:
    """Some lines of a raw LRO photo, with square pixels, east on the right."""
    first, count, tall = one["rows"]  # the first line, how many, and how many times a pixel is taller than wide
    raw = get(one["raw"], start=LINE + first * LINE * 2, end=LINE + (first + count) * LINE * 2 - 1)
    if len(raw) != count * LINE * 2:
        raise ValueError(f"{one['raw']} sent {len(raw)} bytes")
    ground = np.frombuffer(raw, "<i2").reshape(count, LINE)[:, 60:-60].astype(np.float32)
    if one["mirror"]:
        ground = ground[:, ::-1]
    ground = cv2.resize(ground, (ground.shape[1], round(count * tall)), interpolation=cv2.INTER_CUBIC)
    x, _, wide = one["crop"]
    near = ground[:, int((x - wide / 2) * ground.shape[1]) : int((x + wide / 2) * ground.shape[1])]
    dark, light = np.percentile(near, (0.2, 99.8))
    return cv2.cvtColor(np.clip((ground - dark) / (light - dark) * 255, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)


def whole(one: dict, get=picture.get) -> np.ndarray:
    if "rows" in one:
        return lines(one, get)
    full = cv2.imdecode(np.frombuffer(get(one["raw"]), np.uint8), cv2.IMREAD_COLOR)
    if full is None:
        raise ValueError(f"{one['raw']} is not a photo")
    if one.get("turned"):  # taken upside down: north goes to the top
        full = cv2.rotate(full, cv2.ROTATE_180)
    if "alone" in one:  # a picture with two photos side by side, on black: one of them, with black sky around it
        left, right = (int(x * full.shape[1]) for x in one["alone"])
        side = max(0, round(full.shape[0] * 1.5) - (right - left)) // 2
        full = cv2.copyMakeBorder(full[:, left:right], 0, 0, side, side, cv2.BORDER_CONSTANT)
    return full


def piece(one: dict, full: np.ndarray) -> bytes:
    x, y, wide = one.get("crop", (0.5, 0.5, 1.0))
    cut = picture.cut(full, x, y, wide)
    if cut.shape[1] < SMALL:
        cut = cv2.resize(cut, (SMALL, round(cut.shape[0] * SMALL / cut.shape[1])), interpolation=cv2.INTER_CUBIC)
    return picture.webp(cut)


def story(plan: dict) -> dict:
    """What the page reads: the plan without where the photos came from, one by one."""
    return plan | {"photos": [{k: v for k, v in p.items() if k not in ("raw", "crop", "rows", "mirror", "alone", "turned")} | {"file": f"{p['when']}.webp"} for p in plan["photos"]]}


def build(name: str, get=picture.get) -> Path:
    plan = json.loads((HERE / "album" / f"{name}.json").read_text(encoding="utf-8"))
    photos = {p["when"]: piece(p, whole(p, get)) for p in plan["photos"]}  # all three first: a photo that fails leaves the old story
    out = HERE / "archive" / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for when, body in photos.items():
        (out / f"{when}.webp").write_bytes(body)
    (out / "story.json").write_text(json.dumps(story(plan), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return out


def main() -> int:
    for name in sys.argv[1:] or sorted(f.stem for f in (HERE / "album").glob("*.json")):
        out = build(name)
        print(name, *(f"{f.stat().st_size // 1000} kB" for f in sorted(out.glob("*.webp"))), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
