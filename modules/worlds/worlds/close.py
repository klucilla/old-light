"""Looks at each lead of the daily search close up: the later photo divided by the earlier one, and how much the middle changed.

    uv run python -m worlds.close practice           every lead of hunts/daily-practice-leads.csv
    uv run python -m worlds.close extra 8-1          only the leads you name

Writes cache/third/daily/zoom-<list>-<lead>.png: 150 m of ground above and 60 m below, with the earlier photo, the later
one, and the division, where gray is no change and the ends are 15 per cent. Prints the change of brightness in four
rings around the lead and, in brackets, how many times it is larger than the usual change of the ground around it. The
numbers of the first ring are in hunts/daily-words.csv.
"""

from __future__ import annotations

import csv
import sys

import cv2
import numpy as np

from . import sources, third
from .pairs import HERE, lookup

SIZES = (600.0, 150.0, 60.0)  # metres of ground: the first one is only for the numbers
RINGS = ((0, 5), (5, 10), (10, 20), (20, 35))  # metres from the lead
SOFT, SLOW = 1.5, 60.0  # metres: finer than this is noise, slower than this is light


def soft(im: np.ndarray, step: float) -> np.ndarray:
    return cv2.GaussianBlur(np.nan_to_num(im, nan=float(np.nanmedian(im))), (0, 0), SOFT / step)


def rings(earlier: np.ndarray, later: np.ndarray) -> list[tuple[float, float]]:
    """For each ring, the change of brightness against the ground around it, and the same in units of its noise."""
    step = SIZES[0] / third.SIDE
    ratio = soft(later, step) / soft(earlier, step)
    ratio /= cv2.GaussianBlur(ratio, (0, 0), SLOW / step)
    y, x = np.mgrid[: third.SIDE, : third.SIDE] * step
    half = SIZES[0] / 2

    def mean(cx: float, cy: float, low: float, high: float) -> float:
        away = np.hypot(x - cx, y - cy)
        return float(ratio[(away >= low) & (away < high)].mean())

    others = [(cx, cy) for cx in range(40, 561, 40) for cy in range(40, 561, 40) if np.hypot(cx - half, cy - half) > 80]
    out = []
    for low, high in RINGS:
        usual = np.array([mean(cx, cy, low, high) for cx, cy in others])
        middle, here = np.median(usual), mean(half, half, low, high)
        out.append((here / middle - 1, (here - middle) / (1.4826 * np.median(np.abs(usual - middle)))))
    return out


def main(name: str, *only: str) -> None:
    sources.PARTS, third.SIZES = 2, SIZES  # never more than two connections
    with (HERE / "hunts" / f"daily-{name}-leads.csv").open(encoding="utf8") as f:
        leads = [r for r in csv.DictReader(f) if not only or r["event"] in only]
    for r in leads:
        before, after = r["pair"].split("-")
        spot, files = r | {"before_img": before, "after_img": after}, []
        try:
            a, b = (third.views(lookup(n), lookup(after), spot, files) for n in (before, after))
        finally:
            for f in files:
                f.path.unlink(missing_ok=True)
        rows = []
        for size, im, new in zip(SIZES[1:], a[1:], b[1:], strict=True):
            ratio = soft(new, size / third.SIDE) / soft(im, size / third.SIDE)
            rows.append(np.hstack([third.grey(im), third.grey(new), (np.clip((ratio / np.median(ratio) - 0.85) / 0.3, 0, 1) * 255).astype(np.uint8)]))
        path = third.OUT / "daily" / f"zoom-{name}-{r['event']}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(path), np.vstack(rows))
        print(name, r["event"], *(f"{low}-{high}m {light:+.3f} ({times:+.1f})" for (low, high), (light, times) in zip(RINGS, rings(a[0], b[0]), strict=True)), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
