"""The stories told with photos that already have a name: other moons, the Moon, the Earth, Mars from orbit.

Each file of `daily/album/` is a `story.json` with two more things for each photo: `raw`, where the whole photo
is, and `crop`, the piece we show (middle across, middle down, width, all as shares of the photo). This program
downloads the three photos, cuts them, and leaves the story ready in `daily/archive/`.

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


def piece(one: dict, raw: bytes) -> bytes:
    full = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if full is None:
        raise ValueError(f"{one['raw']} is not a photo")
    x, y, wide = one.get("crop", (0.5, 0.5, 1.0))
    cut = picture.cut(full, x, y, wide)
    if cut.shape[1] < SMALL:
        cut = cv2.resize(cut, (SMALL, round(cut.shape[0] * SMALL / cut.shape[1])), interpolation=cv2.INTER_CUBIC)
    return picture.webp(cut)


def story(plan: dict) -> dict:
    """What the page reads: the plan without where the photos came from, one by one."""
    return plan | {"photos": [{k: v for k, v in p.items() if k not in ("raw", "crop")} | {"file": f"{p['when']}.webp"} for p in plan["photos"]]}


def build(name: str, get=picture.get) -> Path:
    plan = json.loads((HERE / "album" / f"{name}.json").read_text(encoding="utf-8"))
    photos = {p["when"]: piece(p, get(p["raw"])) for p in plan["photos"]}  # all three first: a photo that fails leaves the old story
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
