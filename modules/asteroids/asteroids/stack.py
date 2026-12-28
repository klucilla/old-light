"""Shift and add: guess a speed, slide every photo to follow it, add them up. Only numpy.

Positions are in pixels (x to the west, y to the south), speeds in pixels per hour, times in hours
from the middle of the night. A track is where the object is at time 0 plus its speed.
"""

from dataclasses import dataclass

import numpy as np

# Fixed before the first search, and the same for real, planted and shuffled photos
THRESHOLD = 7.0  # signal to noise of the whole night
HALF = 3.0  # and of each half of it, so one bad photo is not enough
STEP = 0.7  # pixels per hour: at most half a pixel off at either end of the night
WEST, SOUTH = (8.0, 45.0), (-15.0, 15.0)  # where main belt asteroids move on that night
BLOCK = 12  # photos added together first, at a coarse speed


@dataclass
class Photos:
    """`signal` is flux over variance, `weight` one over variance, both already smoothed to the size of a star."""

    signal: np.ndarray  # photo, y, x
    weight: np.ndarray  # photo, y, x, or photo, 1, 1 when the noise is the same everywhere
    hours: np.ndarray
    dx: np.ndarray  # where the sky sits in each photo, in pixels
    dy: np.ndarray

    def __len__(self) -> int:
        return len(self.hours)

    def part(self, which) -> "Photos":
        return Photos(self.signal[which], self.weight[which], self.hours[which], self.dx[which], self.dy[which])

    def shuffled(self, seed: int) -> "Photos":
        """The same photos with the times dealt out again. Nothing real survives this."""
        order = np.random.default_rng(seed).permutation(len(self))
        return Photos(self.signal, self.weight, self.hours[order], self.dx, self.dy)


def smooth(a: np.ndarray, sigma: float, power: int = 1) -> np.ndarray:
    """Matched filter: each pixel gathers the light a star centred on it would spread around."""
    r = np.arange(-3, 4)
    k = np.exp(-0.5 * (r / sigma) ** 2)
    k = (k / k.sum()) ** power
    for axis in (-1, -2):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (3, 3)
        p = np.pad(a, pad)
        n = a.shape[axis]
        a = sum(w * np.take(p, np.arange(i, i + n), axis) for i, w in enumerate(k.astype("f4")))
    return a


def add(out: np.ndarray, photo: np.ndarray, sx: int, sy: int) -> None:
    """out[y, x] += photo[y + sy, x + sx], and nothing where the photo ends."""
    h, w = out.shape
    if photo.shape[-1] == 1:
        photo = np.broadcast_to(photo, out.shape)
    y0, y1, x0, x1 = max(0, -sy), min(h, h - sy), max(0, -sx), min(w, w - sx)
    if y0 < y1 and x0 < x1:
        out[y0:y1, x0:x1] += photo[y0 + sy : y1 + sy, x0 + sx : x1 + sx]


def coverage(p: Photos, which, vx: float, vy: float) -> np.ndarray:
    """Sum of the weights when each photo has one weight: only the edges of the photos matter."""
    h, w = p.signal.shape[1:]
    corners = np.zeros((h + 1, w + 1), "f4")
    for k in which:
        sx, sy, u = round(vx * p.hours[k] + p.dx[k]), round(vy * p.hours[k] + p.dy[k]), p.weight[k, 0, 0]
        y0, y1, x0, x1 = max(0, -sy), min(h, h - sy), max(0, -sx), min(w, w - sx)
        if y0 < y1 and x0 < x1:
            corners[y0, x0] += u
            corners[y1, x1] += u
            corners[y0, x1] -= u
            corners[y1, x0] -= u
    return corners.cumsum(0).cumsum(1)[:h, :w]


def stack(p: Photos, vx: float, vy: float) -> np.ndarray:
    """Signal to noise of every pixel for one speed."""
    s, w = np.zeros(p.signal.shape[1:], "f4"), np.zeros(p.signal.shape[1:], "f4")
    for k in range(len(p)):
        sx, sy = round(vx * p.hours[k] + p.dx[k]), round(vy * p.hours[k] + p.dy[k])
        add(s, p.signal[k], sx, sy)
        add(w, p.weight[k], sx, sy)
    return s / np.sqrt(np.maximum(w, 1e-9))


def grid(limits: tuple[float, float], step: float) -> np.ndarray:
    return np.arange(limits[0], limits[1] + step / 2, step)


def search(p: Photos, west=WEST, south=SOUTH, floor=THRESHOLD, border=0, step=STEP) -> list[dict]:
    """Tries every speed and returns the separate tracks above `floor`, brightest first."""
    order = np.argsort(p.hours)
    blocks = np.array_split(order, max(1, round(len(p) / BLOCK)))
    mids = [float(p.hours[b].mean()) for b in blocks]
    reach = max(np.ptp(p.hours[b]) for b in blocks) / 2
    coarse = 0.7 / max(reach, 1e-3)
    shape = p.signal.shape[1:]
    uniform = p.weight.shape[-1] == 1
    halves_of = [np.concatenate([b for i, b in enumerate(blocks) if (2 * i >= len(blocks)) == late]) for late in (False, True)]
    hits, inner = [], np.s_[border : shape[0] - border, border : shape[1] - border]
    for cx in np.arange(west[0] + coarse / 2, west[1] + coarse, coarse):
        for cy in np.arange(south[0] + coarse / 2, south[1] + coarse, coarse):
            sums = []
            for b, mid in zip(blocks, mids):
                s, w = np.zeros(shape, "f4"), np.zeros(shape, "f4")
                for k in b:
                    t = p.hours[k] - mid
                    sx, sy = round(cx * t + p.dx[k]), round(cy * t + p.dy[k])
                    add(s, p.signal[k], sx, sy)
                    if not uniform:
                        add(w, p.weight[k], sx, sy)
                sums.append((s, w))
            for vx in grid(west, step):
                if not cx - coarse / 2 <= vx < cx + coarse / 2:
                    continue
                for vy in grid(south, step):
                    if not cy - coarse / 2 <= vy < cy + coarse / 2:
                        continue
                    halves = [[np.zeros(shape, "f4"), np.zeros(shape, "f4")] for _ in range(2)]
                    for i, ((s, w), mid) in enumerate(zip(sums, mids)):
                        half = halves[2 * i >= len(sums)]
                        add(half[0], s, round(vx * mid), round(vy * mid))
                        if not uniform:
                            add(half[1], w, round(vx * mid), round(vy * mid))
                    (s1, w1), (s2, w2) = halves
                    if uniform:
                        w1, w2 = (coverage(p, half, vx, vy) for half in halves_of)
                    snr = (s1 + s2) / np.sqrt(np.maximum(w1 + w2, 1e-9))
                    y, x = np.nonzero(snr[inner] > floor)
                    y, x = y + border, x + border
                    a, b_ = (s[y, x] / np.sqrt(np.maximum(w[y, x], 1e-9)) for s, w in ((s1, w1), (s2, w2)))
                    ok = np.minimum(a, b_) > HALF
                    if ok.any():
                        x, y = x[ok], y[ok]
                        hits.append(np.stack([snr[y, x], x, y, np.full(len(x), vx), np.full(len(x), vy), a[ok], b_[ok]], 1).astype("f8"))
    return separate(np.concatenate(hits) if hits else [], float(np.abs(p.hours).max()))


def separate(hits, reach: float) -> list[dict]:
    """Many neighbouring guesses light up for one object. Keep the best of each family."""
    kept: list[dict] = []
    left = np.asarray(hits, "f8").reshape(-1, 7)
    left = left[np.lexsort(left.T[::-1])[::-1]]
    times = np.linspace(-reach, reach, 25)
    path = left[:, 1:5].T.astype("f4")  # x, y and speed again, small, for the quick test
    alive, first = np.ones(len(left), bool), 0
    while first < len(left):
        snr, x, y, vx, vy, a, b = left[first].tolist()
        kept.append({"snr": snr, "x": int(x), "y": int(y), "vx": vx, "vy": vy, "first": a, "second": b})
        # the same light if the two tracks come within a few pixels at any time of the night
        px, py, pu, pv = path[:, first:]
        px, py, pu, pv = px - np.float32(x), py - np.float32(y), pu - np.float32(vx), pv - np.float32(vy)
        t = np.clip(-(px * pu + py * pv) / np.maximum(pu * pu + pv * pv, np.float32(1e-9)), -reach, reach).astype("f4")
        close = first + np.flatnonzero((px + pu * t) ** 2 + (py + pv * t) ** 2 < 25.5)  # at their closest: nothing else can be near
        close = close[alive[close]]
        near = np.full(len(close), np.inf)
        for t in times:
            np.minimum(near, np.hypot(left[close, 1] - x + (left[close, 3] - vx) * t, left[close, 2] - y + (left[close, 4] - vy) * t), out=near)
        alive[close[near < 5]] = False
        rest = np.flatnonzero(alive[first:])
        first = first + int(rest[0]) if len(rest) else len(left)
        if len(rest) < 0.7 * (len(left) - first):  # drop what is gone, so that the next rounds are shorter
            left, path = left[first:][alive[first:]], path[:, first:][:, alive[first:]]
            alive, first = np.ones(len(left), bool), 0
    return kept


def plant(raw: np.ndarray, hours, dx, dy, x, y, vx, vy, flux: float, sigma: float) -> None:
    """Adds a fake asteroid to untouched photos, in place. `flux` is the total light, one value or one per photo."""
    flux = np.broadcast_to(np.asarray(flux, "f4"), len(hours))
    h, w = raw.shape[1:]
    for k in range(len(hours)):
        px, py = x + vx * hours[k] + dx[k], y + vy * hours[k] + dy[k]
        x0, y0 = int(px) - 5, int(py) - 5
        yy, xx = np.mgrid[max(0, y0) : min(h, y0 + 12), max(0, x0) : min(w, x0 + 12)]
        if yy.size:
            raw[k][yy, xx] += flux[k] * np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (2 * sigma**2)) / (2 * np.pi * sigma**2)
