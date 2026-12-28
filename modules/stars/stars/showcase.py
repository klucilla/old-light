"""Builds the light files of the other examples of the page: a film of real plates and a colour photo of the same sky.

    uv run --group build python -X utf8 -m stars.showcase [name]
"""
import base64
import gzip
import io
import json
import sys
import urllib.parse

import numpy as np

from . import api, curve
from .build import OUT, RAW, day, keep, years

SCALE = 1.4371  # arcseconds in one pixel of a plate picture, the same for every plate
HIPS = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits?"

# `view`: arcminutes of sky across a plate picture. `sky`: the survey of the colour photo. `sharp`: the plate the others are moved to match
FILMS = {
    "supernova-1987a": dict(
        ra=83.86662, dec=-69.26974, view=18, sky="CDS/P/Skymapper-color-IRG", sharp="b71427",
        plates="b40901 b63894 b71427 dsb2141 dsb2159 dsb2180 dsb2197 dsb2209 dsb2264 dsb2378 dsb2455 dsb2546 dsb2709 dsb2841 dsb2895"),
    "su-tauri": dict(
        ra=87.26554, dec=19.07275, view=13, sky="CDS/P/PanSTARRS/DR1/color-i-r-g", sharp="mf13651",
        plates="mf11354 mf13651 mf13878 b53821 b53910 mf14801 mf14892 mf14974 mf15040 mc25313 mf15253 mf15332 mf16078 mf16201 ma2658 mf16492"),
    "chi-cygni": dict(
        ra=297.64132, dec=32.91406, view=15, sky="CDS/P/DSS2/color", sharp="dnb3741",
        plates="dnb3540 dnb3601 dnb3634 dnb3682 dnb3706 dnb3741 dnb3843 dnb4088 dnb4129 dnb4197 dnb4247 dnb4320 dnb4366 dnb4452 dnb4685 dnb4719"),
    "fu-orionis": dict(
        ra=86.34265, dec=9.07018, view=11, sky="CDS/P/PanSTARRS/DR1/color-i-r-g", sharp="mc18198",
        plates="mc12493 mc18198 mf11375 b60297 rh6957 b61586 rl1194 rl1227 b61718 rl1476 mf24183 rl1671 a20622 j1415 mc37794 mc40064"),
    "supernova-1979c": dict(
        ra=185.7288, dec=15.8223, view=11, sky="CDS/P/SDSS9/color", sharp="mc40124", square=24,
        plates="mc36307 mc38395 mc40124 mc40555"),
}


def exposures(film: dict) -> dict[str, tuple[int, str]]:
    """Plate name, as in PLATES: number of its sky solution, and the date."""
    out: dict[str, tuple[int, str]] = {}
    for r in api.table(api.ask("queryexps", ra_deg=film["ra"], dec_deg=film["dec"])):
        name = f"{r['series']}{int(r['platenum'])}"
        if int(r["solnum"]) >= 0 and name not in out:
            out[name] = (int(r["solnum"]), r["expdate"][:10])
    return out


def scan(film: dict, name: str, solution: int) -> np.ndarray:
    from astropy.io import fits

    series = name.rstrip("0123456789")
    answer = api.ask("cutout", plate_id=f"{series}{int(name[len(series):]):05d}", solution_number=solution,
                     center_ra_deg=film["ra"], center_dec_deg=film["dec"])
    return fits.open(io.BytesIO(gzip.decompress(base64.b64decode(answer))))[0].data.astype(float)[::-1]


def levels(a: np.ndarray) -> tuple[float, float]:
    sky = float(np.nanmedian(a))
    return sky, 1.4826 * float(np.nanmedian(np.abs(a - sky)))


def moved(a: np.ndarray, to: np.ndarray) -> tuple[np.ndarray, tuple[int, int]]:
    """Slides one plate over the other until the stars match. The star of the film is hidden, so it plays no part."""
    from scipy.ndimage import gaussian_filter

    def stars(x):
        sky, noise = levels(x)
        x = np.clip(gaussian_filter(np.nan_to_num(x, nan=sky) - sky, 3), 0, None)
        x = np.sqrt(np.clip(x - 0.4 * noise, 0, None))
        n = len(x)
        y, z = np.mgrid[:n, : x.shape[1]] - n / 2
        x[np.hypot(y, z) < 60] = 0
        return x - x.mean()

    n = min(a.shape[0], to.shape[0], a.shape[1], to.shape[1])
    match = np.fft.irfft2(np.fft.rfft2(stars(to[:n, :n])) * np.conj(np.fft.rfft2(stars(a[:n, :n]))), (n, n))
    r = 60
    near = np.roll(match, (r, r), (0, 1))[: 2 * r + 1, : 2 * r + 1]
    dy, dx = (int(v) - r for v in np.unravel_index(np.argmax(near), near.shape))
    sky, _ = levels(a)
    out = np.roll(np.nan_to_num(a, nan=sky), (dy, dx), (0, 1))
    if dy: out[slice(0, dy) if dy > 0 else slice(dy, None)] = sky
    if dx: out[:, slice(0, dx) if dx > 0 else slice(dx, None)] = sky
    return out, (dx, dy)


def fitted(a: np.ndarray, to: np.ndarray, view: float) -> tuple[np.ndarray, float, int]:
    """Lays one plate on another by the stars around the galaxy, to a fraction of a pixel: shift, turn and scale."""
    from scipy.ndimage import affine_transform

    from .before import images

    def stars(x):
        found = images(np.nan_to_num(x, nan=np.nanmedian(x)))[:, :2]
        far = np.hypot(*(found - np.array(x.shape[::-1]) / 2).T) * SCALE / 60
        return found[(far > 2.7) & (far < view)]  # the arms and the supernova play no part

    p, q = stars(a), stars(to)
    turn, move = np.eye(2), np.zeros(2)
    for reach in (12, 8, 5, 3, 2, 2):
        d = np.linalg.norm((q @ turn + move)[:, None] - p[None], axis=2)
        i = np.flatnonzero((d.min(1) < reach) & (d.argmin(0)[d.argmin(1)] == np.arange(len(q))))
        j = d[i].argmin(1)
        # x' = a x - b y + c and y' = b x + a y + d
        x, y, one, no = q[i, 0], q[i, 1], np.ones(len(i)), np.zeros(len(i))
        c = np.linalg.lstsq(np.r_[np.c_[x, -y, one, no], np.c_[y, x, no, one]], np.r_[p[j, 0], p[j, 1]], rcond=None)[0]
        turn, move = np.array([[c[0], c[1]], [-c[1], c[0]]]), c[2:]
    off = np.linalg.norm(q[i] @ turn + move - p[j], axis=1)
    sky, _ = levels(a)
    out = affine_transform(np.nan_to_num(a, nan=sky), turn[::-1, ::-1].T, move[::-1], output_shape=to.shape, order=3, cval=sky)
    return out, float(np.sqrt((off**2).mean()) * SCALE), len(i)


def picture(a: np.ndarray, view: float, size: int = 760):
    """The plate on a light table. The contrast comes from the other stars, so a bright one does not dim the rest."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter

    half = int(view * 60 / SCALE / 2)
    c = len(a) // 2
    a = gaussian_filter(a[c - half : c + half, c - half : c + half], 0.7)
    sky, noise = levels(a)
    y, x = np.mgrid[: 2 * half, : 2 * half] - half
    top = np.percentile(a[np.hypot(x, y) > 60], 99.6)
    dark = np.clip((a - sky - 0.5 * noise) / max(0.85 * (top - sky), 7 * noise), 0, 1) ** 0.8
    return Image.fromarray(np.uint8(255 - 245 * dark)).resize((size, size), Image.LANCZOS)


def even(a: np.ndarray, view: float, size: int = 900):
    """A galaxy on a light table. Every plate gets the contrast that makes the arms equally dark, so that only what is new stands out."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter

    half = int(view * 60 / SCALE / 2)
    c = len(a) // 2
    a = a[c - half : c + half, c - half : c + half]
    y, x = (np.mgrid[: 2 * half, : 2 * half] - half) * SCALE / 60
    far = np.hypot(x, y)
    sky, noise = levels(a[far > 3.6])
    arms = np.median(a[(far > 0.5) & (far < 1.6)]) - sky
    a = gaussian_filter(a, float(np.clip(noise / arms / 1.6, 0.7, 1.5)))
    top = min(4.5 * arms, 0.6 * (a[far < 0.15].max() - sky))  # the heart of the galaxy is black on every plate
    dark = np.clip((a - sky) / top, 0, 1) ** 0.85
    return Image.fromarray(np.uint8(250 - 240 * dark)).resize((size, size), Image.LANCZOS)


def brightness(film: dict) -> dict[str, float]:
    """The star measured on each plate. A plate that does not show it gives the faintest star it could show."""
    near = [e for e in api.catalog(film["ra"], film["dec"]) if e["stdmag"] and float(e["stdmag"]) < 90]
    best = max(near, key=lambda e: int(e["num_matches"] or 0))
    out: dict[str, float] = {}
    for r in api.lightcurve(best):
        value = r["magcal_magdep"] or r["limiting_mag_local"]
        if value and r["plate_number"]:
            out.setdefault(f"{r['series']}{int(r['plate_number'])}", (round(float(value), 1), not r["magcal_magdep"]))
    return out


def build(name: str) -> None:
    from PIL import Image

    film, folder = FILMS[name], OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    found = exposures(film)
    names = film["plates"].split()
    scans = dict(zip(names, api.many([lambda p=p: scan(film, p, found[p][0]) for p in names])))
    measured = {} if name.startswith("supernova") else brightness(film)
    frames = []
    for p in sorted(names, key=lambda p: found[p][1]):
        a, *shift = (fitted if "square" in film else moved)(scans[p], scans[film["sharp"]], *([film["view"]] if "square" in film else []))
        (even if "square" in film else picture)(a, film["view"]).save(folder / f"{p}.webp", quality=52, method=6)
        mag, missing = measured.get(p, (None, None))
        frames.append({"id": p, "day": found[p][1], **({"mag": mag} if mag is not None else {}), **({"missing": True} if missing else {})})
        print(p, found[p][1], mag, "missing" if missing else "", "moved", shift)
    wide = film.get("square", film["view"] * 1.9)
    across, down = (2200, 2200) if "square" in film else (1600, 1000)
    url = HIPS + urllib.parse.urlencode({
        "hips": film["sky"], "width": across, "height": down, "fov": round(wide / 60, 4), "projection": "TAN", "coordsys": "icrs",
        "ra": film["ra"], "dec": film["dec"], "format": "jpg"})
    photo = retouch(name, np.asarray(Image.open(io.BytesIO(keep(f"sky/{name}.jpg", url))).convert("RGB")).astype(float))
    Image.fromarray(np.uint8(photo)).save(folder / "sky.webp", quality=62, method=6)
    data = {"view": film["view"], "sky": round(wide, 3), "plates": frames}
    if name == "supernova-1987a":
        hubble(folder)
    (folder / "film.json").write_text(json.dumps(data, separators=(",", ":")) + "\n", "utf8")
    print(name, f"{sum(f.stat().st_size for f in folder.iterdir()) / 1024:.0f} KB")


def retouch(name: str, a: np.ndarray) -> np.ndarray:
    """Two photos have flaws where the star was too bright for the detector. The page says that we covered them."""
    from scipy.ndimage import gaussian_filter

    y, x = np.mgrid[: a.shape[0], : a.shape[1]]
    if name == "su-tauri":  # the star and the marks around it, painted as empty sky. The scene draws its light back
        spot = (np.hypot((x - 768) / 46, (y - 489) / 13) < 1) | (np.hypot((x - 801) / 21, (y - 503) / 19) < 1)
        mask = gaussian_filter(spot.astype(float), 2.5)[..., None]
        around = a[430:570, 700:900].reshape(-1, 3)
        empty = np.median(around, 0) + np.random.default_rng(1).normal(0, 3, a.shape)
        return np.clip(a * (1 - mask) + empty * mask, 0, 255)
    if name == "fu-orionis":  # a black hole in the middle of the star, painted white
        mask = gaussian_filter((np.hypot(x - 797, y - 500) < 11).astype(float), 2.5)[..., None]
        return a * (1 - mask) + np.array([255, 246, 228]) * mask
    return a


def hubble(folder) -> None:
    """Two Hubble photos of the same place, cut around the ring. https://esahubble.org/images/heic1704a/ and heic0704a"""
    from PIL import Image

    large = "https://cdn.esahubble.org/archives/images/large/"
    a = Image.open(io.BytesIO(keep("sky/heic1704a.jpg", large + "heic1704a.jpg"))).convert("RGB")
    a.resize((1500, 1646), Image.LANCZOS).save(folder / "hubble.webp", quality=66, method=6)
    b = Image.open(io.BytesIO(keep("sky/heic0704a.jpg", large + "heic0704a.jpg"))).convert("RGB")
    b.save(folder / "ring.webp", quality=82, method=6)


if __name__ == "__main__":
    for n in sys.argv[1:] or FILMS:
        build(n)
