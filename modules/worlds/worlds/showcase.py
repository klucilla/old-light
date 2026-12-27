"""Builds the pairs of photos of the parade that are not the Apollo 15 crater. All of them were already known.

    uv run python -m worlds.showcase            or some of: mcgetchin ice star io

Mars: two photos by the same camera, CTX, years apart and under almost the same light. The later one is laid
north up and the earlier one is bent to fit it. Moon: the same, with two LRO photos. Io: NASA's own pair.
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .build import SILVER, WARM, tint
from .pairs import GRID, Pair, cut, line_up, lookup

HERE = Path(__file__).resolve().parent.parent
SITE = HERE.parents[1] / "site/public/data/worlds"
CTX = "https://planetarydata.jpl.nasa.gov/img/data/mro/ctx/{0}/data/{1}.IMG"
MARS = 3389.5 * np.pi / 180  # km per degree
AGENT = {"User-Agent": "map-download/1.0"}


def fetch(url: str, name: str) -> Path:
    file = HERE / "raw" / name
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        part = file.with_suffix(".part")
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as r, part.open("wb") as f:
            while block := r.read(1 << 20):
                f.write(block)
        part.replace(file)
        print(name, file.stat().st_size >> 20, "MB", flush=True)
    return file


def ctx(volume: str, name: str) -> np.ndarray:
    """A CTX photo in even tones: the camera stores square roots, and every column has its own strength."""
    data = fetch(CTX.format(volume, name), f"mars/{name}.IMG").read_bytes()
    label = dict(p for p in ((s.strip() for s in line.split("=", 1)) for line in data[:20000].decode("latin1").splitlines() if "=" in line))
    wide, tall, first = int(label["LINE_SAMPLES"]), int(label["LINES"]), int(label["^IMAGE"]) - 1
    start = first * int(label["RECORD_BYTES"])
    image = np.frombuffer(data, np.uint8, wide * tall, start).reshape(tall, wide)[:, 40:-40].astype(np.float32) ** 2
    image /= np.median(image[::7], 0) + 1e-3  # the lens darkens the sides, and every column has its own strength
    return image[::-1]  # stored south first


def level(image: np.ndarray, light: float, low: float = 0.5, high: float = 99.7) -> np.ndarray:
    """From 0 to 1, without the slow changes of light across the photo (`light`, in pixels)."""
    even = image / cv2.GaussianBlur(image, (0, 0), light) if light else image
    a, b = np.nanpercentile(even, [low, high])
    return np.clip((np.nan_to_num(even, nan=float(a)) - a) / (b - a), 0, 1)


def twins(old: np.ndarray, new: np.ndarray, pixels: int = 12000) -> np.ndarray:
    """Bends `old` to fit `new`, from the details that both show."""
    a, b = ((level(im, 60, 1, 99) * 255).astype(np.uint8) for im in (old, new))
    sift = cv2.SIFT_create(pixels, contrastThreshold=0.01)
    (ka, da), (kb, db) = sift.detectAndCompute(a, None), sift.detectAndCompute(b, None)
    good = [m for m, n in cv2.BFMatcher().knnMatch(da, db, k=2) if m.distance < 0.75 * n.distance]
    pa, pb = np.float32([ka[m.queryIdx].pt for m in good]), np.float32([kb[m.trainIdx].pt for m in good])
    turn, sure = cv2.findHomography(pa, pb, cv2.RANSAC, 4)
    miss = np.linalg.norm(cv2.perspectiveTransform(pa[None], turn)[0] - pb, axis=1)[sure.ravel() > 0]
    print(f"  {sure.sum()} of {len(good)} details agree, {np.median(miss):.2f} pixels apart")
    return cv2.warpPerspective(old, turn, new.shape[::-1], flags=cv2.INTER_CUBIC, borderValue=float("nan"))


SHOTS = {
    "ice": (("mrox_1456", "G18_025234_2165_XN_36N170W"), ("mrox_4645", "U17_077719_2154_XI_35N170W")),
    "star": (("mrox_1190", "G01_018712_1840_XI_04N306W"), ("mrox_1923", "D18_034285_1837_XI_03N306W")),
}


def mars(name: str) -> tuple[np.ndarray, np.ndarray]:
    old, new = (ctx(*shot) for shot in SHOTS[name])
    return twins(old, new), new


def moon(before: str, after: str, lon: float, lat: float) -> tuple[np.ndarray, np.ndarray]:
    pair = Pair(lookup(before), lookup(after))
    piece = pair.around(lon, lat)
    strips = pair.strips([piece])
    for strip in strips:
        strip.download()
    base, _, fit = line_up(pair, piece, *strips)
    # The ground changed so much that the program is not sure around the crater: the fit comes from the ground around it
    far = cv2.GaussianBlur(fit.sure.astype(np.float32), (0, 0), 12) > 0.95
    rows, columns = np.nonzero(far[::9, ::9])
    here = np.column_stack([columns * 9.0, rows * 9.0]).astype(np.float32)
    there = np.column_stack([m[::9, ::9][rows, columns] for m in (fit.x, fit.y)]).astype(np.float32)
    turn, _ = cv2.findHomography(here, there, 0)
    miss = np.linalg.norm(cv2.perspectiveTransform(here[None], turn)[0] - there, axis=1)
    print(f"  one bend for the whole picture misses the fine fit by {np.median(miss) * GRID:.1f} m")
    old = cut(strips[0], pair.before, pair.window(piece))
    return cv2.warpPerspective(old, turn, base.shape[::-1], flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderValue=float("nan")), base


def nasa(name: str) -> np.ndarray:
    return cv2.imread(str(fetch(f"https://images-assets.nasa.gov/image/{name}/{name}~orig.jpg", f"nasa/{name}.jpg")))


def even(old: np.ndarray, new: np.ndarray, light: float, low: float, high: float) -> list[np.ndarray]:
    """Both photos in the same tones, so that only the ground can differ. The scale comes from the later one."""
    out = []
    for im in (old, new):
        ok = np.isfinite(im)
        flat = np.where(ok, im, np.nanmedian(im)).astype(np.float32)
        out.append(flat / cv2.GaussianBlur(np.minimum(flat, np.percentile(flat, 90)), (0, 0), light))
    a, b = np.percentile(out[1], [low, high])
    a = min(a, np.percentile(out[0], low))
    return [np.clip((im - a) / (b - a), 0, 1) for im in out]


def square(im: np.ndarray, middle: tuple[float, float], half: float, size: int) -> np.ndarray:
    turn = np.array([[size / 2 / half, 0, size / 2 * (1 - middle[0] / half)], [0, size / 2 / half, size / 2 * (1 - middle[1] / half)]])
    soft = cv2.GaussianBlur(im, (0, 0), half / size) if half * 2 > size * 1.3 else im
    return cv2.warpAffine(soft, turn, (size, size), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def write(name: str, file: str, rgb: np.ndarray, quality: int = 78) -> None:
    folder = SITE / name
    folder.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb).save(folder / file, quality=quality, method=6)
    print(f"  {name}/{file:12} {rgb.shape[1]}x{rgb.shape[0]}  {(folder / file).stat().st_size // 1024} KB")


def both(name: str, old: np.ndarray, new: np.ndarray, gamma: float = 1.0) -> None:
    write(name, "before.webp", tint(np.clip(old, 0, 1) ** gamma, SILVER))
    write(name, "after.webp", tint(np.clip(new, 0, 1) ** gamma, WARM))


def mcgetchin() -> None:
    old, new = moon("M1404174663L", "M1534216531L", 67.1765, 1.3536)
    old, new = even(old, new, 700, 1, 99.6)
    both("mcgetchin", *(square(im, (840, 900), 838, 1500) for im in (old, new)), gamma=0.62)


def ice() -> None:
    old, new = even(*mars("ice"), 500, 0.3, 99.8)
    both("mars-ice", *(square(im, (2540, 3330), 2400, 1500) for im in (old, new)))


STAR = (2488.0, 3604.0)  # the crater in the CTX photo of 2013


def star() -> None:
    raw, new = mars("star")
    old, new = even(raw, new, 700, 0.3, 99.8)
    both("mars-star", *(square(im, STAR, 420, 1400) for im in (old, new)))
    # The colour photo of the same day, laid on the same ground
    photo, half = nasa("PIA17932"), 105.0
    under = square(new, STAR, half, 1100)
    first = np.array([[0.181, 0.0, 2389.5], [0.0, 0.181, 3533.0]])  # from the details that both show
    k = 1100 / 2 / half
    first = k * first + np.array([[0, 0, 550 - k * STAR[0]], [0, 0, 550 - k * STAR[1]]])
    grey = cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)
    turn = np.linalg.inv(np.vstack([first, [0, 0, 1]]))[:2].astype(np.float32)
    seen, turn = cv2.findTransformECC(level(cv2.GaussianBlur(under, (0, 0), 3), 90).astype(np.float32), level(cv2.GaussianBlur(grey.astype(np.float32), (0, 0), 3), 90).astype(np.float32), turn, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
    print(f"  colour photo agrees with the wide one: {seen:.2f}; {np.linalg.inv(np.vstack([turn, [0, 0, 1]]))[:2].round(3).tolist()}")
    warp = lambda im: cv2.warpAffine(im, turn, (1100, 1100), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)  # noqa: E731
    there = cv2.warpAffine(np.ones(grey.shape, np.float32), turn, (1100, 1100), flags=cv2.WARP_INVERSE_MAP)
    there = np.clip(cv2.GaussianBlur(cv2.erode(there, np.ones((91, 91), np.uint8)), (0, 0), 22), 0, 1)
    color = cv2.cvtColor(warp(photo), cv2.COLOR_BGR2RGB)
    folder = SITE / "mars-star"
    Image.fromarray(np.dstack([color, (there * 255).round().astype(np.uint8)])).save(folder / "color.webp", quality=80, method=6)
    print("  color.webp", (folder / "color.webp").stat().st_size // 1024, "KB")


def io() -> None:
    sheet = nasa("PIA00744")
    lit = sheet.max(2) > 40
    columns = np.nonzero(lit.mean(0) > 0.12)[0]
    gap = int(np.argmax(np.diff(columns)))
    rows = np.nonzero(lit.mean(1) > 0.12)[0]
    top, bottom = int(rows[0]) + 2, int(rows[-1]) - 1
    left, right = sheet[top:bottom, columns[0] + 2 : columns[gap] - 1], sheet[top:bottom, columns[gap + 1] + 2 : columns[-1] - 1]
    print("  panels", left.shape, right.shape)
    a, b = (cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) for im in (left, right))
    sift = cv2.SIFT_create(4000, contrastThreshold=0.01)
    (ka, da), (kb, db) = sift.detectAndCompute(a, None), sift.detectAndCompute(b, None)
    good = [m for m, n in cv2.BFMatcher().knnMatch(da, db, k=2) if m.distance < 0.8 * n.distance]
    turn, sure = cv2.estimateAffine2D(np.float32([ka[m.queryIdx].pt for m in good]), np.float32([kb[m.trainIdx].pt for m in good]), ransacReprojThreshold=4)
    print(f"  {sure.sum()} of {len(good)} details agree", turn.round(3).tolist())
    size = right.shape[1], right.shape[0]
    for file, im in (("before.webp", cv2.warpAffine(left, turn, size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)), ("after.webp", right)):
        write("io", file, cv2.cvtColor(cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB), 86)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("mcgetchin", "ice", "star", "io"):
        print(name)
        globals()[name]()
