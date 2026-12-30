"""Finds dark spots that are in the later photo of a piece of Mars and not in the earlier one, and measures them.

It says how each spot looks. Which ones are leads is decided by the numbers at the end of hunts/daily-mars.md.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import cv2
import numpy as np

from .change import SLOW, blur, noise, roughness
from .mars import GRID, Piece

SCALES = (2.5, 4.0, 6.5, 10.5, 17.0)  # pixels: spots from about 35 to 250 metres across
FLOOR = 4.0  # weaker spots are not even measured
MANY = 60  # spots kept in one piece, strongest first
APART = 40  # pixels between two spots
CUT = 80  # half the side of the small pictures, in pixels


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
    edge: float  # how fast the change grows from the ring to the middle, 1 is all at once
    crowd: int = 0  # other spots at least half as strong within 3 km
    third: float | None = None  # the middle against the ring in the third photo
    third_alike: float | None = None


def broad(image: np.ndarray, sigma: float) -> np.ndarray:
    """A wide blur, made on a small copy of the image: the same within one per cent, and many times faster."""
    if sigma < 20:
        return blur(image, sigma)
    step = 4
    small = cv2.resize(image, (image.shape[1] // step, image.shape[0] // step), interpolation=cv2.INTER_AREA)
    return cv2.resize(blur(small, sigma / step), image.shape[::-1], interpolation=cv2.INTER_LINEAR)


def difference(before: np.ndarray, after: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The later photo minus the earlier one, in logarithms, where it can be trusted, and the contrast of the later over the earlier.

    Dust in the air makes hills and old craters look flatter. So the earlier photo is first given the contrast
    that the later one has in the same neighbourhood. Without this, every old crater looks like a new shadow.
    """
    good = np.isfinite(before) & np.isfinite(after) & (np.nan_to_num(before) > 1e-4) & (np.nan_to_num(after) > 1e-4)
    if good.sum() * GRID**2 < 1e8:
        raise ValueError("The two photos share less than 100 km2")
    share = np.maximum(broad(good.astype(np.float32), SLOW), 1e-3)

    def even(image: np.ndarray) -> np.ndarray:
        log = np.where(good, np.log(np.where(good, image, 1.0)), 0).astype(np.float32)
        log = np.where(good, log - np.median(log[good]), 0).astype(np.float32)
        base = broad(log, SLOW) / share
        calm = np.where(good, base + np.clip(log - base, -0.05, 0.05), 0).astype(np.float32)  # a strong spot does not dig a ring around itself
        return np.where(good, log - broad(calm, SLOW) / share, 0).astype(np.float32)

    old, new = even(before), even(after)
    a, b = (np.clip(blur(v, 1.5) - blur(v, 10.0), -0.15, 0.15) for v in (old, new))
    contrast = np.clip((broad(a * b, SLOW) + 1e-6) / (broad(a * a, SLOW) + 1e-6), 0.4, 3.0)
    return new - contrast * old, cv2.erode(good.astype(np.uint8), np.ones((25, 25), np.uint8), borderValue=0) > 0, contrast


def scores(flat: np.ndarray, before: np.ndarray, contrast: np.ndarray, good: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """How far each point stands out as a dark spot, and the size that sees it best.

    The roughness is the one of the earlier photo, with the contrast of the later: a new spot makes its own ground look rough.
    """
    best, which = np.zeros(flat.shape, np.float32), np.zeros(flat.shape, np.float32)
    for size in SCALES:
        soft = blur(flat, size) - broad(flat, 3 * size)  # a compact spot, and not a slow change of light
        usual = noise(soft, contrast * roughness(before, min(size, 6)), good)
        calm = np.where(good, np.clip(soft / usual, -3, 3) ** 2, 0).astype(np.float32)
        near = np.sqrt(broad(calm, 8 * size) / np.maximum(broad(good.astype(np.float32), 8 * size), 1e-3)) / 1.2
        score = np.where(good, -soft / usual / np.maximum(near, 1), 0).astype(np.float32)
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


def agreement(a: np.ndarray, b: np.ndarray, x: int, y: int, size: float) -> float:
    """Correlation of the ground around the spot, without the spot."""
    r = int(max(40, 6 * size))
    box = (slice(max(0, y - r), y + r + 1), slice(max(0, x - r), x + r + 1))
    fill = lambda im: np.log(np.maximum(np.nan_to_num(im[box], nan=float(np.nanmedian(im[box]))), 1e-3)).astype(np.float32)  # noqa: E731
    p, q = (blur(fill(im), 1.0) - blur(fill(im), 12.0) for im in (a, b))
    yy, xx = np.mgrid[box[0].start : box[0].start + p.shape[0], box[1].start : box[1].start + p.shape[1]]
    out = np.hypot(xx - x, yy - y) > 2.5 * size
    p, q = p[out] - p[out].mean(), q[out] - q[out].mean()
    return float((p * q).sum() / np.sqrt((p * p).sum() * (q * q).sum() + 1e-12))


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
    return len(xx) * GRID**2, float(np.sqrt(spread[1] / spread[0])), float(len(xx) / hull)


def spots(piece: Piece) -> tuple[list[Spot], float]:
    """Every spot above the floor, strongest first, and the square kilometres that were searched."""
    flat, good, contrast = difference(piece.before, piece.after)
    best, which = scores(flat, piece.before, contrast, good)
    out, left = [], best.copy()
    while len(out) < MANY:
        _, top, _, (x, y) = cv2.minMaxLoc(left)
        if top < FLOOR:
            break
        cv2.circle(left, (x, y), APART, 0, -1)
        size = float(which[y, x])
        dark, was = against(piece.after, x, y, size), against(piece.before, x, y, size)
        if dark is None or was is None:
            continue
        r = int(6 * size)
        near = (slice(max(0, y - r), y + r + 1), slice(max(0, x - r), x + r + 1))
        ring = float(np.median(blur(flat[near], 1.0)[0]))
        wide = blur(flat[near], size)[min(r, y), min(r, x)] - ring
        sharp = blur(flat[near], size / 2)[min(r, y), min(r, x)] - ring
        area, long, full = shape(flat, x, y, size)
        rough = float(roughness(piece.after[near], min(size, 6)).mean())
        out.append(Spot(x, y, float(top), size, dark - was, dark, was, area, long, full, float(contrast[y, x]), rough, agreement(piece.before, piece.after, x, y, size), float(wide / sharp) if sharp else 0.0))
    for s in out:
        s.crowd = int(sum(np.hypot(o.x - s.x, o.y - s.y) * GRID < 3000 and o.score > s.score / 2 for o in out)) - 1
    return out, float(good.sum() * GRID**2 / 1e6)


def look_again(found: list[Spot], third: Piece) -> None:
    """Measures the same spots in the third photo, already laid over the later one."""
    for s in found:
        s.third = against(third.before, s.x, s.y, s.scale)
        if s.third is not None:
            s.third_alike = agreement(third.before, third.after, s.x, s.y, s.scale)


def cut(image: np.ndarray, x: int, y: int, half: int = CUT) -> np.ndarray:
    """A small square around a spot, empty outside the photo."""
    wide = cv2.copyMakeBorder(image, half, half, half, half, cv2.BORDER_CONSTANT, value=np.nan)
    return wide[y : y + 2 * half, x : x + 2 * half]


def as_row(s: Spot) -> dict:
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in asdict(s).items()}
