"""The noise of a photo decides how much it weighs, so a photo full of holes may not pass for a quiet one."""

import numpy as np
import pytest
from astropy.wcs import WCS

from asteroids.adopt import Cut

PHOTO = {"seeing": 2.0, "V": 21.0, "filtercode": "zr"}


def header():
    w = WCS(naxis=2)
    w.wcs.ctype, w.wcs.crval, w.wcs.crpix, w.wcs.cdelt = ["RA---TAN", "DEC--TAN"], [150, 10], [60, 60], [-1.0125 / 3600, 1.0125 / 3600]
    h = w.to_header()
    h["MAGZP"] = 26.0
    return h


def sky():
    return np.random.default_rng(3).normal(0, 10, (119, 119))


@pytest.mark.parametrize("share", [0.1, 0.3, 0.45])
def test_holes_do_not_make_a_photo_look_quiet(share):
    data = sky()
    data[:, : int(119 * share)] = -99999
    assert Cut(PHOTO, data, header()).noise == pytest.approx(Cut(PHOTO, sky(), header()).noise, rel=0.12)


def test_a_photo_that_is_all_holes_weighs_nothing():
    c = Cut(PHOTO, np.where(np.arange(119 * 119).reshape(119, 119) < 100, 1.0, -99999), header())
    assert c.model / c.noise == 0
