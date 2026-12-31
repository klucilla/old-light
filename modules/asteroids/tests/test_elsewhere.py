"""A made-up photo with everything known: the reading has to find what we put, and only that."""

import io

import numpy as np
import pytest

pytest.importorskip("astropy")
from astropy.io import fits
from astropy.wcs import WCS

from asteroids import elsewhere as e

SIGMA, NOISE, ZERO, PIXEL, SIDE = 1.9, 10.0, 30.0, 0.27, 1000
SHIFT = np.array([3.0, -2.0])  # the map of the photo is wrong by this many pixels
LINE = {"asteroid": "x", "camera": "DECam", "filter": "r", "date": "2019-01-01T00:00:00", "exposure_s": "90", "site": "W84", "file": "f", "chip": "S1"}
THERE = {"ra": 150.0, "dec": 2.0, "east": 60.0, "north": 40.0, "V": 21.7, "error": 0.3}  # r 21.5


def spot(a, p, light, trail=(0, 0), sigma=SIGMA):
    y, x = np.mgrid[: a.shape[0], : a.shape[1]]
    some = [np.exp(-((x - p[0] - s * trail[0]) ** 2 + (y - p[1] - s * trail[1]) ** 2) / 2 / sigma**2) for s in np.linspace(-0.5, 0.5, 21)]
    k = sum(some)
    a += light * k / k.sum()


def photo(asteroid=True, extra=None):
    rng = np.random.default_rng(5)
    w = WCS(naxis=2)
    w.wcs.ctype, w.wcs.crval, w.wcs.crpix = ["RA---TAN", "DEC--TAN"], [150.0, 2.0], [500, 480]
    w.wcs.cd = np.array([[-PIXEL, 0], [0, PIXEL]]) / 3600
    a = rng.normal(0, NOISE, (SIDE, SIDE))
    real = rng.uniform(40, SIDE - 40, (60, 2))
    mags = rng.uniform(17, 20, 60)
    real = real[np.hypot(*(real - [499, 479]).T) > 80]
    mags = mags[: len(real)]
    for q, m in zip(real, mags):
        c = q.astype(int)
        cut = a[c[1] - 15 : c[1] + 16, c[0] - 15 : c[0] + 16]
        spot(cut, q - c + 15, 10 ** (0.4 * (ZERO - m)))
    place = np.array([499.0, 479.0]) + SHIFT
    if asteroid:
        t = 90 / 3600 / PIXEL
        spot(a, place, 10 ** (0.4 * (ZERO - 21.5)), (-60 * t, 40 * t))
    if extra:
        extra(a, place)
    p = e.Photo.__new__(e.Photo)
    p.line, p.data, p.good, p.wcs, p.pixel, p.shape, p.head, p.top, p._maps = LINE, a, np.ones(a.shape, bool), w, PIXEL, a.shape, {}, {}, {}
    p.turn = p.local = np.array([[1.0, 0, 0], [0, 1, 0]])
    sky = w.all_pix2world(real - SHIFT, 0)
    gaia = np.c_[sky, mags]
    stars = {"gaia": gaia, "fixed": {"Pan-STARRS": np.c_[sky, mags, mags, mags, mags]}, "silent": []}
    p.learn(stars, THERE["ra"], THERE["dec"])
    assert p.scale(stars) == "Pan-STARRS"
    return p, e.Look(p, stars, THERE, LINE), stars


def test_the_photo_is_understood():
    p, look, _ = photo()
    assert p.error < 0.1 and abs(p.zero - ZERO) < 0.05 and abs(p.fwhm - SIGMA * 2.355 * PIXEL) < 0.12
    assert np.allclose(p.at(150.0, 2.0, True)[0], np.array([499, 479]) + SHIFT, atol=0.3)
    assert np.allclose(look.trail, np.array([-60, 40]) * 90 / 3600 / PIXEL, atol=0.05)


def test_the_scale_of_the_archive_and_ours_are_the_same_for_a_round_star():
    p, _, stars = photo()
    assert abs(p.rest_of_light(stars["gaia"])) < 0.05


def test_the_asteroid_is_seen_and_nothing_else_is():
    p, look, _ = photo()
    q = p.at(150.0, 2.0, True)[0]
    found = look.look(q)
    assert found["why"] == "" and found["signal"] > 15 and found["away"] < 0.4 and abs(found["magnitude"] - 21.5) < 0.2
    rng = np.random.default_rng(1)
    places = e.empties(look, q, rng)
    assert len(places) == 200 and sum(not look.look(x)["why"] for x in places) == 0
    back = [look.with_fake(x, 1.0, rng) for x in places[:100]]
    assert sum(not b["why"] for b in back) >= 90
    # the fake is as bright as it says
    assert abs(np.median([b["magnitude"] for b in back]) - 22.5) < 0.15


def test_the_limit_is_the_magnitude_of_a_signal_of_five():
    p, look, _ = photo()
    q = p.at(150.0, 2.0, True)[0]
    found = look.look(q)
    assert abs(e.limit(look, q) - (found["magnitude"] + 2.5 * np.log10(found["signal"] / 5))) < 0.01


def test_real_stars_made_faint_come_back_too():
    p, look, stars = photo()
    dots = e.real_stars(look, stars["gaia"])
    places = e.empties(look, p.at(150.0, 2.0, True)[0], np.random.default_rng(3), 50)
    assert len(dots) >= 5 and e.like_stars(look, places, dots, 15)["back"] >= 45


def test_another_photo_of_the_same_field(monkeypatch):
    """The asteroid is somewhere else there, and the place is empty, or it is not."""
    first, look, stars = photo()
    here = e.limit(look, first.at(150.0, 2.0, True)[0])
    other = LINE | {"file": "g", "date": "2019-01-01T01:00:00"}
    for full, second in [(x, photo(asteroid=x)[0]) for x in (False, True)]:
        monkeypatch.setattr(e, "lines", lambda: [LINE, other])
        monkeypatch.setattr(e, "here_already", lambda x: True)
        monkeypatch.setattr(e, "Photo", lambda x, s=second: s)
        monkeypatch.setattr(e, "stars_of", lambda ph: stars)
        monkeypatch.setattr(e, "path", lambda *a: [THERE | {"ra": 150.0 + 60 / 3600}])
        name, signal = e.another(LINE | {"site": "W84"}, look, THERE, here)
        assert name == "g" and (signal > 15 if full else signal < 4)
    assert e.another(LINE | {"site": "W84"}, look, THERE, here + 1)[0] == ""  # not deep enough
    monkeypatch.setattr(e, "path", lambda *a: [THERE | {"ra": 150.0 + 5 / 3600}])
    assert e.another(LINE | {"site": "W84"}, look, THERE, here)[0] == ""  # the asteroid is still too near


def test_nothing_there_and_a_cosmic_ray():
    p, look, _ = photo(asteroid=False)
    assert look.look(p.at(150.0, 2.0, True)[0])["why"] == "no signal of 5"

    def ray(a, q):
        a[int(q[1]), int(q[0])] += 1500

    p, look, _ = photo(False, ray)
    assert look.look(p.at(150.0, 2.0, True)[0])["why"] == "sharper than a star"


def test_what_blocks_a_place():
    p, look, stars = photo()
    q = p.at(150.0, 2.0, True)[0]
    assert look.free(q, True) == ""
    p.good[int(q[1]) + 2, int(q[0])] = False
    assert look.free(q, True) == "a bad pixel is there"
    stars["gaia"] = np.r_[stars["gaia"], [[150.0 + 2 / 3600, 2.0, 20.0]]]
    assert e.Look(p, stars, THERE, LINE).free(q, True) == "a fixed source is there"
    stars["gaia"][-1] = [150.0 + 8 / 3600, 2.0, 15.0]
    assert e.Look(p, stars, THERE, LINE).free(q, True) == "a bright star is beside it"


def test_a_wrong_map_is_noticed():
    rng = np.random.default_rng(2)
    a = rng.uniform(0, 1000, (30, 2))
    m, off, n = e.fit(a, a * 1.0001 + [3, 4], PIXEL)
    assert off < 0.01 and n == 30
    assert e.fit(a, a + rng.normal(0, 4, a.shape), PIXEL)[1] > e.MAP


def test_the_three_answers():
    yes, no = {"why": "", "signal": 9.0}, {"why": "no signal of 5", "signal": 2.0}
    answer = lambda *a: e.verdict(*a)["answer"]  # noqa: E731
    assert answer(yes, "", 200, 2, 100, 0, "archive", True) == "saw it"
    assert answer(no, "", 200, 2, 100, 90, "NSC", True) == "should have seen it and did not"
    for bad in [(no, "", 200, 0, 100, 89, "NSC", True), (no, "", 200, 0, 100, 100, "archive", True), (yes, "a fixed source is there", 200, 0, 100, 100, "NSC", True),
                (yes, "", 200, 3, 100, 100, "NSC", True), (yes, "", 99, 0, 99, 99, "NSC", True), (yes, "", 200, 0, 100, 100, "NSC", False),
                ({"why": "sharper than a star", "signal": 9.0}, "", 200, 0, 100, 100, "NSC", True)]:  # fmt: skip
        assert answer(*bad) == "cannot tell"


def test_a_copy_with_another_hour_in_the_header_has_the_same_pixels():
    def photo(value, hour):
        made = io.BytesIO()
        head = fits.Header({"HOUR": hour})
        fits.HDUList([fits.PrimaryHDU(), fits.ImageHDU(np.full((4, 4), value, np.float32), head)]).writeto(made)
        return made.getvalue()

    assert e.same(photo(1, 1), photo(1, 1)) == "the same bytes"
    assert e.same(photo(1, 1), photo(1, 2)) == "the same pixels"
    assert e.same(photo(1, 1), photo(2, 1)) == "NOT THE SAME"
