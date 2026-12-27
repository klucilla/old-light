"""The answer key: the search must find the image of SN 2023ixf that was taken before anybody knew.

Everything here runs on recorded answers from the ZTF archive, without the network.
Run `uv run pytest -m live` to ask the archive again.
"""
import csv
import gzip
import io
from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits
from astropy.wcs import WCS

from witness import find, irsa, key, photos
from witness.record import SPOT

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def images() -> list[dict[str, str]]:
    """620 ZTF images from 17 to 21 May 2023, within 6 degrees of the explosion."""
    return list(csv.DictReader(io.StringIO(gzip.decompress((FIXTURES / "ztf_near_m101.csv.gz").read_bytes()).decode())))


@pytest.fixture(scope="module")
def spot() -> dict[str, np.ndarray]:
    return dict(np.load(FIXTURES / "spot.npz"))


def ids(rows) -> list[str]:
    """2329322992515 is exposure 2329322992, CCD and quadrant 25, programme 15. Files use the date instead of 2329."""
    return [r["pid"] for r in rows]


def test_finds_the_one_image_taken_before_the_announcement(images):
    found = find.witnesses(images, key.RA, key.DEC, key.FIRST_LIGHT, key.ANNOUNCED)
    assert ids(found) == ["2329322992515"]
    hours = (key.ANNOUNCED - (float(found[0]["obsjd"]) - find.JD_TO_MJD)) * 24
    assert hours == pytest.approx(9.7, abs=0.05)


def test_the_same_spot_two_days_earlier_and_later_is_not_a_witness(images):
    every = ids(find.witnesses(images, key.RA, key.DEC, 60081, 60086))
    assert every == ["2327316412515", "2327330655215", "2329322992515", "2331331482515"]


def test_an_exposure_counts_from_its_start_to_its_end(images):
    row = find.witnesses(images, key.RA, key.DEC, key.FIRST_LIGHT, key.ANNOUNCED)[0]
    start = float(row["obsjd"]) - find.JD_TO_MJD
    middle = start + 15 / 86400  # the exposure lasts 30 seconds
    assert find.witnesses([row], key.RA, key.DEC, middle, middle + 1)
    assert find.witnesses([row], key.RA, key.DEC, middle - 1, middle)
    assert not find.witnesses([row], key.RA, key.DEC, start + 31 / 86400, start + 1)


def test_the_star_is_there_on_19_may_with_the_published_brightness(spot):
    new = spot["may19"] - spot["may17"]
    flux, noise = photos.brightness(new, SPOT.cx, SPOT.cy, SPOT.step)
    assert flux > 50 * noise
    assert photos.magnitude(flux) == pytest.approx(key.ZTF_MAG, abs=0.05)
    y, x = np.unravel_index(np.argmax(new), new.shape)
    assert np.hypot(x - SPOT.cx, y - SPOT.cy) * SPOT.step < 1.5  # arcseconds from the published position


def test_nothing_is_there_on_17_may(spot):
    flux, noise = photos.brightness(spot["may17"], SPOT.cx, SPOT.cy, SPOT.step)
    assert flux < 3 * noise
    assert photos.magnitude(3 * noise) > key.ZTF_MAG + 4  # the photo was deep enough to show it


def test_every_known_witness_falls_between_the_explosion_and_the_announcement():
    longest = (key.ANNOUNCED - key.FIRST_LIGHT + 0.083) * 24
    assert len(key.KNOWN) == 10
    for k in key.KNOWN:
        assert 0 < k.hours[0] <= k.hours[1] < longest, k.who


def test_corners_work_across_zero_hours_and_at_the_pole():
    assert find.covers([(359, -1), (1, -1), (1, 1), (359, 1)], 0.0, 0.0)
    assert not find.covers([(359, -1), (1, -1), (1, 1), (359, 1)], 2.0, 0.0)
    assert not find.covers([(359, -1), (1, -1), (1, 1), (359, 1)], 180.0, 0.0)
    assert find.covers([(0, 89), (90, 89), (180, 89), (270, 89)], 45.0, 89.9)


@pytest.mark.parametrize("mirror", [1, -1])
def test_a_star_lands_on_the_same_pixel_even_from_a_mirrored_frame(tmp_path, mirror):
    """The ZTF reference images are flipped compared with the nightly ones."""
    w = WCS(naxis=2)
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.crval, w.wcs.crpix, w.wcs.cdelt = [key.RA, key.DEC], [100, 100], [mirror / 3600, 1 / 3600]
    x0, y0 = w.all_world2pix(key.RA + 0.005, key.DEC + 0.002, 0)
    y, x = np.mgrid[0:200, 0:200]
    head = w.to_header()
    head["MAGZP"] = 25.0
    path = tmp_path / "star.fits"
    fits.writeto(path, (1000 * np.exp(-((x - x0) ** 2 + (y - y0) ** 2) / 4) + 50).astype("f4"), head)
    frame = photos.load(path, SPOT)
    top, left = np.unravel_index(np.nanargmax(frame), frame.shape)
    assert (left, top) == tuple(round(v) for v in SPOT.pixel(key.RA + 0.005, key.DEC + 0.002))
    assert left < SPOT.cx and top < SPOT.cy  # east is left, north is up


@pytest.mark.live
def test_the_archive_still_gives_the_same_answer():
    rows = irsa.exposures(key.FIRST_LIGHT, key.ANNOUNCED)
    assert ids(find.witnesses(rows, key.RA, key.DEC, key.FIRST_LIGHT, key.ANNOUNCED)) == ["2329322992515"]
