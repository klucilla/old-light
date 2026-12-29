"""The change found in the extra strips of the daily search, lead 8-1: what is there before, and what is there after?

    uv run python -m worlds.spot       prints the table in hunts/change-8-1-first.md. Writes cache/third/spot-8-1.png and the cut photos, spot-8-1.npz

Every photo of the place that shows it, in any light, is downloaded again (about 15 MB each, 200 MB in all), read back
from the disk itself, laid over the same ground and erased. Photos are laid over each other by the old small craters
around, and the 15 m next to the new one are left out of the fit, so that it cannot pull them.
"""

from __future__ import annotations

import cv2
import numpy as np

from . import disk, sources, third
from .align import flatten
from .pairs import HERE, Photo, header, lookup
from .sources import Strip

FRAME, SPOT = "M1223190979L", (1314.0, 39562.0)  # the later photo of the pair, and the lead in it: column, line
# Photo: the one it is laid over. Each one has its light from about the same side as the one before it.
PHOTOS = {
    FRAME: None,
    "M185404625R": FRAME, "M1207882665R": FRAME, "M1386527935L": FRAME, "M1531825002L": FRAME, "M1240825400R": FRAME,
    "M1113687364L": "M1386527935L", "M1455743028L": "M1113687364L",
    "M1289046522L": "M1113687364L", "M1107803953L": "M1289046522L", "M1523660034R": "M1107803953L", "M177156531R": "M1107803953L",
}  # fmt: skip
STEP, SIDE = 0.2, 1000  # metres in each pixel, pixels: 200 m of ground
LOST = 700  # metres that the archive can be wrong about where a photo points
AWAY = 15.0  # metres around the lead that do not take part in the fit
SHOW = (100.0, 40.0)  # metres of ground in the picture
# The light, the photos under it, and where the hole is in the later ones: metres right and down of the lead. The place
# moves a few metres with the light, because the fit follows the edges of the craters and those are the lit ones.
LIGHTS = {
    "high Sun, from the west": (("M185404625R", "M1207882665R", "M1223190979L", "M1386527935L"), (3.2, 2.4)),
    "low Sun, from the east": (("M177156531R", "M1107803953L", "M1289046522L", "M1523660034R"), (5.6, 2.7)),
    "low Sun, from the west": (("M1113687364L", "M1455743028L"), (2.8, 2.9)),
}
CORE, SPLASH, AROUND = 0.8, (3.0, 6.0), (20.0, 35.0)  # metres: the middle of the hole, the soil thrown out, the ground around
NEAR = 1.0  # metres that the middle may be away from the place above


def rows(photo: Photo, first: int, count: int) -> np.ndarray:
    """Rows of a photo: downloaded now, read from the disk itself and not from the memory of Windows, and erased."""
    first = max(0, first)
    strip = Strip(name=f"{photo.name}C-new", url=photo.url, credit="", header=header(photo.url), width=photo.samples, dtype="<i2", first=first, rows=min(count, photo.lines - first))
    strip.path.unlink(missing_ok=True)
    strip.download()
    try:
        return np.frombuffer(disk.disk(strip.path), "<i2").reshape(strip.rows, strip.width).astype(np.float32)
    finally:
        strip.path.unlink()


def way(photo: Photo, frame: Photo) -> np.ndarray:
    """From metres right and down of the lead, in the frame, to column and line of a photo, as the archive says."""
    about = frame.middle
    into = np.linalg.inv(photo.ground(about)) @ frame.ground(about)
    return into @ np.array([[1 / frame.across, 0, SPOT[0]], [0, 1 / frame.down, SPOT[1]], [0, 0, 1]])


def lay(block: np.ndarray, first: int, to: np.ndarray, side: int, step: float) -> np.ndarray:
    """The ground around the lead on square pixels, with the lead in the middle. Empty where the photo does not reach."""
    k = to @ np.array([[step, 0, -step * (side - 1) / 2], [0, step, -step * (side - 1) / 2], [0, 0, 1]])
    k[1, 2] -= first
    fine = cv2.GaussianBlur(block, (0, 0), max(0.01, step * 0.35 * abs(np.linalg.det(to[:2, :2])) ** 0.5))
    return cv2.warpAffine(fine, k[:2], (side, side), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)


def shapes(im: np.ndarray, step: float) -> np.ndarray:
    """Where the small craters are, whatever side the light comes from."""
    flat = flatten(np.nan_to_num(im, nan=float(np.nanmedian(im))), 12 / step, 1.0 / step)
    return cv2.GaussianBlur(np.hypot(cv2.Sobel(flat, cv2.CV_32F, 1, 0), cv2.Sobel(flat, cv2.CV_32F, 0, 1)), (0, 0), 1.0 / step)


def place(photo: Photo, frame: Photo, still: np.ndarray | None) -> tuple[np.ndarray, str]:
    """The ground around the lead in one photo, laid over `still`."""
    to = way(photo, frame)
    middle, tall = to[1, 2], round((LOST + STEP * SIDE / 2) / photo.down)
    first = max(0, int(middle) - tall)
    block = rows(photo, first, 2 * tall)
    if still is None:
        return lay(block, first, to, SIDE, STEP), "the frame"
    # 1. where it is, to a few metres: the craters of the 200 m around, looked for in the whole block
    coarse, wide = 1.0, int(2 * LOST) + 200
    view = lay(block, first, to, wide, coarse)
    seen = np.isfinite(view).astype(np.uint8)
    small = cv2.resize(still, None, fx=STEP / coarse, fy=STEP / coarse, interpolation=cv2.INTER_AREA)
    score = cv2.matchTemplate(shapes(view, coarse), shapes(small, coarse), cv2.TM_CCOEFF_NORMED)
    inside = cv2.erode(seen, np.ones((1, 1), np.uint8))[: score.shape[0], : score.shape[1]]
    score[inside == 0] = -1
    _, best, _, (x, y) = cv2.minMaxLoc(score)
    rest = score.copy()
    cv2.circle(rest, (x, y), 15, -1, -1)
    second = float(rest.max())
    if best < 1.3 * second:
        raise ValueError(f"no clear place: {best:.2f}, and {second:.2f} somewhere else")
    moved = [(x + small.shape[1] / 2 - wide / 2) * coarse, (y + small.shape[0] / 2 - wide / 2) * coarse]
    to = to @ np.array([[1, 0, moved[0]], [0, 1, moved[1]], [0, 0, 1]])
    im = lay(block, first, to, SIDE, STEP)
    # 2. to a fraction of a pixel, with the craters within 60 m and without the 15 m next to the lead
    mask = np.zeros((SIDE, SIDE), np.uint8)
    cv2.circle(mask, (SIDE // 2, SIDE // 2), round(60 / STEP), 255, -1)
    cv2.circle(mask, (SIDE // 2, SIDE // 2), round(AWAY / STEP), 0, -1)
    mask[~np.isfinite(cv2.GaussianBlur(im, (0, 0), 3))] = 0
    turn, match = np.eye(2, 3, dtype=np.float32), 0.0
    for model in (cv2.MOTION_TRANSLATION, cv2.MOTION_AFFINE):
        stop = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-7)
        match, turn = cv2.findTransformECC(shapes(still, STEP), shapes(im, STEP), turn, model, stop, mask, 5)
    t = np.vstack([turn, [0, 0, 1]]).astype(float)
    half = np.array([[STEP, 0, -STEP * (SIDE - 1) / 2], [0, STEP, -STEP * (SIDE - 1) / 2], [0, 0, 1]])
    im = lay(block, first, to @ half @ t @ np.linalg.inv(half), SIDE, STEP)
    return im, f"moved {np.hypot(*moved):.0f} m, place {best:.2f} against {second:.2f}, match {match:.2f}"


def sun(photo: Photo, frame: Photo) -> np.ndarray:
    """Unit vector towards the Sun, right and down in the frame."""
    east, north = np.sin(np.radians(photo.sun_from)), np.cos(np.radians(photo.sun_from))
    column, line = np.linalg.solve(frame.ground(frame.middle)[:2, :2], [east, north])
    v = np.array([column * frame.across, line * frame.down])
    return v / np.hypot(*v)


def measure(im: np.ndarray, at: tuple[float, float]) -> dict:
    """Brightness of the darkest spot next to a place, and of the ring around it, over the usual ground. And the noise."""
    y, x = (np.mgrid[:SIDE, :SIDE] - (SIDE - 1) / 2) * STEP
    away = np.hypot(x - at[0], y - at[1])
    ground = float(np.nanmedian(im[(away > AROUND[0]) & (away < AROUND[1])]))
    disc = (np.hypot(*(np.mgrid[-4:5, -4:5] * STEP)) <= CORE).astype(np.float32)
    core = cv2.filter2D(np.nan_to_num(im, nan=ground), -1, disc / disc.sum()) / ground
    spots = np.where(away <= NEAR, core, np.inf)
    row, column = np.unravel_index(np.argmin(spots), spots.shape)
    ring = np.hypot(x - x[row, column], y - y[row, column])
    others = core[(away > AROUND[0]) & (away < AROUND[1])]
    return {
        "middle": float(core[row, column]), "splash": float(np.nanmean(im[(ring > SPLASH[0]) & (ring < SPLASH[1])]) / ground),
        "darker": float((others <= core[row, column]).mean()), "at": (float(x[row, column]), float(y[row, column])),
    }  # fmt: skip


def line(im: np.ndarray, at: tuple[float, float], to: np.ndarray, reach: float = 7.0) -> tuple[np.ndarray, np.ndarray]:
    """Brightness along a line that starts on the side of the Sun, mean of a band 1 m wide, over the usual ground."""
    steps = np.arange(-reach, reach + 0.01, 0.5)
    middle = (SIDE - 1) / 2
    bands = []
    for off in (-0.4, 0.0, 0.4):
        x = middle + (at[0] - steps * to[0] - off * to[1]) / STEP
        y = middle + (at[1] - steps * to[1] + off * to[0]) / STEP
        bands.append(cv2.remap(im, x.astype(np.float32)[None], y.astype(np.float32)[None], cv2.INTER_LINEAR)[0])
    yy, xx = (np.mgrid[:SIDE, :SIDE] - middle) * STEP
    away = np.hypot(xx - at[0], yy - at[1])
    return steps, np.mean(bands, 0) / float(np.nanmedian(im[(away > AROUND[0]) & (away < AROUND[1])]))


def width(steps: np.ndarray, value: np.ndarray) -> float:
    """Metres of the dark part next to the middle, at half height between its darkest point and the lower of its two shoulders."""
    fine = np.linspace(steps[0], steps[-1], 2801)
    value = np.interp(fine, steps, value)
    low = int(np.argmin(np.where(np.abs(fine) <= 1, value, np.inf)))
    left, right = value[:low], value[low:]
    half = (value[low] + min(left.max(), right.max())) / 2
    return float((np.argmax(left[::-1] > half) + np.argmax(right > half)) * (fine[1] - fine[0]))


def draw(seen: dict[str, np.ndarray], frame: Photo) -> None:
    columns = []
    for name in sorted(seen, key=lambda n: lookup(n).date):
        photo, to, middle, tiles = lookup(name), sun(lookup(name), frame), SIDE // 2, []
        for size in SHOW:
            half = round(size / 2 / STEP)
            tiles.append(cv2.resize(third.grey(seen[name][middle - half : middle + half, middle - half : middle + half]), (330, 330), interpolation=cv2.INTER_CUBIC))
        cv2.arrowedLine(tiles[0], (int(35 + 25 * to[0]), int(35 + 25 * to[1])), (35, 35), 255, 2, tipLength=0.4)
        cv2.putText(tiles[0], photo.date, (6, 322), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 255, 2, cv2.LINE_AA)
        columns.append(np.vstack(tiles))
    cv2.imwrite(str(HERE / "cache" / "third" / "spot-8-1.png"), np.hstack(columns))


def main() -> None:
    sources.PARTS = 2  # never more than two connections
    frame, seen = lookup(FRAME), {}
    for name, still in PHOTOS.items():
        seen[name], note = place(lookup(name), frame, seen[still] if still else None)
        print(name, lookup(name).date, note, flush=True)
    for light, (names, at) in LIGHTS.items():
        print(f"\n{light}")
        for name in names:
            photo, m = lookup(name), measure(seen[name], at)
            told = f"  {photo.date} {name} {photo.across:.2f} m per pixel, Sun {photo.incidence:.0f} from overhead: middle {m['middle']:.2f}, splash {m['splash']:.2f}, {100 * m['darker']:.1f}% of the ground is as dark"
            steps, value = line(seen[name], m["at"], sun(photo, frame))
            across = width(*line(seen[name], m["at"], sun(photo, frame)[::-1] * [1, -1]))
            print(told + f", dark part {width(steps, value):.1f} m along the light and {across:.1f} m across")
            print("     every 0.5 m from the side of the Sun:", " ".join(f"{v:.2f}" for v in value))
    (HERE / "cache" / "third").mkdir(parents=True, exist_ok=True)
    draw(seen, frame)
    np.savez(HERE / "cache" / "third" / "spot-8-1.npz", **seen)


if __name__ == "__main__":
    main()
