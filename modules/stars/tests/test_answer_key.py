"""The answer key. It runs on saved measurements, without the network."""
import json

import numpy as np
import pytest

from stars import curve, key

STARS = json.loads((key.DATA / "stars.json").read_text("utf8"))
LIMITS = json.loads((key.DATA / "limits.json").read_text("utf8"))


def test_the_key_has_ten_stars_of_each_kind():
    assert sum(s["changes"] for s in STARS) == 10
    assert sum(not s["changes"] for s in STARS) == 10


@pytest.mark.parametrize("star", STARS, ids=lambda s: s["name"])
def test_star(star):
    v = curve.verdict(key.load(star["name"]), LIMITS)
    assert v["points"] >= 300
    assert v["changed"] == star["changes"], v


def test_the_explosion_of_1946_is_on_the_plates():
    c = key.load("T CrB")
    burnt = c.burnt()
    first = burnt.jd[burnt.year > 1946].min()
    # Schaefer 2023 puts the peak at JD 2431860.0. The first burnt plate is from the next night
    assert 0 < first - 2431860.0 < 1
    before = c.good()
    assert before.mag[(before.jd > 2431850) & (before.jd < 2431860)].min() > 11
    # On those nights the pipeline has no usable value, so none may enter the curve
    assert not np.any((before.jd > 2431860) & (before.jd < 2431870))


def test_a_burnt_plate_is_never_a_measurement():
    one = curve.Curve(np.array([2431861.0]), np.array([8.0]), np.array([0.1]), np.array([curve.TOO_BRIGHT]), np.array(["ai"]))
    assert len(one.good()) == 0 and len(one.burnt()) == 1


def test_decades_with_few_points_are_ignored():
    n = 20
    jd = 2415020.5 + np.r_[np.linspace(10, 3000, n), 8000]
    c = curve.Curve(jd, np.r_[np.full(n, 11.0), 5.0], np.full(n + 1, 0.1), np.zeros(n + 1, int), np.full(n + 1, "ac"))
    assert curve.drift(c) == 0
