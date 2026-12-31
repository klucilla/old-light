"""The spots of Mars, on ground made up here: no internet and no photo."""

import numpy as np

from worlds.mars_score import MEASURES, agrees, learn, unseen
from worlds.mars_spots import NEAR, darkening, line_up, stands


def ground(seed: int = 1, side: int = 700) -> np.ndarray:
    from worlds.change import blur

    rough = np.random.default_rng(seed).normal(0, 1, (side, side)).astype(np.float32)
    return 0.2 * np.exp(0.6 * (blur(rough, 2) - blur(rough, 9)))


def test_ground_that_is_off_is_lined_up_again():
    old = ground()
    new = np.roll(old, (30, -50), (0, 1))
    _, off, alike = line_up(old, new, 350, 350, 4.0)
    assert abs(off - np.hypot(30, 50)) < 1.5 and alike > 0.95


def test_only_a_new_spot_stands_out():
    old = ground()
    yy, xx = np.mgrid[:700, :700]
    new = old * (1 - 0.3 * np.exp(-((xx - 350) ** 2 + (yy - 350) ** 2) / 50)).astype(np.float32)
    seen = {}
    for name, later in {"spot": new, "nothing": old * 1.1}.items():
        square, _, _ = line_up(old, later, 350, 350, 4.0)
        box = later[350 - NEAR : 351 + NEAR, 350 - NEAR : 351 + NEAR]
        seen[name] = stands(darkening(square, box, 4.0), 4.0)[0]
    assert seen["spot"] > 20 and seen["nothing"] < 11


def test_the_third_photo_is_read_by_its_date():
    has = {"third": -0.2, "third_like": 1.0, "third_same": 1.0}
    none = {"third": 0.0, "third_like": 0.0, "third_same": 0.0}
    assert agrees(has, "after") == 1 and agrees(has, "before") == 0
    assert agrees(none, "after") == 0 and agrees(none, "before") == 1
    assert agrees(none, "between") == agrees(has, "between") == 1
    assert agrees({"third": None, "third_like": None, "third_same": None}, "after") is None


def test_a_place_does_not_score_itself():
    random = np.random.default_rng(3)
    rows, new = random.normal(0, 1, (400, len(MEASURES))), np.arange(400) < 100
    place = np.array([f"p{i}" for i in range(400)])
    seen = learn(rows, new).score(rows)
    blind = unseen(rows, new, place)
    order = lambda s: (s[new][:, None] > s[~new]).mean()  # noqa: E731
    assert order(seen) > 0.55 and 0.35 < order(blind) < 0.62  # numbers without meaning only look good to the line that saw them
