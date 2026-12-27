"""Lines up two photos of the same ground, taken by different cameras from different places.

Nothing is typed in by hand: the old photo may be turned, stretched or mirrored. The steps are
1. try every turn, with and without a mirror, and keep the one that fits best;
2. compare small patches all over the picture and follow what is left, which is mostly relief;
3. measure the error on patches that were kept out of step 2;
4. leave out the ground where the two photos still do not agree, instead of guessing there.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

AGREE = 0.3  # lined up ground scores about 0.6 and the rest about 0, with little in between


def flatten(image: np.ndarray, sigma: float, smooth: float = 0.0) -> np.ndarray:
    """Removes slow changes of brightness and evens out the contrast, so film and digital look alike."""
    image = image.astype(np.float32)
    if smooth:
        image = cv2.GaussianBlur(image, (0, 0), smooth)
    detail = image - cv2.GaussianBlur(image, (0, 0), sigma)
    return detail / np.sqrt(cv2.GaussianBlur(detail * detail, (0, 0), 2 * sigma) + 1e-12)


@dataclass
class Alignment:
    """For every pixel of the new photo, where to look in the old one."""

    x: np.ndarray
    y: np.ndarray
    match: float  # how well the best turn fits, from 0 to 1
    landmarks: int  # patches that agree with one affine map
    mirrored: bool
    checked: int  # patches kept out of the fit
    error_px: float  # median error on those patches, in pixels of the new photo
    error_p90_px: float
    sure: np.ndarray  # where the two photos agree

    def warp(self, old: np.ndarray) -> np.ndarray:
        """The old photo laid over the new one, empty where they do not line up."""
        seen = cv2.remap(old.astype(np.float32), self.x, self.y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)
        return np.where(self.sure, seen, np.nan).astype(np.float32)


def agreement(seen: np.ndarray, new: np.ndarray, width: float = 40) -> np.ndarray:
    """How alike the two photos are around each point, from 0 to 1, once they are lined up."""
    a, b = (flatten(np.nan_to_num(im, nan=float(np.nanmedian(im))), 14, 1.2) for im in (seen, new))
    near = lambda im: cv2.GaussianBlur(im, (0, 0), width)  # noqa: E731
    return near(a * b) / np.sqrt(near(a * a) * near(b * b) + 1e-6)


def _disc(old: np.ndarray, new: np.ndarray, turns: np.ndarray, scales: tuple[float, ...], flips: tuple[int, ...]):
    """Best place, turn, scale and mirror for a round cut-out of `new` inside `old`. Both on square pixels."""
    h, w = new.shape
    size = min(h, w) | 1
    c = size // 2
    yy, xx = np.mgrid[:size, :size]
    disc = ((xx - c) ** 2 + (yy - c) ** 2 < (c - 4) ** 2).astype(np.float32)
    pad = c
    field = cv2.copyMakeBorder(flatten(old, 10, 0.8), pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    marks = flatten(new, 10, 0.8)
    energy = cv2.matchTemplate(field * field, disc, cv2.TM_CCORR)
    best = (-1.0, np.eye(3))
    for flip in flips:
        for turn in turns:
            for k in scales:
                cos, sin = k * np.cos(np.radians(turn)), k * np.sin(np.radians(turn))
                # from a pixel of `new` to a pixel of the cut-out
                m = np.array([[cos, -sin, 0], [sin, cos, 0], [0, 0, 1.0]]) @ np.diag([flip, 1, 1.0]) @ np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1.0]])
                m[:2, 2] += c
                t = cv2.warpAffine(marks, m[:2], (size, size)) * disc
                r = cv2.matchTemplate(field, t, cv2.TM_CCORR) / np.sqrt(np.maximum(energy, 0.4 * disc.sum()) * (t * t).sum())
                _, top, _, (i, j) = cv2.minMaxLoc(r)
                if top > best[0]:
                    best = (top, np.array([[1, 0, i - pad], [0, 1, j - pad], [0, 0, 1.0]]) @ m, turn, k, flip)
    return best


def rough(old: np.ndarray, new: np.ndarray, old_size: float, new_size: tuple[float, float]) -> tuple[np.ndarray, float, bool]:
    """The affine map from the new photo to the old one. Tries every turn, with and without a mirror.

    `old_size` and `new_size` are metres per pixel, from the height and the lens of each camera.
    """
    ground = 8.0  # metres per pixel while searching
    square = lambda im, x, y: cv2.resize(im.astype(np.float32), None, fx=x / ground, fy=y / ground, interpolation=cv2.INTER_AREA)  # noqa: E731
    small_old, small_new = square(old, old_size, old_size), square(new, *new_size)
    found = _disc(small_old, small_new, np.arange(0, 360, 3.0), (1.0,), (1, -1))
    fine = np.arange(-3, 3.1, 0.5) + found[2]
    top, m, *_, flip = _disc(small_old, small_new, fine, (0.94, 0.96, 0.98, 1.0, 1.02, 1.04, 1.06), (found[4],))
    into = np.diag([new_size[0] / ground, new_size[1] / ground, 1.0])
    return (np.diag([ground / old_size, ground / old_size, 1.0]) @ m @ into)[:2], float(top), flip < 0


def steady(old: np.ndarray, new: np.ndarray, matrix: np.ndarray) -> tuple[np.ndarray, int]:
    """Improves the affine map with patches from all over the picture, at half size."""
    small = lambda im: cv2.resize(im.astype(np.float32), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)  # noqa: E731
    a, b = small(old), small(new)
    m = matrix.copy()
    m[:, 2] /= 2
    count = 0
    for reach in (24, 12):
        seen = cv2.warpAffine(a, m, b.shape[::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=np.nan)
        where, move, score = offsets(seen, b, 30, 30, reach)
        there = (where + move) @ m[:, :2].T.astype(np.float32) + m[:, 2].astype(np.float32)
        cv2.setRNGSeed(7)
        better, agree = cv2.estimateAffine2D(where, there, method=cv2.RANSAC, ransacReprojThreshold=5, maxIters=20000, confidence=0.999)
        count = 0 if better is None else int(agree.sum())
        if count < 12:
            raise ValueError("The two photos share too few landmarks")
        m = better
    m = m.copy()
    m[:, 2] *= 2
    return m, count


def offsets(old: np.ndarray, new: np.ndarray, step: int, half: int, reach: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """How far each patch of `new` has to move to match `old`. Returns positions, moves and how well they match."""
    a, b = flatten(np.nan_to_num(old, nan=float(np.nanmedian(old))), 14, 1.2), flatten(new, 14, 1.2)
    holes = ~np.isfinite(old)
    where, move, score = [], [], []
    edge = half + reach
    for y in range(edge, new.shape[0] - edge, step):
        for x in range(edge, new.shape[1] - edge, step):
            field = (slice(y - edge, y + edge + 1), slice(x - edge, x + edge + 1))
            if holes[field].any():
                continue
            r = cv2.matchTemplate(a[field], b[y - half : y + half + 1, x - half : x + half + 1], cv2.TM_CCOEFF_NORMED)
            _, top, _, (i, j) = cv2.minMaxLoc(r)
            if not (0 < i < 2 * reach and 0 < j < 2 * reach):
                continue
            peak = lambda l, c, h: 0.0 if l - 2 * c + h == 0 else 0.5 * (l - h) / (l - 2 * c + h)  # noqa: E731
            where.append((x, y))
            move.append((i - reach + peak(r[j, i - 1], top, r[j, i + 1]), j - reach + peak(r[j - 1, i], top, r[j + 1, i])))
            score.append(top)
    return np.float32(where).reshape(-1, 2), np.float32(move).reshape(-1, 2), np.float32(score)


def _field(where: np.ndarray, move: np.ndarray, weight: np.ndarray, at: np.ndarray, width: float) -> np.ndarray:
    """A smooth field through scattered moves: a plane fitted around each point, weighted by distance."""
    out = np.empty((len(at), 2), np.float64)
    for k, p in enumerate(at):
        d = (where - p) / width
        w = weight * np.exp(-0.5 * (d * d).sum(1)) + 1e-9 * weight
        m = np.column_stack([np.ones(len(d)), d])
        out[k] = np.linalg.solve(m.T @ (m * w[:, None]) + np.diag([0, 0.02, 0.02]) * w.sum(), m.T @ (move * w[:, None]))[0]
    return out


def align(old: np.ndarray, new: np.ndarray, old_size: float, new_size: tuple[float, float], *, step: int = 40, half: int = 32) -> Alignment:
    matrix, match, mirrored = rough(old, new, old_size, new_size)
    matrix, landmarks = steady(old, new, matrix)
    h, w = new.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    dx, dy = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)  # what the affine map misses
    into_old = lambda px, py: tuple((r[0] * px + r[1] * py + r[2]).astype(np.float32) for r in matrix)  # noqa: E731
    x, y = into_old(gx, gy)
    rng = np.random.default_rng(5)
    errors = np.empty(0)
    for reach, width in ((14, 260), (8, 170), (5, 130)):
        seen = cv2.remap(old.astype(np.float32), x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)
        where, move, score = offsets(seen, new, step, half, reach)
        keep = score > 0.3
        where, move, score = where[keep], move[keep], score[keep]
        for _ in range(3):  # drops patches that disagree with their neighbours
            off = np.hypot(*(move - _field(where, move, score, where, width)).T)
            keep = off < max(3.5 * float(np.median(off)), 0.7)
            where, move, score = where[keep], move[keep], score[keep]
        out = rng.random(len(where)) < 0.2
        errors = np.hypot(*(move[out] - _field(where[~out], move[~out], score[~out], where[out], width)).T)
        nx, ny = np.arange(0, w + 23, 24), np.arange(0, h + 23, 24)
        nodes = np.stack(np.meshgrid(nx, ny), -1).reshape(-1, 2).astype(np.float32)
        field = _field(where[~out], move[~out], score[~out], nodes, width).reshape(len(ny), len(nx), 2).astype(np.float32)
        mx, my = (cv2.remap(field[..., i], gx / 24, gy / 24, cv2.INTER_CUBIC) for i in (0, 1))
        dx, dy = (m + cv2.remap(d, gx + mx, gy + my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for m, d in ((mx, dx), (my, dy)))
        x, y = into_old(gx + dx, gy + dy)
    if float(np.median(errors)) > 2:
        raise ValueError("The two photos do not line up")
    seen = cv2.remap(old.astype(np.float32), x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)
    sure = agreement(seen, new) > AGREE
    return Alignment(x, y, match, landmarks, mirrored, len(errors), float(np.median(errors)), float(np.percentile(errors, 90)), sure)
