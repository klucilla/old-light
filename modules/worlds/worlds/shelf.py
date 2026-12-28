"""The stories of the archive, for the days without a new photo. Picked and written by hand, built by this file.

    python -m worlds.shelf      builds daily/archive/ again from the raw files
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

from worlds import arrival, daily, photo, picture, words

HERE = Path(__file__).parents[1] / "daily"


def build(k: int, one: dict, stops: dict) -> str:
    item = json.loads(picture.get(f"https://mars.nasa.gov/rss/api/?feed=raw_images&category=mars2020&feedtype=json&id={one['photo']}"))
    item = item.get("image", item)[0] if isinstance(item.get("image", item), list) else item
    small = cv2.imdecode(np.frombuffer(picture.get(item["image_files"]["medium"]), np.uint8), cv2.IMREAD_COLOR)
    m = photo.measure(small, photo.camera(item))
    chapter = next(i for i, c in enumerate(arrival.chapters()) if c["file"] == one["arrival"])
    out = HERE / "archive" / f"{k:02d}-{one['name']}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    told = [{"site": -1, "drive": -1, "driven": 0}] * chapter
    story, kept = daily.tell(item, m, stops, told, 0, out, wide=one["wide"])
    story["photos"][0]["phrase"] = words.before(k, int(story["photos"][0]["date"][:4]), kept["wide"])
    story["photos"][2] |= {"phrase": one["phrase"], "alt": one["alt"]}
    story["question"] = one["question"]
    story = {"label": story["label"], "idea": one["idea"]} | story
    (out / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return f"{out.name}: {kept['orbit']}, {story['photos'][0]['date']}"


def main() -> int:
    stops = daily.path()
    for k, one in enumerate(json.loads((HERE / "archive.json").read_text(encoding="utf-8")), 1):
        if one.get("retired"):  # it left the archive. Its line stays, so that no number moves and no name comes back
            continue
        if len(sys.argv) < 2 or one["name"] in sys.argv[1:]:
            print(build(k, one, stops), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
