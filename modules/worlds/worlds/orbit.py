"""A piece of a very large photo from orbit, without downloading the photo.

The US Geological Survey keeps each HiRISE photo as a cloud-optimised GeoTIFF: small tiles and ready-made smaller
copies inside one file. We read the table of contents, then only the tiles we need. Only what these files use is here:
deflate, horizontal differencing, 8 or 16 bits.
"""

from __future__ import annotations

import math
import struct
import time
import zlib
from collections.abc import Callable
from dataclasses import dataclass
from urllib.request import Request, urlopen

import cv2
import numpy as np

MARS = 3396190.0  # metres, the sphere both files use
SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 11: 4, 12: 8, 13: 4, 16: 8, 18: 8}
Reader = Callable[[int, int], bytes]  # first byte, how many


def web(url: str, agent: str, pause: float = 0.2) -> Reader:
    def read(first: int, count: int) -> bytes:
        for k in range(4):
            try:
                ask = Request(url, headers={"User-Agent": agent, "Range": f"bytes={first}-{first + count - 1}"})
                with urlopen(ask, timeout=60) as answer:
                    if answer.status != 206:
                        raise OSError("the server ignored the range")
                    time.sleep(pause)
                    return answer.read()
            except OSError:
                if k == 3:
                    raise
                time.sleep(3 * 2**k)
        raise AssertionError

    return read


@dataclass
class Level:
    width: int
    height: int
    tile: int
    bands: int
    dtype: np.dtype
    compression: int
    predictor: int
    where: tuple[tuple[int, int, str], tuple[int, int, str]]  # the tables of the tiles: first byte, size, type

    def tables(self, read: Reader) -> tuple[np.ndarray, np.ndarray]:
        """Where each tile is and how long it is. Read only for the level in use, because these tables are long."""
        if not hasattr(self, "_tables"):
            self._tables = tuple(np.frombuffer(read(first, size), code) for first, size, code in self.where)
        return self._tables


@dataclass
class Photo:
    read: Reader
    x0: float  # metres, left edge
    y0: float  # metres, top edge
    scale: float  # metres per pixel of the first level
    levels: list[Level]
    empty: float

    def spot(self, lon: float, lat: float) -> tuple[float, float]:
        return math.radians(lon) * MARS, math.radians(lat) * MARS

    def piece(self, x: float, y: float, wide: float, tall: float, scale: float) -> np.ndarray:
        """The ground around (x, y), `wide` by `tall` metres, at `scale` metres per pixel. NaN where there is no photo."""
        level, step = self.levels[0], self.scale
        for one in self.levels:
            s = self.scale * self.levels[0].width / one.width
            if s <= scale * 1.05:
                level, step = one, s
        cols, rows = round(wide / step), round(tall / step)
        left, top = round((x - wide / 2 - self.x0) / step), round((self.y0 - y - tall / 2) / step)
        out = np.full((rows, cols, level.bands), np.nan, np.float32)
        across = math.ceil(level.width / level.tile)
        offsets, counts = level.tables(self.read)
        for ty in range(max(0, top // level.tile), min(math.ceil(level.height / level.tile), (top + rows - 1) // level.tile + 1)):
            for tx in range(max(0, left // level.tile), min(across, (left + cols - 1) // level.tile + 1)):
                k = ty * across + tx
                if not counts[k]:
                    continue
                block = self._tile(level, int(offsets[k]), int(counts[k]))
                oy, ox = ty * level.tile - top, tx * level.tile - left
                a, b = max(0, oy), max(0, ox)
                c, d = min(rows, oy + level.tile), min(cols, ox + level.tile)
                out[a:c, b:d] = block[a - oy : c - oy, b - ox : d - ox]
        size = (round(wide / scale), round(tall / scale))
        return cv2.resize(out, size, interpolation=cv2.INTER_AREA).reshape(size[1], size[0], level.bands)

    def _tile(self, level: Level, first: int, count: int) -> np.ndarray:
        data = self.read(first, count)
        if level.compression in (8, 32946):
            data = zlib.decompress(data)
        elif level.compression != 1:
            raise ValueError(f"compression {level.compression}")
        block = np.frombuffer(data, level.dtype).reshape(level.tile, level.tile, level.bands)
        if level.predictor == 2:
            block = np.cumsum(block, axis=1, dtype=level.dtype.newbyteorder("="))
        elif level.predictor != 1:
            raise ValueError(f"predictor {level.predictor}")
        real = block.astype(np.float32)
        real[(block == self.empty).all(axis=2)] = np.nan
        return real


def open_photo(read: Reader) -> Photo:
    head = read(0, 65536)
    e = "<" if head[:2] == b"II" else ">"
    big = struct.unpack(e + "H", head[2:4])[0] == 43
    at = struct.unpack(e + "Q", head[8:16])[0] if big else struct.unpack(e + "I", head[4:8])[0]
    levels: list[Level] = []
    place: tuple[float, float, float] | None = None
    empty = 0.0

    def look(first: int, count: int) -> bytes:
        return head[first : first + count] if first + count <= len(head) else read(first, count)

    while at:
        n = struct.unpack(e + ("Q" if big else "H"), look(at, 8 if big else 2))[0]
        entry, start = (20, at + 8) if big else (12, at + 2)
        table = look(start, n * entry + 8)
        tags: dict = {}
        for k in range(n):
            row = table[k * entry : (k + 1) * entry]
            tag, kind = struct.unpack(e + "HH", row[:4])
            count = struct.unpack(e + ("Q" if big else "I"), row[4 : 12 if big else 8])[0]
            value = row[12 if big else 8 :]
            size = SIZES.get(kind, 1) * count
            code = {1: "u1", 3: "u2", 4: "u4", 12: "f8", 16: "u8", 11: "f4", 9: "i4"}.get(kind)
            if tag in (324, 325):
                inside = size <= len(value)
                first = start + k * entry + (12 if big else 8) if inside else struct.unpack(e + ("Q" if big else "I"), value)[0]
                tags[tag] = first, size, e + (code or "u4")
                continue
            if size > len(value):
                value = look(struct.unpack(e + ("Q" if big else "I"), value)[0], size)
            tags[tag] = np.frombuffer(value[:size], e + code) if code else value[:size]
        if 324 in tags and int(tags.get(254, [0])[0]) in (0, 1):
            bits, form = int(tags[258][0]), int(tags.get(339, [1])[0])
            levels.append(
                Level(
                    int(tags[256][0]), int(tags[257][0]), int(tags[322][0]), int(tags.get(277, [1])[0]),
                    np.dtype(f"{e}{'uif'[form - 1]}{bits // 8}"), int(tags.get(259, [1])[0]), int(tags.get(317, [1])[0]),
                    (tags[324], tags[325]),
                )
            )  # fmt: skip
        if 33550 in tags and 33922 in tags:
            place = float(tags[33922][3]), float(tags[33922][4]), float(tags[33550][0])
        if 42113 in tags:
            empty = float(bytes(tags[42113]).split(b"\0")[0])
        at = struct.unpack(e + ("Q" if big else "I"), table[n * entry : n * entry + (8 if big else 4)])[0]
    if place is None or not levels:
        raise ValueError("not a map-projected tiled photo")
    return Photo(read, *place, levels, empty)
