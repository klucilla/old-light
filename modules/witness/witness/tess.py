"""What the TESS satellite filmed before a supernova was first recorded. The rule is in hunts/tess-films.md.

Only a small square of the film is asked from TESScut, and it is thrown away once measured. The place of the supernova
in the last days of the film stays closed until the cut is written: `last_hours` refuses to open it before that.
"""
import http.client
import io
import json
import re
import time
import urllib.request
import warnings
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

HOME = Path(__file__).parents[1]
CACHE = HOME / "cache" / "tess"
AGENT = {"User-Agent": "Mozilla/5.0 (research script)"}
CUTOUT = "https://mast.stsci.edu/tesscut/api/v0.1/astrocut?ra={ra:.6f}&dec={dec:.6f}&y={n}&x={n}&units=px&sector={s}"
SHAPES = "https://archive.stsci.edu/missions/tess/models/prf_fitsfiles"
ZERO = 20.44  # magnitude of 1 electron per second, TESS Instrument Handbook
SIZE, BIN = 35, 0.25  # pixels, days
STRAY_LIGHT = 2048 | 4096  # the only two flags that keep a frame in
AWAY, BEFORE_PAUSE, LONG_AGO = 6.0, 2.0, 9.0  # days, see "Reference" and "First orbit" in the rule


def ask(url: str) -> bytes:
    for wait in (10, 40, 120, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=600) as r:
                return r.read()
        except (OSError, http.client.HTTPException):
            if wait is None:
                raise
            time.sleep(wait)
    raise AssertionError


@dataclass
class Film:
    t: np.ndarray  # MJD of each good frame
    flux: np.ndarray  # frames, rows, columns, in electrons per second
    x: float  # where the asked place falls in the square
    y: float
    column: float  # and on the detector
    row: float
    camera: int
    ccd: int


def film(ra: float, dec: float, sector: int) -> Film:
    path = CACHE / "films" / f"{sector}_{ra:.5f}_{dec:.5f}.npz"
    if not path.exists():
        with zipfile.ZipFile(io.BytesIO(ask(CUTOUT.format(ra=ra, dec=dec, n=SIZE, s=sector)))) as z:
            raw = z.read(z.namelist()[0])
        with fits.open(io.BytesIO(raw)) as f, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            d, h = f[1].data, f[1].header
            x, y = WCS(f[2].header).all_world2pix([[ra, dec]], 0)[0]
            flux = np.asarray(d["FLUX"], np.float32)
            good = ((d["QUALITY"].astype(int) & ~STRAY_LIGHT) == 0) & np.isfinite(d["TIME"]) & np.isfinite(flux).any((1, 2)) & (np.nansum(np.abs(flux), (1, 2)) > 0)
            # TIME is for the Sun. TIMECORR takes it back to the satellite. 57000 days is where the TESS clock starts, 56999.5 in MJD
            t = np.asarray(d["TIME"], float) - np.asarray(d["TIMECORR"], float) + 56999.5
            path.parent.mkdir(parents=True, exist_ok=True)
            np.savez(path, t=t[good], flux=flux[good], place=[x, y, h["1CRV4P"] + x, h["2CRV4P"] + y, f[0].header["CAMERA"], f[0].header["CCD"]])
    with np.load(path) as z:
        x, y, column, row, camera, ccd = z["place"]
        return Film(z["t"], z["flux"], x, y, column, row, int(camera), int(ccd))


def point_shape(f: Film, sector: int) -> np.ndarray:
    """The published shape of a point of light on that part of the detector: 13 by 13 pixels, 9 samples in each."""
    folder = f"{SHAPES}/start_s000{1 if sector < 4 else 4}/cam{f.camera}_ccd{f.ccd}/"
    kept = CACHE / "shapes" / f"{f.camera}{f.ccd}_{1 if sector < 4 else 4}.json"
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(sorted(set(re.findall(r'href="([^"]*\.fits)"', ask(folder).decode())))))
    names = [n for n in json.loads(kept.read_text()) if re.match(r"tess\d+-prf-\d", n)]  # one folder also has files of another kind
    near = min(names, key=lambda n: np.hypot(*(np.array(re.search(r"row(\d+)-col(\d+)", n).groups(), float) - (f.row, f.column))))
    path = kept.with_name(near)
    if not path.exists():
        path.write_bytes(ask(folder + near))
    with fits.open(path) as z:
        return np.asarray(z[0].data, float)


def star(shape: np.ndarray, dx: float, dy: float) -> np.ndarray:
    """11 by 11 pixels with a star of 1 electron per second, dx and dy pixels from the center of the middle one."""
    at = lambda d: 58 + 9 * np.arange(-5, 6) - round(9 * d)
    return shape[np.ix_(at(dy), at(dx))]


def pause(t: np.ndarray, end: float) -> float | None:
    """The last frame before the last pause of the film that starts at least 9 days before its end."""
    starts = t[:-1][np.diff(t) > 0.15]
    starts = starts[starts <= end - LONG_AGO]
    return float(starts[-1]) if len(starts) else None


def spots(f: Film) -> np.ndarray:
    """Control spots (column, row): every 3 pixels, 5 or more away from the asked place, with their 5 by 5 pixels on the detector."""
    g, seen = np.arange(2, SIZE - 2, 3), np.isfinite(f.flux).any(0)
    all_ = np.array([(x, y) for y in g for x in g if seen[y - 2:y + 3, x - 2:x + 3].all()])
    return all_[np.hypot(all_[:, 0] - f.x, all_[:, 1] - f.y) >= 5]


def boxes(image: np.ndarray, at: np.ndarray) -> np.ndarray:
    """Sum of 3 by 3 pixels at each spot. The first axis of `image`, if there are three, is time."""
    return sum(image[..., at[:, 1] + j, at[:, 0] + i] for i in (-1, 0, 1) for j in (-1, 0, 1))


def spread(v: np.ndarray, axis: int = 0) -> np.ndarray:
    return 1.4826 * np.nanmedian(np.abs(v - np.nanmedian(v, axis, keepdims=True)), axis)


class End:
    """One end of an orbit: the 6-hour bins counted back from `end`, cleaned, and the score of any spot there."""

    def __init__(self, f: Film, end: float, film_end: float, stop: float | None):
        self.f, self.end = f, end
        keep = f.t <= end + 1e-6
        step = float(np.median(np.diff(f.t)))
        self.after = np.floor((end - f.t) / BIN).astype(int)
        self.frames = {k: np.flatnonzero(self.after == k) for k in range(int(self.after.min()), int(self.after.max()) + 1)}
        self.frames = {k: i for k, i in self.frames.items() if len(i) >= BIN / step / 2 and (k >= 0 or not keep[i].any())}
        middle = {k: end - (k + 0.5) * BIN for k in self.frames}
        self.old = [k for k, m in middle.items() if m < film_end - AWAY and not (stop and stop - BEFORE_PAUSE <= m <= stop)]
        self.last = [k for k in range(4) if k in self.frames]
        self.days = len(self.old) * BIN
        self.ready = self.days >= 5 and len(self.last) >= 2 and 0 in self.last
        if not self.ready:
            return
        old = np.stack([np.nanmean(f.flux[self.frames[k]], 0) for k in self.old])
        self.reference = np.nanmedian(old, 0)
        n = SIZE
        y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
        gy, gx = np.gradient(np.nan_to_num(self.reference))
        g = max(np.abs(gx).max(), np.abs(gy).max(), 1e-9)
        self.model = np.stack([np.ones((n, n)), x, y, x * x, x * y, y * y, gx / g, gy / g], -1).reshape(-1, 8)
        self.weight = np.ones(n * n)
        first = np.stack([self.clean(b) for b in old])
        noise = spread(first)
        self.weight = 1 / np.maximum(noise, np.nanmedian(noise) / 2).ravel()
        self.old_clean = np.stack([self.clean(b) for b in old])

    def clean(self, image: np.ndarray) -> np.ndarray:
        """The bin minus the reference, the smooth sky, the small shifts of the satellite and the glow of each column."""
        d = (image - self.reference).ravel()
        ok = np.isfinite(d)
        for _ in range(4):
            w = self.weight[ok]
            c = np.linalg.lstsq(self.model[ok] * w[:, None], d[ok] * w, rcond=None)[0]
            rest = (d - self.model @ c) * self.weight
            s = spread(rest[ok])
            new = np.isfinite(d) & (np.abs(rest) < 4 * s)
            if s == 0 or (new == ok).all():
                break
            ok = new
        out = (d - self.model @ c).reshape(SIZE, SIZE)
        return out - np.nanmedian(out, 0)

    def look(self, at: np.ndarray, extra: np.ndarray | None = None, controls: np.ndarray | None = None) -> dict[str, np.ndarray]:
        """Scores of the spots `at`. `extra` is a planted image, added to the last day before anything else."""
        controls = spots(self.f) if controls is None else controls
        add = 0 if extra is None else extra
        bins = {k: self.clean(np.nanmean(self.f.flux[self.frames[k]], 0) + add) for k in self.last}
        i = self.frames[0]
        halves = [self.clean(np.nanmean(self.f.flux[j], 0) + add) for j in np.array_split(i, 2)]
        plain = {k: self.clean(np.nanmean(self.f.flux[self.frames[k]], 0)) for k in self.last} if extra is not None else bins
        plain_halves = [self.clean(np.nanmean(self.f.flux[j], 0)) for j in np.array_split(i, 2)] if extra is not None else halves

        def z(image: np.ndarray, sky: np.ndarray, wider: float = 1.0) -> np.ndarray:
            def u(image: np.ndarray, at: np.ndarray) -> np.ndarray:
                old = boxes(self.old_clean, at)
                return (boxes(image, at) - np.median(old, 0)) / (spread(old) * wider)
            c = u(sky, controls)
            return (u(image, at) - np.nanmedian(c)) / max(1.0, float(spread(c)))

        zs = {k: z(bins[k], plain[k]) for k in self.last}
        both = [z(h, p, np.sqrt(2)) for h, p in zip(halves, plain_halves)]
        two = np.sum([zs[k] for k in self.last if k < 2], 0) / np.sqrt(2)
        four = np.sum([zs[k] for k in self.last], 0) / 2
        short = np.mean([bins[k] for k in self.last if k < 2], 0)
        long = np.mean([bins[k] for k in self.last], 0)
        peak, light = [], []
        for (x, y), a, b in zip(at, two, four):
            image = short if a >= b else long
            j, i = np.unravel_index(np.nanargmax(image[y - 2:y + 3, x - 2:x + 3]), (5, 5))
            peak.append(max(abs(i - 2), abs(j - 2)) <= 1)
            light.append(image[y - 1:y + 2, x - 1:x + 2].sum() - np.median(boxes(self.old_clean, np.array([[x, y]]))))
        score = np.maximum(two, four)
        fine = (zs[0] >= 3) & np.array(peak) & (both[0] >= 2) & (both[1] >= 2)
        return {"score": score, "fine": fine, "light": np.array(light), "last": zs[0]}

    def planted(self, shape: np.ndarray, magnitude: float, seed: int = 1) -> tuple[np.ndarray, np.ndarray]:
        """Scores and `fine` of fake stars of that magnitude, nine at a time so that they do not fill the square."""
        rng, c, score, fine = np.random.default_rng(seed), spots(self.f), [], []
        for ox in (0, 1, 2):
            at = c[((c[:, 0] - 2) // 3 % 3 == ox) & ((c[:, 1] - 2) // 3 % 3 == ox)]
            image = np.zeros((SIZE + 10, SIZE + 10))
            for x, y in at:
                dx, dy = rng.uniform(-0.5, 0.5, 2)
                image[y:y + 11, x:x + 11] += star(shape, dx, dy) * 10 ** ((ZERO - magnitude) / 2.5)
            r = self.look(at, image[5:-5, 5:-5])
            score.append(r["score"])
            fine.append(r["fine"])
        return np.concatenate(score), np.concatenate(fine)


def place(f: Film) -> np.ndarray:
    return np.array([[round(f.x), round(f.y)]])


def last_hours(f: Film, stop: float, cut_file: Path) -> End:
    """The hunt itself. It opens only after the cut is written down."""
    if not cut_file.exists():
        raise SystemExit(f"{cut_file.name} does not exist yet, so the last hours at the supernova stay closed")
    return End(f, float(f.t[f.t <= stop][-1]), float(f.t[f.t <= stop][-1]), pause(f.t, f.t[-1]))
