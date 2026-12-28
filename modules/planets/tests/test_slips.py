from collections import Counter

import pytest

from planets.slips import rows, times

JUPITER_IN_EARTHS = 11.209  # radii
OWN_FACTOR = {
    "TOI-2374 b": 1.194 / 0.194,
    "TOI-677 b": 0.2 / 112.9,
    "TOI-2379 b": 10,
    "TOI-402 Ab": 3.09,
    "HIP 41378 b": 0.054 / 0.2315,
    "V1298 Tau c": 0.0428 / 0.45,
    "TOI-2445 b": 0.1,
    "55 Cnc d": 1 / 317.83,  # the opposite slip
    "TOI-2076 c": 11.209 * 4.438 / 3.38,  # the wrong unit on top of the size before the erratum
    "Kepler-538 b": 0.4669 / 0.3548,
    "BEBOP-3 (AB)b": 347 / 547,
    "HD 134113 b": 0.1,
    "SCR J1214-2345 b": 10,
    "WASP-63 b": 10,
    "Ross 458 (AB)b": 0.1,
    "WASP-91 b": 1.798581 / 2.798581,
    "TOI-1408 b": 1,  # half a second in 4.4 days, see the test below
    "Gl 725 B c": 6.842357 / 3.5231,
    "Kepler-808 b": 0.0166 / 0.0116,
    "Kepler-636 b": 310.301 / 497.466,
    "Kepler-633 b": 680.54 / 933.377,
    "Kepler-633 c": 680.54 / 933.377,
    ("HD 48948 b", "temp_calculated"): 957 / 715,
    ("HD 48948 c", "temp_calculated"): 553 / 413,
    ("HD 48948 d", "temp_calculated"): 349 / 261,
    ("HD 48948 c", "eccentricity"): 0.55 / 0.11,
    ("HD 48948 d", "eccentricity"): 0.055 / 0.13,
}


# How many times the number of the paper is the listed one, when the unit is not the same.
OTHER_UNIT = {
    "HD 164922 d": {"0.2292": 0.12292 / 0.2292},  # 0.2292 with a digit more
    "HD 219134 c": {"1.511": 1 / 317.83},  # the size in Earths, turned as if it were a mass
    "G 123-45 b": {"0.20903": 1000},  # as if it were km/s
    "HD 167665 b": {"4.8164": 365},  # years turned into days
    "[DRS2009] 1996 b": {"0.77": 302.3},  # the angle times the distance of the row, in parsecs
    "PSR J1810+1744 b": {"1.7": 1 / 24},  # as if the milliseconds of the spin were hours
}


def test_each_slip_is_the_one_its_claim_names():
    expected = {
        "planets-eu-earth-masses": 317.83,
        "planets-eu-km-per-second": 1 / 1000,
        "planets-oec-earth-units": 11.209,
        "planets-oec-star-temperature": 3.6,
    }
    for r in rows():
        want = OWN_FACTOR.get((r["planet"], r["column"])) or OWN_FACTOR.get(r["planet"]) or expected[r["claim"]]
        # Kepler-104 d: the paper rounds 5.54 to 6
        assert abs(times(r) / want - 1) < 0.08, r["planet"]


def test_every_row_was_read_in_the_paper_itself():
    # Except the ones that live in a table: the candidates of Kepler at NASA, and the TESS Input Catalog at MAST
    tables = {"Kepler-808 b", "Kepler-636 b", "Kepler-633 b", "Kepler-633 c"}
    assert {r["planet"] for r in rows() if r["read"] != "paper"} == tables


def test_a_number_of_another_quantity_equals_the_one_in_the_paper():
    for r in rows("01-other-quantity"):
        listed, paper, expected = (float(r[k]) for k in ("listed", "in_paper", "expected"))
        # HD 99706 c was found by hand, and is closer to the right number than the hunt would look
        assert max(listed / expected, expected / listed) > (1.13 if r["planet"] == "HD 99706 c" else 1.15), r["planet"]
        if r["claim"] == "planets-eu-wobble-angle":
            assert min(abs(paper / listed / 1000 / k - 1) for k in (1, 10)) < 0.05, r["planet"]
        elif r["claim"] == "planets-oec-old-radii":
            assert listed == pytest.approx(paper / JUPITER_IN_EARTHS, rel=0.005), r["planet"]
        elif r["claim"] == "planets-solar-radii" and r["column"] == "semi_major_axis":  # Exoplanet.eu keeps the error of the ratio in the orbit
            ratio = next(x for x in rows("01-other-quantity") if x["planet"] == r["planet"] and x["column"] == "pl_ratdor")
            assert listed / expected == pytest.approx(float(ratio["listed"]) / float(ratio["expected"]), rel=0.02)
        else:
            times_more = OTHER_UNIT.get(r["planet"], {}).get(r["in_paper"], 1)
            assert listed == pytest.approx(paper * times_more, rel=0.006), r["planet"]  # 1.307 is listed as 1.3


def test_the_two_numbers_from_before_an_erratum():
    old = {r["planet"]: r for r in rows() if r["claim"] == "planets-oec-before-errata"}
    period, sun = 81.73778 / 365.25, 0.89  # Kepler-538 in the same file of the catalogue
    assert (sun * period**2) ** (1 / 3) == pytest.approx(float(old["Kepler-538 b"]["published"]), rel=0.01)
    late = float(old["TOI-1408 b"]["published"]) - float(old["TOI-1408 b"]["listed"])
    assert late * 86400 == pytest.approx(0.54, abs=0.01)  # seconds
    assert late / 0.0000016 == pytest.approx(3.9, abs=0.1)  # times the error that the catalogue shows


def test_the_paper_of_hd_48948_gives_the_temperatures_of_its_erratum():
    new = {r["planet"]: float(r["published"]) for r in rows() if r["claim"] == "planets-eu-before-erratum" and r["column"] == "temp_calculated"}
    for planet, orbit_au in (("HD 48948 b", 0.0652), ("HD 48948 c", 0.1951), ("HD 48948 d", 0.4894)):
        teq = 4593 * (0.679 * 0.00465047 / (2 * orbit_au)) ** 0.5  # the star and the orbits of the first version
        assert teq == pytest.approx(new[planet], rel=0.005), planet


def smallest_mass(speed: float, days: float, star: float, eccentricity: float = 0) -> float:
    """In Jupiters, from the wobble of the star in m/s, the period and the mass of the star."""
    return speed / 28.43 * (1 - eccentricity**2) ** 0.5 * (days / 365.25) ** (1 / 3) * star ** (2 / 3)


def orbit(days: float, star: float) -> float:
    """In au, from the period and the mass of the star. Kepler's third law."""
    return (star * (days / 365.25) ** 2) ** (1 / 3)


def test_the_same_row_already_says_that_something_is_wrong():
    # Every number here is in the row of the catalog, on 28 December 2026. No paper is needed.
    # The listed orbit and the one that the period gives:
    assert 1.444 > 1.3 * orbit(347.0, 1.4361)  # BEBOP-3 (AB)b
    assert 0.037 > 1.3 * orbit(1.798581, 0.84)  # WASP-91 b
    assert 0.04089 < 0.75 * orbit(4.8084983, 1.063)  # TOI-2796 b
    assert 0.12292 > 1.2 * orbit(12.458, 0.874)  # HD 164922 d
    assert 0.0531 > 1.25 * orbit(4.3050011, 0.514)  # WASP-60 b, where the mass of the star is wrong
    assert 0.0396 > 1.4 * orbit(3.1239035, 0.256)  # LTT 1445 A c
    # The listed mass, in Jupiters, and the one that the speed gives:
    assert 0.0331 > 2 * smallest_mass(1.3, 12.458, 0.874, 0.086)  # HD 164922 d
    assert 1.3 < smallest_mass(156, 1920, 0.77, 0.29) / 5  # TOI-2537 c
    assert 0.004754 < smallest_mass(1.4, 6.765159, 0.794) / 2  # HD 219134 c
    assert 0.0286 < smallest_mass(20.2, 6.1841876, 0.725) / 5  # TOI-5734 b
    assert 0.515 < smallest_mass(137.7, 4.35301101, 1.19) / 2  # WASP-13 b
    assert 47 < smallest_mass(3965, 201.68, 1.177, 0.0891) / 2  # HD 134113 b, where the eccentricity is wrong
    assert 52 > 10 * smallest_mass(397, 0.2335002682, 1.67)  # PSR J1555-2908 b
    assert 40.51 > 10 * smallest_mass(209.03, 34.7557, 0.1898, 0.3758)  # G 123-45 b
    # The listed angle, and the orbit divided by the distance:
    assert 0.001739 == pytest.approx(10 * 0.0574 / 330, rel=0.01)  # WASP-63 b
    assert 10.245614 < 0.2 * 1168 / 11.7  # Ross 458 (AB)b
    assert 3.37 < 0.2 * 370 / 10.773  # SCR J1214-2345 b
    assert 0.001294 < 0.3 * 0.0563 / 9.9  # LHS 1610 b
    # The orbit in radii of the star:
    assert 75.2 < 0.7 * 0.591 * 215.03 / 1.06  # TIC 279401253 c
    # The orbit from the angle and the distance:
    assert 31.7 > 3 * 0.07 * 146.25  # UScoCTIO 66 b
    assert 232.5 > 3 * 0.22 * 302.3  # [DRS2009] 1996 b
    # The smallest mass cannot be above the mass:
    assert 51.51 > 2 * 20.5  # HD 167665 b
    # The listed orbit is too wide for a period of 1.7 hours:
    assert 0.00566 > 1.4 * orbit(0.070833333, 1.445)  # PSR J1810+1744 b
    assert 0.0166 > 1.4 * orbit(0.63133171, 0.526)  # Kepler-808 b
    assert 51.24 > 9 * smallest_mass(167.023, 85.5961, 1.83, 0.0327)  # KIC 9451096 b
    # The listed distance, and the one that the parallax gives:
    assert 6.842357 > 1.9 * 1000 / 285.2  # Gl 725 B c
    # The listed wobble, and the one that the right mass gives:
    assert 112.9 > 3 * 28.43 * 0.194 / (4.3136193 / 365.25) ** (1 / 3) / 0.802 ** (2 / 3)  # TOI-2374 Bb


def test_the_mass_of_hd_99706_c_from_its_own_line_of_the_table():
    # Bryan et al. 2016, Table 5: 13.8 m/s, 1278 days, 1.72 Suns, eccentricity 0.411. The table prints 5.69 Jupiters
    assert smallest_mass(13.8, 1278, 1.72, 0.411) == pytest.approx(0.96, abs=0.005)


def test_the_large_flags_all_have_a_verdict():
    table = rows("01-sources")
    assert len(table) == 134
    assert Counter(r["verdict"] for r in table)["possible error"] == 36
    claims = {r["claim"] for r in rows() + rows("01-other-quantity")}
    assert {r["note"] for r in table if r["verdict"] == "possible error"} <= claims


def test_what_somebody_else_noticed_first_is_not_ours():
    assert "HD 110113 b" not in {r["planet"] for r in rows() + rows("01-other-quantity")}
