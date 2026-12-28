"""Hunt 1: 30 of the 302 verdicts that nobody had read, against their sources."""

import csv

from pytest import approx

from planets.archive import ROOT
from planets.sample import drawn


def cells() -> list[dict]:
    with (ROOT / "hunts" / "01-sample.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def decimals(x: str) -> int:
    return len(x.rstrip("0").partition(".")[2])


def test_the_rows_are_the_first_of_the_draw() -> None:
    order = drawn()
    assert len(order) == 302
    rows = {int(c["order"]): (c["catalog"], c["check"], c["planet"]) for c in cells()}
    assert list(rows) == list(range(1, 32))
    assert all((r["catalog"], r["check"], r["planet"]) == rows[n] for n, r in enumerate(order[:31], 1))


def test_every_number_that_was_read_is_the_one_of_its_source() -> None:
    unread = {c["planet"] for c in cells() if not c["in_source"]}
    assert unread == {"CoRoT-2 Ab"}
    read = [c for c in cells() if c["planet"] not in unread]
    assert len({(c["check"], c["planet"]) for c in read}) == 30
    assert len(read) == 117
    for c in read:
        assert c["url"].startswith("https://") and c["result"] == "fits"
        digits = min(decimals(c["listed"]), decimals(c["in_source"]))
        off = abs(float(c["listed"]) - float(c["in_source"])) * 10**digits
        assert off < (1 if c["note"] == "cut and not rounded" else 0.5001), (c["planet"], c["column"])


def test_no_slip_in_30_still_leaves_room_for_some() -> None:
    most = 1 - 0.025 ** (1 / 30)  # Clopper and Pearson, 95%, none in 30
    assert round(most, 3) == 0.116
    assert round(most * 302) == 35
    # With one in 30, the chance of one or none has to be 2.5%.
    assert 0.828**30 + 30 * 0.172 * 0.828**29 == approx(0.025, abs=0.0005)
