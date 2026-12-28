"""The stories of daily/album/, without the internet."""

import json

import cv2
import numpy as np
import pytest

from worlds import album

PLANS = sorted((album.HERE / "album").glob("*.json"))


@pytest.mark.parametrize("file", PLANS, ids=lambda f: f.stem)
def test_the_archive_says_what_the_plan_says(file):
    plan = json.loads(file.read_text(encoding="utf-8"))
    made = album.HERE / "archive" / file.stem
    assert json.loads((made / "story.json").read_text(encoding="utf-8")) == album.story(plan)
    assert plan["cover"] in ("before", "after", "now")
    assert [p["date"] for p in plan["photos"]] == sorted(p["date"] for p in plan["photos"])
    for p in plan["photos"]:
        assert p["raw"].startswith("https://") and p["source"]["credit"].startswith(("NASA", "Image data: NASA", "U.S. Geological Survey"))
        h, w = cv2.imread(str(made / f"{p['when']}.webp")).shape[:2]
        assert w >= album.SMALL and abs(w / h - 1.5) < 0.02


def test_no_two_stories_ask_the_same_or_use_the_same_photo():
    plans = [json.loads(f.read_text(encoding="utf-8")) for f in PLANS]
    asked = [p["question"]["pt"] for p in plans]
    raw = [x["raw"] for p in plans for x in p["photos"]]
    assert len(set(asked)) == len(asked) and len(set(raw)) == len(raw)


def test_a_photo_that_fails_leaves_the_old_story(tmp_path, monkeypatch):
    name = PLANS[0].stem
    (tmp_path / "album").mkdir()
    (tmp_path / "album" / PLANS[0].name).write_bytes(PLANS[0].read_bytes())
    monkeypatch.setattr(album, "HERE", tmp_path)
    ground = cv2.GaussianBlur(np.random.default_rng(3).integers(0, 255, (700, 2000, 3), np.uint8), (0, 0), 3)
    good = cv2.imencode(".png", ground)[1].tobytes()
    out = album.build(name, get=lambda url: good)
    before = {f.name: f.read_bytes() for f in out.iterdir()}
    assert set(before) == {"before.webp", "after.webp", "now.webp", "story.json"}
    with pytest.raises(ValueError, match="not a photo"):
        album.build(name, get=lambda url: b"<html>sorry</html>")
    assert {f.name: f.read_bytes() for f in out.iterdir()} == before


def test_a_raw_photo_of_the_moon_gets_square_pixels_and_east_on_the_right():
    ground = np.full((90, album.LINE), 1000, "<i2")
    ground[40:52, 1000:1028] = 3000  # a bright thing on the left of the file, 12 lines by 28 pixels
    asked = {}

    def get(url, start, end):
        asked["bytes"] = end - start + 1
        return ground.tobytes()

    one = {"raw": "a.IMG", "rows": [500, 90, 2.333], "mirror": True, "crop": [0.8, 0.5, 0.1]}
    full = album.lines(one, get)
    assert asked["bytes"] == 90 * album.LINE * 2 and full.shape[0] == 210
    y, x = np.nonzero(full[:, :, 0] > 200)
    assert abs(x.mean() - 3989.5) < 2 and abs(np.ptp(y) - np.ptp(x)) <= 3
    with pytest.raises(ValueError, match="sent 5 bytes"):
        album.lines(one, lambda url, start, end: b"short")


def test_one_of_two_photos_side_by_side_gets_black_sky_around_it():
    both = np.full((100, 160, 3), 200, np.uint8)
    both[:, 80:] = 90
    sent = cv2.imencode(".png", both)[1].tobytes()
    full = album.whole({"raw": "two.png", "alone": [0, 0.5]}, lambda url: sent)
    assert full.shape == (100, 150, 3) and (full[:, 35:115] == 200).all() and not full[:, :35].any() and not full[:, 115:].any()


def test_a_photo_taken_upside_down_is_turned():
    full = np.zeros((40, 60, 3), np.uint8)
    full[:5, :5] = 255
    sent = cv2.imencode(".png", full)[1].tobytes()
    turned = album.whole({"raw": "down.png", "turned": True}, lambda url: sent)
    assert turned.shape == full.shape and turned[-1, -1].min() == 255 and turned[0, 0].max() == 0


def test_every_story_says_its_idea():
    for file in (album.HERE / "archive").glob("*/story.json"):
        assert json.loads(file.read_text(encoding="utf-8")).get("idea"), file.parent.name
