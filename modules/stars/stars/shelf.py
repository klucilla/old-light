"""The photos of the archive stories that come from the big telescopes: each one downloaded, turned, cut and saved light.

uv run python -m stars.shelf [name ...]

The words of each story are written by hand in `daily/archive/<name>/story.json`. The bright stars of the daily robot are in `daily.py`.
"""

import re
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

from . import api, before

HERE = Path(__file__).parents[1]
RAW, OUT = HERE / "raw" / "shelf", HERE / "daily" / "archive"
AGENT = "old-light/0.1 (+https://oldlight.refute.science/)"
LIMIT, SIZE = 118_000, 1000
HUBBLE, ESO = "https://cdn.esahubble.org/archives/images/large/{}.jpg", "https://cdn.eso.org/images/large/{}.jpg"
WEBB = "https://cdn.esawebb.org/archives/images/large/{}.jpg"
NASA = "https://assets.science.nasa.gov/dynamicimage/assets/science/{}"
SUN = "https://sdo.gsfc.nasa.gov/assets/img/browse/{}"

# name: before, after, now. Each one is (what, the box to keep in parts of the photo: left, top, right, bottom)
WHOLE = (0, 0, 1, 1)
DISK = (0.03, 0.02, 0.97, 0.96)  # leaves out the line of text of the file
CENTRE = (0.09, 0.1, 0.89, 0.9)
HEAD = (0, 0, 1, 0.86)  # less neck, so that the head is in the middle of a wide cut and of a tall one
STORIES = {
    "flash-in-the-dust": [(HUBBLE.format(n), WHOLE) for n in ("heic0304b", "heic0304c", "heic0304e")],
    "smiling-sun": [(SUN.format(n), DISK) for n in ("2022/10/24/20221024_120805_1024_0193.jpg", "2022/10/26/20221026_120805_1024_0193.jpg", "2022/10/28/20221028_120829_1024_0193.jpg")],
    "horse-in-the-sky": [
        # plate, right ascension, declination, arcminutes across, degrees to turn to the left, pixels of blur against the grain.
        # North is at the left in the photo of the VLT, and the centre was set by the bright star above the head
        (("b02312", 85.2536, -2.4485, 6.6, 90, 2.5), HEAD),
        (ESO.format("eso0202a"), HEAD),
        (HUBBLE.format("heic1307a"), HEAD),
    ],
    "stars-that-race": [(ESO.format(n), CENTRE) for n in ("eso2119b", "eso2119c", "eso2119e")],
    "star-that-blew-up": [(("a00195", 83.633, 22.0145, 6.4, 0, 1), WHOLE), (HUBBLE.format("heic2607b"), WHOLE), (HUBBLE.format("heic2607a"), WHOLE)],
    "towers-of-dust": [(HUBBLE.format("opo9544a"), (0, 0.27, 0.72, 1)), (HUBBLE.format("heic1501a"), (0.08, 0.04, 0.92, 0.96)), (WEBB.format("weic2216b"), (0, 0.1, 1, 0.72))],
    # the same piece of the three strips of one picture: the thin lines are of the team, and show what moved
    "baby-star-spits": [(HUBBLE.format("heic1113b"), (0.594, 0.112, 0.835, 0.375)), (HUBBLE.format("heic1113b"), (0.594, 0.623, 0.835, 0.886)), (HUBBLE.format("potw2210a"), WHOLE)],
    "star-that-lost-its-light": [(ESO.format("eso2109a"), (n / 4 + 0.012, 0.14, n / 4 + 0.238, 0.8)) for n in (0, 1, 3)],
    "star-that-boils": [(ESO.format("eso2412b"), (x - 0.095, 0.2, x + 0.095, 0.8)) for x in (0.176, 0.5, 0.824)],
    "ball-of-stars": [(("b25712", 201.697, -47.4795, 15, 0, 0.8), WHOLE), (("mf39985", 201.697, -47.4795, 15, 0, 0.8), WHOLE), (HUBBLE.format("heic0910g"), (0.36, 0.12, 0.64, 0.68))],
    "last-breath": [(("b30687", 337.411, -20.837, 19.5, 0, 1.5), WHOLE), (HUBBLE.format("heic0307a"), (0.08, 0.08, 0.92, 0.92)), (WEBB.format("weic2601a"), (0.1, 0, 0.9, 1))],
    "star-in-a-cocoon": [(("a07885", 287.8795, 16.8606, 6, 0, 1), WHOLE), (HUBBLE.format("potw1533a"), WHOLE), (WEBB.format("weic2307a"), WHOLE)],
    "broken-star": [(("mc29126", 350.866, 58.8117, 8, 0, 1), WHOLE), (HUBBLE.format("heic0609a"), (0.12, 0, 0.88, 1)), (WEBB.format("weic2330a"), WHOLE)],
    "bite-out-of-the-sun": [(SUN.format(f"2025/07/25/20250725_{n}_1024_0171.jpg"), DISK) for n in ("022634", "032658", "034658")],
    "fingerprint": [(("mc29681", 305.1166, 43.8545, 8, 0, 1), WHOLE)] + [(WEBB.format(n), (0.06, 0, 0.98, 1)) for n in ("weic2501e", "weic2501d")],
    "hole-in-the-sky": [(("a03794", 260.661, -23.826, 9, 0, 1), WHOLE), (ESO.format("eso0102a"), WHOLE), (ESO.format("eso0102b"), WHOLE)],
    "sun-with-freckles": [(SUN.format(n), (0.01, 0.005, 0.99, 0.965)) for n in ("2019/12/10/20191210_120000_1024_HMIIC.jpg", "2024/08/08/20240808_133000_1024_HMIIC.jpg", "2026/12/15/20261215_094500_1024_HMIIC.jpg")],
    # the same height of the Sun in the three, and the box goes to the right with the tornado
    "tornado-on-the-sun": [
        (SUN.format("2023/03/14/20230314_114906_4096_0304.jpg"), (0.44, 0.02, 0.66, 0.2)),
        (SUN.format("2023/03/17/20230317_115806_4096_0304.jpg"), (0.55, 0.02, 0.77, 0.2)),
        (SUN.format("2023/03/18/20230318_043830_4096_0304.jpg"), (0.55, 0.02, 0.77, 0.2)),
    ],
    "butterfly": [(("a23368", 258.435, -37.103, 5, 0, 1), WHOLE), (HUBBLE.format("heic0910h"), WHOLE), (HUBBLE.format("heic2011b"), WHOLE)],
    "two-balloons": [(("a13259", 161.265, -59.684, 10, 0, 1), WHOLE), (HUBBLE.format("opo9623a"), WHOLE), (HUBBLE.format("heic1912a"), WHOLE)],
    "bubble-that-grows": [(HUBBLE.format(n).replace("large", "screen"), WHOLE) for n in ("opo0032d", "opo0032e", "opo0032f")],
    "ring-of-fire": [(("mc26423", 187.7059, 12.3911, 9, 0, 1), WHOLE), (HUBBLE.format("opo0020a"), (0, 0, 0.75, 0.75)), (ESO.format("eso1907a"), (0.22, 0, 0.78, 1))],
    "glowing-spider": [(("a07101", 84.676, -69.101, 17, 0, 1), WHOLE), (HUBBLE.format("heic1206a"), (0, 0, 0.75, 1)), (WEBB.format("weic2212a"), (0.22, 0, 0.78, 1))],
    "searchlights": [(("mc37132", 315.578, 36.694, 4, 0, 1), WHOLE), (HUBBLE.format("opo0309a"), (0.14, 0, 0.8, 1)), (HUBBLE.format("heic2604a"), WHOLE)],
    "cat-in-the-sky": [(("mc29618", 269.639, 66.633, 6, 0, 1), WHOLE), (HUBBLE.format("heic0414a"), (0.08, 0.08, 0.92, 0.92)), (HUBBLE.format("potm2602a"), (0.07, 0.03, 0.47, 0.9))],
    "hourglass": [(ESO.format("potw1850b"), (0.2, 0.05, 0.8, 0.95)), (ESO.format("potw1850a"), (0.2, 0.05, 0.8, 0.95)), (HUBBLE.format("heic2413a"), WHOLE)],
    "spiral-around-a-star": [(("a16149", 21.744, -32.543, 5, 0, 1), WHOLE), (ESO.format("eso1239a"), (0.2, 0.03, 0.82, 1)), (ESO.format("potw1807a"), WHOLE)],
    "flash-on-the-sun": [(SUN.format(f"2024/10/03/20241003_{n}_2048_0131.jpg"), DISK) for n in ("113556", "121545", "125520")],
    "colours-of-the-sun": [(SUN.format(f"2023/12/14/20231214_{n}.jpg"), DISK) for n in ("120906_2048_0304", "120026_2048_0335", "120524_2048_0094")],
    # the bright star is 52 Cygni, and the veil passes at its left, north up. The two of Hubble are small pieces of that band
    "lace-in-the-sky": [(("a06915", 311.5, 30.72, 14, 0, 0.8), WHOLE), (HUBBLE.format("heic0712a"), (0, 0, 1, 1)), (HUBBLE.format("heic1520a"), (0.1, 0, 0.9, 1))],
    "monster-in-the-fog": [(("mc21099", 100.3, 9.42, 14, 0, 1), WHOLE), (HUBBLE.format("heic0206c"), (0, 0, 0.92, 1)), (ESO.format("eso2215a"), WHOLE)],
    "box-of-jewels": [(("a10690", 193.42, -60.37, 9, 0, 0.8), WHOLE), (ESO.format("eso0940a"), WHOLE), (HUBBLE.format("heic0913a"), (0.03, 0, 0.53, 1))],
    # the upper half of the picture of GALEX, without the thin line that parts it from the lower one
    "star-with-a-tail": [(("a25505", 34.837, -2.977, 10, 0, 1), WHOLE), (NASA.format("psd/photojournal/pia/pia09/pia09961/PIA09961.jpg?w=4000&h=4000&fit=clip"), (0.46, 0, 1, 0.495)), (ESO.format("potw1447a"), WHOLE)],
    "ring-in-the-sky": [(("a02759", 283.396, 33.029, 4, 0, 0.8), WHOLE), (HUBBLE.format("opo9901a"), WHOLE), (WEBB.format("weic2320b"), WHOLE)],
    # the right half of a pair, without the word written at the foot
    "mountain-with-lightning": [(("a14749", 161.05, -59.51, 14, 0, 0.8), WHOLE), (HUBBLE.format("heic1007a"), WHOLE), (HUBBLE.format("heic1007b"), (0.517, 0.038, 0.973, 0.92))],
    "lamp-in-the-fog": [(("a23495", 123.267, -34.578, 6, 0, 1), WHOLE), (ESO.format("eso0805a"), (0.15, 0.15, 0.85, 0.85)), (HUBBLE.format("heic1323a"), (0.1, 0.05, 0.9, 0.95))],
    "two-jets": [(("a14541", 126.43, -51.01, 10, 0, 1), WHOLE), (HUBBLE.format("potw2107a"), WHOLE), (NASA.format("missions/webb/science/2023/07/STScI-01H5309J2AAYSABKVQ89R7V44T.png?w=4000&h=2330&fit=clip"), (0.2, 0, 0.8, 1))],
    "fireworks-of-babies": [(("a13917", 168.78, -61.26, 8, 0, 0.8), WHOLE), (HUBBLE.format("opo9920a"), WHOLE), (HUBBLE.format("opo1022a"), WHOLE)],
    # one picture holds the three dates, one above the other
    "echo-of-an-old-light": [(NASA.format("missions/webb/science/2025/01/STScI-01JFG6C4EZ5YRAV2HCBJEMR5CR.png?w=3000&h=4094&fit=clip"), (0.012, top, 0.425, low)) for top, low in ((0.022, 0.303), (0.355, 0.653), (0.689, 0.986))],
    "runaway-star": [(("a10068", 249.29, -10.567, 18, 0, 1), WHOLE), (NASA.format("psd/photojournal/pia/pia16/pia16604/PIA16604.jpg?w=3000&h=3000&fit=clip"), WHOLE), (NASA.format("psd/photojournal/pia/pia13/pia13455/PIA13455.jpg?w=3000&h=3000&fit=clip"), WHOLE)],
    # 1120 pixels around the spot, on a Sun of 4096
    "spot-bigger-than-earth": [(SUN.format("2024/05/07/20240507_120000_4096_HMIIC.jpg"), (0.3760, 0.4932, 0.6494, 0.7666)), (SUN.format("2024/05/09/20240509_120000_4096_HMIIC.jpg"), (0.5542, 0.4956, 0.8276, 0.7690)), (SUN.format("2024/05/11/20240511_120000_4096_HMIIC.jpg"), (0.6982, 0.5005, 0.9717, 0.7739))],
    # the picture of 2004 has steps at the corners, left out
    "party-ribbons": [(("a02183", 14.77, -72.18, 14, 0, 0.8), WHOLE), (HUBBLE.format("heic0502a"), (0.11, 0.155, 0.825, 0.86)), (WEBB.format("weic2301a"), WHOLE)],
    "nursery": [(HUBBLE.format("opo9545a"), WHOLE), (HUBBLE.format("heic0601a"), WHOLE), (WEBB.format("weic2315b"), WHOLE)],
    "tower-that-points": [(("a12089", 261.18, -34.20, 10, 0, 0.8), WHOLE), (HUBBLE.format("heic0619a"), WHOLE), (NASA.format("missions/webb/science/2025/09/STScI-01K2JB448ZJPP4WK4JJ7W05EC8.png?w=2400&h=3313&fit=clip"), WHOLE)],
    # the edge of the Sun on the right, 946 pixels of 4096
    "coil-on-the-sun": [(SUN.format("2017/09/10/20170910_131158_4096_0171.jpg"), (0.769, 0.4639, 1, 0.6948)), (SUN.format("2017/09/10/20170910_162658_4096_0171.jpg"), (0.769, 0.4639, 1, 0.6948)), (SUN.format("2017/09/10/20170910_212710_4096_0171.jpg"), (0.769, 0.4639, 1, 0.6948))],
    "soap-bubble": [(("mc20966", 350.2, 61.21, 14, 0, 0.8), WHOLE), (HUBBLE.format("opo0004a"), (0, 0.28, 0.72, 1)), (HUBBLE.format("heic1608a"), WHOLE)],
    "ghost-with-wings": [(("a13000", 191.19, -54.52, 5, 0, 1), WHOLE), (HUBBLE.format("opo0525a"), WHOLE), (ESO.format("potw1724a"), WHOLE)],
    "shadow-in-the-fan": [(("mc25757", 99.79, 8.745, 4.5, 0, 1), WHOLE), (("mc36265", 99.79, 8.745, 4.5, 0, 1), WHOLE), (HUBBLE.format("opo9935c"), WHOLE)],
    "ray-from-a-galaxy": [(("mc26423", 187.706, 12.391, 8, 0, 0.8), WHOLE), (HUBBLE.format("opo0020a"), (0, 0, 0.75, 0.75)), (ESO.format("eso2105d"), WHOLE)],
    "nest-of-stars": [(("a04897", 22.385, -73.56, 7, 0, 0.8), WHOLE), (HUBBLE.format("heic0702a"), WHOLE), (WEBB.format("weic2425c"), (0.07, 0, 0.93, 1))],
}


def photo(url: str) -> Image.Image:
    file = RAW / re.sub(r"[^\w.]+", "-", url.split("//")[1])
    if not file.is_file():
        time.sleep(1)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
            body = r.read()
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(body)
    return Image.open(file).convert("RGB")


def plate(name: str, ra: float, dec: float, wide: float, turn: int, blur: float) -> Image.Image:
    """A piece of a Harvard plate as the eye sees the sky: light on dark, north up before the turn."""
    from scipy.ndimage import gaussian_filter

    a = gaussian_filter(before.cutout({"plate": name, "solution": 0}, ra, dec), blur)
    r, c = a.shape[0] // 2, round(wide * 60 / before.PIXEL / 2)
    a = a[r - c : r + c, r - c : r + c][::-1]
    low, high = np.nanpercentile(a, [0.5, 99])
    grey = Image.fromarray((255 * np.clip((a - low) / (high - low), 0, 1)).astype("uint8"))
    return grey.rotate(turn).resize((SIZE, SIZE), Image.LANCZOS).convert("RGB")


def make(name: str) -> None:
    api.AGENT = AGENT
    for when, (what, box) in zip(("before", "after", "now"), STORIES[name], strict=True):
        im = photo(what) if isinstance(what, str) else plate(*what)
        im = im.crop([round(v * s) for v, s in zip(box, im.size * 2)])
        file = OUT / name / f"{when}.webp"
        file.parent.mkdir(parents=True, exist_ok=True)
        for size, quality in ((s, q) for s in (SIZE, 750) for q in range(90, 28, -6)):  # smaller before rougher than this
            im.thumbnail((size, 1200), Image.LANCZOS)
            im.save(file, "WEBP", quality=quality, method=6)
            if file.stat().st_size <= LIMIT:
                break
        print(name, when, im.size, file.stat().st_size // 1000, "kB, quality", quality, flush=True)


if __name__ == "__main__":
    Image.MAX_IMAGE_PIXELS = None
    for story in sys.argv[1:] or STORIES:
        make(story)
