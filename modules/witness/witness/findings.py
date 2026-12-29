"""The pairs of photos for the page of findings: the place long before, and our photo.

    uv run --locked python -X utf8 -m witness.findings           # writes site/public/data/findings/<card>/before.webp and after.webp
    uv run --locked python -X utf8 -m witness.findings 2020xqj

They are the photos themselves, not the difference. The two of a pair come from the same camera chip and the same filter, and go through
the same steps with the same numbers: north up, east left, the place of the star in the middle, one scale and one contrast for both.
The contrast comes from our photo: white is a little above the star. The cutouts are small and stay in cache/findings/.
"""

import io
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

from witness import hunt, hunt3

SIDE = 640
MOST = 90_000  # bytes
OUT = Path(__file__).parents[3] / "site" / "public" / "data" / "findings"
CACHE = hunt.CACHE.parent / "findings"


class Pair(NamedTuple):
    plate: str  # field, filter, chip and quarter, as in the names of the files
    before: list[str]  # exposures, added up when there is more than one
    after: list[str]
    wide: float  # arc seconds from side to side
    white: float = 1.2  # how many times the light at the star is white
    curve: float = 2  # higher shows more of the faint parts
    black: float = 0  # in units of the grain of the sky


PAIRS = {
    "2020xqj": Pair("000671_zr_c02_o_q3", ["20191105511597"], ["20201017519931"], 80, 1.0, 14, -0.5),
    "2021smj": Pair("000525_zg_c03_o_q1", ["20200512200683"], ["20210707206111"], 64, 1.2, 2, -0.5),
    "2021qvv": Pair("000525_zr_c06_o_q3", ["20200426286227"], ["20210622192593"], 64, 1.3, 3, -1),
    "2024ahv": Pair("000482_zi_c16_o_q4", ["20210222505081"], ["20240114525150"], 50, 1.2, 1.5, 0),
    "2021bhd": Pair("000845_zr_c08_o_q4", ["20200104556620"], ["20210117478796"], 44, 1.1, 1, 2),
    "2022acfz": Pair("000663_zi_c16_o_q4", ["20211103497905"], ["20221130392917"], 64, 1.1, 2, 0),
    "2022ubg": Pair("000699_zr_c12_o_q4", ["20210912410845"], ["20220901474792"], 50, 1.2, 2, 0),
    "2024jz": Pair("000429_zr_c11_o_q2", ["20221218563125", "20221218565498", "20221218567882", "20221218570266", "20221218572639"],
                   ["20240102554549", "20240102557049", "20240102559560", "20240102562060", "20240102564572"], 64),
}


def place(name: str) -> tuple[float, float]:
    star = next(s for s in [*hunt.supernovas(), *hunt3.supernovas(), *hunt3.loose_ends()] if s["name"] == name)
    return hunt.position(name, star["ra"], star["dec"])


def cutout(plate: str, exposure: str, ra: float, dec: float) -> bytes:
    path = CACHE / f"{exposure}_{plate}.fits"
    if not path.exists():
        url = f"{hunt.SCI}/{exposure[:4]}/{exposure[4:8]}/{exposure[8:]}/ztf_{exposure}_{plate}_sciimg.fits"
        data = hunt.ask(f"{url}?center={ra:.6f},{dec:.6f}&size=2.8arcmin&gzip=false")
        if not data:
            raise SystemExit(f"IRSA has no photo {exposure}")
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return path.read_bytes()


def photo(data: bytes, ra: float, dec: float, wide: float) -> np.ndarray:
    """The light of the photo on the common grid, brought to one scale of brightness, with the sky at zero."""
    with fits.open(io.BytesIO(data)) as f:
        hdu = next(h for h in f if h.data is not None)
        light, head = hdu.data.astype(float), hdu.header
    light[light < -9000] = np.nan
    light = gaussian_filter(np.where(np.isfinite(light), light, np.nanmedian(light)), 0.6)
    step = wide / SIDE / 3600
    down, right = np.mgrid[0:SIDE, 0:SIDE] + 0.5
    x, y = WCS(head).all_world2pix(ra + (SIDE / 2 - right) * step / np.cos(np.radians(dec)), dec + (SIDE / 2 - down) * step, 0)
    if min(x.min(), y.min()) < -1 or x.max() > light.shape[1] or y.max() > light.shape[0]:
        raise SystemExit("the cutout does not cover the picture")
    return map_coordinates(light, [y, x], order=3, mode="nearest") * 10 ** (-0.4 * (head["MAGZP"] - 26))


def sky(light: np.ndarray) -> tuple[float, float]:
    """The level of the empty sky and its grain, without the stars and the galaxy."""
    v = light.ravel()
    for _ in range(8):
        level = np.median(v)
        grain = 1.4826 * np.median(abs(v - level))
        v = v[abs(v - level) < 2.5 * grain]
    return float(level), float(grain)


def shades(before: np.ndarray, after: np.ndarray, p: Pair) -> list[np.ndarray]:
    (low_b, grain_b), (low_a, grain_a) = sky(before), sky(after)
    grain = max(grain_b, grain_a)
    before, after = (before - low_b) / grain, (after - low_a) / grain
    middle, near = SIDE // 2, int(2 / p.wide * SIDE)
    white = p.white * after[middle - near : middle + near, middle - near : middle + near].max()
    bend = max(white / p.curve, 2)
    dark, light = np.arcsinh(p.black / bend), np.arcsinh(white / bend)
    return [(np.clip((np.arcsinh(x / bend) - dark) / (light - dark), 0, 1) * 255).round().astype("u1") for x in (before, after)]


def draw(name: str) -> None:
    p, (ra, dec) = PAIRS[name], place(name)
    old, new = (np.mean([photo(cutout(p.plate, e, ra, dec), ra, dec, p.wide) for e in group], axis=0) for group in (p.before, p.after))
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    for file, picture in zip(("before.webp", "after.webp"), shades(old, new, p), strict=True):
        Image.fromarray(picture).convert("RGB").save(folder / file, "WEBP", quality=88, method=6)
        size = (folder / file).stat().st_size
        if size > MOST:
            raise SystemExit(f"{folder / file} has {size} bytes")
        print(name, file, size)


if __name__ == "__main__":
    for each in sys.argv[1:] or PAIRS:
        draw(each)
