"""What the page says has to be what the numbers give."""

import json

import pytest

from planets import cause
from planets.archive import ROOT, tois
from planets.build import OUT, energies
from planets.rules import factor

CONTENT = json.loads((ROOT.parents[1] / "site/src/scenes/planets/examples/toi-6478-b.json").read_text(encoding="utf-8"))


def test_the_scene_file_matches_the_check():
    assert json.loads(OUT.read_text(encoding="utf-8"))["energy"] == energies()


def test_the_page_shows_the_same_four_results():
    rows = next(d["table"]["rows"] for d in CONTENT["details"] if "table" in d)
    assert [r[1]["en"] for r in rows] == [f"{v:.2f}" for v in energies()["ways"].values()]


def test_every_planet_has_a_size_for_every_year():
    sizes = json.loads(OUT.read_text(encoding="utf-8"))["sizes"]
    assert sizes["years"] == sorted(sizes["years"])
    for p in sizes["planets"]:
        assert len(p["radii"]) == len(sizes["years"])
        assert all(0.3 < r < 25 for r in p["radii"])


def test_corrected_periods_kept_the_old_energy():
    """The five SPOC rows whose comment gives the first period: the energy still fits that one, not the real one."""
    noted = [(t, n) for t, n in cause.noted_multiples([t for t in tois() if cause.complete(t)]) if cause.pipeline(t) == "spoc"]
    assert len(noted) == 5
    for t, n in noted:
        assert cause.fitting_period(t) == pytest.approx(n * t["period"], rel=0.02)
        assert factor(cause.off(t)) > 5


def test_the_first_case_took_the_gap_between_two_shadows_as_a_year():
    row = cause.for_planets()["TOI-6478 b"]
    assert row["period"] / 34.005019 == pytest.approx(43, abs=0.001)
