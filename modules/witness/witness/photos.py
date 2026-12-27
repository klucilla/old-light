"""Puts ZTF frames on one grid and one brightness scale, measures the star, and draws the pictures for the site.

Every frame is resampled through its own sky coordinates. The reference images are mirrored
compared with the nightly ones, so matching them pixel by pixel would be wrong.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates

ZERO = 25.0  # after `load`, a magnitude is ZERO - 2.5 log10(flux)


@dataclass(frozen=True)
class Grid:
    """North up, east to the left, `step` arcseconds per pixel. The centre can sit anywhere in the picture."""

    ra: float
    dec: float
    step: float
    w: int
    h: int
    cx: float
    cy: float

    def sky(self) -> tuple[np.ndarray, np.ndarray]:
        y, x = np.mgrid[0 : self.h, 0 : self.w]
        return self.wcs().all_pix2world(x, y, 0)

    def pixel(self, ra: float, dec: float) -> tuple[float, float]:
        x, y = self.wcs().all_world2pix(ra, dec, 0)
        return float(x), float(y)

    def wcs(self) -> WCS:
        w = WCS(naxis=2)
        w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
        w.wcs.crval = [self.ra, self.dec]
        w.wcs.crpix = [self.cx + 1, self.cy + 1]
        w.wcs.cdelt = [-self.step / 3600, -self.step / 3600]  # row 0 is the top, so rows go south
        return w


def load(path: Path, grid: Grid) -> np.ndarray:
    """One frame on the grid, sky removed, scaled so that every frame has the same zero point."""
    with fits.open(path) as f:
        hdu = next(h for h in f if h.data is not None)
        data, head = hdu.data.astype("f4"), hdu.header
    sky = np.nanmedian(data[data <= np.nanpercentile(data, 60)])
    x, y = WCS(head).all_world2pix(*grid.sky(), 0)
    bad = ~np.isfinite(data)
    out = map_coordinates(np.where(bad, sky, data), [y, x], order=3, cval=np.nan)
    return (out - sky) * 10 ** (0.4 * (ZERO - head["MAGZP"]))


def brightness(frame: np.ndarray, x: float, y: float, step: float, radius: float = 6.0) -> tuple[float, float]:
    """Flux inside a circle minus the median around it, and how uncertain it is. Radius in arcseconds."""
    j, i = np.mgrid[0 : frame.shape[0], 0 : frame.shape[1]]
    r = np.hypot(i - x, j - y) * step
    inside, ring = r <= radius, (r > 8) & (r < 14)
    noise = 1.4826 * np.median(np.abs(frame[ring] - np.median(frame[ring])))
    return float(frame[inside].sum() - np.median(frame[ring]) * inside.sum()), float(noise * inside.sum() ** 0.5)


def magnitude(flux: float) -> float:
    return ZERO - 2.5 * np.log10(flux)
