"""Finds dark spots that are in the later photo of a piece of Mars and not in the earlier one, and measures them.

It says how each spot looks. Which ones are leads is decided by the numbers at the end of hunts/daily-mars.md.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import cv2
import numpy as np

from .change import SLOW, blur, noise, roughness
from .mars import GRID, Piece

SMALL, LARGE = (
    (2.5, 4.0, 6.5),
    (10.5, 17.0),
)  # pixels: spots from about 35 to 250 metres across
FLOOR = 4.0  # weaker spots are not even measured
LOOK = {SMALL: 800, LARGE: 200}  # spots measured in one piece, strongest first
APART = {SMALL: 30, LARGE: 60}  # pixels between two spots
MANY = (
    150  # spots kept in one piece: the ones that stand out most from their own ground
)
CUT = 80  # half the side of the small pictures, in pixels
REACH = 80  # pixels that the ground around a spot may still be off, after the whole piece was lined up
NEAR = 110  # half the side of the ground that is lined up again


@dataclass
class Spot:
    x: int
    y: int
    score: float  # how far above the noise of ground as rough as its own
    scale: float  # the size that sees it best, in pixels
    depth: float  # change of light in the middle against the ring around it: -0.1 is 10 per cent darker
    dark: float  # the middle against the ring, in the later photo alone
    was: float  # the same in the earlier photo: near 0 when nothing was there
    area: float  # square metres darker than half the depth
    long: float  # length divided by width of that patch
    full: float  # part of its own outline that the patch fills: 1 is a clean disc
    contrast: float  # of the ground around, in the later photo over the earlier: far from 1 when the air was dusty
    rough: float  # how much the ground around varies, in the later photo
    alike: float  # how well the two photos agree on the ground around the spot, from -1 to 1
    edge: (
        float  # how fast the change grows from the ring to the middle, 1 is all at once
    )
    crowd: int = 0  # other spots at least half as strong within 3 km
    over: float = (
        0.0  # the score over the usual one of the 150 strongest spots of the piece
    )
    clear: float = 0.0  # the same, for how much it stands out
    third: float | None = None  # the middle against the ring in the third photo
    third_alike: float | None = None
    off: float = 0.0  # pixels that the earlier photo had to move here
    stand: float = 0.0  # the darkening, over the usual difference of the ground around, both seen at the size of the spot
    other: float = 0.0  # the strongest darkening elsewhere around, over this one: small when the spot is alone
    bright: float = 0.0  # the strongest brightening around, over this darkening: large for a dust devil or a slope
    third_off: float = 0.0
    third_like: float | None = (
        None  # how much of the darkening is in the third photo: 1 is all of it, 0 is none
    )
    third_same: float | None = (
        None  # how alike the darkening looks when measured with the third photo, from -1 to 1
    )


def broad(image: np.ndarray, sigma: float) -> np.ndarray:
    """A wide blur, made on a small copy of the image: the same within one per cent, and many times faster."""
    if sigma < 20:
        return blur(image, sigma)
    step = 4
    small = cv2.resize(
        image,
        (image.shape[1] // step, image.shape[0] // step),
        interpolation=cv2.INTER_AREA,
    )
    return cv2.resize(
        blur(small, sigma / step), image.shape[::-1], interpolation=cv2.INTER_LINEAR
    )


def difference(
    before: np.ndarray, after: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The later photo minus the earlier one, in logarithms, where it can be trusted, and the contrast of the later over the earlier.

    Dust in the air makes hills and old craters look flatter. So the earlier photo is first given the contrast
    that the later one has in the same neighbourhood. Without this, every old crater looks like a new shadow.
    """
    good = (
        np.isfinite(before)
        & np.isfinite(after)
        & (np.nan_to_num(before) > 1e-4)
        & (np.nan_to_num(after) > 1e-4)
    )
    if good.sum() * GRID**2 < 1e8:
        raise ValueError("The two photos share less than 100 km2")
    share = np.maximum(broad(good.astype(np.float32), SLOW), 1e-3)

    def even(image: np.ndarray) -> np.ndarray:
        log = np.where(good, np.log(np.where(good, image, 1.0)), 0).astype(np.float32)
        log = np.where(good, log - np.median(log[good]), 0).astype(np.float32)
        base = broad(log, SLOW) / share
        calm = np.where(good, base + np.clip(log - base, -0.05, 0.05), 0).astype(
            np.float32
        )  # a strong spot does not dig a ring around itself
        return np.where(good, log - broad(calm, SLOW) / share, 0).astype(np.float32)

    old, new = even(before), even(after)
    a, b = (np.clip(blur(v, 1.5) - blur(v, 10.0), -0.15, 0.15) for v in (old, new))
    contrast = np.clip(
        (broad(a * b, SLOW) + 1e-6) / (broad(a * a, SLOW) + 1e-6), 0.4, 3.0
    )
    return (
        new - contrast * old,
        cv2.erode(good.astype(np.uint8), np.ones((25, 25), np.uint8), borderValue=0)
        > 0,
        contrast,
    )


def scores(
    flat: np.ndarray,
    before: np.ndarray,
    contrast: np.ndarray,
    good: np.ndarray,
    sizes: tuple[float, ...],
) -> tuple[np.ndarray, np.ndarray]:
    """How far each point stands out as a dark spot, and the size that sees it best.

    The roughness is the one of the earlier photo, with the contrast of the later: a new spot makes its own ground look rough.
    """
    best, which = np.zeros(flat.shape, np.float32), np.zeros(flat.shape, np.float32)
    for size in sizes:
        soft = blur(flat, size) - broad(
            flat, 3 * size
        )  # a compact spot, and not a slow change of light
        usual = noise(soft, contrast * roughness(before, min(size, 6)), good)
        calm = np.where(good, np.clip(soft / usual, -3, 3) ** 2, 0).astype(np.float32)
        near = (
            np.sqrt(
                broad(calm, 8 * size)
                / np.maximum(broad(good.astype(np.float32), 8 * size), 1e-3)
            )
            / 1.2
        )
        score = np.where(good, -soft / usual / np.maximum(near, 1), 0).astype(
            np.float32
        )
        which = np.where(score > best, size, which)
        best = np.maximum(best, score)
    return best, which


def rings(size: float) -> tuple[np.ndarray, np.ndarray, int]:
    """The middle of a spot and the ground around it."""
    r = int(np.ceil(5 * size))
    d = np.hypot(*np.mgrid[-r : r + 1, -r : r + 1])
    return d <= 1.2 * size, (d >= 3 * size) & (d <= 5 * size), r


def against(image: np.ndarray, x: int, y: int, size: float) -> float | None:
    """The logarithm of the middle over the ring. Nothing when the photo does not show it all."""
    middle, ring, r = rings(size)
    if min(x, y) < r or x + r >= image.shape[1] or y + r >= image.shape[0]:
        return None
    cut = image[y - r : y + r + 1, x - r : x + r + 1]
    if np.isfinite(cut[middle]).mean() < 0.95 or np.isfinite(cut[ring]).mean() < 0.8:
        return None
    return float(np.log(np.nanmedian(cut[middle]) / np.nanmedian(cut[ring])))


def shape(flat: np.ndarray, x: int, y: int, size: float) -> tuple[float, float, float]:
    """Area in square metres, length over width, and how full the outline is, of what is darker than half the middle."""
    r = int(np.ceil(6 * size)) + 4
    box = (slice(max(0, y - r), y + r + 1), slice(max(0, x - r), x + r + 1))
    soft = blur(flat, 1.2)[box] if flat.size < 1e6 else blur(flat[box], 1.2)
    cy, cx = y - box[0].start, x - box[1].start
    level = float(np.median(soft[max(0, cy - 1) : cy + 2, max(0, cx - 1) : cx + 2]))
    marks = cv2.connectedComponents((soft < min(level, -1e-4) / 2).astype(np.uint8))[1]
    if marks[cy, cx] == 0:
        return 0.0, 99.0, 0.0
    patch = (marks == marks[cy, cx]).astype(np.uint8)
    yy, xx = np.nonzero(patch)
    if len(xx) < 6:
        return len(xx) * GRID**2, 99.0, 0.0
    spread = np.linalg.eigvalsh(np.cov(np.stack([xx, yy])) + np.eye(2) / 12)
    outline = cv2.convexHull(np.column_stack([xx, yy]).astype(np.int32))
    hull = cv2.fillConvexPoly(np.zeros_like(patch), outline, 1).sum()
    return (
        len(xx) * GRID**2,
        float(np.sqrt(spread[1] / spread[0])),
        float(len(xx) / hull),
    )


def window(image: np.ndarray, x: int, y: int, half: int) -> np.ndarray:
    """A square around a point, empty outside the photo."""
    out = np.full((2 * half + 1, 2 * half + 1), np.nan, np.float32)
    top, left = max(0, half - y), max(0, half - x)
    part = image[max(0, y - half) : y + half + 1, max(0, x - half) : x + half + 1]
    out[top : top + part.shape[0], left : left + part.shape[1]] = part
    return out


def logs(patch: np.ndarray) -> np.ndarray:
    """The logarithm of a small picture, with its holes filled by the usual light."""
    usual = float(np.nanmedian(patch)) if np.isfinite(patch).any() else 1.0
    return np.log(np.maximum(np.nan_to_num(patch, nan=usual), 1e-3)).astype(np.float32)


def fine(log: np.ndarray, wide: float = 8.0) -> np.ndarray:
    return np.clip(blur(log, 1.0) - blur(log, wide), -0.2, 0.2)


def line_up(
    old: np.ndarray, new: np.ndarray, x: int, y: int, size: float
) -> tuple[np.ndarray, float, float]:
    """The ground of the other photo around a spot, moved so that it fits: the square, the pixels moved, and how alike they are.

    The spot itself has no say. When nothing fits clearly better, nothing moves.
    """
    wide = window(old, x, y, NEAR + REACH)
    a, b = fine(logs(wide)), fine(logs(window(new, x, y, NEAR)))
    yy, xx = np.mgrid[-NEAR : NEAR + 1, -NEAR : NEAR + 1]
    say = ((np.hypot(xx, yy) > 3 * size) & np.isfinite(window(new, x, y, NEAR))).astype(
        np.float32
    )
    fit = np.nan_to_num(
        cv2.matchTemplate(a, b, cv2.TM_CCORR_NORMED, mask=say),
        nan=0,
        posinf=0,
        neginf=0,
    )
    _, top, _, (i, j) = cv2.minMaxLoc(fit)
    still = float(fit[REACH - 1 : REACH + 2, REACH - 1 : REACH + 2].max())
    if top < max(0.25, still + 0.05):
        i = j = REACH
        top = still
    return (
        wide[j : j + 2 * NEAR + 1, i : i + 2 * NEAR + 1],
        float(np.hypot(i - REACH, j - REACH)),
        float(top),
    )


def darkening(old: np.ndarray, new: np.ndarray, size: float) -> np.ndarray:
    """The later square minus the earlier one, in logarithms, seen at the size of a spot. The contrast is made equal first."""
    a, b = logs(old), logs(new)
    p, q = fine(a, 12), fine(b, 12)
    yy, xx = np.mgrid[-NEAR : NEAR + 1, -NEAR : NEAR + 1]
    out = np.hypot(xx, yy) > 3 * size
    gain = float(np.clip((p * q)[out].sum() / ((p * p)[out].sum() + 1e-6), 0.3, 3))
    flat = b - gain * a
    both = np.isfinite(old) & np.isfinite(new)
    flat = np.where(both, flat - np.median(flat[both]) if both.any() else 0, 0).astype(
        np.float32
    )
    return blur(flat, 0.7 * size) - blur(np.clip(flat, -0.3, 0.3), 3 * size)


def stands(seen: np.ndarray, size: float) -> tuple[float, float, float]:
    """The darkening in the middle over the usual one around, and the strongest dark and bright things around, over it."""
    yy, xx = np.mgrid[-NEAR : NEAR + 1, -NEAR : NEAR + 1]
    d = np.hypot(xx, yy)
    here = -float(seen[d <= max(2, size)].min())
    around = seen[(d > 4 * size) & (d < NEAR - 5)]
    usual = 1.4826 * float(np.median(np.abs(around - np.median(around)))) + 1e-4
    here = max(here, 1e-3)
    return here / usual, float(-around.min()) / here, float(around.max()) / here


def peaks(
    piece: Piece, flat: np.ndarray, contrast: np.ndarray, good: np.ndarray
) -> list[tuple[float, int, int, float]]:
    """Score, place and size of the strongest dark spots, small and large ones apart, so that one does not hide the other."""
    out = []
    for sizes in (SMALL, LARGE):
        best, which = scores(flat, piece.before, contrast, good, sizes)
        for _ in range(LOOK[sizes]):
            _, top, _, (x, y) = cv2.minMaxLoc(best)
            if top < FLOOR:
                break
            cv2.circle(best, (x, y), APART[sizes], 0, -1)
            out.append((float(top), x, y, float(which[y, x])))
    return sorted(out, reverse=True)


def measure(
    piece: Piece,
    flat: np.ndarray,
    contrast: np.ndarray,
    top: float,
    x: int,
    y: int,
    size: float,
) -> Spot | None:
    """All that the pair says about one spot. Nothing when a photo does not show it all."""
    old, off, alike = line_up(piece.before, piece.after, x, y, size)
    dark, was = against(piece.after, x, y, size), against(old, NEAR, NEAR, size)
    if dark is None or was is None:
        return None
    here = window(piece.after, x, y, NEAR)
    stand, other, bright = stands(darkening(old, here, size), size)
    r = int(6 * size)
    near = (slice(max(0, y - r), y + r + 1), slice(max(0, x - r), x + r + 1))
    ring = float(np.median(blur(flat[near], 1.0)[0]))
    wide = blur(flat[near], size)[min(r, y), min(r, x)] - ring
    sharp = blur(flat[near], size / 2)[min(r, y), min(r, x)] - ring
    change = logs(here) - logs(old)
    area, long, full = shape(change - float(np.median(change)), NEAR, NEAR, size)
    rough = float(roughness(piece.after[near], min(size, 6)).mean())
    edge = float(wide / sharp) if sharp else 0.0
    return Spot(
        x,
        y,
        top,
        size,
        dark - was,
        dark,
        was,
        area,
        long,
        full,
        float(contrast[y, x]),
        rough,
        alike,
        edge,
        off=off,
        stand=stand,
        other=other,
        bright=bright,
    )


def spots(piece: Piece) -> tuple[list[Spot], float]:
    """The spots that stand out most, and the square kilometres that were searched."""
    flat, good, contrast = difference(piece.before, piece.after)
    found = [
        measure(piece, flat, contrast, *p) for p in peaks(piece, flat, contrast, good)
    ]
    out = [s for s in found if s is not None]
    if not out:
        return [], float(good.sum() * GRID**2 / 1e6)
    usual, clear = (
        float(np.median([getattr(s, n) for s in out[:MANY]]))
        for n in ("score", "stand")
    )
    at, score = (
        np.array([(s.x, s.y) for s in out], float),
        np.array([s.score for s in out]),
    )
    for s in out:
        s.over, s.clear = s.score / usual, s.stand / clear
        s.crowd = (
            int(
                (
                    (np.hypot(at[:, 0] - s.x, at[:, 1] - s.y) * GRID < 3000)
                    & (score > s.score / 2)
                ).sum()
            )
            - 1
        )
    return sorted(out, key=lambda s: -s.stand)[:MANY], float(good.sum() * GRID**2 / 1e6)


def look_again(found: list[Spot], piece: Piece, third: Piece) -> None:
    """Measures the same spots in the third photo, already laid over the later one."""
    yy, xx = np.mgrid[-NEAR : NEAR + 1, -NEAR : NEAR + 1]
    for s in found:
        last, s.third_off, s.third_alike = line_up(
            third.before, piece.after, s.x, s.y, s.scale
        )
        s.third = against(last, NEAR, NEAR, s.scale)
        if s.third is None:
            continue
        old, new = (
            line_up(piece.before, piece.after, s.x, s.y, s.scale)[0],
            window(piece.after, s.x, s.y, NEAR),
        )
        here = np.hypot(xx, yy) <= 3 * s.scale
        one = darkening(old, new, s.scale)[here]  # the spot, from the pair
        two = darkening(old, last, s.scale)[
            here
        ]  # what the third photo has and the earlier one does not
        s.third_like = float((one * two).sum() / ((one * one).sum() + 1e-6))
        s.third_same = float(np.corrcoef(one, two)[0, 1])


def cut(image: np.ndarray, x: int, y: int, half: int = CUT) -> np.ndarray:
    """A small square around a spot, empty outside the photo."""
    wide = cv2.copyMakeBorder(
        image, half, half, half, half, cv2.BORDER_CONSTANT, value=np.nan
    )
    return wide[y : y + 2 * half, x : x + 2 * half]


def as_row(s: Spot) -> dict:
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in asdict(s).items()}
