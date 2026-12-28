"""Hunt 2, the look at one plate: is there something at the place of the supernova that older plates do not show?

The plate and a few plates of the same camera, from other years, are laid on each other star by star. The older plate is
turned into what the new one should look like, and the rest is measured in units of the noise at that level of brightness.
"""
import base64
import gzip
import io

import numpy as np

from . import api

PIXEL = 1.44  # arcseconds in every cutout
BOX = 835
EDGE = 40


def cutout(plate: dict, ra: float, dec: float) -> np.ndarray:
    """20 arcminutes of a plate, sky low and stars high. x grows to the west and y to the north."""
    from astropy.io import fits

    answer = api.ask("cutout", plate_id=plate["plate"], solution_number=plate["solution"], center_ra_deg=round(ra, 5), center_dec_deg=round(dec, 5))
    page = fits.open(io.BytesIO(gzip.decompress(base64.b64decode(answer))))[0]
    a = page.data.astype(float)
    if page.header["CD1_1" if "CD1_1" in page.header else "CDELT1"] > 0:
        a = a[:, ::-1]
    return a


def images(a: np.ndarray, strong: float = 6) -> np.ndarray:
    """x, y, light and size in pixels of the clear images."""
    from scipy import ndimage

    soft = ndimage.gaussian_filter(a - np.median(a), 2)
    soft -= ndimage.median_filter(soft[::8, ::8], 15).repeat(8, 0).repeat(8, 1)[: a.shape[0], : a.shape[1]]
    noise = 1.4826 * np.median(np.abs(soft - np.median(soft)))
    spots, n = ndimage.label(soft > strong * noise)
    if not n:
        return np.zeros((0, 4))
    which = np.arange(1, n + 1)
    area = ndimage.sum(np.ones_like(a), spots, which)
    y, x = np.array(ndimage.center_of_mass(np.clip(soft, 0, None), spots, which)).T
    light = ndimage.sum(soft, spots, which)
    keep = (area > 12) & (area < 20000)
    return np.column_stack([x, y, light, np.sqrt(area / np.pi) * 2])[keep]


def shift(p: np.ndarray, r: np.ndarray, most: float = 60) -> tuple[np.ndarray, int, float]:
    """Pixels to move r onto p: the move shared by most pairs of images. Then how many agree, and how well."""
    if len(p) < 4 or len(r) < 4:
        return np.zeros(2), 0, np.inf
    a, b = p[np.argsort(-p[:, 2])][:120, :2], r[np.argsort(-r[:, 2])][:120, :2]
    move = (a[:, None] - b[None]).reshape(-1, 2)
    move = move[np.hypot(*move.T) < most]
    if len(move) < 4:
        return np.zeros(2), 0, np.inf
    votes = (np.hypot(move[:, None, 0] - move[None, :, 0], move[:, None, 1] - move[None, :, 1]) < 5).sum(1)
    best = move[np.argmax(votes)]
    for _ in range(3):
        close = move[np.hypot(*(move - best).T) < 5]
        best = np.median(close, axis=0)
    left = np.hypot(*(close - best).T)
    return best, len(close), float(np.median(left) * PIXEL)


def blur(a: np.ndarray, stars: np.ndarray) -> float:
    """Typical size of the small images of a plate, in pixels (sigma)."""
    small = np.sort(stars[:, 3])[: max(3, len(stars) // 2)]
    return float(np.median(small) / 2.6) if len(small) else 3.0


def rest(p: np.ndarray, r: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """How much brighter p is than r says it should be: in units of the noise at that brightness, and as it is. Then p, made even."""
    from scipy import ndimage

    sp, sr = images(p), images(r)
    move, stars, scatter = shift(sp, sr)
    info = {"stars": stars, "scatter": round(scatter, 1)}
    if stars < 6 or scatter > 6:
        return p, p, p, info | {"fits": False}
    moved = ndimage.shift(r, move[::-1], order=1, mode="constant", cval=np.nan)
    hole = ~np.isfinite(moved)
    moved[hole] = np.nanmedian(moved)
    bp, br = blur(p, sp), blur(r, sr)
    wide = max(bp, br, 2.0)
    even = lambda a, b: ndimage.gaussian_filter(a, np.sqrt(max(wide**2 - b**2, 0) + (0.6 * wide) ** 2))
    a, b = even(p, bp), even(moved, br)
    flat = lambda x: x - ndimage.gaussian_filter(ndimage.median_filter(x[::10, ::10], 21), 3).repeat(10, 0).repeat(10, 1)[: x.shape[0], : x.shape[1]]
    a, b = flat(a), flat(b)
    # The brightness of p for every brightness of r, from the whole field: it is a curve, not a line, because glass burns
    order = np.argsort(b, axis=None)
    parts = np.array_split(order, 60)
    level = np.array([np.median(b.flat[i]) for i in parts])
    mid = np.maximum.accumulate([np.median(a.flat[i]) for i in parts])
    # the brightest pixels are few: split the last part again
    last = np.array_split(parts[-1], 12)
    level = np.r_[level[:-1], [np.median(b.flat[i]) for i in last]]
    mid = np.maximum.accumulate(np.r_[mid[:-1], [np.median(a.flat[i]) for i in last]])
    level = np.maximum.accumulate(level) + np.arange(len(level)) * 1e-9
    d = a - np.interp(b, level, mid)
    wide_noise = [1.4826 * np.median(np.abs(d.flat[i])) for i in parts[:-1]] + [1.4826 * np.median(np.abs(d.flat[i])) for i in last]
    noise = np.interp(b, level, np.maximum.accumulate(np.maximum(wide_noise, 1e-6)))
    z = d / noise
    z[hole] = d[hole] = np.nan
    return z, d, a, info | {"fits": True, "sigma": round(wide, 1)}


def score(z: np.ndarray, x: float, y: float, reach: float) -> tuple[float, float, bool]:
    """The highest point within reach pixels of a place, how far it is in arcseconds, and if it is a peak and not a slope."""
    r = int(np.ceil(reach))
    x0, y0 = int(round(x)), int(round(y))
    if min(x0, y0) - r < 0 or max(x0, y0) + r >= BOX:
        return np.nan, np.nan, False
    yy, xx = np.mgrid[y0 - r: y0 + r + 1, x0 - r: x0 + r + 1]
    part = np.where(np.hypot(xx - x, yy - y) <= reach, z[y0 - r: y0 + r + 1, x0 - r: x0 + r + 1], np.nan)
    if not np.isfinite(part).any():
        return np.nan, np.nan, False
    k = np.nanargmax(part)
    y1, x1 = yy.flat[k], xx.flat[k]
    around = z[max(y1 - 4, 0): y1 + 5, max(x1 - 4, 0): x1 + 5]
    return float(np.nanmax(part)), float(np.hypot(x1 - x, y1 - y) * PIXEL), bool(np.nanmax(part) >= np.nanmax(around))


def response(even: np.ndarray, stars: np.ndarray, place: np.ndarray, mag: float) -> float:
    """How high a star of this magnitude stands on this plate, from the catalogue stars of the field."""
    high, mags = [], []
    for x, y, _, m in stars:
        lonely = np.sum((np.hypot(stars[:, 0] - x, stars[:, 1] - y) < 25) & (stars[:, 3] < m + 1.5)) == 1
        v = score(even, x + place[0], y + place[1], 4)[0]
        if lonely and np.isfinite(v):
            high.append(v)
            mags.append(m)
    if len(mags) < 5:
        return np.nan
    order = np.argsort(np.abs(np.array(mags) - mag))[:9]
    return float(np.median(np.array(high)[order]))


def plant(p: np.ndarray, place: np.ndarray, stars: np.ndarray, which: int, spot: np.ndarray) -> np.ndarray:
    """Copies a real star of the plate, with its dark sky taken off, to another place of the same plate."""
    half = 22
    x, y = np.round(stars[which, :2] + place).astype(int)
    u, v = np.round(spot).astype(int)
    stamp = p[y - half: y + half + 1, x - half: x + half + 1]
    yy, xx = np.mgrid[-half: half + 1, -half: half + 1]
    far = np.hypot(xx, yy)
    stamp = np.where(far < half - 2, stamp - np.median(stamp[far > half - 6]), 0)
    out = p.copy()
    out[v - half: v + half + 1, u - half: u + half + 1] += stamp
    return np.minimum(out, np.nanmax(p))


def sky(ra: float, dec: float, faintest: float = 99) -> np.ndarray:
    """x, y, brightness and magnitude of the catalogue stars of the field, where a perfect plate would have them."""
    out = []
    for e in api.table(api.ask("querycat", refcat="apass", ra_deg=float(ra), dec_deg=float(dec), radius_arcsec=800)):
        if not e["stdmag"] or float(e["stdmag"]) > min(faintest, 90):
            continue
        a, d, a0, d0 = np.radians([float(e["ra_deg"]), float(e["dec_deg"]), ra, dec])
        c = np.sin(d0) * np.sin(d) + np.cos(d0) * np.cos(d) * np.cos(a - a0)
        east = np.degrees(np.cos(d) * np.sin(a - a0) / c) * 3600
        north = np.degrees((np.cos(d0) * np.sin(d) - np.sin(d0) * np.cos(d) * np.cos(a - a0)) / c) * 3600
        x, y = (BOX - 1) / 2 - east / PIXEL, (BOX - 1) / 2 + north / PIXEL
        if 0 < x < BOX and 0 < y < BOX:
            out.append([x, y, 10 ** (-0.4 * float(e["stdmag"])), float(e["stdmag"])])
    return np.array(out).reshape(-1, 4)


def anchor(p: np.ndarray, plate: dict, ra: float, dec: float) -> tuple[np.ndarray, int, float]:
    """The archive can place a cutout wrongly. This says how many pixels the plate is off, by the catalogue stars it should show."""
    return shift(images(p), sky(ra, dec, plate["limit"] + 0.5))


def compare(plate: dict, olds: list[dict], ra: float, dec: float, reach: float, mag: float, planted: int | None = None) -> dict:
    """The plate against each older one. The score is the median, so one bad old plate cannot make or hide anything."""
    p = cutout(plate, ra, dec)
    place, tied, scatter = anchor(p, plate, ra, dec)
    if tied < 6 or scatter > 6:
        return {"fits": False, "why": "the plate cannot be tied to the catalogue", "tied": tied}
    middle = (BOX - 1) / 2
    stars = sky(ra, dec, plate["limit"] + 0.5)
    if planted is not None:
        p = plant(p, place, stars, planted, place + middle)
    maps, plain, infos = [], [], []
    for o in olds:
        z, d, even, info = rest(p, cutout(o, ra, dec))
        infos.append(info | {"plate": o["plate"]})
        if info["fits"]:
            maps.append(z)
            tall = response(even, stars, place, mag)  # the two are smoothed alike, so each old plate has its own scale
            plain.append(d / tall)
    if len(maps) < 2:
        return {"fits": False, "why": "fewer than 2 other plates fit", "tied": tied, "olds": infos}
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the corners that no old plate covers
        z, d = np.nanmedian(maps, axis=0), np.nanmedian(plain, axis=0)
    part, _, top = score(d, middle + place[0], middle + place[1], reach / PIXEL)
    mine, off, peak = score(z, middle + place[0], middle + place[1], reach / PIXEL)
    # The same question at 400 places of the same plate, at least an arcminute away
    dice = np.random.default_rng(1895)
    spots = dice.uniform(EDGE, BOX - EDGE, (1200, 2))
    spots = spots[np.hypot(*(spots - middle).T) > 60 / PIXEL][:400]
    others = np.array([score(z, x, y, reach / PIXEL)[0] for x, y in spots])
    others = others[np.isfinite(others)]
    return {"fits": True, "place": place, "tied": tied, "moved": round(float(np.hypot(*place) * PIXEL), 1), "score": round(mine, 1), "off": round(off, 1), "peak": peak, "part": round(part, 3), "part_peak": top, "neighbours": len(others), "higher": int((others >= mine).sum()),
            "false5": int((others >= 5).sum()), "used": len(maps), "olds": infos, "map": z, "gain": d, "picture": p}
