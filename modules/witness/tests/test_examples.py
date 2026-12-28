"""The known cases of the parade: what we measure has to fall where the papers say it is.

    uv run pytest                          # the light files that are in the repository
    uv run pytest -m live                  # measures again, with downloads (about 2 GB the first time)
"""
import base64
import json

import numpy as np
import pytest

from witness import examples


def test_the_flash_is_in_the_file() -> None:
    data = json.loads((examples.OUT / "sn-2008d/photons.json").read_text())
    east, north = data["spot"]
    here = [sum(np.hypot(e - east, n - north) < 47 for _, e, n, _ in data[visit]) for visit in ("before", "flash")]
    assert here == [1, 677]
    assert max(t for t, *_ in data["flash"]) <= 600


@pytest.mark.live
def test_one_explosion_three_times() -> None:
    """Chen et al. 2022, figure 1: three images around the galaxy, the second one the brightest."""
    found = examples.three_images()
    for (e, n), (east, north, strength) in zip([(-2.13, 0.45), (-0.78, -0.90), (1.98, -1.62)], found, strict=True):
        assert np.hypot(e - east, n - north) < 0.1
        assert strength > 5


@pytest.mark.live
def test_the_star_of_1895() -> None:
    """The note of 1895: 16 arcseconds east and 23 north of the galaxy, seen on the plates of July and not of June."""
    grid, found, _ = examples.plates()
    for east, north, strength in examples.new_star(grid, found).values():
        assert np.hypot(east - 16, north - 23) < 15
        assert strength > 5


@pytest.mark.live
def test_the_hidden_star_is_red() -> None:
    ours, typical, _ = examples.redness()
    assert ours > 10 * typical


def test_the_star_lights_up_in_the_film():
    """The light file of the page: dark at the supernova until 16 February 2020, lit from 17 February on."""
    d = json.loads((examples.OUT / "sn-2020cxd/film.json").read_text())
    n = d["size"]
    film = np.frombuffer(base64.b64decode(d["frames"]), "u1").reshape(-1, n, n) / d["per"]
    j, i = np.mgrid[:n, :n]
    away = np.hypot(*(d["corner"][k] + i * d["column"][k] + j * d["row"][k] for k in (0, 1)))
    assert abs(np.hypot(*d["column"]) - 21) < 0.5 and abs(np.hypot(*d["row"]) - 21) < 0.5  # arcseconds in a pixel
    here = film[:, away < 25].max(1)
    t = np.array(d["times"])
    assert here[t < 58896].max() < 3
    assert here[t > 58896.25].min() > 7
