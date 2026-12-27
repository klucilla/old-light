"""The checks of hunt 1, on planets whose answer everybody knows. No catalog is needed here."""

import math

import pytest

from planets.catalogs import Planet, degrees, key, rounding, value
from planets.hunt import CHECKS, by_chance, half, match, only_errors, planted, ready, run, slip

# Rounded textbook values, with small errors: Jupiter, Earth and HD 209458 b.
SUN = {"st_mass": 1.0, "st_rad": 1.0, "st_teff": 5772}
JUPITER = SUN | {"period": 4332.6, "a": 5.203, "e": 0.048, "k": 12.5, "mass": 1.0, "anymass": 1.0, "mass_earth": 317.8, "radius": 1.0, "radius_earth": 11.21, "inc": 90, "teq": 122, "density": 1.24, "logg": 3.39, "ratio": 0.1028, "a_stars": 1118.8, "dist": 10, "plx": 100, "angle": 0.5203}
EARTH = SUN | {"period": 365.25, "a": 1.0, "e": 0.017, "k": 0.0895, "mass": 1 / 317.83, "anymass": 1 / 317.83, "mass_earth": 1.0, "radius": 1 / 11.21, "radius_earth": 1.0, "inc": 90, "teq": 278, "density": 5.51, "logg": 2.99, "ratio": 0.00917, "a_stars": 215.0, "dist": 20, "plx": 50, "angle": 0.05}
HOT = {"st_mass": 1.119, "st_rad": 1.155, "st_teff": 6065, "period": 3.5247, "a": 0.0471, "k": 84.3, "mass": 0.685, "anymass": 0.685, "radius": 1.359, "radius_earth": 15.23, "inc": 86.7, "teq": 1449, "ratio": 0.1209, "a_stars": 8.76, "logg": 2.97}  # fmt: skip


def planet(numbers: dict, catalog: str = "NASA", error: float = 0.03) -> Planet:
    return Planet(catalog, "Test b", "Test", {"testb"}, (10, 10), {k: (v, error, "") for k, v in numbers.items()}, transits=True, label="Mass")


def results(numbers: dict, catalog: str) -> dict:
    p = planet(numbers, catalog)
    return {c.name: run(c, p, {}) for c in CHECKS if ready(c, p)}


@pytest.mark.parametrize("numbers", [JUPITER, EARTH, HOT])
@pytest.mark.parametrize("catalog", ["NASA", "EU"])
def test_known_planets_agree_with_themselves(numbers, catalog):
    found = results(numbers, catalog)
    assert len(found) >= 4
    for name, r in found.items():
        assert not r.outside, f"{name}: {r.r}"
        assert r.r == pytest.approx(1, abs=0.06), name


def test_every_check_runs():
    names = set(results(JUPITER, "NASA")) | set(results(JUPITER, "EU"))
    assert names == {c.name for c in CHECKS}


@pytest.mark.parametrize("name", ["teq", "a", "k", "radius_earth", "mass_earth", "density", "a_stars", "dist"])
def test_a_value_ten_times_too_big_is_flagged(name):
    assert any(r.flag for r in results(HOT | JUPITER | {name: JUPITER[name] * 10}, "NASA").values())


def test_a_wide_error_hides_a_flag():
    p = planet(HOT | {"teq": 1449 * 1.5})
    c = CHECKS[0]
    assert run(c, p, {}).flag
    p.values["teq"] = (1449 * 1.5, 0.4, "")
    assert run(c, p, {}).outside
    assert not run(c, p, {}).flag


def test_the_false_alarm_is_small_and_planted_mistakes_are_caught():
    p = planet(JUPITER)
    some = [run(c, p, {}) for c in CHECKS if ready(c, p)]
    assert all(full <= 0.1 for _, full in only_errors(some, {}).values())
    assert all(caught / count > 0.7 for caught, count in planted(some, {}).values())


def test_a_name_needs_the_same_place():
    a, near, far = planet(HOT), planet(HOT), planet(HOT)
    near.position, far.position = (10.01, 10), (50, 10)
    assert len(match([a], [near])[0]) == 1
    assert match([a], [far]) == ([], 1)


def test_reading():
    assert key("HD 209458 b") == key("hd209458-b")
    assert key("HD 3651 b") != key("HD 3651 B")
    assert (rounding("0.0070000"), rounding("20"), rounding("1.5e-3")) == pytest.approx((0.0005, 0.5, 0.00005))
    assert value("e", "0", "", "") == (0, None, "")
    assert value("mass", "0", "", "") is None
    assert value("mass", "2", "0.1", "-0.4") == (2, 0.2, "")
    assert degrees("-00 30 00", False) == -0.5
    assert math.isclose(degrees("12 00 00", True), 180)
    assert half("Kepler-90") in "AB"


def test_slips():
    assert slip(1010) == "x1000" and slip(1 / 317) == "Earth and Jupiter masses" and slip(11.5) == "Earth and Jupiter sizes"
    assert slip(5) == ""
    assert by_chance([1000, 317.8]) == 0
