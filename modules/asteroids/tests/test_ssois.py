"""The list of photos of other telescopes: the parts that can go wrong without anybody noticing."""

import math

import numpy as np

from asteroids import ssois

JPL = """header
 Date_________JDUT, , ,R.A.___(ICRF), DEC____(ICRF), dRA*cosD,d(DEC)/dt, Azimuth_(a-app), Elevation_(a-app),   APmag,   S-brt, RA_3sigma, DEC_3sigma, SMAA_3sig, SMIA_3sig,    Theta,  Area_3sig,
******
$$SOE
2458372.734810269, ,m, 342.05,  1.10,  30.0, -40.0, 10.0, 55.0, 20.5, n.a., 0.1, 0.2, 0.36, 0.05, -45.0, 0.1,
$$EOE
"""


def test_the_columns_of_jpl_are_read_by_name():
    row = ssois.read_path(JPL)[0]
    assert (row["ra"], row["dec"], row["V"], row["error"], row["up"]) == (342.05, 1.10, 20.5, 0.36, 55.0)
    assert math.hypot(row["east"], row["north"]) == 50


def test_what_the_movement_takes():
    assert ssois.kept_part(0, 1.2) == 1
    few, many = ssois.kept_part(1, 1.2), ssois.kept_part(4, 1.2)
    assert 0.9 < few < 1 and 0.5 < many < few
    # the same number, by adding up a real picture of a trail
    y, x = np.mgrid[-15:15:0.05, -15:15:0.05]
    s = 1.2 / 2.355
    dot = np.exp(-(x**2 + y**2) / 2 / s**2)
    trail = sum(np.exp(-((x - d) ** 2 + y**2) / 2 / s**2) for d in np.linspace(-2, 2, 161))
    ratio = math.sqrt((trail**2).sum() / trail.sum() ** 2 / ((dot**2).sum() / dot.sum() ** 2))
    assert abs(ratio - many) < 0.01


def test_inside_and_outside_of_a_picture():
    square = np.array([[-10, -20], [30, -20], [30, 20], [-10, 20], [-10, -20]], float)
    assert ssois.inside(square) == 10
    assert ssois.inside(square - [40, 0]) == -10
    chip = {"hdu:ra_min": "0.10", "hdu:ra_max": "359.90", "hdu:dec_min": "-0.10", "hdu:dec_max": "0.10"}
    assert abs(ssois.edge_of(chip, {"ra": 359.95, "dec": 0.0}) - 180) < 1e-6
    assert ssois.edge_of(chip, {"ra": 0.2, "dec": 0.0}) < 0


def test_the_calibrated_photo_is_the_one_we_take():
    names = ["c4d_1_ori.fits.fz a", "c4d_1_ooi_i_ls10.fits.fz b", "c4d_1_ooi_i_v1.fits.fz c", "c4d_1_oki_i_v1.fits.fz d", "c4d_1_opi_i_v1.fits.fz e"]
    assert ssois.product([{"Image": n} for n in names])["Image"].endswith(" c")


def test_dates_and_names():
    assert ssois.mjd("2018-09-11T05:37:22.596") - 58372.23428931 < 1e-6
    assert ssois.day(58372.0) == "2018-09-11T00:00:00"
    assert ssois.same_name("2020WA5", "2020 WA5") and not ssois.same_name("M1", "2020 WA5")
    assert ssois.same_site("K91", "K93") and ssois.same_site("W84", "W84") and not ssois.same_site("W84", "W85")
    assert [ssois.filter_of(f) for f in ("GRI.MP9605", "U.MP9302", "rp", "bokr", "VR DECam", "zs")] == ["GRI", "u", "r", "r", "VR", "z"]
