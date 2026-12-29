"""The map of "Adopt an asteroid". It needs only the files of the site: no photo, no network."""

import json
from pathlib import Path

import pytest

DATA = Path(__file__).parents[3] / "site" / "public" / "data" / "adopt"
QUEUE, SKY = (json.loads((DATA / f"{name}.json").read_text("utf8")) for name in ("queue", "sky"))
EVERY = [QUEUE["example"], *QUEUE["pieces"], *QUEUE["later"]]


def test_every_place_is_in_the_sky_of_the_telescope_and_in_its_constellation():
    coordinates = pytest.importorskip("astropy.coordinates")
    for p in EVERY:
        assert 0 <= p["ra"] < 360 and -32 < p["dec"] <= 90, p["name"]
        assert coordinates.get_constellation(coordinates.SkyCoord(p["ra"], p["dec"], unit="deg"), short_name=True) == p["con"], p["name"]


def test_eight_asteroids_only_start_at_the_place_on_the_map():
    assert sum(p.get("far", False) for p in EVERY) == 8 and "far" not in QUEUE["example"]


def test_the_stars_are_where_the_books_put_them():
    for con, ra, dec in (("CMa", 101.3, -16.7), ("Lyr", 279.2, 38.8), ("Ori", 88.8, 7.4), ("UMi", 37.9, 89.3)):  # Sirius, Vega, Betelgeuse and the north star
        stars = [chain[i : i + 2] for chain in SKY["lines"][con] for i in range(0, len(chain), 2)]
        assert any(abs(s[0] / 10 - ra) < 0.35 and abs(s[1] / 10 - dec) < 0.15 for s in stars), (con, stars)


def test_the_licence_goes_with_the_lines():
    assert "Copyright (c) 2015, Olaf Frohn" in SKY["licence"] and "Redistribution and use" in SKY["licence"]
    assert {p["con"] for p in EVERY} <= set(SKY["lines"]) and len(SKY["lines"]) >= 88
