"""Hunt 1: the flags after the tenth of each check have a verdict too."""

import csv
import gzip

from planets.archive import ROOT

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


def test_the_new_possible_errors_have_a_row_with_both_numbers() -> None:
    errors = rows("01-rest-errors.csv")
    found = {r["planet"] for r in rows("01-sources-rest.csv") if r["verdict"] == "possible error"}
    assert {r["planet"] for r in errors} <= found
    assert all(r["listed"] != r["expected"] and (r["expected"] or r["seems_to_be"]) for r in errors)
