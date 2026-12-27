"""The answer key. It runs on the very files the browser downloads, with limits fixed beforehand in stack.py.

Every test runs twice: added up by numpy, and by the graphics card when there is one.
"""

import numpy as np
import pytest

from asteroids import gpu, shipped
from asteroids.stack import SOUTH, WEST, plant, search, stack

SHUFFLES = 10
PLANTED = 12
FAINT = 1.0  # signal to noise of a planted asteroid in one photo. Nobody sees that


@pytest.fixture(scope="module")
def meta():
    return shipped.meta()


@pytest.fixture(scope="module")
def raw():
    return shipped.raw()


@pytest.fixture(scope="module", params=["numpy", "card"])
def look(request, meta):
    """The search, by either way: takes the photos and, for the shuffles, the times."""
    dx, dy = np.array(meta["dx"]), np.array(meta["dy"])
    if request.param == "numpy":
        def by_numpy(levels, hours=meta["hours"]):
            p = shipped.photos(levels, meta)
            p.hours = np.array(hours)
            return search(p)

        return by_numpy
    card = gpu.device()
    if card is None:
        pytest.skip("no graphics card here, or no wgpu: uv run --group gpu pytest")
    return lambda levels, hours=meta["hours"]: gpu.Card(card, levels + 128, meta["noise"]).search(np.array(hours), dx, dy)


@pytest.fixture(scope="module")
def found(raw, look):
    return look(raw)


def match(track, tracks, pixels=4, speed=2.5):
    near = [t for t in tracks if np.hypot(t["x"] - track["x"], t["y"] - track["y"]) < pixels and np.hypot(t["vx"] - track["vx"], t["vy"] - track["vy"]) < speed]
    return near[0] if near else None


def one_by_one(p, t):
    """Signal to noise at the asteroid's place in each photo."""
    return np.array([
        p.signal[k][round(t["y"] + t["vy"] * h + p.dy[k]), round(t["x"] + t["vx"] * h + p.dx[k])] for k, h in enumerate(p.hours)
    ])


def test_there_are_144_photos_in_every_list(raw, meta):
    assert len(raw) == len(meta["hours"]) == len(meta["dx"]) == len(meta["dy"]) == 144


def test_noise_of_an_empty_photo_is_one(raw, meta):
    p = shipped.photos(raw, meta)
    assert 0.9 < 1.4826 * np.median(np.abs(p.signal)) < 1.1


def test_finds_every_known_asteroid_without_being_told_where(found, meta):
    assert len(meta["known"]) >= 3
    for o in meta["known"]:
        t = match(o, found)
        assert t, f"{o['name']} is missing from {found}"
        print(o["name"], {k: round(v, 1) for k, v in t.items()})
    print("not on the list:", [t for t in found if not any(match(o, [t]) for o in meta["known"])])


def test_one_of_them_is_in_no_single_photo(raw, meta, found):
    p = shipped.photos(raw, meta)
    singles = {o["name"]: one_by_one(p, match(o, found)) for o in meta["known"]}
    for name, s in singles.items():
        print(name, "median", round(float(np.median(s)), 2), "best photo", round(float(s.max()), 2))
    # The archive only reports a dot above 5. The best of 144 photos must stay under it
    assert min(s.max() for s in singles.values()) < 5
    assert min(np.median(s) for s in singles.values()) < 1.5


def test_recovers_planted_asteroids(raw, meta, found, look):
    r, planted = np.random.default_rng(1801), []  # the year the first asteroid was found
    hours, dx, dy = (np.array(meta[k]) for k in ("hours", "dx", "dy"))
    reach = np.abs(hours).max()
    while len(planted) < PLANTED:
        o = {"x": r.uniform(10, meta["w"] - 10), "y": r.uniform(10, meta["h"] - 10), "vx": r.uniform(*WEST), "vy": r.uniform(*SOUTH)}
        ends = [(o["x"] + o["vx"] * t, o["y"] + o["vy"] * t) for t in (-reach, reach)]
        inside = all(8 < x < meta["w"] - 8 and 8 < y < meta["h"] - 8 for x, y in ends)
        apart = all(
            min(np.hypot(o["x"] - q["x"] + (o["vx"] - q["vx"]) * t, o["y"] - q["y"] + (o["vy"] - q["vy"]) * t) for t in np.linspace(-reach, reach, 25)) > 12
            for q in planted + found
        )
        if inside and apart:
            planted.append(o)
    # The light that, after smoothing, stands FAINT times above the noise of one photo
    flux = FAINT * meta["noise"] * 4 * np.pi * shipped.SIGMA**2
    levels = raw.copy()
    for o in planted:
        plant(levels, hours, dx, dy, o["x"], o["y"], o["vx"], o["vy"], flux, shipped.SIGMA)
    tracks = look(shipped.whole(levels))  # packed the way the site packs its photos
    back = sum(match(o, tracks) is not None for o in planted)
    print(f"{back} of {PLANTED} planted asteroids came back")
    assert back >= 0.8 * PLANTED


@pytest.mark.parametrize("seed", range(SHUFFLES))
def test_photos_out_of_order_show_nothing(raw, meta, look, seed):
    alarms = look(raw, shipped.photos(raw, meta).shuffled(seed).hours)
    print(f"shuffle {seed}: {len(alarms)} false alarms", alarms)
    assert len(alarms) <= 1


def test_the_card_adds_up_the_same_numbers_as_numpy(raw, meta):
    card = gpu.device()
    if card is None:
        pytest.skip("no graphics card here, or no wgpu: uv run --group gpu pytest")
    speeds = np.array([[0, 0], [27.6, -1.0], [37.4, -3.1], [44.3, 14.4]])
    hits = gpu.Card(card, raw + 128, meta["noise"]).above(speeds, np.array(meta["hours"]), np.array(meta["dx"]), np.array(meta["dy"]), floor=3.5)
    p, worst = shipped.photos(raw, meta), 0.0
    for vx, vy in speeds:
        here, sums = [h for h in hits if (h[3], h[4]) == (vx, vy)], stack(p, vx, vy)
        halves = [stack(p.part(k), vx, vy) for k in np.array_split(np.argsort(p.hours), 2)]
        expected = (sums > 3.5) & (np.minimum(*halves) > 3)
        assert abs(len(here) - expected.sum()) <= 2  # a pixel right on the limit may fall either way
        worst = max([worst, *(abs(sums[y, x] - snr) for snr, x, y, *_ in here)])
    print(f"{len(hits)} pixels compared, the furthest {worst:.5f} apart")
    assert len(hits) > 50 and worst < 0.01
