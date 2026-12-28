"""Hunt 2, on invented plates, without the network: a new star must be seen, and an old one must not."""
import numpy as np
import pytest
from scipy import ndimage

from stars import before

PLACE = (417.0, 417.0)


def plate(seed: int, gain: float, extra: tuple | None = None) -> np.ndarray:
    dice, noise = np.random.default_rng(1), np.random.default_rng(seed)
    a = np.zeros((before.BOX, before.BOX))
    for x, y, light in zip(dice.uniform(30, 805, 60), dice.uniform(30, 805, 60), dice.uniform(200, 3000, 60)):
        if np.hypot(x - PLACE[0], y - PLACE[1]) > 40:
            a[int(y), int(x)] += light
    a[417, 370] += 6000  # a bright neighbour, in the place of a galaxy
    if extra:
        a[int(PLACE[1]), int(PLACE[0])] += extra[0]
    return 100 + gain * ndimage.gaussian_filter(a, 3) + noise.normal(0, 1, a.shape)


def look(light: float) -> tuple[float, float, bool]:
    z, _, _, info = before.rest(plate(2, 1.3, (light,)), plate(3, 1.0))
    assert info["fits"]
    return before.score(z, *PLACE, 8 / before.PIXEL)


@pytest.mark.parametrize("light", [600, 1500])
def test_a_new_star_is_seen_in_its_place(light):
    high, off, peak = look(light)
    assert high >= 5 and off <= 4 and peak


def test_nothing_new_is_seen_where_nothing_changed():
    assert look(0)[0] < 5
