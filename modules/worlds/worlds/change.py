"""Finds what changed between two LRO photos taken under the same light, by subtracting one from the other.

The two photos line up to a fraction of a pixel, so the ground cancels and a change is what stays. New
craters throw out soil that can be brighter or darker than the ground, far beyond the hole, so both count.

Slopes never cancel completely, because the Sun is never in exactly the same place. So the noise is
measured on the photo itself, as a function of how rough the ground is, and a change has to stand out from
the noise of ground as rough as its own, and from the noise of the ground around it.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

SCALES = (2.0, 6.0)  # pixels: the hole with the soil around it, and the wider splash
HALO = 14.0  # pixels: the soil thrown far from the hole
SLOW = 60.0  # pixels: slower changes of brightness are light and lens, not ground
APART = 200  # pixels, 300 metres: closer peaks are one event, since a splash is wide
SCORE, WIDE = 8.0, 5.0  # an event needs both: a strong change, inside a wide halo


@dataclass(frozen=True)
class Change:
    x: int
    y: int
    score: float  # how far above the noise of ground as rough as this one
    light: float  # change of brightness at the peak: 0.1 is 10 per cent brighter
    scale: float  # which of the two sizes saw it best
    wide: int  # pixels of the connected change around the peak
    halo: float  # the same score for the wide halo that a crater leaves, at its best within 45 metres
    hole: float  # shading of a hole in the later photo, in units of noise: above 0 a hole appeared, below 0 one went away


def blur(image: np.ndarray, sigma: float) -> np.ndarray:
    return cv2.GaussianBlur(image, (0, 0), sigma)


def difference(seen: np.ndarray, base: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Logarithm of later over earlier, without slow changes, and where it can be trusted."""
    good = np.isfinite(seen) & (np.nan_to_num(seen) > 1e-4) & (base > 1e-4)
    ratio = np.where(good, np.log(np.maximum(base, 1e-4) / np.maximum(np.nan_to_num(seen, nan=1.0), 1e-4)), 0).astype(np.float32)
    ratio = np.where(good, ratio - np.median(ratio[good]), 0).astype(np.float32)
    share = np.maximum(blur(good.astype(np.float32), SLOW), 1e-3)
    calm = np.clip(ratio, -0.05, 0.05)  # so that a strong change does not dig a ring around itself
    flat = np.where(good, ratio - blur(np.where(good, calm, 0).astype(np.float32), SLOW) / share, 0).astype(np.float32)
    return flat, cv2.erode(good.astype(np.uint8), np.ones((25, 25), np.uint8), borderValue=0) > 0


def roughness(image: np.ndarray, sigma: float) -> np.ndarray:
    """How much the brightness of the ground itself varies around each point."""
    log = np.log(np.maximum(np.nan_to_num(image, nan=float(np.nanmedian(image))), 1e-4)).astype(np.float32)
    detail = blur(log, sigma / 2) - blur(log, 3 * sigma)
    return np.sqrt(blur(detail * detail, 2 * sigma) + 1e-10)


def noise(smooth: np.ndarray, rough: np.ndarray, good: np.ndarray) -> np.ndarray:
    """The usual size of the leftover for each roughness: medians in steps, never falling.

    The steps get finer at the rough end, where the walls of old craters are."""
    r, s = np.log(rough[good][::5]), np.abs(smooth[good][::5])
    edges = np.quantile(r, [*np.linspace(0, 0.9, 19), 0.93, 0.96, 0.98, 0.99, 0.995, 0.998, 1])
    middle = (edges[1:] + edges[:-1]) / 2
    usual = np.array([1.4826 * np.median(s[(r >= a) & (r <= b)]) for a, b in zip(edges[:-1], edges[1:], strict=True)])
    usual = np.maximum.accumulate(usual)
    # beyond the roughest step the leftover keeps growing in proportion
    line = np.interp(np.log(rough), middle, np.log(usual)) + np.maximum(np.log(rough) - middle[-1], 0)
    return np.exp(line).astype(np.float32)


def around(score: np.ndarray, good: np.ndarray, width: float = 60) -> np.ndarray:
    """How noisy a neighbourhood is, compared with what its roughness says. Strong points have little say."""
    share = np.maximum(blur(good.astype(np.float32), width), 1e-3)
    return np.maximum(blur(np.minimum(score, 3).astype(np.float32), width) / share / 0.8, 1)


def hole(flat: np.ndarray, x: int, y: int, sun: tuple[float, float]) -> float:
    """A hole is dark on the side of the Sun and bright on the far side. Positive when the later photo has one."""
    r = 14
    if min(x, y) < r + 8 or x >= flat.shape[1] - r - 8 or y >= flat.shape[0] - r - 8:
        return 0.0
    cut = flat[y - r - 8 : y + r + 9, x - r - 8 : x + r + 9]
    cut = cut - blur(cut, 4)
    yy, xx = np.mgrid[-4:5, -4:5]
    mark = -(xx * sun[0] + yy * sun[1]) * np.exp(-(xx**2 + yy**2) / (2 * 1.6**2))
    mark = (mark - mark.mean()).astype(np.float32)
    answer = cv2.filter2D(cut, -1, mark)[8:-8, 8:-8]
    ring = answer[np.hypot(*np.mgrid[-r : r + 1, -r : r + 1]) > 9]
    core = answer[r - 6 : r + 7, r - 6 : r + 7]
    best = core.flat[np.argmax(np.abs(core))]
    return float(best / (1.4826 * np.median(np.abs(ring - np.median(ring))) + 1e-9))


def changes(seen: np.ndarray, base: np.ndarray, sun: tuple[float, float] = (1.0, 0.0), floor: float = 6.0) -> list[Change]:
    """Every change above `floor`, strongest first. `seen` is the earlier photo laid over `base`, the later one."""
    flat, good = difference(seen, base)
    if good.sum() < 10000:
        raise ValueError("The two photos share too little ground")
    best, which = np.zeros(flat.shape, np.float32), np.zeros(flat.shape, np.float32)
    for sigma in (*SCALES, HALO):
        smooth = blur(flat, sigma)
        rough = np.maximum(roughness(base, min(sigma, 6)), roughness(seen, min(sigma, 6)))
        score = np.where(good, np.abs(smooth) / noise(smooth, rough, good), 0)
        score = score / around(score, good)
        if sigma == HALO:
            wide_score = score
            break
        which = np.where(score > best, sigma, which)
        best = np.maximum(best, score)
    out, left = [], best.copy()
    while len(out) < 60:
        _, top, _, (x, y) = cv2.minMaxLoc(left)
        if top < floor:
            break
        near = (slice(max(0, y - APART), y + APART + 1), slice(max(0, x - APART), x + APART + 1))
        marks = cv2.connectedComponents((best[near] > max(floor, top / 5)).astype(np.uint8))[1]
        wide = int((marks == marks[y - near[0].start, x - near[1].start]).sum())
        out.append(Change(int(x), int(y), float(top), float(np.expm1(blur(flat[near], 2.0)[y - near[0].start, x - near[1].start])), float(which[y, x]), wide, float(wide_score[max(0, y - 30) : y + 31, max(0, x - 30) : x + 31].max()), hole(flat, x, y, sun)))
        cv2.circle(left, (x, y), APART, 0, -1)
    return out


def is_event(change: dict) -> bool:
    return change["score"] >= SCORE and change["halo"] >= WIDE
