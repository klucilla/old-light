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
    "TOI-1408 b": 1,  # half a second in 4.4 days, see the test below
}


def test_each_slip_is_the_one_its_claim_names():
    expected = {
        "planets-eu-earth-masses": 317.83,
        "planets-eu-km-per-second": 1 / 1000,
        "planets-oec-earth-units": 11.209,
        "planets-oec-star-temperature": 3.6,
    }
    for r in rows():
        want = OWN_FACTOR.get(r["planet"]) or expected[r["claim"]]
        # Kepler-104 d: the paper rounds 5.54 to 6
        assert abs(times(r) / want - 1) < 0.08, r["planet"]


def test_every_row_was_read_in_the_paper_itself():
    assert {r["read"] for r in rows()} == {"paper"}


def test_a_number_of_another_quantity_equals_the_one_in_the_paper():
    for r in rows("01-other-quantity"):
        listed, paper, expected = (float(r[k]) for k in ("listed", "in_paper", "expected"))
        assert max(listed / expected, expected / listed) > 1.15, r["planet"]
        if r["claim"] == "planets-eu-wobble-angle":
            assert min(abs(paper / listed / 1000 / k - 1) for k in (1, 10)) < 0.05, r["planet"]
        elif r["claim"] == "planets-oec-old-radii":
            assert listed == pytest.approx(paper / JUPITER_IN_EARTHS, rel=0.005), r["planet"]
        elif r["column"] == "semi_major_axis":  # Exoplanet.eu keeps the error of the ratio in the orbit
            ratio = next(x for x in rows("01-other-quantity") if x["planet"] == r["planet"] and x["column"] == "pl_ratdor")
            assert listed / expected == pytest.approx(float(ratio["listed"]) / float(ratio["expected"]), rel=0.02)
        else:
            assert listed == pytest.approx(paper, rel=0.005), r["planet"]


def test_the_two_numbers_from_before_an_erratum():
    old = {r["planet"]: r for r in rows() if r["claim"] == "planets-oec-before-errata"}
    period, sun = 81.73778 / 365.25, 0.89  # Kepler-538 in the same file of the catalogue
    assert (sun * period**2) ** (1 / 3) == pytest.approx(float(old["Kepler-538 b"]["published"]), rel=0.01)
    late = float(old["TOI-1408 b"]["published"]) - float(old["TOI-1408 b"]["listed"])
    assert late * 86400 == pytest.approx(0.54, abs=0.01)  # seconds
    assert late / 0.0000016 == pytest.approx(3.9, abs=0.1)  # times the error that the catalogue shows


def test_the_large_flags_all_have_a_verdict():
    table = rows("01-sources")
    assert len(table) == 134
    assert Counter(r["verdict"] for r in table)["possible error"] == 34
    claims = {r["claim"] for r in rows() + rows("01-other-quantity")}
    assert {r["note"] for r in table if r["verdict"] == "possible error"} <= claims


def test_what_somebody_else_noticed_first_is_not_ours():
    assert "HD 110113 b" not in {r["planet"] for r in rows() + rows("01-other-quantity")}
