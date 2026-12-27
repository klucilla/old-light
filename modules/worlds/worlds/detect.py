"""Finds bright spots in the new photo that the old one should show and does not.

Fresh craters splash bright soil around, so a new one is a bright spot with nothing under it in the
old photo. For each bright spot we compare two stories:
- "it was already there": then the old photo shows it about as well as it shows other spots this bright;
- "there was nothing": then the old photo shows what it shows at any random place.
The score is how much better the second story fits (natural logarithm of the odds).

Two things that are not new craters get the same score, so each hit is checked again:
- on steep ground the old photo is shifted, so we line up the surroundings of the hit once more;
- the wall of a big crater shines on one side or the other depending on the Sun, so the hit has to be
  brightest in the middle and fade in every direction, as a splash does.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

SIZE = 4.0  # radius of the spots we look for, in pixels
SLACK = 3  # the old photo may be this many pixels off
FADE = 0.5  # share of the brightness that must be gone 3 radii away, in every direction
THRESHOLD = 5.0  # odds of about 150 to 1; set on the strip that holds the crater, before opening the one next door


@dataclass(frozen=True)
class Spot:
    x: int
    y: int
    new: float  # how much it stands out in the new photo, in units of that photo's own noise
    old: float  # the same in the old photo
    expected: float  # what the old photo shows for other spots this bright
    fade: float  # share of the brightness gone 3 radii away, in the direction where it fades least
    score: float  # log of the odds that nothing was there


def standout(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """How much each point stands out from the ring around it, and where there is enough picture to say so."""
    holes = ~np.isfinite(image)
    filled = np.where(holes, np.nanmedian(image), image).astype(np.float32)
    out = cv2.GaussianBlur(filled, (0, 0), SIZE) - cv2.GaussianBlur(filled, (0, 0), 3 * SIZE)
    usable = np.zeros(image.shape, np.uint8)
    edge = int(8 * SIZE)
    usable[edge:-edge, edge:-edge] = 1
    usable &= cv2.erode((~holes).astype(np.uint8), np.ones((2 * edge + 1,) * 2, np.uint8))
    usable = usable > 0
    return out / (1.4826 * np.median(np.abs(out[usable]))), usable


def fades(image: np.ndarray, x: int, y: int) -> float:
    """1 when the spot stands alone, 0 when something as bright goes on in some direction."""
    r = int(6 * SIZE)
    cut = image[y - r : y + r + 1, x - r : x + r + 1]
    soft = cv2.GaussianBlur(cut, (0, 0), SIZE / 1.6)
    turn = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    ring = [soft[round(r + 3 * SIZE * np.sin(a)), round(r + 3 * SIZE * np.cos(a))] for a in turn]
    floor = np.percentile(cut, 20)
    return float((soft[r, r] - max(ring)) / (soft[r, r] - floor + 1e-12))


def look_again(old: np.ndarray, new: np.ndarray, x: int, y: int, half: int = 48, reach: int = 16) -> tuple[int, int]:
    """Where the surroundings of a hit really are in the old photo. The hit itself has no vote."""
    edge = half + reach
    if min(x, y) < edge or x >= new.shape[1] - edge or y >= new.shape[0] - edge:
        return 0, 0
    a = old[y - edge : y + edge + 1, x - edge : x + edge + 1]
    if not np.isfinite(a).all():
        return 0, 0
    smooth = lambda im: cv2.GaussianBlur(im.astype(np.float32), (0, 0), 1.5) - cv2.GaussianBlur(im.astype(np.float32), (0, 0), 12)  # noqa: E731
    b = smooth(new[y - half : y + half + 1, x - half : x + half + 1])
    b = np.clip(b, *np.percentile(b, [1, 99])).astype(np.float32)
    yy, xx = np.mgrid[-half : half + 1, -half : half + 1]
    vote = (np.hypot(xx, yy) > 3 * SIZE).astype(np.float32)
    match = cv2.matchTemplate(smooth(a), b, cv2.TM_CCORR_NORMED, mask=vote)
    _, top, _, (i, j) = cv2.minMaxLoc(match)
    return (i - reach, j - reach) if top > 0.35 and top > match[reach, reach] + 0.03 else (0, 0)


def spots(old: np.ndarray, new: np.ndarray) -> list[Spot]:
    """Every bright spot of `new`, with what `old` shows there. Both photos must be lined up already."""
    b, seen_b = standout(new)
    a, seen_a = standout(old)
    top = (b == cv2.dilate(b, np.ones((9, 9), np.uint8))) & (b > 4) & seen_a & seen_b
    ys, xs = np.nonzero(top)
    if len(xs) < 50:
        raise ValueError("Too few bright spots to learn from")
    best = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * SLACK + 1,) * 2))
    n, f = b[ys, xs], best[ys, xs]
    # What the old photo shows for a spot of a given brightness: a straight line in logarithms.
    # The line stops at the fifth brightest spot, so nothing is judged beyond what the picture teaches.
    ln, lf = np.log(np.minimum(n, np.sort(n)[-5])), np.log(np.maximum(f, 0.5))
    use = ln > np.median(ln)
    for _ in range(10):
        slope, level = np.polyfit(ln[use], lf[use], 1)
        off = lf - (slope * ln + level)
        spread = 1.4826 * np.median(np.abs(off[use]))
        use = (ln > np.median(ln)) & (np.abs(off) < 3 * spread)
    expected = np.exp(slope * ln + level)
    # What it shows at a random place
    anywhere = best[::7, ::7][(seen_a & seen_b)[::7, ::7]]
    middle = np.median(anywhere)
    width = 1.4826 * np.median(np.abs(anywhere - middle))
    # The grain of the film adds one unit of noise, by definition of the units
    u = np.linspace(-5, 5, 101)
    chance = np.exp(-0.5 * u * u)
    chance /= chance.sum()

    def odds(shown: float, usual: float) -> float:
        there = (np.exp(-0.5 * (shown - usual * np.exp(spread * u)) ** 2) * chance).sum()
        nothing = np.exp(-0.5 * ((shown - middle) / width) ** 2) / width
        return float(np.log(nothing + 1e-30) - np.log(there + 1e-30))

    score = np.array([odds(*pair) for pair in zip(f, expected, strict=True)])
    fade = np.zeros(len(n))
    for i in np.nonzero(score > THRESHOLD / 2)[0]:
        dx, dy = look_again(old, new, xs[i], ys[i])
        f[i] = max(f[i], best[np.clip(ys[i] + dy, 0, best.shape[0] - 1), np.clip(xs[i] + dx, 0, best.shape[1] - 1)])
        score[i], fade[i] = odds(f[i], expected[i]), fades(new, xs[i], ys[i])
    found = [Spot(int(x), int(y), *(float(v) for v in row)) for x, y, *row in zip(xs, ys, n, f, expected, fade, score, strict=True)]
    return sorted(found, key=lambda s: -s.score)


def new_spots(old: np.ndarray, new: np.ndarray, threshold: float = THRESHOLD) -> list[Spot]:
    """Only the spots the old photo should show and does not: brightest surprise first."""
    return [s for s in spots(old, new) if s.score > threshold and s.fade > FADE]
