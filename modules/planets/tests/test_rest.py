"""Hunt 1: the flags after the tenth of each check have a verdict too."""

import csv
import gzip

from planets.archive import ROOT
from planets.verdicts import by_numbers, old_angle

HUNTS = ROOT / "hunts"


def rows(name: str) -> list[dict]:
    with (HUNTS / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_every_flag_has_a_verdict() -> None:
    names = {"NASA": "NASA Exoplanet Archive", "EU": "Exoplanet.eu", "OEC": "Open Exoplanet Catalogue"}
    flags = []
    for half in "ab":
        with gzip.open(HUNTS / f"01-half-{half}.csv.gz", "rt", encoding="utf-8") as f:
            flags += [(names[r["catalog"]], r["check"], r["planet"]) for r in csv.DictReader(f) if r["flag"] == "1"]
    assert len(flags) == 629
    first, rest = (
        {(r["catalog"], r["check"], r["planet"]) for r in rows(n)} for n in ("01-sources.csv", "01-sources-rest.csv")
    )
    assert not first & rest
    assert set(flags) <= first | rest


def test_the_new_possible_errors_say_what_the_listed_number_is() -> None:
    errors = rows("01-rest-errors.csv")
    found = {r["planet"] for r in rows("01-sources-rest.csv") if r["verdict"] == "possible error"}
    assert {r["planet"] for r in errors} <= found
    assert all(r["seems_to_be"] and r["listed"] != r["expected"] for r in errors)


def test_a_verdict_without_a_paper_says_so() -> None:
    rest = rows("01-sources-rest.csv")
    assert {r["read"] for r in rest} == {"claim", "paper", "catalog", "numbers", "no"}
    assert all(r["source"].startswith("https://") for r in rest if r["read"] == "paper")
    assert not [r for r in rest if r["read"] == "numbers" and r["verdict"] in ("possible error", "source not found")]


def test_the_numbers_alone_settle_only_an_older_orbit_or_distance() -> None:
    assert "0.35 au" in old_angle(0.35 / 6.06, 1.354, 6.06, [0.35])
    assert "300 parsecs" in old_angle(0.03 / 300, 0.03, 213, [])
    # Twice the distance of a near star, or ten times that of any star, is not an older distance.
    assert not old_angle(27.4 / 31, 27.4, 15.5, [])
    assert not old_angle(0.0574 / 33, 0.0574, 330, [])
    assert by_numbers("angle", "", [], "")[0] == "not read"
    assert by_numbers("temperature", "", ["ExoFOP"], "") == ("not read", "NASA has the same number in ExoFOP")
