"""Measures a new star on a plate printed in a paper, against a reference plate from before it.

    uv run --group build python -m stars.printed tie      # stars only, nothing of the galaxy
    uv run --group build python -m stars.printed measure  # the brightest thing that is on the photo and not on the reference
    uv run --group build python -m stars.printed distance  # from the dot to it, after the table is committed

The rule is in hunts/2026-12-sn-1981a.md, test 1, source 3. The figure and the plates are not in the repository: see that file for where they come from.
"measure" never uses the place of the dot of the Harvard plates. "distance" does, and it reads the table that "measure" left.
"""

import csv
import hashlib
import io
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS, FITSFixedWarning
from scipy.ndimage import gaussian_filter, maximum_filter

PHOTO, REFERENCE, STARS = Path("cache/web/plate1.jpeg"), Path("cache/dss/blue.fits"), Path("cache/web/gaia.csv")
FRAME = slice(300, 2895), slice(330, 2365)  # the figure inside the page, rows and columns
RA, DEC, WIDE = 63.0411667, -32.87, 40.0  # 04h12m09.88s, -32d52m12s and the radius of the rule, in arcseconds
YEAR = 1981.82
DOT = 63.0382917, -32.8702222  # 04h12m09.19s, -32d52m12.8s, only for the distance
SEEN, SAME, FAINTER = 5.0, 3.0, 1.5  # noise units, arcseconds, magnitudes


def gaia() -> np.ndarray:
    """ra, dec at the date of the photo, and magnitude."""
    if not STARS.exists():
        q = "SELECT ra,dec,pmra,pmdec,phot_g_mean_mag,phot_bp_mean_mag FROM gaia.dr3lite WHERE 1=CONTAINS(POINT(ra,dec),CIRCLE(63.05,-32.90,0.24)) AND phot_g_mean_mag<19.5"
        body = urllib.parse.urlencode(dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=q)).encode()
        STARS.write_bytes(urllib.request.urlopen("https://dc.g-vo.org/tap/sync", body, timeout=170).read())  # a copy of the archive of ESA
    out = []
    for r in csv.DictReader(STARS.open(encoding="utf8")):
        a, d, pa, pd = float(r["ra"]), float(r["dec"]), float(r["pmra"] or 0), float(r["pmdec"] or 0)
        t = YEAR - 2016.0
        out.append([a + pa * t / 3.6e6 / np.cos(np.radians(d)), d + pd * t / 3.6e6, float(r["phot_g_mean_mag"]), float(r["phot_bp_mean_mag"] or r["phot_g_mean_mag"])])
    return np.array(out)


def plane(a: np.ndarray, d: np.ndarray) -> np.ndarray:
    """East and north of the middle of the search, in arcseconds."""
    a, d, a0, d0 = np.radians(a), np.radians(d), np.radians(RA), np.radians(DEC)
    c = np.sin(d0) * np.sin(d) + np.cos(d0) * np.cos(d) * np.cos(a - a0)
    return np.degrees(np.stack([np.cos(d) * np.sin(a - a0) / c, (np.cos(d0) * np.sin(d) - np.sin(d0) * np.cos(d) * np.cos(a - a0)) / c], -1)) * 3600


def back(east: float, north: float) -> tuple[float, float]:
    x, y, d0 = np.radians(east / 3600), np.radians(north / 3600), np.radians(DEC)
    r = np.hypot(x, y)
    c = np.arctan(r)
    if r == 0:
        return RA, DEC
    d = np.arcsin(np.cos(c) * np.sin(d0) + y * np.sin(c) * np.cos(d0) / r)
    return RA + np.degrees(np.arctan2(x * np.sin(c), r * np.cos(d0) * np.cos(c) - y * np.sin(d0) * np.sin(c))), np.degrees(d)


def peaks(z: np.ndarray, small: float, many: float = SEEN) -> np.ndarray:
    """x, y and height of everything as sharp as a star, over the light around it. The noise is that of the whole picture."""
    s = gaussian_filter(z, small) - gaussian_filter(z, 2.5 * small)
    noise = 1.4826 * np.median(abs(s - np.median(s)))
    y, x = np.where((s == maximum_filter(s, int(2 * small) * 2 + 1)) & (s > many * noise))
    out, k = [], max(2, int(round(1.5 * small)))
    for i, j in zip(y, x):
        if k <= i < z.shape[0] - k and k <= j < z.shape[1] - k:
            w = np.clip(s[i - k : i + k + 1, j - k : j + k + 1], 0, None)
            v, u = np.mgrid[-k : k + 1, -k : k + 1]
            out.append([j + (w * u).sum() / w.sum(), i + (w * v).sum() / w.sum(), s[i, j] / noise])
    return np.array(out)


def design(p: np.ndarray, order: int) -> np.ndarray:
    u, v = p[:, 0] / 1000, p[:, 1] / 1000
    return np.stack([u**i * v**j for i in range(order + 1) for j in range(order + 1 - i)], -1)


def tie(found: np.ndarray, stars: np.ndarray, guess, order: int, reach: float = 4.0):
    """Fits picture to sky, throwing out what does not match. guess turns pixels into arcseconds."""
    sky = plane(stars[:, 0], stars[:, 1])
    now = guess(found[:, :2])
    for near in (12.0, 8.0, 5.0, reach, reach / 2, reach / 2):
        d = np.hypot(*(now[:, None] - sky[None]).transpose(2, 0, 1))
        i, j = d.argmin(1), d.argmin(0)
        pairs = np.array([(k, i[k]) for k in range(len(found)) if d[k, i[k]] < near and j[i[k]] == k])
        c, *_ = np.linalg.lstsq(design(found[pairs[:, 0], :2], order), sky[pairs[:, 1]], rcond=None)
        now = design(found[:, :2], order) @ c
    return c, pairs, now, now[pairs[:, 0]] - sky[pairs[:, 1]]


def depth(found: np.ndarray, pairs: np.ndarray, mags: np.ndarray):
    """Magnitude for a height, from the stars: a smooth curve through the running median."""
    h, m = np.log10(found[pairs[:, 0], 2]), mags[pairs[:, 1]]
    c = np.polyfit(h, m, 2)
    keep = abs(np.polyval(c, h) - m) < 1.0
    c = np.polyfit(h[keep], m[keep], 2)
    return (lambda x: np.polyval(c, np.log10(x))), np.std(np.polyval(c, h[keep]) - m[keep]), keep.sum()


def both():
    from PIL import Image

    stars = gaia()
    z = 255.0 - np.array(Image.open(io.BytesIO(PHOTO.read_bytes())).convert("L")).astype(float)[FRAME]
    f = peaks(z, 2.2)
    # First guess: north up, east left, about 0.63" a pixel. Slide it over the bright stars until most of them match.
    sky = plane(stars[:, 0], stars[:, 1])
    bright, top = sky[stars[:, 2] < 15.5], f[np.argsort(-f[:, 2])[:150], :2]
    best = (0,)
    for scale in np.arange(0.56, 0.72, 0.004):
        q = np.stack([-top[:, 0], -top[:, 1]], -1) * scale
        shifts = (bright[:, None] - q[None]).reshape(-1, 2)
        h, ex, ey = np.histogram2d(*shifts.T, bins=[np.arange(-200, 1700, 6), np.arange(-200, 1900, 6)])
        if h.max() > best[0]:
            i, j = np.unravel_index(h.argmax(), h.shape)
            best = (h.max(), scale, ex[i] + 3, ey[j] + 3)
    n, scale, e0, n0 = best
    print("first guess:", int(n), "bright stars agree, scale", round(scale, 3))
    photo = (z, f, *tie(f, stars, lambda p: np.stack([e0 - p[:, 0] * scale, n0 - p[:, 1] * scale], -1), 3))
    page = fits.open(io.BytesIO(REFERENCE.read_bytes()))[0]
    r = page.data.astype(float)
    g = peaks(r, 1.2)
    w = WCS(page.header)
    ref = (r, g, *tie(g, stars, lambda p: plane(*w.all_pix2world(p[:, 0], p[:, 1], 0)), 1))
    return stars, photo, ref, page.header


def main() -> None:
    import warnings

    warnings.simplefilter("ignore", FITSFixedWarning)
    for p in (PHOTO, REFERENCE, STARS):
        if p.exists():
            print(p.name, "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    stars, photo, ref, head = both()
    print("reference:", head.get("SURVEY"), head.get("REGION"), head.get("DATE-OBS"))
    curves = []
    for name, (z, f, c, pairs, now, res), mags in (("photo", photo, stars[:, 2]), ("reference", ref, stars[:, 3])):
        curve, spread, n = depth(f, pairs, mags)
        curves.append(curve)
        near = np.hypot(*now[pairs[:, 0]].T)
        close = near < 300
        print(name, "tied by", len(pairs), "stars, rms east and north", repr(res.std(0).round(3)), "| within 5 arcminutes:", close.sum(), res[close].std(0).round(3), "mean", res[close].mean(0).round(3), "| faintest", mags[pairs[:, 1]].max().round(1), "| magnitudes agree within", round(spread, 2), "for", n)
    if sys.argv[1:] == ["distance"]:  # only after the table is committed
        rms = max(0.5, float(np.sqrt((photo[5].std(0) ** 2).mean())))
        new = next(r for r in csv.DictReader(open("hunts/2026-12-sn-1981a/photo-1981-10-27.csv", encoding="utf8")) if r["new"] == "True")
        e, n = (plane(np.array([float(new["ra"])]), np.array([float(new["dec"])])) - plane(np.array([DOT[0]]), np.array([DOT[1]])))[0]
        print("from the dot to the brightest new thing:", repr(float(np.hypot(e, n))), "arcseconds; limit", repr(3.03 * float(np.hypot(2.0, rms))), "error of the photo", repr(rms))
    if sys.argv[1:] != ["measure"]:
        return
    pz, pf, _, _, pnow, _ = photo
    _, rf, _, _, rnow, _ = ref
    rows = []
    for k in np.where(np.hypot(*pnow.T) < WIDE)[0]:
        d = np.hypot(*(rnow - pnow[k]).T)
        i = d.argmin()
        mag, there = float(curves[0](pf[k, 2])), float(curves[1](rf[i, 2])) if d[i] < SAME else None
        a, dd = back(*pnow[k])
        rows.append(dict(ra=round(a, 6), dec=round(dd, 6), height=round(float(pf[k, 2]), 2), photo_mag=round(mag, 2), reference_mag="" if there is None else round(there, 2), new=there is None or there - mag >= FAINTER))
    rows.sort(key=lambda r: -r["height"])
    for r in rows:
        print("  ", *r.values())
    new = [r for r in rows if r["new"]]
    print("the brightest new thing:", new[0] if new else "none")
    with Path("hunts/2026-12-sn-1981a/photo-1981-10-27.csv").open("w", newline="", encoding="utf8") as out:
        w = csv.DictWriter(out, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
