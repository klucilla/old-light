"""Searches any two LRO photos of the same ground for places that changed.

    uv run python -m worlds.pairs M108971316L M1488735380R        writes cache/pairs/<before>-<after>.json

This file finds the ground the two photos share, cuts it in pieces, lines them up (align.py), subtracts
(change.py) and keeps a table. Sizes and corners come from the archive, for each photo.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path
from urllib.request import Request

import cv2
import numpy as np

from .align import Alignment, align
from .change import changes, is_event
from .sources import RAW, Strip, lro, patient

HERE = Path(__file__).resolve().parent.parent
CACHE = HERE / "cache" / "pairs"
GRID = 1.5  # metres per pixel of the search
TALL, STEP = 2750.0, 2530.0  # metres along the photo: one piece, and from one piece to the next
MARGIN = 800.0  # metres added around a piece in the other photo: the archive rounds corners to 0.01 degree
NARROW = 1200.0  # metres: a thinner shared band is not searched
EDGE = 40 / 5064  # share of the columns at each side that never see the Moon
MOON = 1737400 * np.pi / 180  # metres per degree
ODE = "https://oderest.rsl.wustl.edu/live2/?target=moon&query=product&output=JSON&ihid=LRO&iid=LROC&pt=CDRNAC4"
MIRROR = ("https://pds.lroc.im-ldi.com/data/LRO-L-LROC-3-CDR-V1.0/", "https://pds.mcp.nasa.gov/data/store/img/lunar_reconnaissance_orbiter/pds4/lroc/lro-l-lroc-3-cdr/")


def ask(address: str, tries: int = 4) -> bytes:
    for k in range(tries):
        try:
            with patient(Request(address, headers={"User-Agent": "crater-hunt/1.0"}), 180) as reply:
                return reply.read()
        except OSError:
            if k == tries - 1:
                raise
            time.sleep(5 * (k + 1))
    raise AssertionError


@dataclass(frozen=True)
class Photo:
    """What the archive says about one photo."""

    name: str
    date: str
    url: str
    lines: int
    samples: int
    across: float  # metres per pixel
    down: float
    emission: float
    incidence: float
    sun_lat: float
    sun_lon: float
    corners: tuple[tuple[float, float], ...]  # longitude, latitude: upper right, lower right, lower left, upper left

    @classmethod
    def read(cls, product: dict) -> Photo:
        notes = product["ODE_notes"]["ODE_note"]
        row = next(csv.reader([notes[notes.index("NOTE: Index Record:") + 1].removeprefix("NOTE: ")]))
        row = [cell.strip() for cell in row]
        at = next(i for i in range(len(row) - 2) if row[i + 1] in ("5064", "2532") and row[i + 2] in ("8", "16"))
        number = [float(v) for v in row[at : at + 27]]
        lat, lon = number[19:27:2], number[20:27:2]
        return cls(
            name=product["Product_name"].split("C.")[0], date=product["UTC_start_time"][:10],
            url=product["LabelURL"].replace(*MIRROR).replace(".xml", ".IMG"),
            lines=int(number[0]), samples=int(number[1]), across=number[3], down=number[4],
            emission=number[6], incidence=number[7], sun_lat=number[11], sun_lon=number[12],
            corners=tuple(zip(lon, lat, strict=True)),
        )

    @property
    def middle(self) -> tuple[float, float]:
        lon = np.unwrap([c[0] for c in self.corners], period=360)
        return float(np.mean(lon) % 360), float(np.mean([c[1] for c in self.corners]))

    @property
    def sun_from(self) -> float:
        """Where the Sun is, in degrees from north to east, seen from the middle of the photo."""
        lon, lat = np.radians(self.middle)
        slon, slat = np.radians([self.sun_lon, self.sun_lat])
        return float(np.degrees(np.arctan2(np.sin(slon - lon) * np.cos(slat), np.cos(lat) * np.sin(slat) - np.sin(lat) * np.cos(slat) * np.cos(slon - lon))) % 360)

    def ground(self, about: tuple[float, float]) -> np.ndarray:
        """From (column, line, 1) to metres east and north of a place."""
        here = np.array([[self.samples, 0, 1], [self.samples, self.lines, 1], [0, self.lines, 1], [0, 0, 1]], float)
        there = [(((lon - about[0] + 180) % 360 - 180) * MOON * np.cos(np.radians(about[1])), (lat - about[1]) * MOON) for lon, lat in self.corners]
        return np.vstack([np.linalg.lstsq(here, np.array(there), rcond=None)[0].T, [0, 0, 1]])


def lookup(name: str) -> Photo:
    """From a name such as M108971316L. The answer is kept in cache/photos."""
    keep = HERE / "cache" / "photos" / f"{name}.json"
    if not keep.exists():
        found = json.loads(ask(f"{ODE}&results=m&productid=nac.{name.lower()}c"))["ODEResults"]["Products"]
        if isinstance(found, str):
            raise LookupError(f"{name} is not in the archive")
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_text(json.dumps(found["Product"]))
    return Photo.read(json.loads(keep.read_text()))


def sun_on_image(photo: Photo) -> tuple[float, float]:
    """Unit vector towards the Sun on the photo laid on square pixels: right, down."""
    east, north = np.sin(np.radians(photo.sun_from)), np.cos(np.radians(photo.sun_from))
    column, line = np.linalg.solve(photo.ground(photo.middle)[:2, :2], [east, north])
    v = np.array([column * photo.across, line * photo.down])
    return tuple(float(c) for c in v / np.hypot(*v))  # type: ignore[return-value]


def turn_between(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


@cache
def header(url: str) -> int:
    """Bytes before the first pixel, from the label."""
    keep = HERE / "cache" / "labels" / f"{Path(url).stem}.xml"
    if not keep.exists():
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_bytes(ask(url.replace(".IMG", ".xml")))
    return int(re.findall(r'<offset unit="byte">(\d+)</offset>', keep.read_text(encoding="utf8"))[-1])


@dataclass(frozen=True)
class Pair:
    before: Photo
    after: Photo

    @property
    def name(self) -> str:
        return f"{self.before.name}-{self.after.name}"

    def into_before(self) -> np.ndarray:
        """From (column, line, 1) of the later photo to the same in the earlier one, good to a few hundred metres."""
        about = self.after.middle
        return np.linalg.inv(self.before.ground(about)) @ self.after.ground(about)

    def pieces(self) -> list[tuple[int, int, int, int]]:
        """(top, bottom, left, right) in the later photo, only where the earlier one also looked."""
        a, b, m = self.after, self.before, self.into_before()
        tall, step = round(TALL / a.down), round(STEP / a.down)
        out = []
        for top in range(0, a.lines - tall + 1, step):
            columns = np.linspace(EDGE * a.samples, (1 - EDGE) * a.samples, 200)
            shared = np.ones(200, bool)
            for line in (top, top + tall):
                c, r, _ = m @ np.stack([columns, np.full(200, float(line)), np.ones(200)])
                shared &= (c > EDGE * b.samples) & (c < (1 - EDGE) * b.samples) & (r > 0) & (r < b.lines)
            if shared.sum() > 1 and np.ptp(columns[shared]) * a.across >= NARROW:
                out.append((top, top + tall, int(columns[shared].min()), int(columns[shared].max())))
        return out

    @property
    def km2(self) -> float:
        return sum((right - left) * self.after.across * STEP for *_, left, right in self.pieces()) / 1e6

    def window(self, piece: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        """The same ground in the earlier photo, with a margin."""
        top, bottom, left, right = piece
        b = self.before
        ends = self.into_before() @ np.array([[c, r, 1] for c in (left, right) for r in (top, bottom)], float).T
        dc, dr = MARGIN / b.across, MARGIN / b.down
        return (
            max(0, int(ends[1].min() - dr)), min(b.lines, int(ends[1].max() + dr)),
            max(round(EDGE * b.samples), int(ends[0].min() - dc)), min(round((1 - EDGE) * b.samples), int(ends[0].max() + dc)),
        )

    def around(self, lon: float, lat: float) -> tuple[int, int, int, int]:
        """One piece with a given place near the middle, for a crater whose position is published."""
        a, b, about = self.after, self.before, self.after.middle
        spot = np.array([((lon - about[0] + 180) % 360 - 180) * MOON * np.cos(np.radians(about[1])), (lat - about[1]) * MOON, 1])
        line = (np.linalg.inv(a.ground(about)) @ spot)[1]
        tall = round(TALL / a.down)
        top = int(np.clip(line - tall / 2, 0, a.lines - tall))
        columns = np.linspace(EDGE * a.samples, (1 - EDGE) * a.samples, 200)
        c, _, _ = self.into_before() @ np.stack([columns, np.full(200, top + tall / 2), np.ones(200)])
        shared = columns[(c > EDGE * b.samples) & (c < (1 - EDGE) * b.samples)]
        if len(shared) < 2 or np.ptp(shared) * a.across < NARROW:
            raise ValueError("The two photos share too little ground here")
        return top, top + tall, int(shared.min()), int(shared.max())

    def strips(self, there: list[tuple[int, int, int, int]] | None = None) -> tuple[Strip, Strip]:
        """The rows of each file that the search needs."""
        there = there or self.pieces()
        rows = [(p[0], p[1]) for p in map(self.window, there)], [(p[0], p[1]) for p in there]
        return tuple(  # type: ignore[return-value]
            Strip(f"{p.name}C", p.url, "NASA/GSFC/Intuitive Machines", header(p.url), p.samples, "<i2", min(r[0] for r in span), max(r[1] for r in span) - min(r[0] for r in span))
            for p, span in zip((self.before, self.after), rows, strict=True)
        )


def cut(strip: Strip, photo: Photo, window: tuple[int, int, int, int]) -> np.ndarray:
    """A piece of a photo on square pixels of GRID metres."""
    top, bottom, left, right = window
    piece = lro(strip, slice(top - strip.first, bottom - strip.first), slice(left, right))
    size = round(piece.shape[1] * photo.across / GRID), round(piece.shape[0] * photo.down / GRID)
    return cv2.resize(piece, size, interpolation=cv2.INTER_AREA if photo.across <= GRID else cv2.INTER_LINEAR)


def look(before: str, after: str, number: int, only: tuple[int, int, int, int] | None = None) -> dict:
    """One piece of one pair: the numbered one, or `only` when a single piece was downloaded."""
    cv2.setNumThreads(1)
    pair = Pair(lookup(before), lookup(after))
    piece = only or pair.pieces()[number]
    first, second = pair.strips([only] if only else None)
    out: dict = {"before": before, "after": after, "piece": number, "window": piece}
    try:
        base, seen, fit = line_up(pair, piece, first, second)
        found = changes(seen, base, sun_on_image(pair.after))
        return out | {
            "km2": round(float(np.isfinite(seen).sum()) * GRID**2 / 1e6 * (1 if only else STEP / TALL), 2),
            "match": round(fit.match, 2), "error_m": round(fit.error_px * GRID, 2),
            "changes": [
                {k: round(v, 3) for k, v in asdict(c).items()}
                | {"column": round(piece[2] + c.x * GRID / pair.after.across), "line": round(piece[0] + c.y * GRID / pair.after.down)}
                for c in found
            ],
        }
    except ValueError as error:
        return out | {"refused": str(error)}


def line_up(pair: Pair, piece: tuple[int, int, int, int], first: Strip, second: Strip) -> tuple[np.ndarray, np.ndarray, Alignment]:
    """The later photo, and the earlier one laid over it."""
    base = cut(second, pair.after, piece)
    other = cut(first, pair.before, pair.window(piece))
    fit = align(other, base, GRID, (GRID, GRID))
    seen = fit.warp(other)
    if np.isfinite(seen).mean() < 0.05:
        raise ValueError("The two photos agree almost nowhere")
    return base, seen, fit


def place(pair: Pair, spot: dict) -> tuple[float, float]:
    """Longitude and latitude, as good as the corners in the archive: a few hundred metres."""
    about = pair.after.middle
    east, north, _ = pair.after.ground(about) @ np.array([spot["column"], spot["line"], 1.0])
    return about[0] + east / (MOON * np.cos(np.radians(about[1]))), about[1] + north / MOON


def search(before: str, after: str, workers: int = 4) -> dict:
    """Downloads what is missing, searches every piece and saves the table."""
    CACHE.mkdir(parents=True, exist_ok=True)
    pair = Pair(lookup(before), lookup(after))
    keep = CACHE / f"{pair.name}.json"
    if keep.exists():
        return json.loads(keep.read_text())
    for strip in pair.strips():
        strip.download()
    count = len(pair.pieces())
    with ProcessPoolExecutor(workers) as pool:
        pieces = list(pool.map(look, [before] * count, [after] * count, range(count)))
    out = {"before": before, "after": after, "dates": [pair.before.date, pair.after.date], "pieces": pieces}
    keep.write_text(json.dumps(out))
    return out


def summary(result: dict) -> dict:
    pair = Pair(lookup(result["before"]), lookup(result["after"]))
    done = [p for p in result["pieces"] if "refused" not in p]
    events: list[dict] = []
    for s in sorted((s for p in done for s in p["changes"] if is_event(s)), key=lambda s: -s["score"]):
        # pieces overlap a little, so the same place can come up twice
        if all(np.hypot((s["column"] - t["column"]) * pair.after.across, (s["line"] - t["line"]) * pair.after.down) > 300 for t in events):
            events.append(s | dict(zip(("lon", "lat"), (round(v, 4) for v in place(pair, s)), strict=True)))
    return {
        "pair": pair.name, "dates": result["dates"], "km2": round(sum(p["km2"] for p in done), 1),
        "pieces": len(result["pieces"]), "refused": len(result["pieces"]) - len(done), "events": events,
    }


def main() -> None:
    result = search(*sys.argv[1:3])
    for p in result["pieces"]:
        if "refused" in p:
            print(f"{p['piece']:3} refused: {p['refused']}")
        else:
            print(f"{p['piece']:3} {p['km2']:5.1f} km2 match {p['match']:.2f} error {p['error_m']:.2f} m  {brief(p['changes'])}")
    print(json.dumps(summary(result), indent=1))


def brief(found: list[dict], count: int = 5) -> str:
    return " ".join(f"{'>' if is_event(s) else ''}{s['score']:.0f}/{s['halo']:.1f}/{s['light']:+.2f}" for s in found[:count])


if __name__ == "__main__":
    main()
