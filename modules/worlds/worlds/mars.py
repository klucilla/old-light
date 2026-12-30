"""Two photos of the same ground of Mars, by the CTX camera, one laid over the other.

The archive keeps each photo as one block of bytes, not compressed, so we ask only for the lines we need.
Where each photo is comes from the index of the archive, which counts longitude to the WEST and rounds it
to 0.01 degree. Its latitudes are planetographic, measured from the slope of the flattened planet. Maps and lists
use planetocentric ones, measured from the middle of it: at 40 degrees the two are 20 km apart. We turn them into
planetocentric when we read the index. So the index says roughly where to look, and the ground itself says the rest.
"""

from __future__ import annotations

import csv
import re
import time
from dataclasses import dataclass
from datetime import datetime
from functools import cache
from pathlib import Path
from urllib.request import Request

import cv2
import numpy as np

from .align import flatten, offsets
from .sources import patient

SITE = "https://planetarydata.jpl.nasa.gov/img/data/mro/ctx/"
AGENT = {"User-Agent": "OldLight/1.0 (+https://oldlight.refute.science)"}
DEGREE = 3389500 * np.pi / 180  # metres
FLAT = (3376.2 / 3396.19) ** 2  # the radius to the pole over the one to the equator, squared
WIDTH = 5056  # bytes in a line, and in the label before the first line
FIRST, LAST = 46, 5028  # the columns that see Mars
GRID = 6.0  # metres per pixel once laid on the ground, north up
MARGIN = 500  # lines added on each side in the earlier photo: the corners are rounded
PAUSE = 1.0  # seconds between two requests
NUMBERS = (
    "LINES", "EMISSION_ANGLE", "INCIDENCE_ANGLE", "CENTER_LONGITUDE", "CENTER_LATITUDE",
    *(f"{a}_{b}_{c}" for a in ("UPPER", "LOWER") for b in ("LEFT", "RIGHT") for c in ("LONGITUDE", "LATITUDE")),
    "SUB_SOLAR_LONGITUDE", "SUB_SOLAR_LATITUDE", "SOLAR_LONGITUDE",
)  # fmt: skip


def centric(latitude: np.ndarray) -> np.ndarray:
    """Planetographic latitude, in degrees, to planetocentric."""
    return np.degrees(np.arctan(FLAT * np.tan(np.radians(latitude))))


def read_index(folder: Path) -> dict[str, np.ndarray]:
    """The photos we can use: good quality, full resolution, full width, light and view not too low. Longitude to the EAST, latitude planetocentric."""
    label = (folder / "cumindex.lbl").read_text(encoding="latin1")
    names = [n.strip().strip('"') for n in re.findall(r"^\s*NAME\s*=\s*(.+?)\s*$", label, re.M)]
    at = {n: i for i, n in enumerate(names)}
    keep: list[list[str]] = []
    with (folder / "cumindex.tab").open(encoding="latin1") as f:
        for row in csv.reader(f):
            cell = lambda n: row[at[n]].strip()  # noqa: B023, E731
            if (cell("TARGET_NAME"), cell("DATA_QUALITY_DESC"), cell("SPATIAL_SUMMING"), cell("LINE_SAMPLES")) != ("MARS", "OK", "1", str(WIDTH)):
                continue
            if float(cell("INCIDENCE_ANGLE")) < 75 and float(cell("EMISSION_ANGLE")) < 30:
                keep.append(row)
    column = lambda n: np.array([r[at[n]].strip() for r in keep])  # noqa: E731
    out = {n.lower(): column(n).astype(float) for n in NUMBERS}
    for n in out:
        if n.endswith("longitude") and n != "solar_longitude":
            out[n] = (360 - out[n]) % 360
        if n.endswith("latitude"):
            out[n] = centric(out[n])
    out["name"] = column("PRODUCT_ID")
    out["path"] = np.array([f"{v.lower()}/data/{Path(p).name}" for v, p in zip(column("VOLUME_ID"), column("FILE_SPECIFICATION_NAME"), strict=True)])
    out["day"] = np.array([datetime.fromisoformat(t[:19] + "+00:00").timestamp() / 86400 for t in column("IMAGE_TIME")])
    return out


@dataclass(frozen=True)
class Shot:
    """What the index says about one photo."""

    name: str
    path: str
    day: float  # days since 1970
    lines: int
    incidence: float
    emission: float
    season: float  # solar longitude
    sun: tuple[float, float]  # longitude and latitude of the place under the Sun
    corners: tuple[tuple[float, float], ...]  # first line left and right, last line left and right
    centre: tuple[float, float]

    @classmethod
    def at(cls, index: dict[str, np.ndarray], i: int) -> Shot:
        v = lambda n: float(index[n][i])  # noqa: E731
        return cls(
            str(index["name"][i]), str(index["path"][i]), v("day"), int(v("lines")), v("incidence_angle"), v("emission_angle"), v("solar_longitude"),
            (v("sub_solar_longitude"), v("sub_solar_latitude")),
            tuple((v(f"{a}_{b}_longitude"), v(f"{a}_{b}_latitude")) for a in ("upper", "lower") for b in ("left", "right")),
            (v("center_longitude"), v("center_latitude")),
        )  # fmt: skip

    @property
    def date(self) -> str:
        return str(np.datetime64(int(self.day), "D"))

    def ground(self, about: tuple[float, float], column: np.ndarray, line: np.ndarray) -> np.ndarray:
        """Metres east and north of a place, for columns and lines of the photo. The track bends a little: the centre says how much."""
        metres = lambda p: np.array([((p[0] - about[0] + 180) % 360 - 180) * DEGREE * np.cos(np.radians(about[1])), (p[1] - about[1]) * DEGREE])  # noqa: E731
        a, b, c, d = (metres(p) for p in self.corners)
        u, v = np.asarray(column, float)[..., None] / WIDTH, np.asarray(line, float)[..., None] / self.lines
        bend = metres(self.centre) - (a + b + c + d) / 4
        return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v + 4 * v * (1 - v) * bend

    def find(self, about: tuple[float, float], spot: tuple[float, float] = (0.0, 0.0)) -> tuple[np.ndarray, np.ndarray]:
        """The column and line that see a spot, in metres from `about`, and how both move for one metre east and north."""
        p = np.array([WIDTH / 2, self.lines / 2])
        for _ in range(8):
            here = self.ground(about, *p)
            step = np.column_stack([self.ground(about, p[0] + 50, p[1]) - self.ground(about, p[0] - 50, p[1]), self.ground(about, p[0], p[1] + 50) - self.ground(about, p[0], p[1] - 50)]) / 100
            p = p + np.linalg.solve(step, np.asarray(spot) - here)
        return p, np.linalg.inv(step)

    def sun_from(self, place: tuple[float, float]) -> float:
        """Where the Sun is in the sky of a place, in degrees from north to east."""
        lon, lat, slon, slat = np.radians([*place, *self.sun])
        return float(np.degrees(np.arctan2(np.sin(slon - lon) * np.cos(slat), np.cos(lat) * np.sin(slat) - np.sin(lat) * np.cos(slat) * np.cos(slon - lon))) % 360)


_last = [0.0]


def lines(shot: Shot, first: int, count: int, keep: Path | None = None) -> np.ndarray:
    """A block of lines, from the disk if it is there. The numbers are proportional to light: the camera sends the square root."""
    path = keep / f"{shot.name}_{first}-{first + count}.bin" if keep else None
    size = count * WIDTH
    if path and path.exists() and path.stat().st_size == size:
        raw = np.fromfile(path, np.uint8)
    else:
        time.sleep(max(0.0, _last[0] + PAUSE - time.monotonic()))
        span = f"bytes={(1 + first) * WIDTH}-{(1 + first + count) * WIDTH - 1}"
        with patient(Request(SITE + shot.path, headers={**AGENT, "Range": span}), 120) as reply:
            body = reply.read() if reply.status == 206 else b""
        _last[0] = time.monotonic()
        if len(body) != size:
            raise OSError(f"{shot.name}: the archive did not send the lines we asked for")
        raw = np.frombuffer(body, np.uint8)
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
    return raw.reshape(count, WIDTH)


def light(raw: np.ndarray) -> np.ndarray:
    """From the numbers of the camera to light, with each column evened out. Empty where the camera saw nothing."""
    out = raw.astype(np.float32) ** 2
    out[(raw < 2) | (raw > 253)] = np.nan
    out[:, :FIRST] = out[:, LAST:] = np.nan
    seen = out[:, FIRST:LAST]
    usual = np.nanmedian(seen[:: max(1, len(seen) // 600)], 0)
    out[:, FIRST:LAST] = seen / np.where(usual > 0, usual, np.nan)
    return out


@dataclass
class Piece:
    """The same ground in both photos, north up, 6 metres per pixel."""

    about: tuple[float, float]  # longitude and latitude of the middle
    before: np.ndarray
    after: np.ndarray
    moved: tuple[float, float]  # metres that the index was wrong by, one photo against the other
    error: float  # median error of the fit, in pixels, on patches kept out of it
    share: float  # part of the patches that found their place
    into: np.ndarray  # from a pixel of the piece to a column and line of the later photo


def lay(image: np.ndarray, first: int, spot: np.ndarray, turn: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """A block of lines laid on the ground. `spot` and `turn` come from Shot.find."""
    w, h = size
    m = turn @ np.diag([GRID, -GRID])  # one pixel right is 6 m east, one down is 6 m south
    start = spot - m @ [w / 2, h / 2] - [0, first]
    return cv2.warpAffine(image, np.column_stack([m, start]), size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=np.nan)


def smooth_moves(where: np.ndarray, move: np.ndarray, score: np.ndarray, step: int, shape: tuple[int, int], width: float) -> tuple[np.ndarray, float, float]:
    """A smooth field through the moves of the patches, and its error on one patch in five that is kept out."""
    rows, cols = shape[0] // step + 1, shape[1] // step + 1
    grid = np.full((rows, cols, 2), np.nan, np.float32)
    weight = np.zeros((rows, cols), np.float32)
    r, c = (where[:, 1] // step).astype(int), (where[:, 0] // step).astype(int)
    grid[r, c], weight[r, c] = move, np.where(score > 0.3, score, 0)
    share = float((score > 0.3).mean())
    out = (np.add.outer(np.arange(rows) * 2, np.arange(cols)) % 5 == 0) & (weight > 0)

    def field(w: np.ndarray) -> np.ndarray:
        near = lambda im: cv2.GaussianBlur(im, (0, 0), width / step)  # noqa: E731
        total = near(w) + 1e-6
        middle = [float(np.median(grid[..., i][w > 0])) for i in (0, 1)]
        return np.stack([near(w * np.nan_to_num(grid[..., i] - middle[i])) / total + middle[i] for i in (0, 1)], -1)

    fit = np.where(out, 0, weight).astype(np.float32)
    for _ in range(3):  # drops the patches that disagree with their neighbours
        off = np.hypot(*np.moveaxis(grid - field(fit), -1, 0))
        fit = np.where(np.nan_to_num(off, nan=99) < max(3.5 * float(np.median(off[fit > 0])), 0.7), fit, 0).astype(np.float32)
    left = np.hypot(*np.moveaxis(grid - field(fit), -1, 0))[out]
    x, y = np.meshgrid(np.arange(shape[1], dtype=np.float32) / step - 0.5, np.arange(shape[0], dtype=np.float32) / step - 0.5)
    whole = field(fit)
    return np.stack([cv2.remap(whole[..., i], x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for i in (0, 1)], -1), float(np.median(left)), share


def shift(before: np.ndarray, after: np.ndarray) -> tuple[float, float]:
    """The one move that puts most of the ground in place, looked for up to 3 km away."""
    small = lambda im: cv2.resize(im, None, fx=0.125, fy=0.125, interpolation=cv2.INTER_AREA)  # noqa: E731
    a, b = small(before), small(after)
    fill = lambda im: np.where(np.isfinite(im), flatten(np.nan_to_num(im, nan=float(np.nanmedian(im))), 10, 0.8), 0).astype(np.float32)  # noqa: E731
    reach = 62
    wide = cv2.copyMakeBorder(fill(a), reach, reach, reach, reach, cv2.BORDER_CONSTANT, value=0)
    mask = lambda im: np.isfinite(im).astype(np.float32)  # noqa: E731
    seen = cv2.copyMakeBorder(mask(a), reach, reach, reach, reach, cv2.BORDER_CONSTANT, value=0)
    fit = cv2.matchTemplate(wide, fill(b), cv2.TM_CCORR)
    norm = np.sqrt(np.maximum(cv2.matchTemplate(wide * wide, mask(b), cv2.TM_CCORR) * cv2.matchTemplate(seen, fill(b) ** 2, cv2.TM_CCORR), 1))
    shared = cv2.matchTemplate(seen, mask(b), cv2.TM_CCORR)
    fit = np.where(shared > 0.5 * shared.max(), fit / norm, -1)
    _, top, _, (i, j) = cv2.minMaxLoc(fit.astype(np.float32))
    if top < 0.15:
        raise ValueError(f"The two photos do not show the same ground: {top:.2f}")
    return (i - reach) * 8.0, (j - reach) * 8.0


def ground_of(after: Shot, first: int, count: int) -> tuple[tuple[float, float], np.ndarray]:
    """The middle of a piece, as longitude and latitude, and its four corners in metres from there."""
    middle = after.ground(after.centre, WIDTH / 2, first + count / 2)
    about = (after.centre[0] + middle[0] / DEGREE / np.cos(np.radians(after.centre[1])), after.centre[1] + middle[1] / DEGREE)
    return about, after.ground(about, np.array([0, WIDTH, 0, WIDTH]), np.array([first, first, first + count, first + count]))


def same_ground(other: Shot, about: tuple[float, float], edge: np.ndarray) -> tuple[int, int]:
    """The lines of another photo that see the piece, with a margin."""
    reach = [other.find(about, e)[0][1] for e in edge]
    start, end = max(0, int(min(reach)) - MARGIN), min(other.lines, int(max(reach)) + MARGIN)
    if end - start < 1200:
        raise ValueError("The two photos share too little ground")
    return start, end


def lay_pair(before: Shot, after: Shot, first: int, count: int, keep: Path | None = None) -> Piece:
    """Lines `first` to `first + count` of the later photo, and the same ground in the earlier one."""
    about, edge = ground_of(after, first, count)
    size = tuple(int(2 * np.abs(edge[:, i]).max() / GRID) + 2 for i in (0, 1))
    spot, turn = after.find(about)
    new = lay(light(lines(after, first, count, keep)), first, spot, turn, size)
    into = np.column_stack([turn @ np.diag([GRID, -GRID]), spot - turn @ np.diag([GRID, -GRID]) @ [size[0] / 2, size[1] / 2]])
    spot, turn = before.find(about)
    start, end = same_ground(before, about, edge)
    raw = light(lines(before, start, end - start, keep))
    old = lay(raw, start, spot, turn, size)
    jump = shift(old, new)
    m = turn @ np.diag([GRID, -GRID])
    x, y = np.meshgrid(np.arange(size[0], dtype=np.float32), np.arange(size[1], dtype=np.float32))
    move = np.zeros((*x.shape, 2), np.float32) + np.float32(jump)
    origin = spot - m @ [size[0] / 2, size[1] / 2] - [0, start]

    def seen(move: np.ndarray, how: int) -> np.ndarray:
        px, py = x + move[..., 0], y + move[..., 1]
        return cv2.remap(raw, (m[0, 0] * px + m[0, 1] * py + origin[0]).astype(np.float32), (m[1, 0] * px + m[1, 1] * py + origin[1]).astype(np.float32), how, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)

    half = lambda im: cv2.resize(im, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)  # noqa: E731
    fill = lambda im: np.nan_to_num(im, nan=1.0)  # noqa: E731
    error = share = 0.0
    for scale, step, reach_px, width in ((2, 64, 14, 260), (1, 64, 7, 160), (1, 48, 4, 110)):
        a, b = seen(move, cv2.INTER_LINEAR), new
        if scale == 2:
            a, b = half(a), half(b)
        hidden = ~np.isfinite(b)
        where, off, score = offsets(a, fill(b), step, 24, reach_px)
        inside = ~hidden[where[:, 1].astype(int), where[:, 0].astype(int)]
        where, off, score = where[inside], off[inside], score[inside]
        if (score > 0.3).sum() < 60:
            raise ValueError("The two photos share too few landmarks")
        extra, error, share = smooth_moves(where, off, score, step, b.shape, width)
        if scale == 2:
            extra = 2 * cv2.resize(extra, size, interpolation=cv2.INTER_LINEAR)
            error *= 2
        move = move + extra
    return Piece(about, seen(move, cv2.INTER_LINEAR), new, (jump[0] * GRID, -jump[1] * GRID), error, share, into)
