"""The answer key: the check has to point at three known cases by itself, and leave normal planets alone."""

import pytest

from planets import archive
from planets.check import check_all

KNOWN = ["TOI-6478 b", "TOI-178 f", "TOI-1136 d"]
NORMAL_PLANETS = ["HD 209458 b", "TRAPPIST-1 e", "GJ 1214 b", "WASP-39 b", "K2-18 b", "TOI-700 d"]


@pytest.fixture(scope="module")
def results():
    return {r.name: r for r in check_all(archive.planets())}


@pytest.mark.parametrize("name", KNOWN)
def test_flags_the_known_cases_with_both_rules(results, name):
    assert results[name].fails_temperature
    assert results[name].fails_star()


@pytest.mark.parametrize("name", NORMAL_PLANETS)
def test_leaves_normal_planets_alone(results, name):
    assert not results[name].fails_temperature
    assert not results[name].fails_star()


def test_flags_are_rare(results):
    """A check that flags everything would also find the three."""
    assert len(results) > 4500
    assert sum(r.fails_temperature for r in results.values()) / len(results) < 0.03


def test_the_first_case_is_about_a_thousand_times_off(results):
    r = results["TOI-6478 b"]
    assert r.listed == 0.0003
    assert r.expected == pytest.approx(0.34, abs=0.01)
    assert 900 < r.expected / r.listed < 1500
