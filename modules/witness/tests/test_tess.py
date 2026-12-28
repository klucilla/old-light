"""The TESS measurement on a made-up film: no network and no real sky."""
import numpy as np
import pytest

from witness import tess


def fake(seed: int = 0, glow: float = 300.0) -> tess.Film:
    rng = np.random.default_rng(seed)
    t = np.concatenate([np.arange(0, 13, 1 / 48), np.arange(14, 27, 1 / 48)]) + 58870
    y, x = np.mgrid[:tess.SIZE, :tess.SIZE]
    stars = sum(b * np.exp(-((x - a) ** 2 + (y - c) ** 2) / 1.6) for a, c, b in ((6, 28, 900), (25, 9, 400), (18, 19, 60)))
    end = np.where(t < 58883.5, 58883, 58897)
    sky = glow * np.exp(-(end - t) / 0.7)[:, None, None] * (1 + 0.3 * x / tess.SIZE + 0.2 * (y / tess.SIZE) ** 2)
    shift = 0.02 * np.sin(t)[:, None, None] * np.gradient(stars, axis=1)
    flux = 100 + stars + sky + shift
    flux = flux + rng.normal(0, np.sqrt(flux / 1440))
    return tess.Film(t, flux.astype(np.float32), 17.2, 17.4, 1000.0, 1000.0, 1, 1)


def ends(f: tess.Film) -> tuple[tess.End, tess.End]:
    stop, last = tess.pause(f.t, f.t[-1]), float(f.t[-1])
    return tess.End(f, last, last, stop), tess.End(f, stop, last, stop)


def test_finds_the_pause():
    assert tess.pause(fake().t, fake().t[-1]) == pytest.approx(58883, abs=0.03)


def test_scattered_light_alone_is_not_a_star():
    for end in ends(fake()):
        r = end.look(tess.spots(end.f))
        assert end.ready and not ((r["score"] >= 5) & r["fine"]).any()


def test_a_new_star_in_the_last_day_is_found_only_there():
    f = fake()
    y, x = np.mgrid[:tess.SIZE, :tess.SIZE]
    f.flux[f.t > f.t[-1] - 1] += (3 * np.exp(-((x - 17) ** 2 + (y - 17) ** 2) / 1.6)).astype(np.float32)
    hunt, first = ends(f)
    new, old = hunt.look(tess.place(f)), first.look(tess.place(f))
    assert new["score"][0] > 8 and new["fine"][0]
    assert old["score"][0] < 5


def test_a_thing_that_crosses_in_an_hour_is_not_a_star():
    f = fake()
    y, x = np.mgrid[:tess.SIZE, :tess.SIZE]
    f.flux[f.t > f.t[-1] - 0.06] += (60 * np.exp(-((x - 17) ** 2 + (y - 17) ** 2) / 1.6)).astype(np.float32)
    assert not ends(f)[0].look(tess.place(f))["fine"][0]


def test_the_last_hours_stay_closed_without_a_cut(tmp_path):
    with pytest.raises(SystemExit):
        tess.last_hours(fake(), 58897.5, tmp_path / "cut.json")
