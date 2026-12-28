"""Draws the light files of the known cases in the parade: one folder per example in site/public/data/witness/.

    uv run python -m witness.examples            # all of them
    uv run python -m witness.examples sn-2008d   # only one

sn-1895b      four Harvard plates of 1895 on one brightness scale, and the same sky today
abell-370     one Hubble photo of 2010 with the same explosion three times, the same place five years later, and what changed
sn-2008d      every X-ray photon that Swift counted in the ten minutes after the flash, and the galaxy
sn-1996cr     the Circinus galaxy in 1999 and in 2025
sn-2020cxd    the film of TESS, 37 steps of 3 hours, over a photo of the galaxy, and a Harvard plate of 1935

Every map has north up and east to the left. Downloads stay in raw/examples/, which git ignores.
"""
import base64
import gzip
import io
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings
import zipfile
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, maximum_filter, shift
from scipy.optimize import minimize

from witness import tess

RAW = Path(__file__).parents[1] / "raw" / "examples"
OUT = Path(__file__).parents[3] / "site/public/data/witness"
AGENT = {"User-Agent": "Mozilla/5.0 (research script)"}
PLATES = "https://api.starglass.cfa.harvard.edu/public/dasch/dr7/cutout"
HUBBLE = "https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:HST/product/"
SWIFT = "https://heasarc.gsfc.nasa.gov/FTP/swift/data/obs/2008_01"
LEGACY = "https://www.legacysurvey.org/viewer/cutout.jpg"


def get(name: str, url: str, body: dict | None = None) -> Path:
    path = RAW / name
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        head = AGENT | ({"Content-Type": "application/json"} if body else {})
        for n in range(6):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode() if body else None, head), timeout=300) as r:
                    data = r.read()
                break
            except (urllib.error.URLError, TimeoutError):
                if n == 5:
                    raise
                time.sleep(4 * 2**n)
        part = path.with_suffix(".part")
        part.write_bytes(data)
        part.replace(path)
    return path


class Map:
    """A flat map of the sky, `step` arcseconds per pixel, with the point (ra, dec) in the middle."""

    def __init__(self, ra: float, dec: float, step: float, w: int, h: int):
        self.step, self.w, self.h = step, w, h
        self.wcs = WCS(naxis=2)
        self.wcs.wcs.ctype, self.wcs.wcs.crval, self.wcs.wcs.crpix = ["RA---TAN", "DEC--TAN"], [ra, dec], [w / 2 + 0.5, h / 2 + 0.5]
        self.wcs.wcs.cdelt = [-step / 3600, -step / 3600]  # rows go down, so north is already up
        j, i = np.mgrid[:h, :w]
        self.sky = self.wcs.all_pix2world(i, j, 0)

    def load(self, hdu, blank: bool = True) -> np.ndarray:
        """NaN where there is no photo."""
        image = hdu.data.astype("f8")
        own = WCS(hdu.header)
        x, y = own.all_world2pix(*self.sky, 0)
        ratio = self.step / (abs(np.linalg.det(own.pixel_scale_matrix)) ** 0.5 * 3600)
        hole = ~np.isfinite(image) | (blank & (image == 0))
        image = np.where(hole, 0, image)
        if ratio > 1.3:
            image = gaussian_filter(image, ratio * 0.4)
        out = map_coordinates(image, [y, x], order=1, cval=np.nan)
        return np.where(map_coordinates(hole.astype("f4"), [y, x], order=0, cval=1) > 0.5, np.nan, out)

    def spot(self, ra: float, dec: float) -> tuple[float, float]:
        x, y = self.wcs.all_world2pix(ra, dec, 0)
        return round(float(x), 1), round(float(y), 1)


def hubble(name: str, grid: Map) -> np.ndarray:
    kind = "drz" if "wfpc2" in name else "drc"
    with fits.open(get(f"{name}_{kind}.fits", f"{HUBBLE}{name}_{kind}.fits")) as f:
        photo = grid.load(f["SCI"])
        if "wfpc2" in name:  # the rim of each old detector got too little light: only grain is left there
            weight = gaussian_filter(np.nan_to_num(grid.load(f["WHT"])), 0.8 / grid.step)
            photo[weight < 0.45 * np.median(weight[weight > 0])] = np.nan
    return photo


def noise(a: np.ndarray) -> tuple[float, float]:
    """The empty sky and its grain."""
    v = a[np.isfinite(a)]
    for _ in range(6):
        middle, wide = np.median(v), 1.4826 * np.median(np.abs(v - np.median(v)))
        v = v[v < middle + 3 * wide]
    return float(middle), float(wide)


def curve(a: np.ndarray, knee: float, top: float) -> np.ndarray:
    return np.clip(np.arcsinh(np.maximum(np.nan_to_num(a), 0) / knee) / np.arcsinh(top / knee), 0, 1)


def edge(a: np.ndarray, width: int) -> np.ndarray:
    """Fades to nothing where the photo ends."""
    return np.clip(distance_transform_edt(np.pad(np.isfinite(a), 1))[1:-1, 1:-1] / width, 0, 1)


def negative(light: np.ndarray) -> Image.Image:
    return Image.fromarray((255 * (1 - 0.94 * light)).round().astype("u1"))


def save(image: Image.Image, example: str, name: str, quality: int = 82) -> None:
    path = OUT / example / f"{name}.webp"
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, quality=quality, method=6)


def legacy(name: str, ra: float, dec: float, step: float, size: int, layer: str) -> Image.Image:
    query = urllib.parse.urlencode({"ra": ra, "dec": dec, "layer": layer, "pixscale": step, "size": size})
    return Image.open(get(name, f"{LEGACY}?{query}")).convert("RGB")


# ---- 1895 ----
NGC5253 = 204.98323, -31.64011
JULY = {"b13524": "4 June", "b13965": "8 July", "b14018": "10 July", "b14072": "11 July"}


def brightness(a: np.ndarray, y: int, x: int, k: int = 7) -> float:
    ring = np.r_[a[y - 14 : y - 9, x - 14 : x + 15].ravel(), a[y + 10 : y + 15, x - 14 : x + 15].ravel()]
    return float((a[y - k : y + k + 1, x - k : x + k + 1] - np.median(ring)).sum())


def plates() -> tuple[Map, dict[str, np.ndarray], float]:
    """The four plates on the brightness scale of the first one, by the same nine stars. Also the peak of the third brightest."""
    grid = Map(*NGC5253, 1.5, 800, 800)
    found = {}
    for name in JULY:
        path = get(f"plate-{name}.json", PLATES, {"plate_id": name, "solution_number": 0, "center_ra_deg": NGC5253[0], "center_dec_deg": NGC5253[1]})
        with fits.open(io.BytesIO(gzip.decompress(base64.b64decode(json.loads(path.read_text()))))) as f:
            a = grid.load(f[0], blank=False)
        found[name] = np.nan_to_num(a - np.nanmedian(a))
    first = gaussian_filter(found["b13524"], 2)
    _, grain = noise(first)
    y, x = np.where((first == maximum_filter(first, 25)) & (first > 8 * grain))
    stars = sorted(((first[j, i], j, i) for j, i in zip(y, x) if 100 < j < 700 and 100 < i < 700 and np.hypot(j - 400, i - 400) > 45), reverse=True)[:25]
    base = np.array([brightness(first, j, i) for _, j, i in stars])
    for name, a in found.items():
        light = gaussian_filter(a, 2)
        found[name] = a / np.median(np.array([brightness(light, j, i) for _, j, i in stars]) / base)
    return grid, found, float(stars[2][0])


def new_star(grid: Map, found: dict[str, np.ndarray]) -> dict[str, tuple[float, float, float]]:
    """Light that was not there on 4 June: arcseconds east and north of the middle of the galaxy, and how many times the grain."""
    first, answer = gaussian_filter(found["b13524"], 2), {}
    for name in list(found)[1:]:
        extra = gaussian_filter(gaussian_filter(found[name], 2) - first, 1)
        near = extra[360:440, 360:440]
        y, x = np.unravel_index(near.argmax(), near.shape)
        answer[name] = ((39.5 - x) * grid.step, (39.5 - y) * grid.step, float(near.max() / noise(extra)[1]))
    return answer


def sn_1895b() -> None:
    grid, found, star = plates()
    for name, (e, n, high) in new_star(grid, found).items():
        print(JULY[name], f"new light {e:.0f} arcsec east, {n:.0f} north, {high:.0f} times the grain")
    for name, a in found.items():
        soft = gaussian_filter(a, 1.0)
        save(negative(curve(soft - 1.2 * noise(soft)[1], star * 0.35, star * 1.6) * edge(a, 30)), "sn-1895b", name, 74)
    save(legacy("ngc-5253.jpg", *NGC5253, 0.8, 1500, "ls-dr10"), "sn-1895b", "today", 80)


# ---- three images of one explosion ----
CLUSTER, LENS = (39.9713, -1.5800), (39.98037, -1.56431)
F2010, F2015 = "hst_11591_22_acs_wfc_f814w_jb5m22", "hst_14038_b1_acs_wfc_f814w_jcszb1"
AROUND_LENS = Map(*LENS, 0.03, 600, 360)
RED_GREEN_BLUE = (F2015, "hst_14038_a1_acs_wfc_f606w_jcsza1", "hst_14038_b1_acs_wfc_f435w_jcszb1")


def what_changed() -> tuple[np.ndarray, np.ndarray]:
    """The 2010 photo minus the 2015 one, around the galaxy that bends the light, in times its own grain. The second
    photo is moved, and made a little brighter, until the galaxy itself cancels: only its inner arcsecond is used."""
    a, b = (gaussian_filter(q - np.median(q), 1.6) for q in (np.nan_to_num(hubble(f, AROUND_LENS)) for f in (F2010, F2015)))
    j, i = np.mgrid[: AROUND_LENS.h, : AROUND_LENS.w]
    middle = np.hypot(j - (AROUND_LENS.h - 1) / 2, i - (AROUND_LENS.w - 1) / 2) * AROUND_LENS.step
    left = lambda q: float((((a - q[2] * shift(b, q[:2], order=3))[middle < 1]) ** 2).sum())  # noqa: E731
    tries = [minimize(left, (y, x, 1.0), method="Nelder-Mead", options={"xatol": 0.005, "fatol": 1e-9}) for y in (-1, 1) for x in (-1, 1)]
    dy, dx, gain = min(tries, key=lambda t: t.fun).x
    gone = a - gain * shift(b, (dy, dx), order=3)
    sky, grain = noise(gone)
    return (gone - sky) / grain, middle


def three_images() -> list[tuple[float, float, float]]:
    """The three brightest things that were in the 2010 photo and not in the 2015 one, away from the middle of the galaxy."""
    gone, middle = what_changed()
    j, i = np.mgrid[: AROUND_LENS.h, : AROUND_LENS.w]
    left, answer = np.where((middle > 1) & (middle < 3), gone, 0), []
    for _ in range(3):
        y, x = np.unravel_index(left.argmax(), left.shape)
        answer.append((round(((AROUND_LENS.w - 1) / 2 - x) * AROUND_LENS.step, 2), round(((AROUND_LENS.h - 1) / 2 - y) * AROUND_LENS.step, 2), round(float(left[y, x]), 1)))
        left[np.hypot(j - y, i - x) < 12] = 0
    return answer


def abell_370() -> None:
    print("east, north, times the grain:", three_images())
    for name, grid, soft in (("wide", Map(*CLUSTER, 0.1, 2000, 1800), 0.5), ("close", Map(*LENS, 0.03, 1100, 700), 1.3)):
        bands = [hubble(f, grid) for f in RED_GREEN_BLUE]
        bands = [gaussian_filter(np.nan_to_num(b - noise(b)[0]), soft) * k for b, k in zip(bands, (1.0, 0.95, 3.9))]
        light = np.mean(bands, 0)
        bands = [light + 0.8 * (b - light) for b in bands]
        k = curve(light - noise(light)[1], 0.012, 1.2) / np.maximum(light, 1e-4)
        here = edge(hubble(RED_GREEN_BLUE[1], grid), 60)[..., None]
        save(Image.fromarray((255 * np.clip(np.stack(bands, -1) * k[..., None], 0, 1) * here).round().astype("u1")), "abell-370", f"{name}-new", 80)
        old = hubble(F2010, grid)
        light = gaussian_filter(np.nan_to_num(old - noise(old)[0]), soft)
        save(negative(curve(light - noise(light)[1], 0.012, 1.2) * edge(old, 60)), "abell-370", f"{name}-old", 78)
    gone, _ = what_changed()
    fade = np.clip((np.minimum(*np.mgrid[: AROUND_LENS.h, : AROUND_LENS.w]) - 8) / 30, 0, 1)
    fade = np.minimum(fade, fade[::-1, ::-1])
    save(negative(np.clip((gone - 0.8) / 11, 0, 1) ** 0.8 * fade), "abell-370", "gone", 80)


# ---- the flash ----
NGC2770, FLASH = (137.3900, 33.1300), (137.377917, 33.138639)


def photons(visit: str) -> tuple[dict[str, np.ndarray], fits.Header]:
    """Every X-ray that Swift counted in a visit: when, where and how much energy."""
    name = f"sw{visit}xpcw2po_cl.evt.gz"
    with fits.open(get(name, f"{SWIFT}/{visit}/xrt/event/{name}")) as f:
        e, h = f["EVENTS"].data, f["EVENTS"].header
        col = {h[k]: k[5:] for k in h if k.startswith("TTYPE")}
        i, j = col["X"], col["Y"]
        own = WCS(naxis=2)
        own.wcs.ctype = [h["TCTYP" + i], h["TCTYP" + j]]
        own.wcs.crval, own.wcs.crpix, own.wcs.cdelt = ([h[k + i], h[k + j]] for k in ("TCRVL", "TCRPX", "TCDLT"))
        ra, dec = own.all_pix2world(e["X"], e["Y"], 1)
        return {"t": e["TIME"] - h["TSTART"], "ra": ra, "dec": dec, "kev": e["PI"] * 0.01}, h


def at_flash(p: dict[str, np.ndarray], radius: float = 47) -> np.ndarray:
    return np.hypot((p["ra"] - FLASH[0]) * np.cos(np.radians(FLASH[1])), p["dec"] - FLASH[1]) * 3600 < radius


def sn_2008d() -> None:
    cos, days = np.cos(np.radians(NGC2770[1])), []
    for visit in ("00031081001", "00031081002"):
        p, h = photons(visit)
        east, north = (p["ra"] - NGC2770[0]) * cos * 3600, (p["dec"] - NGC2770[1]) * 3600
        use = (p["t"] < 600) & (np.abs(east) < 480) & (np.abs(north) < 300)
        days.append(sorted([round(float(v), 1) for v in row] for row in zip(p["t"][use], east[use], north[use], p["kev"][use])))
        print(visit, h["DATE-OBS"], round(h["EXPOSURE"]), "s,", at_flash(p).sum(), "photons at the spot,", (at_flash(p) & (p["t"] < 600)).sum(), "in the first 10 minutes")
    spot = [round((FLASH[0] - NGC2770[0]) * cos * 3600, 1), round((FLASH[1] - NGC2770[1]) * 3600, 1)]
    (OUT / "sn-2008d").mkdir(parents=True, exist_ok=True)
    (OUT / "sn-2008d" / "photons.json").write_text(json.dumps({"spot": spot, "before": days[0], "flash": days[1]}, separators=(",", ":")), encoding="utf8", newline="\n")
    galaxy = legacy("ngc-2770-06.jpg", *NGC2770, 0.6, 1700, "ls-dr9")
    save(galaxy, "sn-2008d", "new", 72)
    save(negative(np.clip((np.asarray(galaxy.convert("L"), "f8") - 40) / 190, 0, 1) ** 0.8), "sn-2008d", "old", 70)


# ---- hidden for years ----
CIRCINUS, HIDDEN = (213.2915, -65.3415), (213.291708, -65.345667)
F1999 = "hst_7273_01_wfpc2_pc_{}_u4im01"


def redness() -> tuple[float, float, int]:
    """April 1999, red light of hydrogen over yellow light: the dot at the radio position, the typical dot around it, and how many."""
    grid = Map(*HIDDEN, 0.05, 601, 601)
    red, yellow = (hubble(F1999.format(f), grid) for f in ("f656n", "f547m"))
    j, i = np.mgrid[:601, :601]

    def light(a: np.ndarray, y: int, x: int) -> float:
        far = np.hypot(i - x, j - y) * grid.step
        return float(np.nansum((a - np.nanmedian(a[(far > 0.5) & (far < 0.9)]))[far < 0.25]))

    soft = gaussian_filter(np.nan_to_num(red), 2)
    middle, grain = noise(soft)
    dots = [(y, x) for y, x in zip(*np.where((soft == maximum_filter(soft, 15)) & (soft > middle + 15 * grain))) if 30 < y < 570 and 30 < x < 570]
    ratio = {(y, x): light(red, y, x) / max(light(yellow, y, x), 1e-3) for y, x in dots}
    ours = min(ratio, key=lambda q: np.hypot(q[0] - 300, q[1] - 300))
    return ratio[ours], float(np.median(list(ratio.values()))), len(ratio)


def sn_1996cr() -> None:
    print("red over yellow: the dot, the typical one, how many", redness())
    grid = Map(*CIRCINUS, 0.08, 1800, 1200)
    red = hubble(F1999.format("f656n"), grid)
    print("spot", grid.spot(*HIDDEN))
    light = gaussian_filter(np.nan_to_num(red - noise(red)[0]), 0.7)
    top = np.nanpercentile(red, 99.9)
    save(negative(curve(light - noise(light)[1], top * 0.03, top) * edge(red, 4)), "sn-1996cr", "old", 74)
    r, b = (hubble(f"hst_17731_04_wfc3_uvis_{f}_ifgl04", grid) for f in ("f625w", "f475w"))
    here = edge(r, 40)
    r, b = (gaussian_filter(np.nan_to_num(q - np.nanpercentile(q, 1)), 0.6) / np.nanpercentile(q - np.nanpercentile(q, 1), 99.7) for q in (r, b))
    rgb = np.stack([r, (r + b) / 2, b], -1)
    mean = rgb.mean(-1, keepdims=True)
    save(Image.fromarray((255 * np.clip(rgb / np.maximum(mean, 1e-4) * curve(mean, 0.05, 1.3), 0, 1) * here[..., None]).round().astype("u1")), "sn-1996cr", "new", 78)
    # In 1999 the dot is 0.16 arcsec south of the radio position. In 2025 two dots are there, 0.22 arcsec apart, and
    # the two photos do not line up well enough (about 0.2 arcsec) to say which one it is: that view is centred between them.
    for name, photo, south in (("spot-old", F1999.format("f656n"), 0.16), ("spot-new", "hst_17731_04_wfc3_uvis_f625w_ifgl04", 0.27)):
        a = gaussian_filter(np.nan_to_num(hubble(photo, Map(HIDDEN[0], HIDDEN[1] - south / 3600, 0.02, 300, 300))), 1.5)
        middle, grain = noise(a)
        light = curve(a - middle, 4 * grain, a[130:170, 130:170].max() - middle)
        save(negative(light) if name == "spot-old" else Image.fromarray((255 * light).round().astype("u1")), "sn-1996cr", name, 80)


# ---- a star lights up ----
CXD, PLATE_1935, SECTOR = (261.62196, 71.09406), "mc27797", 21
STEP, QUIET = 3 / 24, ("2020-02-13T12:00", "2020-02-16T12:00")  # days, and the days that are taken away from the film


def lighting_up() -> tuple[np.ndarray, np.ndarray, np.ndarray, WCS]:
    """The end of the TESS film in steps of 3 hours, minus the quiet days: the times, the new light, and the same in times the noise.

    The noise of a pixel is what it does in the quiet days, plus what a shake of 0.4% of a pixel would do to it. That
    part matters next to bright stars, where the light changes a lot from one pixel to the next.
    """
    path = get(f"tess-s{SECTOR}-sn-2020cxd.zip", tess.CUTOUT.format(ra=CXD[0], dec=CXD[1], n=tess.SIZE, s=SECTOR))
    with zipfile.ZipFile(path) as z, fits.open(io.BytesIO(z.read(z.namelist()[0]))) as f:
        own = WCS(f[2].header)
    film = tess.film(*CXD, SECTOR)
    end = float(film.t[-1])
    cleaner = tess.End(film, end, end, tess.pause(film.t, end))
    first, last = (Time(q).mjd for q in QUIET)
    quiet = (film.t > first) & (film.t < last)
    cleaner.reference = np.nanmedian(film.flux[quiet], 0)
    middle = end - (np.arange(int((end - film.t[quiet][0]) / STEP))[::-1] + 0.5) * STEP
    light = np.stack([cleaner.clean(np.nanmean(film.flux[np.abs(film.t - m) <= STEP / 2 + 1e-6], 0)) for m in middle])
    calm = light[middle < last]
    shake = 0.004 * np.hypot(*np.gradient(cleaner.reference))
    grain = np.hypot(np.maximum(tess.spread(calm), np.nanmedian(tess.spread(calm))), shake)
    return middle, light, light / grain, own


def sn_2020cxd() -> None:
    middle, light, strength, own = lighting_up()
    x, y = own.all_world2pix(*CXD, 0)
    i, j = round(float(x)), round(float(y))
    for m, a, b in zip(middle, light, strength):
        print(Time(m, format="mjd").isot[:16], f"{a[j - 1:j + 2, i - 1:i + 2].sum():5.1f} electrons per second in 3 by 3 pixels, best pixel {b[j - 1:j + 2, i - 1:i + 2].max():4.1f} times the noise")
    # Where the pixel (0, 0) is, and how far one column and one row take you: arcseconds east and north of the supernova
    n = tess.SIZE - 1
    ra, dec = own.all_pix2world([0, n, 0], [0, 0, n], 0)
    at = np.stack([(ra - CXD[0]) * np.cos(np.radians(dec)) * 3600, (dec - CXD[1]) * 3600], -1)
    look = np.clip(np.nan_to_num(strength) * 8, 0, 255).round().astype("u1")  # 8 steps for each time the noise. Light that went down is not drawn
    out = {"size": tess.SIZE, "per": 8, "corner": at[0].round(1).tolist(), "column": ((at[1] - at[0]) / n).round(3).tolist(), "row": ((at[2] - at[0]) / n).round(3).tolist(),
           "times": [round(float(m), 4) for m in middle], "frames": base64.b64encode(look.tobytes()).decode()}
    (OUT / "sn-2020cxd").mkdir(parents=True, exist_ok=True)
    (OUT / "sn-2020cxd" / "film.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf8", newline="\n")
    galaxy = legacy("ngc-6395-06.jpg", *CXD, 0.6, 1500, "ls-dr10")
    save(galaxy.crop((0, 400, 1500, 1100)), "sn-2020cxd", "today", 74)
    path = get(f"plate-{PLATE_1935}.json", PLATES, {"plate_id": PLATE_1935, "solution_number": 0, "center_ra_deg": CXD[0], "center_dec_deg": CXD[1]})
    with fits.open(io.BytesIO(gzip.decompress(base64.b64decode(json.loads(path.read_text()))))) as f:
        plate = Map(*CXD, 1.0, 900, 420).load(f[0], blank=False)
    soft = gaussian_filter(np.nan_to_num(plate, nan=np.nanmedian(plate)), 1.6)
    sky, grain = noise(soft)
    save(negative(curve(soft - sky - 0.6 * grain, 6 * grain, 45 * grain) * edge(plate, 20)), "sn-2020cxd", "plate", 78)


BUILD = {"sn-1895b": sn_1895b, "abell-370": abell_370, "sn-2008d": sn_2008d, "sn-1996cr": sn_1996cr, "sn-2020cxd": sn_2020cxd}

if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    for name in sys.argv[1:] or BUILD:
        print("==", name)
        BUILD[name]()
        for f in sorted((OUT / name).iterdir()):
            print("  ", f.name, f.stat().st_size // 1024, "KB")
