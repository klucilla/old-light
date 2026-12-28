"""The answer key of hunt 2, with planets that everybody knows and slips that we plant. No catalog is opened."""

import pytest

from planets import density as d
from planets.catalogs import Planet
from planets.hunt import run

EARTH = 1 / d.EARTHS_IN_JUPITER_MASS, 1 / d.EARTHS_IN_JUPITER_RADIUS
TYPICAL = {"mass": 0.1, "radius": 0.05}


def planet(mass, radius, error=0.05):
    return Planet("OEC", "test b", "test", {"testb"}, None, {"mass": (mass, error, ""), "radius": (radius, error, "")}, transits=True)


def flags(p):
    return [c.name for c in d.CHECKS if run(c, p, TYPICAL).flag]


def test_iron_formula():
    # Fortney et al. 2007: an iron ball with the mass of the Earth has 0.79 of its radius
    assert d.iron_radius(EARTH[0]) / EARTH[1] == pytest.approx(0.7932)
    assert d.iron_radius(100 * EARTH[0]) / EARTH[1] == pytest.approx(2.1708)


@pytest.mark.parametrize(
    ("name", "mass", "radius", "expected"),
    [("Mercury", 0.0553, 0.383, 5.43), ("Earth", 1, 1, 5.51), ("Neptune", 17.15, 3.883, 1.61), ("Saturn", 95.16, 9.449, 0.62), ("Jupiter", 317.83, 11.209, 1.24)],
)
def test_the_solar_system_passes(name, mass, radius, expected):
    m, r = mass * EARTH[0], radius * EARTH[1]
    assert d.density(m, r) == pytest.approx(expected, rel=0.02), name
    assert flags(planet(m, r)) == [], name


def test_a_brown_dwarf_is_not_a_mistake():
    assert flags(planet(60, 0.85)) == []


def test_swapped_units_are_caught():
    assert flags(planet(1, EARTH[1])) == ["too-dense"]  # 1 Earth mass written as 1 Jupiter
    assert flags(planet(EARTH[0], 1)) == ["too-light"]  # 1 Earth radius written as 1 Jupiter
    assert "mass in Earths" in d.repair(planet(1, EARTH[1]))
    assert "radius in Earths" in d.repair(planet(EARTH[0], 1))


def test_a_wide_error_bar_forgives():
    assert flags(planet(20 * EARTH[0], 1.2 * EARTH[1], error=0.6)) == []


def test_what_this_check_cannot_see():
    assert flags(planet(2.5, 1.36)) == []  # TOI-1411 b: both numbers in Earths make an ordinary density
    p = planet(7.8, 0.17)  # K2-321 b: an error as large as the value forgives anything
    p.values["mass"] = (7.8, 7.78 / 7.8, "")
    assert flags(p) == []


def test_the_look_before_the_rule():
    rows = [{"name": "A b", "mass": "", "mass_sini": "5", "radius": "0.2"}, {"name": "B b", "mass": "1", "mass_sini": "", "radius": "1"}, {"name": "K2-166 b", "mass": "", "mass_sini": "", "radius": ""}]
    assert d.looked_at(rows) == {"A b", "K2-166 b"}


def test_what_we_saw_before_the_rule_is_marked():
    known = d.known_names()
    for name in ("K2-123 b", "K2-153 b", "K2-174 b", "K2-321 b", "K2-166 c", "HD 110113 b", "TOI-1411 b"):
        assert d.catalogs.key(name) in known, name
