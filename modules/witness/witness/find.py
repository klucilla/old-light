"""The search itself: which exposures cover this point, and were made between two moments?

It needs no network, so the answer key can test it on recorded archive answers.
"""
from collections.abc import Iterable, Mapping
from math import atan2, cos, radians, sin

JD_TO_MJD = 2400000.5


def tangent(ra: float, dec: float, ra0: float, dec0: float) -> tuple[float, float] | None:
    """Flat coordinates around (ra0, dec0), in radians. None when the point is on the other half of the sky."""
    a, d, d0 = radians(ra - ra0), radians(dec), radians(dec0)
    depth = sin(d0) * sin(d) + cos(d0) * cos(d) * cos(a)
    if depth <= 0:
        return None
    return cos(d) * sin(a) / depth, (cos(d0) * sin(d) - sin(d0) * cos(d) * cos(a)) / depth


def covers(corners: list[tuple[float, float]], ra: float, dec: float) -> bool:
    """True when the image contains the point. The corners go around it in order."""
    flat = [tangent(a, d, ra, dec) for a, d in corners]
    if any(p is None for p in flat):
        return False
    inside = False
    for (x1, y1), (x2, y2) in zip(flat, flat[1:] + flat[:1]):
        if (y1 > 0) != (y2 > 0) and x1 + (x2 - x1) * (-y1) / (y2 - y1) > 0:
            inside = not inside
    return inside


def around(corners: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Puts corners in order around their centre, so that no two sides cross."""
    a0, d0 = corners[0]
    flat = [tangent(a, d, a0, d0) for a, d in corners]
    cx, cy = sum(p[0] for p in flat) / len(flat), sum(p[1] for p in flat) / len(flat)
    order = sorted(range(len(flat)), key=lambda i: atan2(flat[i][1] - cy, flat[i][0] - cx))
    return [corners[i] for i in order]


def witnesses(rows: Iterable[Mapping[str, str]], ra: float, dec: float, start: float, end: float) -> list[Mapping[str, str]]:
    """Exposures that cover the point and have any part between `start` and `end` (MJD), oldest first."""
    found = []
    for row in rows:
        begin = float(row["obsjd"]) - JD_TO_MJD
        finish = begin + float(row["exptime"]) / 86400
        if finish > start and begin < end and covers(around([(float(row[f"ra{i}"]), float(row[f"dec{i}"])) for i in (1, 2, 3, 4)]), ra, dec):
            found.append(row)
    return sorted(found, key=lambda r: float(r["obsjd"]))
