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
        assert p["raw"].startswith("https://") and p["source"]["credit"].startswith("NASA")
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
