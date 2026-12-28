"""Is there a new hole at event 2-1 of the second hunt? The bright spot is new. This looks at it with a low Sun.

    uv run python -m worlds.pit        prints the numbers in hunts/sharp-pairs.md and writes cache/third/pit.png

Photos lit from the same side are laid over each other by the small craters around the spot, and the spot itself is
left out of the fit. Then we read the brightness along a line that starts at the Sun's side.
"""

from __future__ import annotations

import csv

import cv2
import numpy as np

from . import third
from .pairs import HERE, Photo, lookup

EVENT, SPOT = "2-1", (-2.8, 7.5)  # the bright spot, in metres right and down from the middle of the event
SIZE, SIDE = 80.0, 800  # metres of ground, pixels: 10 pixels are 1 m
# Photo: the shift in metres that puts the small craters near the same place, the photo it is laid over, where we read.
PHOTOS = {
    "M1160504707R": ((0, 0), "M1400320556R", (401, 403)),
    "M1167568789L": ((-10.7, -1.5), "M1437855769L", (405, 392)),
    "M1236992537L": ((0, 0), "M1400320556R", (401, 403)),
    "M1400320556R": ((0, 0), None, (401, 403)),
    "M1437855769L": ((-14.6, -2.3), None, (405, 392)),
}


def flat(im: np.ndarray) -> np.ndarray:
    im = cv2.GaussianBlur(im, (0, 0), 4)
    rest = im - cv2.GaussianBlur(im, (0, 0), 40)
    return rest / np.sqrt(cv2.GaussianBlur(rest * rest, (0, 0), 80) + 1e-12)


def over(moving: np.ndarray, still: np.ndarray) -> tuple[np.ndarray, float]:
    """`moving` laid over `still` by the 40 m around the spot, without the 3.5 m next to it."""
    mask = np.zeros((SIDE, SIDE), np.uint8)
    mask[200:600, 200:600] = 255
    cv2.circle(mask, (SIDE // 2, SIDE // 2), 35, 0, -1)
    stop = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 400, 1e-7)
    match, way = 0.0, np.eye(2, 3, dtype=np.float32)
    for model in (cv2.MOTION_TRANSLATION, cv2.MOTION_AFFINE):
        match, way = cv2.findTransformECC(flat(still), flat(moving), way, model, stop, mask, 5)
    return cv2.warpAffine(moving, way, (SIDE, SIDE), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP), match


def from_sun(photo: Photo, after: Photo) -> np.ndarray:
    """Unit vector towards the Sun, right and down in the later photo of the pair."""
    way = [np.sin(np.radians(photo.sun_from)), np.cos(np.radians(photo.sun_from))]
    column, line = np.linalg.solve(after.ground(after.middle)[:2, :2], way)
    v = np.array([column * after.across, line * after.down])
    return v / np.hypot(*v)


def main() -> None:
    with (HERE / "hunts" / "hunt2-events.csv").open(encoding="utf8") as f:
        event = next(row for row in csv.DictReader(f) if row["event"] == EVENT)
    after = lookup(event["after_img"])
    third.SIZES, third.SIDE = (SIZE,), SIDE
    files: list = []
    seen: dict[str, np.ndarray] = {}
    for name, ((right, down), _, _) in PHOTOS.items():
        column = float(event["column"]) + (SPOT[0] + right) / after.across
        line = float(event["line"]) + (SPOT[1] + down) / after.down
        seen[name] = third.views(lookup(name), after, {**event, "column": column, "line": line}, files)[0].astype(np.float32)
    for path in {f.path for f in files if f.path.exists()}:
        path.unlink()
    steps, tiles = np.arange(-4, 4.01, 0.5), []
    for name, (_, still, (x, y)) in PHOTOS.items():
        photo, im = lookup(name), seen[name]
        note = "not moved"
        if still:
            im, match = over(im, seen[still])
            note = f"laid over {still}, match {match:.2f}"
        soft = cv2.GaussianBlur(im, (0, 0), 2.5)
        sun = from_sun(photo, after)
        read = lambda cx, cy: cv2.getRectSubPix(soft, (1, 1), (float(cx), float(cy)))[0, 0]  # noqa: E731
        line = [np.mean([read(x - 10 * s * sun[0] - o * sun[1], y - 10 * s * sun[1] + o * sun[0]) for o in (-3, 0, 3)]) for s in steps]
        line = np.array(line) / np.median(soft[250:550, 250:550])
        around = [(cx, cy) for cy in range(230, 420, 8) for cx in range(260, 560, 8) if np.hypot(cx - x, cy - y) > 40]
        noise = np.percentile([abs(soft[cy, cx] / np.median(soft[cy - 25 : cy + 25, cx - 25 : cx + 25]) - 1) for cx, cy in around], 68)
        print(f"{photo.date} {name} sun {photo.incidence:.0f} from overhead, {photo.across:.2f} m per pixel, {note}, noise {noise:.3f}")
        print("   every 0.5 m from the Sun's side:", " ".join(f"{v:.2f}" for v in line))
        tile = cv2.resize(third.grey(im[250:550, 250:550]), (420, 420), interpolation=cv2.INTER_CUBIC)
        cv2.putText(tile, f"{photo.date} {name}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 255, 1, cv2.LINE_AA)
        tiles += [tile, np.zeros((420, 4), np.uint8)]
    cv2.imwrite(str(HERE / "cache" / "third" / "pit.png"), np.hstack(tiles))


if __name__ == "__main__":
    main()
