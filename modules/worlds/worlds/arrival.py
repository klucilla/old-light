"""The photos of the arrival, one chapter per story, in the order of the fall.

Six cameras filmed the landing on 18 February 2021. The photos came down over the next years, so the date
written in the list is the date of the download, not of the photo. These were picked by hand, once, from the
raw list, and are kept here: nothing of this changes any more. `daily/arrival/chapters.json` says which is which.

    python -m worlds.arrival      builds the photos again from the raw files of NASA
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

from worlds import photo, picture

HERE = Path(__file__).parents[1] / "daily" / "arrival"
LANDED = "2021-02-18"


def chapters() -> list[dict]:
    return json.loads((HERE / "chapters.json").read_text(encoding="utf-8"))


def build(one: dict, raw: bytes) -> bytes:
    full = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_UNCHANGED)
    if not one.get("grey"):  # the first photos on the ground were taken in black and white
        full = photo.colour(full[..., :3] if full.ndim == 3 else full)
        full = picture.balance(full, one["name"], one.get("light", 1.0))
    x, y, wide = one.get("crop", (0.5, 0.5, 1.0))  # middle and width, as shares of the photo
    return picture.webp(picture.cut(full, x, y, wide))


def main() -> int:
    for one in chapters():
        body = build(one, picture.get(one["raw"]))
        (HERE / one["file"]).write_bytes(body)
        print(one["file"], len(body) // 1000, "kB", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
