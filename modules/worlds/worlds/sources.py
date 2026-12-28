"""The original images: where they live, which part of each file we need, and how to open it.

All files are uncompressed, so we ask the archive for a block of rows instead of the whole file.

    uv run python -m worlds.sources        downloads what is missing into raw/ (2.2 GB)
"""

from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import cv2
import numpy as np

RAW = Path(__file__).resolve().parent.parent / "raw"
PARTS = 4
NAC_SCALE = 3.05185094759972e-05  # SCALING_FACTOR in the label: stored integer to I/F
NAC_FIRST_VALID = -32752  # VALID_MINIMUM in the label


def patient(request: Request, timeout: float):  # noqa: ANN201
    """Opens an address. When the server says there were too many requests, or is out, it waits longer each time."""
    for k in range(7):
        try:
            return urlopen(request, timeout=timeout)
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or k == 6:
                raise
            asked = error.headers.get("Retry-After", "")
            time.sleep(min(900, max(int(asked) if asked.isdigit() else 0, 20 * 2**k)))
    raise AssertionError


@dataclass(frozen=True)
class Strip:
    """A block of rows inside an uncompressed image file."""

    name: str
    url: str
    credit: str
    header: int  # bytes before the first pixel
    width: int  # pixels per row
    dtype: str
    first: int  # first row we need
    rows: int

    @property
    def path(self) -> Path:
        return RAW / f"{self.name}_rows{self.first}-{self.first + self.rows}.bin"

    def open(self) -> np.memmap:
        return np.memmap(self.path, self.dtype, "r", shape=(self.rows, self.width))

    def download(self) -> None:
        size = self.rows * self.width * 2
        if self.path.exists() and self.path.stat().st_size == size:
            return
        RAW.mkdir(exist_ok=True)
        start = self.header + self.first * self.width * 2
        edges = [size * i // PARTS for i in range(PARTS + 1)]

        def part(i: int) -> Path:
            """Resumes from what an earlier run already saved."""
            path, want = self.path.with_suffix(f".{i}.part"), edges[i + 1] - edges[i]
            have = path.stat().st_size if path.exists() else 0
            if have < want:
                span = f"bytes={start + edges[i] + have}-{start + edges[i + 1] - 1}"
                with patient(Request(self.url, headers={"Range": span}), 60) as reply, path.open("ab") as out:
                    if reply.status != 206:
                        raise RuntimeError(f"{self.url} did not send a part of the file")
                    while block := reply.read(1 << 20):
                        out.write(block)
            if path.stat().st_size != want:
                raise RuntimeError(f"{path.name} has the wrong size")
            return path

        with ThreadPoolExecutor(PARTS) as pool:
            parts = list(pool.map(part, range(PARTS)))
        with self.path.open("wb") as out:
            for p in parts:
                with p.open("rb") as f:
                    while block := f.read(1 << 24):
                        out.write(block)
        for p in parts:
            p.unlink()
        print(f"{self.path.name}  {size / 1e6:.0f} MB")


# Raw film scans are in the public domain: https://apollo.im-ldi.com/ABOUT_SCANS/index.html
APOLLO = Strip(
    name="AS15-P-9527_0004",
    url="https://data.lroc.im-ldi.com/data/pancam/AS15/raw/AS15-P-9527_0004.tif",
    credit="NASA/JSC/Arizona State University",
    header=203881, width=39793, dtype="<u2", first=7500, rows=10000,
)
_PDS = "https://pds.mcp.nasa.gov/data/store/img/lunar_reconnaissance_orbiter/pds4/lroc/lro-l-lroc-3-cdr/"
LRO_2009 = Strip(
    name="M108971316LC",
    url=_PDS + "LROLRC_1001/DATA/MAP/2009273/NAC/M108971316LC.IMG",
    credit="NASA/GSFC/Intuitive Machines",
    header=5064, width=5064, dtype="<i2", first=0, rows=52224,
)
LRO_2009_RIGHT = Strip(  # the twin camera, same second, ground next door: used only to measure false alarms
    name="M108971316RC",
    url=_PDS + "LROLRC_1001/DATA/MAP/2009273/NAC/M108971316RC.IMG",
    credit="NASA/GSFC/Intuitive Machines",
    header=5064, width=5064, dtype="<i2", first=0, rows=52224,
)
LRO_2024 = Strip(
    name="M1488735380RC",
    url=_PDS + "LROLRC_1061C/DATA/ESM5/2024348/NAC/M1488735380RC.IMG",
    credit="NASA/GSFC/Intuitive Machines",
    header=5064, width=5064, dtype="<i2", first=9000, rows=36000,
)
ALL = (APOLLO, LRO_2009, LRO_2009_RIGHT, LRO_2024)

# Maps for the turning Moon and the dive. The search does not use them.
_USGS = (
    "https://planetarymaps.usgs.gov/cgi-bin/mapserv?map=/maps/earth/moon_simp_cyl.map&SERVICE=WMS&VERSION=1.1.1"
    "&REQUEST=GetMap&LAYERS=LROC_WAC&STYLES=&SRS=EPSG:4326&FORMAT=image/png"
)
MAPS = {  # west, south, east, north in degrees
    "wac_wide.png": _USGS + "&BBOX=20,-3,61,37&WIDTH=1640&HEIGHT=1600",
    "wac_near.png": _USGS + "&BBOX=38,14.5,43,19.3&WIDTH=1600&HEIGHT=1536",
    "lroc_color_poles_4k.tif": "https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_poles_4k.tif",
}


def download_maps() -> None:
    for name, url in MAPS.items():
        if not (RAW / name).exists():
            with urlopen(Request(url, headers={"User-Agent": "map-download/1.0"}), timeout=120) as answer:
                data = answer.read()
            (RAW / name).write_bytes(data)


def shrink(block: np.ndarray, down: int, across: int) -> np.ndarray:
    """Averages blocks of `down` rows by `across` columns."""
    h, w = block.shape[0] // down, block.shape[1] // across
    return cv2.resize(block[: h * down, : w * across].astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)


def lro(strip: Strip, rows: slice, columns: slice, down: int = 1, across: int = 1) -> np.ndarray:
    """Calibrated brightness (I/F). Pixels without data take the middle value of the block."""
    block = np.array(strip.open()[rows, columns])
    empty = block < NAC_FIRST_VALID
    out = block.astype(np.float32) * NAC_SCALE
    if empty.any():
        out[empty] = np.median(out[~empty])
    return shrink(out, down, across)


def film(rows: slice, columns: slice, down: int = 1, across: int = 1) -> np.ndarray:
    """The scanned film. Bigger numbers are brighter ground."""
    return shrink(np.array(APOLLO.open()[rows, columns]), down, across)


if __name__ == "__main__":
    for strip in ALL:
        strip.download()
    download_maps()
    sys.exit(0)
