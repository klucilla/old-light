"""Finds the crater and writes the light files the scene uses.

    uv run python -m worlds.build          needs raw/ (worlds.sources) and cache/strip.json (worlds.strip)

Output, in site/public/data/worlds/: the pair, the steps of the zoom (each in the tones of the old
and of the new side) and scene.json.
With --fixtures it also writes the photos the tests use, straight from the originals.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .align import align
from .detect import FADE, THRESHOLD, new_spots
from .sources import APOLLO, LRO_2009, LRO_2009_RIGHT, RAW, film, lro
from .strip import CACHE, EDGE, FILM, GRID, MAP_2009, PIECE, PIXEL, TO_FILM, TWIN, film_around, ground, hits

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site/public/data/worlds"
TESTS = Path(__file__).resolve().parent.parent / "tests/photos"
MOON = 1737.4  # km
VIEW = 800  # metres across the pair
SHARP = 0.5  # metres per pixel of the pair
NEAR = 4000  # metres across the last step of the zoom
ACROSS, DOWN = PIXEL[LRO_2009.name]

SILVER = ((26, 27, 30), (226, 227, 222))  # darkest and brightest tone of the old side
WARM = ((17, 14, 20), (255, 247, 232))


def tint(grey: np.ndarray, tones: tuple) -> np.ndarray:
    v = np.clip(grey, 0, 1)[..., None]
    return (np.array(tones[0]) * (1 - v) + np.array(tones[1]) * v).round().astype(np.uint8)


def level(image: np.ndarray, low: float, high: float, gamma: float = 1.0) -> np.ndarray:
    a, b = np.nanpercentile(image, [low, high])
    return np.clip((np.nan_to_num(image, nan=float(a)) - a) / (b - a), 0, 1) ** gamma


def save(name: str, rgb: np.ndarray, quality: int) -> None:
    SITE.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb).save(SITE / name, quality=quality, method=6)
    print(f"{name:18} {rgb.shape[1]}x{rgb.shape[0]}  {(SITE / name).stat().st_size // 1024} KB")


def square(half: float, step: float) -> tuple[np.ndarray, np.ndarray]:
    """Metres east and south of the middle, for every pixel of a square picture."""
    n = round(2 * half / step)
    m = ((np.arange(n) + 0.5) * step - half).astype(np.float32)
    return np.meshgrid(m, m)


def from_map(name: str, box: tuple[float, float, float, float], lon: float, lat: float, half_km: float, size: int) -> np.ndarray:
    """A piece of a longitude and latitude map as seen from right above the crater, north up."""
    im = np.array(Image.open(RAW / name).convert("RGB")).astype(np.float32)
    e, s = square(half_km, 2 * half_km / size)
    n, a, b = -s / MOON, e / MOON, np.radians(lat)
    up = np.sqrt(np.maximum(0, 1 - a * a - n * n))
    la = np.degrees(np.arcsin(np.clip(n * np.cos(b) + up * np.sin(b), -1, 1)))
    lo = lon + np.degrees(np.arctan2(a, up * np.cos(b) - n * np.sin(b)))
    west, south, east, north = box
    h, w = im.shape[:2]
    return cv2.remap(im, ((lo - west) / (east - west) * w - 0.5).astype(np.float32), ((north - la) / (north - south) * h - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def both(name: str, grey: np.ndarray, quality: int = 72) -> None:
    save(f"{name}-old.webp", tint(0.08 + 0.92 * grey, SILVER), quality)
    save(f"{name}-new.webp", tint(grey, WARM), quality)


def near(fit, column: float, line: float, map_piece: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The last step of the zoom, a few kilometres across: the film on one side, the two LRO strips on the other."""
    east, south = square(NEAR / 2, 4)
    c, r = column - east / ACROSS, line + south / DOWN
    # One affine map is enough at this size, and it reaches beyond the piece that was searched
    ys, xs = np.nonzero(fit.sure[::25, ::25])
    here = np.column_stack([EDGE + (xs * 25 + 0.5) * GRID / ACROSS, (ys * 25 + 0.5) * GRID / DOWN, np.ones(len(xs))])
    there = np.column_stack([m[::25, ::25][ys, xs] * 2 + 0.5 for m in (fit.x, fit.y)])
    turn = np.linalg.lstsq(here, there, rcond=None)[0].T
    ends = np.array([[x, y, 1] for x in (0, 5064) for y in (0, PIECE)], float) @ TO_FILM.T
    x0, y0 = max(0, int(ends[:, 0].min() - 1100)), max(0, int(ends[:, 1].min() - 1100) - APOLLO.first)
    fx, fy = ((t[0] * c + t[1] * r + t[2] + z).astype(np.float32) for t, z in zip(turn, (x0, y0), strict=True))
    a, b = max(0, int(fx.min()) - 8), max(0, int(fy.min()) - 8)
    scan = film(slice(b, int(fy.max()) + 8), slice(a, int(fx.max()) + 8), 2, 2)
    old = cv2.remap(cv2.GaussianBlur(scan, (0, 0), 1.2), (fx - a) / 2 - 0.25, (fy - b) / 2 - 0.25, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)
    new = np.full(c.shape, np.nan, np.float32)
    for strip, shift in ((LRO_2009_RIGHT, TWIN), (LRO_2009, 0)):
        whole = lro(strip, slice(0, 8000), slice(EDGE, 5064 - EDGE), 8, 8)
        part = cv2.remap(whole, ((c - shift - EDGE) / 8 - 0.5).astype(np.float32), (r / 8 - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)
        new = np.where(np.isfinite(part), part, new)
    # Outside the photos, the map of the step before
    n = map_piece.shape[0]
    cut = round(n * NEAR / 120_000 / 2) + 2
    piece = map_piece[n // 2 - cut : n // 2 + cut, n // 2 - cut : n // 2 + cut]
    under = level(cv2.resize(piece, None, fx=c.shape[0] / (n * NEAR / 120_000), fy=c.shape[0] / (n * NEAR / 120_000), interpolation=cv2.INTER_CUBIC), 0.5, 99.5) * 0.25 + 0.15
    k = (under.shape[0] - c.shape[0]) // 2
    under = under[k : k + c.shape[0], k : k + c.shape[0]]
    out = []
    for im in (old, new):
        there = cv2.erode(np.isfinite(im).astype(np.uint8), np.ones((31, 31), np.uint8), borderValue=1).astype(np.float32)
        there = cv2.GaussianBlur(there, (0, 0), 9) * np.isfinite(im)
        out.append(under * (1 - there) + level(im, 0.5, 99.9, 0.85) * there)
    return out[0], out[1]


def fixtures() -> None:
    """Photos for the tests, as the cameras left them: turned, mirrored and with different pixels."""
    TESTS.mkdir(parents=True, exist_ok=True)
    byte = lambda im: (level(im, 0.05, 99.97) * 255).round().astype(np.uint8)  # noqa: E731
    for name, strip, first, shift in (("crater", LRO_2009, 2100, 0), ("quiet", LRO_2009_RIGHT, 16000, TWIN)):
        new = lro(strip, slice(first, first + 3900), slice(EDGE, 5064 - EDGE), 3, 3)
        ends = np.array([[c + shift, r, 1] for c in (0, 5064) for r in (first, first + 3900)], float) @ TO_FILM.T
        (x0, y0), (x1, y1) = ends.min(0) - 260, ends.max(0) + 260
        old = film(slice(max(0, int(y0) - APOLLO.first), int(y1) - APOLLO.first), slice(int(x0), int(x1)), 2, 2)
        for year, im in (("1971", old), ("2009", new)):
            path = TESTS / f"{name}-{year}.jpg"
            Image.fromarray(byte(im)).save(path, quality=92)
            print(path.name, im.shape, path.stat().st_size // 1024, "KB")
    thumb = Image.open(RAW / "published/M108971316L_thumba.png").convert("L")
    thumb.crop((0, 0, 800, 760)).resize((400, 380), Image.Resampling.LANCZOS).save(TESTS / "published-2009.jpg", quality=92)


def main() -> None:
    # The search starts from the originals and is not told where to look
    base, old = ground(LRO_2009, 0, PIECE), film_around(0)
    fit = align(old, base, 2 * FILM, (GRID, GRID))
    found = new_spots(fit.warp(old), base)
    if len(found) != 1:
        raise SystemExit(f"Expected one new crater here, found {len(found)}")
    crater = found[0]
    column, line = EDGE + (crater.x + 0.5) * GRID / ACROSS, (crater.y + 0.5) * GRID / DOWN
    lon, lat = (float(v) for v in MAP_2009 @ [column, line, 1])
    print(f"Crater at column {column:.0f}, line {line:.0f}: {lat:.2f} N, {lon:.2f} E, score {crater.score:.1f}")

    # The pair, north up. Both photos keep their own detail: only the film is bent to fit.
    east, south = square(VIEW / 2, SHARP)
    c, r = column - east / ACROSS, line + south / DOWN
    top, left = int(r.min()) - 8, int(c.min()) - 8
    sharp = lro(LRO_2009, slice(top, int(r.max()) + 8), slice(left, int(c.max()) + 8))
    new = cv2.remap(sharp, c - left - 0.5, r - top - 0.5, cv2.INTER_CUBIC)
    u, v = (c - EDGE) * ACROSS / GRID - 0.5, r * DOWN / GRID - 0.5
    ends = np.array([[x, y, 1] for x in (0, 5064) for y in (0, PIECE)], float) @ TO_FILM.T
    x0, y0 = max(0, int(ends[:, 0].min() - 1100)), max(0, int(ends[:, 1].min() - 1100) - APOLLO.first)
    fx, fy = (2 * cv2.remap(m, u, v, cv2.INTER_LINEAR) + 0.5 for m in (fit.x, fit.y))
    a, b = int(fx.min()) - 8, int(fy.min()) - 8
    scan = film(slice(y0 + b, y0 + int(fy.max()) + 8), slice(x0 + a, x0 + int(fx.max()) + 8))
    before = cv2.GaussianBlur(cv2.remap(scan, fx - a, fy - b, cv2.INTER_CUBIC), (0, 0), 1.8)  # softens the grain, which is finer than the film's own detail

    even = lambda im, k: im - k * cv2.GaussianBlur(im, (0, 0), 240)  # noqa: E731  takes out part of the slow shading
    save("before.webp", tint(0.1 + 0.9 * level(even(before, 0.6), 0.5, 99.95, 0.8), SILVER), 62)
    save("after.webp", tint(level(even(new, 0.4), 0.5, 99.93, 0.8), WARM), 78)

    # The way down. The first two are maps from the same LRO mission, shared by both sides.
    grey = lambda im: im.mean(2) / 255  # noqa: E731
    wide = grey(from_map("wac_wide.png", (20, -3, 61, 37), lon, lat, 500, 1000))
    region = grey(from_map("wac_near.png", (38, 14.5, 43, 19.3), lon, lat, 60, 1000))
    both("zoom-1", level(wide, 0.2, 99.8))
    both("zoom-2", level(region, 0.2, 99.8), 84)
    film_side, lro_side = near(fit, column, line, region)
    save("zoom-3-old.webp", tint(0.08 + 0.92 * film_side, SILVER), 66)
    save("zoom-3-new.webp", tint(lro_side, WARM), 72)
    globe = Image.open(RAW / "lroc_color_poles_4k.tif").convert("RGB").resize((1440, 720), Image.Resampling.LANCZOS)
    save("moon.webp", np.array(globe), 78)

    runs = json.loads((CACHE / "strip.json").read_text())
    count = {}
    for run in ("known", "unseen", "later"):
        done = [p for p in runs if p["run"] == run and "refused" not in p]
        count[run] = {"km2": round(sum(p["km2"] for p in done), 1)} | {s: sum(len(hits(p[s])) for p in done) for s in ("forward", "backward")}
    facts = {
        "crater": {"lat": round(lat, 3), "lon": round(lon, 3), "score": round(crater.score, 1), "odds": round(float(np.exp(crater.score)))},
        "view_m": VIEW,
        "zoom_km": [1000, 120, NEAR / 1000],
        "fit_error_m": round(fit.error_px * GRID, 1),
        "rules": {"threshold": THRESHOLD, "fade": FADE},
        "searched": count,
        "photos": {"1971": {"id": "AS15-P-9527", "credit": APOLLO.credit}, "2009": {"id": "M108971316LC", "credit": LRO_2009.credit}},
    }
    (SITE / "scene.json").write_text(json.dumps(facts, indent=1) + "\n")
    print(json.dumps(facts))


if __name__ == "__main__":
    fixtures() if "--fixtures" in sys.argv else main()
