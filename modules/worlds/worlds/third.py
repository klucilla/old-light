"""Looks at one event of the hunt in every other photo with similar light, to see when the ground changed.

    uv run python -m worlds.third 1-1                      writes cache/third/1-1.png and says which photos it used
    uv run python -m worlds.third 5-6 M1498567311R         the same, with the photos you name
    uv run python -m worlds.third hunt2/6-1                an event of the second hunt

Each photo is laid over the later photo of the pair. From the top: 600 m of ground
divided by the first photo of the pair (gray is no change), then 180 m, 50 m and 20 m as sharp as the photo is.
The downloads are erased at the end.
"""

from __future__ import annotations

import csv
import re
import sys
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np

from .align import align
from .choose import light, photos_at
from .pairs import GRID, HERE, Pair, Photo, cut, lookup
from .sources import NAC_SCALE, RAW, Strip

OUT = HERE / "cache" / "third"
SIZES, SIDE = (600.0, 180.0, 50.0, 20.0), 420  # metres of ground, pixels of each picture
EACH = 3  # photos before the pair, between its two photos, and after it


def grey(im: np.ndarray) -> np.ndarray:
    a, b = np.nanpercentile(im, [1, 99.7])
    small = np.nan_to_num(np.clip((im - a) / (b - a + 1e-9), 0, 1))
    return (small * 255).astype(np.uint8)


def crop(field: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return cv2.remap(field, x.astype(np.float32), y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def held(strip: Strip, files: list) -> Strip:
    """The rows we need: from a larger block that is already here, or downloaded now and erased at the end."""
    for path in RAW.glob(f"{strip.name}_rows*.bin"):
        top, bottom = map(int, re.findall(r"rows(\d+)-(\d+)", path.name)[0])
        if top <= strip.first and strip.first + strip.rows <= bottom:
            return replace(strip, first=top, rows=bottom - top)
    strip.download()
    files.append(strip)
    return strip


def views(other: Photo, after: Photo, spot: dict, files: list) -> list[np.ndarray]:
    """The place in one photo, wide and close."""
    lon, lat = float(spot["lon"]), float(spot["lat"])
    pair = Pair(other, after) if other.name != after.name else None
    helper = pair or Pair(lookup(spot["before_img"]), after)
    piece = helper.around(lon, lat)
    first, second = helper.strips([piece])
    if pair and first.rows <= 0:
        raise ValueError("the photo ends before this place")
    first, second = (held(strip, files) if pair or strip is second else strip for strip in (first, second))
    column, line = float(spot["column"]), float(spot["line"])
    fit = align(cut(first, other, pair.window(piece)), cut(second, after, piece), GRID, (GRID, GRID)) if pair else None
    out = []
    for size in SIZES:
        step = (np.arange(SIDE) + 0.5) / SIDE * size - size / 2
        east, south = np.meshgrid(step, step)
        c, r = column + east / after.across, line + south / after.down  # in the later photo
        if pair is None:
            field, x, y = second, c, r - second.first
        else:
            gx, gy = (c - piece[2]) * after.across / GRID, (r - piece[0]) * after.down / GRID
            window = pair.window(piece)
            x = window[2] + crop(fit.x.astype(np.float32), gx, gy) * GRID / other.across
            y = window[0] + crop(fit.y.astype(np.float32), gx, gy) * GRID / other.down - first.first
            field = first
        top, left = max(0, int(y.min()) - 4), max(0, int(x.min()) - 4)
        block = np.array(field.open()[top : int(y.max()) + 5, left : int(x.max()) + 5]).astype(np.float32) * NAC_SCALE
        block[block <= 0] = np.nan
        out.append(crop(block, x - left, y - top))
    return out


def main(name: str, only: tuple[str, ...] = ()) -> None:
    hunt, _, event = name.rpartition("/")
    with (HERE / "hunts" / f"{hunt or 'hunt'}-events.csv").open(encoding="utf8") as f:
        spot = next(row for row in csv.DictReader(f) if row["event"] == event)
    before, after = lookup(spot["before_img"]), lookup(spot["after_img"])
    here = []
    for p in photos_at(float(spot["lon"]), float(spot["lat"])):
        if p.name in (before.name, after.name):
            continue
        try:
            Pair(p, after).around(float(spot["lon"]), float(spot["lat"]))
        except (ValueError, np.linalg.LinAlgError):
            continue
        here.append((light(p, after), p))
    here.sort(key=lambda q: q[0])
    groups = ([q for q in here if q[1].date < before.date], [q for q in here if before.date <= q[1].date < after.date], [q for q in here if q[1].date >= after.date])
    print(f"{name}: other photos before, between, after: {[len(g) for g in groups]}")
    if only:
        groups = ([(light(p, after), p) for p in map(lookup, only)],)
    chosen = sorted([q for g in groups for q in g[: len(only) or EACH]] + [(light(before, after), before), (0.0, after)], key=lambda q: q[1].date)
    picture(spot, chosen, OUT / f"{name}{'-named' if only else ''}.png")


def picture(spot: dict, chosen: list[tuple[float, Photo]], path: Path) -> None:
    """One column for each photo. `chosen` has the light and the photo, and both photos of the pair are in it."""
    before, after = lookup(spot["before_img"]), lookup(spot["after_img"])
    files: list[Strip] = []
    seen: dict[str, list[np.ndarray]] = {}
    for angle, p in chosen:
        try:
            seen[p.name] = views(p, after, spot, files)
        except (ValueError, IndexError, cv2.error, RuntimeError, OSError) as error:
            print(f"  {p.date} {p.name} light {angle:.0f} skipped: {str(error)[:90]}")
            continue
        print(f"  {p.date} {p.name} light {angle:.0f} degrees away, {p.across:.2f} m per pixel, sun {p.incidence:.0f} from overhead", flush=True)
    columns = []
    soft = lambda im: cv2.GaussianBlur(im, (0, 0), 1.2)  # noqa: E731
    for _, p in chosen:
        if p.name not in seen or before.name not in seen:
            continue
        ratio = soft(seen[p.name][0]) / soft(seen[before.name][0])
        ratio /= cv2.GaussianBlur(np.nan_to_num(ratio, nan=1.0), (0, 0), 60)
        bar = np.zeros((26, SIDE), np.uint8)
        cv2.putText(bar, f"{p.date} {p.name}{' *' if p in (before, after) else ''}", (4, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 255, 1, cv2.LINE_AA)
        wide = (np.nan_to_num(np.clip((ratio - 0.8) / 0.4, 0, 1)) * 255).astype(np.uint8)
        line = np.full((4, SIDE), 128, np.uint8)
        columns.append(np.vstack([bar, wide, line, grey(seen[p.name][1]), line, grey(seen[p.name][2]), line, grey(seen[p.name][3])]))
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [columns[i : i + 6] for i in range(0, len(columns), 6)]
    empty = np.zeros_like(columns[0])
    cv2.imwrite(str(path), np.vstack([np.hstack([*(r + [empty] * (min(6, len(columns)) - len(r)))]) for r in rows]))
    gone = {s.path for s in files if s.path.exists()}
    size = sum(p.stat().st_size for p in gone)
    for file in gone:
        file.unlink()
    print(f"  erased {len(gone)} files, {size >> 20} MB")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2].startswith("M"):  # one event in the photos you name, whatever their light
        main(sys.argv[1], tuple(sys.argv[2:]))
    else:
        for event in sys.argv[1:]:
            main(event)
