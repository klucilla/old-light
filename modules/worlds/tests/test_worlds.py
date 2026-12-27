"""The answer key: a crater the LROC team published in 2024, and a patch of ground where nothing changed.

The photos are cut straight from the originals (`python -m worlds.build --fixtures`), so the old one is
still turned, mirrored and on a different scale. Nothing here tells the code where the crater is.
"""

import json
from functools import cache
from pathlib import Path

import cv2
import numpy as np
import pytest

from worlds.align import align
from worlds.detect import new_spots
from worlds.strip import GRID

PHOTOS = Path(__file__).parent / "photos"
SITE = Path(__file__).resolve().parents[3] / "site/public/data/worlds"
OLD, RAW_NEW, NEW = 2.0, (1.41, 1.65), (GRID, GRID)  # metres per pixel: 1971, 2009 as cut, 2009 as searched


def photo(name: str) -> np.ndarray:
    image = cv2.imread(str(PHOTOS / f"{name}.jpg"), cv2.IMREAD_GRAYSCALE).astype(np.float32)
    if name.endswith("2009"):  # on the same square pixels as the real search
        h, w = image.shape
        image = cv2.resize(image, (round(w * RAW_NEW[0] / GRID), round(h * RAW_NEW[1] / GRID)), interpolation=cv2.INTER_LINEAR)
    return image


@cache
def pair(place: str):
    old, new = photo(f"{place}-1971"), photo(f"{place}-2009")
    fit = align(old, new, OLD, NEW)
    return fit, fit.warp(old), new


# Column and line of the crater in crater-2009.jpg. We matched the picture on https://lroc.im-ldi.com/posts/205,
# 400 m across with the crater in the middle, against this photo: one place fits (0.78) and the next best
# is far behind (0.48). Only the checks below use it. The search never sees it.
PUBLISHED = (936.0 * RAW_NEW[0] / GRID, 309.2 * RAW_NEW[1] / GRID)


def metres(spot, place: tuple[float, float]) -> float:
    return float(np.hypot((spot.x - place[0]) * NEW[0], (spot.y - place[1]) * NEW[1]))


@pytest.mark.parametrize("place", ["crater", "quiet"])
def test_lines_up_the_two_photos(place):
    fit, *_ = pair(place)
    assert fit.checked > 50  # patches that had no part in the fit
    assert fit.error_px * max(NEW) < 2  # metres
    assert fit.sure.mean() > 0.85


def test_finds_the_new_crater_and_nothing_else():
    _, old, new = pair("crater")
    found = new_spots(old, new)
    assert len(found) == 1
    assert metres(found[0], PUBLISHED) < 15


def test_finds_it_with_the_old_photo_turned_and_mirrored():
    old, new = np.rot90(photo("crater-1971"))[:, ::-1].copy(), photo("crater-2009")
    found = new_spots(align(old, new, OLD, NEW).warp(old), new)
    assert len(found) == 1
    assert metres(found[0], PUBLISHED) < 15


def test_stays_silent_where_nothing_changed():
    _, old, new = pair("quiet")
    assert new_spots(old, new) == []


def test_sees_the_same_crater_when_it_is_put_somewhere_else():
    """Pastes the crater on quiet ground, at places picked by chance, to count how many we miss."""
    fit, old, new = pair("quiet")
    x, y = (round(v) for v in PUBLISHED)
    r = 40
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    soft = np.clip((r - np.hypot(xx, yy)) / 12, 0, 1)
    source = photo("crater-2009")[y - r : y + r + 1, x - r : x + r + 1]
    rng = np.random.default_rng(1971)
    seen = 0
    for _ in range(10):
        while True:
            cx, cy = rng.integers(80, new.shape[1] - 80), rng.integers(80, new.shape[0] - 80)
            if fit.sure[cy - 60 : cy + 60, cx - 60 : cx + 60].all() and np.isfinite(old[cy - 60 : cy + 60, cx - 60 : cx + 60]).all():
                break
        changed = new.copy()
        patch = changed[cy - r : cy + r + 1, cx - r : cx + r + 1]
        patch += soft * (source - np.median(source))
        seen += any(np.hypot(s.x - cx, s.y - cy) < 8 for s in new_spots(old, changed))
    assert seen >= 8


def test_does_not_judge_ground_that_is_not_the_same():
    old, new = photo("quiet-1971"), photo("crater-2009")
    try:
        fit = align(old, new, OLD, NEW)
    except ValueError:
        return
    assert fit.sure.mean() < 0.02


def test_site_data_matches_the_published_crater():
    facts = json.loads((SITE / "scene.json").read_text())
    assert abs(facts["crater"]["lat"] - 16.92) < 0.01  # published: 16.92 N, 40.50 E
    assert abs(facts["crater"]["lon"] - 40.50) < 0.01
    scene = (SITE.parents[2] / "src/scenes/worlds/scene.ts").read_text(encoding="utf8")
    assert f"[LAT, LON] = [{facts['crater']['lat']}, {facts['crater']['lon']}]" in scene
    assert facts["searched"]["known"]["forward"] == 1
    assert facts["photos"]["2009"]["credit"] == "NASA/GSFC/Arizona State University"
    assert sum(f.stat().st_size for f in SITE.iterdir()) < 20e6
