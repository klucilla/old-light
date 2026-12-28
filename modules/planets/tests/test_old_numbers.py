"""Hunt 3, part 3: how an old number is recognized. The last test needs raw/, which is not in the repository."""

import pytest

from planets import old_numbers
from planets.archive import ROOT


@pytest.mark.parametrize(
    ("listed", "number", "unit", "same"),
    [
        ("0.4669000000", "0.4669", "au", True),
        ("0.467", "0.4669", "au", True),
        ("0.3548", "0.4669", "au", False),
        ("0.1838", "2.06", "Earth radii", True),
        ("0.1838", "2.61", "Earth radii", False),
        ("4.438", "4.438", "Earth radii", True),
        ("4.42471100", "4.4247110", "days", True),
        ("4.42471100", "4.4247173", "days", False),
        ("3300", "3.3", "kpc", True),
    ],
)
def test_equal(listed: str, number: str, unit: str, same: bool) -> None:
    assert old_numbers.equal(listed, number, unit) == same


def test_a_change_counts_outside_the_error_or_above_five_percent() -> None:
    assert old_numbers.far("4.424711", "0.0000016", "", "4.4247110", "4.4247173")
    assert not old_numbers.far("0.259", "0.026", "", "0.259", "0.265")
    assert old_numbers.far("0.4669", "", "", "0.4669", "0.3548")
    assert not old_numbers.far("0.4669", "", "", "0.4669", "0.4670")


@pytest.mark.skipif(not (ROOT / "raw" / "oec.xml.gz").exists(), reason="needs raw/")
def test_the_answer_key_is_found_again() -> None:
    rows, _ = old_numbers.compare()
    found = {r["planet"] for r in rows if r["verdict"] == "answer key"}
    assert found == old_numbers.ANSWER_KEY


def test_a_number_that_another_paper_also_gives_is_not_from_the_erratum() -> None:
    change = {
        "planet": "TOI-1 b",
        "paper": "2020A",
        "quantity": "period",
        "old": "3.21",
        "unit": "days",
    }
    rows = [
        ("TOI-1 b", "2020A", {"period": ("3.21", "", "")}),
        ("TOI-1 b", "2022B", {"period": ("3.2100", "", "")}),
        ("TOI-1 b", "2023C", {"period": ("3.35", "", "")}),
        ("TOI-1 c", "2024D", {"period": ("3.21", "", "")}),
    ]
    assert old_numbers.elsewhere(rows, change) == ["2022B"]
    assert old_numbers.elsewhere(rows[:1] + rows[2:], change) == []
