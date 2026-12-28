"""Hunt 4: the cut, the same star, and the table that was kept. No internet needed."""

import csv
import gzip
from collections import Counter

import pytest

from planets import distances
from planets.archive import ROOT


@pytest.mark.parametrize(
    ("nasa", "tic", "error", "group"),
    [
        (6.842357, 3.52247, 0.00134, "large"),  # Gl 725 B, the answer key
        (100.0, 100.05, None, "same"),
        (105.0, 100.0, 0.1, "small"),
        (120.0, 100.0, 10.0, "large, inside the errors"),
        (120.0, 100.0, None, "large"),
    ],
)
def test_the_cut(nasa: float, tic: float, error: float | None, group: str) -> None:
    assert distances.group(nasa, tic, error) == group


def test_the_place_follows_the_motion_of_the_star() -> None:
    tic = {"ra": 280.683471, "dec": 59.634887, "pmRA": -1400.02, "pmDEC": 1862.41}
    ten_years = {"ra": 280.683471 - 14.0002 / 3600 / 0.50554, "dec": 59.634887 + 18.6241 / 3600}
    assert distances.apart(ten_years, tic) < 0.1
    assert distances.apart(ten_years, tic | {"pmRA": 0, "pmDEC": 0}) > 20


def test_one_line_for_each_star_with_a_distance_of_the_tic() -> None:
    row = {"hostname": "A", "sy_dist": "10", "sy_dist_reflink": "<a href=x>TICv8</a>", "tic_id": "TIC 1"}
    table = [row, dict(row), row | {"hostname": "B", "sy_dist_reflink": "Gaia"}, row | {"hostname": "C", "tic_id": ""}]
    found, out = distances.stars(table)
    assert {k: v["planets"] for k, v in found.items()} == {"A": 2}
    assert out == {"another source": 1, "no TIC number": 1}


def test_the_table_that_was_kept() -> None:
    with gzip.open(ROOT / "hunts" / "04-distances.csv.gz", "rt", encoding="utf-8", newline="") as f:
        table = list(csv.DictReader(f))
    assert Counter(r["group"] for r in table) == {
        "same": 4469,
        "small": 3,
        "large": 4,
        "large, inside the errors": 4,
    }
    large = {r["star"] for r in table if r["group"] == "large"}
    assert large == {"Gl 725 B", "Kepler-636", "Kepler-633", "HD 41004 A"}


def test_only_the_two_that_gaia_confirms_are_finds() -> None:
    with (ROOT / "hunts" / "04-gaia.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            gaia = 1000 / float(r["parallax_mas"])
            fits = abs(float(r["tic_today"]) / gaia - 1) <= 0.05 and abs(float(r["nasa"]) / gaia - 1) > 0.10
            assert fits == (r["verdict"] in ("find", "answer key")), r["star"]
