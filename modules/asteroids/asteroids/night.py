"""Reads the downloaded photos and puts them on one grid: same sky in the same pixel, noise measured, stars gone.

The archive already took the stars out (its "difference" photos). Whatever stays put over the night goes too.
"""

import warnings

import numpy as np

from . import fetch
from .stack import Photos, smooth

SIGMA = 0.80  # size of a star in pixels (Gaussian), for seeing of about 1.8 arcseconds
CLIP = 6.0  # no single pixel of a single photo may count more than this, in units of its noise


def read(path, points):
    """The pixels of one file, where `points` fall in it, and its header."""
    from astropy.io import fits
    from astropy.wcs import WCS

    with warnings.catch_warnings(), fits.open(path) as file:
        warnings.simplefilter("ignore")
        hdu = next(h for h in file if h.data is not None)
        return np.asarray(hdu.data, "f4"), WCS(hdu.header).all_world2pix(points, 0), hdu.header


class Night:
    """All photos of the night around one patch of sky. `cube` is in units of each photo's own noise."""

    def __init__(self, kind: str = "diff"):
        rows = [r for r in fetch.photos() if (fetch.CACHE / f"{kind}-{r['filefracday']}.fits").exists()]
        centre = np.array([[fetch.RA, fetch.DEC]])
        self.rows, self.size = rows, 872
        half = self.size // 2
        jd = np.array([float(r["obsjd"]) for r in rows]) + 15 / 86400
        first, middle, last = fetch.moments(fetch.photos())
        self.jd0, self.hours = middle, (jd - middle) * 24
        self.cube = np.zeros((len(rows), self.size, self.size), "f4")
        self.good = np.zeros(self.cube.shape, bool)
        self.dx, self.dy, self.sigma, self.zero = (np.zeros(len(rows), "f4") for _ in range(4))
        self.wcs = None
        for k, r in enumerate(rows):
            a, xy, header = read(fetch.CACHE / f"{kind}-{r['filefracday']}.fits", centre)
            cx, cy = xy[0]
            ix, iy = round(cx), round(cy)
            self.dx[k], self.dy[k] = cx - ix, cy - iy
            a = a[iy - half : iy + half, ix - half : ix + half]
            if kind == "diff":
                ok = a > -1000  # the archive marks saturated stars with a huge negative number
                level = np.median(a[ok])
                self.sigma[k] = 1.4826 * np.median(np.abs(a[ok] - level))
                self.cube[k], self.good[k] = np.where(ok, (a - level) / self.sigma[k], 0), ok
            else:
                self.cube[k] = a
            self.zero[k] = header["MAGZP"]

    def place(self, ra, dec):
        """Pixel of a sky position in the common grid, good to a hundredth of a pixel over the patch."""
        x = -(np.asarray(ra) - fetch.RA) * 3600 * np.cos(np.radians(np.asarray(dec)))
        y = -(np.asarray(dec) - fetch.DEC) * 3600
        m = self.matrix()
        return self.size // 2 + m[0, 0] * x + m[0, 1] * y, self.size // 2 + m[1, 0] * x + m[1, 1] * y

    def matrix(self):
        if self.wcs is None:
            arcs = np.array([[0, 0], [100, 0], [0, 100.0]])
            dec = fetch.DEC - arcs[:, 1] / 3600
            ra = fetch.RA - arcs[:, 0] / 3600 / np.cos(np.radians(dec))
            _, p, _ = read(fetch.CACHE / f"diff-{self.rows[0]['filefracday']}.fits", np.c_[ra, dec])
            self.wcs = np.c_[p[1] - p[0], p[2] - p[0]] / 100
        return self.wcs

    def known(self) -> list[dict]:
        """Known asteroids that cross the patch, with their track in pixels."""
        tables = [{o["name"]: o for o in fetch.known(jd)} for jd in fetch.moments(fetch.photos())]
        found = []
        span = (float(fetch.moments(fetch.photos())[2]) - self.jd0) * 24
        for name, o in tables[1].items():
            if o["error"] > 60 or not all(name in t for t in tables):
                continue
            x, y = self.place([t[name]["ra"] for t in tables], [t[name]["dec"] for t in tables])
            if 0 < x[1] < self.size and 0 < y[1] < self.size:
                found.append({
                    "name": name, "number": o["number"], "V": o["V"], "error": o["error"], "x": float(x[1]), "y": float(y[1]),
                    "vx": float(x[2] - x[0]) / (2 * span), "vy": float(y[2] - y[0]) / (2 * span),
                })
        return sorted(found, key=lambda o: o["V"])

    def clean(self) -> tuple[np.ndarray, np.ndarray]:
        """Takes out what does not move, and how much noisier each pixel is than an empty one (1 or more)."""
        c = self.cube
        still = np.median(c, 0)
        spread = 1.4826 * np.median(np.abs(c - still), 0)
        return still, np.maximum(smooth(spread, 1.0), 1)


def photos(cube, good, still, spread, sigma_k, hours, dx, dy) -> Photos:
    z = np.clip((cube - still) / spread, -CLIP, CLIP) * good
    w = (1 / (sigma_k[:, None, None] * spread)).astype("f4")
    signal, weight = np.empty_like(z), np.empty_like(z)
    for k in range(len(z)):
        signal[k] = smooth(z[k] * w[k], SIGMA)
        weight[k] = smooth(w[k] ** 2 * good[k], SIGMA, 2)
    # Neighbouring pixels share some noise, so measure what is left of it and make it 1
    ratio = signal[:, ::3, ::3] / np.sqrt(np.maximum(weight[:, ::3, ::3], 1e-9))
    left = 1.4826 * np.median(np.abs(ratio), (1, 2))
    signal /= left[:, None, None]
    return Photos(signal, weight, hours, dx, dy)
