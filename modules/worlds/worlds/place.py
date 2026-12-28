"""The same place, seen from orbit before the robot came.

The survey says where each orbit photo is, but with an error of 100 to 350 metres. So every photo is fitted, each time,
to the map that the robot itself carried to land (6 metres per pixel, kept here as a small file). Checked in another way
too: in nine photos taken after the landing, the robot shows up less than 12 metres from the point this gives.

    python -m worlds.place      keeps new copies of the ground around the robot, for the days when the survey is down
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from worlds import orbit, picture

HERE = Path(__file__).parents[1] / "daily"
X0, Y0, STEP, TOP = 4573663.250853, 1109693.140188, 6.0, 1800  # corner of the full map; TOP: first row we kept
# metres fitted, metres searched, the weakest match we accept. Against 1,920 wrong places the best match was 0.16, and
# the best was never more than 0.04 above the second, so 0.4 and 0.1 leave room on both sides
SIDE, LOOK, SURE = 1200, 420, 0.4
STAC = "https://stac.astrogeology.usgs.gov/api/collections/mro_hirise_uncontrolled_observations/items"
CREDIT = "NASA/JPL-Caltech/UArizona"


def chart() -> np.ndarray:
    return cv2.imread(str(HERE / "landing-map.webp"), cv2.IMREAD_GRAYSCALE)


def flat(a: np.ndarray) -> np.ndarray:
    """Only the shapes of the ground, without the light of the day."""
    a = a.astype(np.float32)
    a = np.where(np.isfinite(a), a, np.nanmedian(a))
    b = a - cv2.GaussianBlur(a, (0, 0), 12)
    return b / (np.sqrt(cv2.GaussianBlur(b * b, (0, 0), 12)) + 1e-3)


def fit(ground: np.ndarray, chart_: np.ndarray, x: float, y: float) -> tuple[float, float, float] | None:
    """How far the photo is from the map, in metres east and north, and how good the match is. None: not sure."""
    if np.isnan(ground).mean() > 0.1:
        return None
    half = round((SIDE / 2 + LOOK) / STEP)
    c, r = round((x - X0) / STEP), round((Y0 - y) / STEP) - TOP
    if min(c, r) < half or c + half > chart_.shape[1] or r + half > chart_.shape[0]:
        return None
    m = cv2.matchTemplate(flat(chart_[r - half : r + half, c - half : c + half]), flat(ground), cv2.TM_CCOEFF_NORMED)
    _, best, _, (mx, my) = cv2.minMaxLoc(m)
    if min(mx, my) == 0 or mx == m.shape[1] - 1 or my == m.shape[0] - 1:
        return None
    rest = m.copy()
    cv2.circle(rest, (mx, my), 5, -1, -1)
    if best < SURE or best - rest.max() < 0.1:
        return None
    k = (m.shape[1] - 1) / 2
    return (k - mx) * STEP, (my - k) * STEP, float(best)


def listed(lon: float, lat: float, landed: str) -> list[dict]:
    """The photos of this point taken before the landing, newest first. Each one has a wide grey copy (RED), and most
    have a narrow copy in colour (COLOR) of the same moment, in the same position."""
    d = 0.0002
    url = f"{STAC}?bbox={lon - d},{lat - d},{lon + d},{lat + d}&datetime=2005-01-01T00:00:00Z/{landed}T00:00:00Z&limit=100"
    found: dict[str, dict] = {}
    for f in json.loads(picture.get(url))["features"]:
        name, kind = f["id"].rsplit("_", 1)
        date = f["properties"]["datetime"][:10]
        if kind in ("RED", "COLOR") and date < landed:
            one = found.setdefault(name, {"id": name, "date": date})
            one[kind] = f["assets"]["image"]["href"]
            one["page " + kind] = f["assets"].get("thumbnail", f["assets"]["image"])["href"]  # the whole photo, light
    return sorted((i for i in found.values() if "RED" in i), key=lambda i: (i["date"], i["id"]), reverse=True)


@dataclass
class Copy:
    """A piece of an orbit photo that we keep, read like the real one. It has the position the survey gave, not corrected."""

    image: np.ndarray
    x0: float
    y0: float
    scale: float

    def piece(self, x: float, y: float, wide: float, tall: float, scale: float) -> np.ndarray:
        cols, rows = round(wide / self.scale), round(tall / self.scale)
        left, top = round((x - wide / 2 - self.x0) / self.scale), round((self.y0 - y - tall / 2) / self.scale)
        out = np.full((rows, cols), np.nan, np.float32)
        a, b, c, d = max(0, top), max(0, left), min(self.image.shape[0], top + rows), min(self.image.shape[1], left + cols)
        if a < c and b < d:
            part = self.image[a:c, b:d].astype(np.float32)
            out[a - top : c - top, b - left : d - left] = np.where(part < 20, np.nan, part)  # 0 is no photo, and the ground starts at 50
        size = (round(wide / scale), round(tall / scale))
        return cv2.resize(out, size, interpolation=cv2.INTER_AREA)[..., None]


def copies() -> list[dict]:
    return json.loads((HERE / "orbit" / "copies.json").read_text(encoding="utf-8"))


def keep(lon: float, lat: float, items: list[dict], side: float = 5000, scale: float = 2.0) -> None:
    """Copies of the ground around the robot, `side` metres wide. They serve until it leaves that ground."""
    folder = HERE / "orbit"
    folder.mkdir(exist_ok=True)
    x, y = math.radians(lon) * orbit.MARS, math.radians(lat) * orbit.MARS
    kept = []
    for item in items:
        ground = opened(item, "RED").piece(x, y, side, side, scale)[..., 0]
        low, high = np.nanpercentile(ground, (0.2, 99.8))
        image = np.nan_to_num(np.clip((ground - low) / (high - low), 0, 1) * 205 + 50).astype(np.uint8)
        file = f"{item['id']}.webp"
        cv2.imwrite(str(folder / file), image, [cv2.IMWRITE_WEBP_QUALITY, 72])
        kept.append({"id": item["id"], "date": item["date"], "file": file, "x0": x - side / 2, "y0": y + side / 2, "scale": scale, "page RED": item["page RED"]})
    (folder / "copies.json").write_text(json.dumps(kept, indent=1) + "\n", encoding="utf-8", newline="\n")


def opened(item: dict, kind: str) -> orbit.Photo | Copy:
    if "file" in item:
        image = cv2.imread(str(HERE / "orbit" / item["file"]), cv2.IMREAD_GRAYSCALE)
        return Copy(image, item["x0"], item["y0"], item["scale"])
    return orbit.open_photo(orbit.web(item[kind], picture.AGENT))


def look(item: dict) -> tuple[float, float]:
    """Where the camera was looking: compass direction in degrees, and how wide it sees."""
    w, a, b, c = (float(v) for v in item["attitude"].strip("()").split(","))
    x, y, z = (float(v) for v in item["camera"]["camera_vector"].strip("()").split(","))
    north = (1 - 2 * (b * b + c * c)) * x + 2 * (a * b - w * c) * y + 2 * (a * c + w * b) * z
    east = 2 * (a * b + w * c) * x + (1 - 2 * (a * a + c * c)) * y + 2 * (b * c - w * a) * z
    name = item["imageid"]
    if name.startswith("ZL0"):  # the last block of the name starts with the zoom, in millimetres
        wide = 2 * math.degrees(math.atan(12.2 / 2 / int(name.rsplit("_", 1)[1][:3])))
    else:  # the wide camera sees 96 degrees, and sends the photo in parts
        wide = 96 * int(item["extended"]["subframeRect"].strip("()").split(",")[2]) / 5120
    return math.degrees(math.atan2(east, north)) % 360, wide


def mark(ground: np.ndarray, side: float, wide: float) -> np.ndarray:
    """A small ring where the robot is, and a soft light to where it looks. The rest of the photo is untouched."""
    h, w = ground.shape[:2]
    big = 2  # drawn larger, then reduced, for soft edges
    layer = np.zeros((h * big, w * big), np.uint8)
    middle, far = (w * big // 2, h * big // 2), int(0.42 * h * big)
    wide = max(wide, 14)
    cv2.ellipse(layer, middle, (far, far), side - 90, -wide / 2, wide / 2, 255, -1, cv2.LINE_AA)
    light = cv2.resize(layer, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    yy, xx = np.mgrid[0:h, 0:w]
    away = np.hypot(xx - w / 2, yy - h / 2)[..., None] / (0.42 * h)
    light = light * np.clip(1 - away, 0, 1) * 0.55
    out = ground.astype(np.float32) * (1 - light) + np.array([205, 240, 255], np.float32) * light
    out = out.astype(np.uint8)
    middle, r = (w // 2, h // 2), max(9, w // 75)
    cv2.circle(out, middle, r, (20, 20, 20), max(4, w // 200), cv2.LINE_AA)
    cv2.circle(out, middle, r, (235, 250, 255), max(2, w // 400), cv2.LINE_AA)
    return out


def tone(ground: np.ndarray) -> np.ndarray:
    """From the numbers of the camera to a picture. Colour photos of this camera are infrared, red and blue-green."""
    low, high = (np.nanpercentile(ground, q, axis=(0, 1)) for q in (0.5, 99.7))
    out = np.clip((ground - low) / (high - low + 1e-6), 0, 1)
    out = np.nan_to_num(out) * 225 + 12
    return cv2.cvtColor(out[..., 0].astype(np.uint8), cv2.COLOR_GRAY2BGR) if out.shape[2] == 1 else out[..., ::-1].astype(np.uint8)


def before(lon: float, lat: float, items: list[dict], wide: float, side: float, angle: float, most: int = 8) -> dict | None:
    """The first photo of the list that fits the map and covers the whole piece, in colour when there is colour.
    When none covers it, a smaller piece. Never more than `most` photos, so a hard place does not take all day."""
    chart_ = chart()
    x, y = math.radians(lon) * orbit.MARS, math.radians(lat) * orbit.MARS
    fits: list[tuple[dict, orbit.Photo, tuple[float, float, float]]] = []

    def all_fits():
        yield from fits
        for item in items[len(tried) : most]:
            tried.append(item)
            photo = opened(item, "RED")
            found = fit(photo.piece(x, y, SIDE, SIDE, STEP)[..., 0], chart_, x, y)
            if found:
                fits.append((item, photo, found))
                yield fits[-1]

    tried: list[dict] = []
    for wide in (w for w in (wide, 1200, 600) if w <= wide):
        for item, grey, (east, north, match) in all_fits():
            for kind in ("COLOR", "RED"):
                if kind == "COLOR" and kind not in item:
                    continue
                photo = grey if kind == "RED" else opened(item, kind)
                if wide / photo.scale < 400:
                    continue  # too few pixels: our copies are coarser than the real photos
                if np.isnan(photo.piece(x + east, y + north, wide, wide * 2 / 3, 8)).any(axis=2).mean() > 0:
                    continue  # a quick look first
                piece = photo.piece(x + east, y + north, wide, wide * 2 / 3, max(photo.scale, wide / 1200))
                if np.isnan(piece).any(axis=2).mean() < 0.001:
                    view = mark(tone(piece), side, angle)
                    return {"id": item["id"], "date": item["date"], "kind": kind, "url": item["page " + kind], "picture": view, "off": math.hypot(east, north), "match": match, "wide": wide}
    return None


if __name__ == "__main__":
    from worlds import arrival, daily

    here = max(daily.path().values(), key=lambda p: p["sol"])
    keep(here["lon"], here["lat"], listed(here["lon"], here["lat"], arrival.LANDED)[:2])
    sys.exit(0)
