"""The story of HIP 41378 b says what the hunt, the claim and the paper say."""

import json

import pytest

from planets import corrected, daily


def test_the_story_has_the_numbers_of_the_claim():
    r = next(r for r in daily.table(corrected.ROOT / "hunts" / "01-slips.csv") if r["planet"] == corrected.NAME)
    claim = (corrected.ROOT.parents[1] / "claims" / f"{corrected.CLAIM}.yaml").read_text(encoding="utf-8")
    assert f"{corrected.NAME}, radius from {r['listed']} to {corrected.NOW}" in claim
    earths = daily.UNITS["Jupiter radii"]
    assert corrected.NOW * earths == pytest.approx(float(r["published"]), abs=0.036)  # the error in the paper
    assert corrected.NOW / float(r["listed"]) == pytest.approx(4.3, abs=0.05)  # "4 times"
    story = json.loads((corrected.ROOT / "daily" / "archive" / "grew-in-a-day" / "story.json").read_text(encoding="utf-8"))
    assert story["corrected"] is True and story["claim"] == corrected.CLAIM
    assert "61%" in story["photos"][0]["phrase"]["en"] and "2.6 times" in story["photos"][1]["phrase"]["en"]
