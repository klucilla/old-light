"""Draws the places for the two tests of the search on Mars. It reads tables only, and opens no photo.

    uv run python -m worlds.mars_lots        writes hunts/mars-known.csv and hunts/mars-random.csv

It needs three files in raw/mars/catalog/: cumindex.lbl and cumindex.tab, from index/ of the volume mrox_5626
of the CTX archive, and daubar.xlsx, from https://doi.org/10.5281/zenodo.6604912.
"""

from __future__ import annotations

import csv
import re
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

import numpy as np

from .mars import DEGREE, WIDTH, Shot, ground_of, read_index

HERE = Path(__file__).resolve().parent.parent
CATALOG, HUNTS = HERE / "raw" / "mars" / "catalog", HERE / "hunts"
SEED = 20261230
BAND = 40.0  # degrees of latitude: beyond it, frost comes and goes every winter
STORMS = ((13684, 13806), (17680, 17801))  # days since 1970: 20 June to 20 October 2007, 29 May to 27 September 2018
NEW = 18231.0  # 1 December 2019, the last photo of the search of Wagstaff and others
GAP = 300.0  # days between the two photos
LIGHT = (10.0, 20.0)  # degrees: height of the Sun, and the side it comes from
LOOSE = (20.0, 40.0)  # the same, for the third photo
SIDE, END = 300, 400  # columns and lines between a place and the edge of a photo
TALL = 4096  # lines of a piece
FAR = 40000.0  # metres: a random place is never this close to a known impact or to another random place
CLEAR = 45000.0  # metres between the middles of two pieces, so that they never share ground: a piece is about 28 by 25 km
TOGETHER = 60000.0  # metres: known impacts closer than this go to the same part
KNOWN = {"tuning": 120, "closed": 120}
RANDOM = {"tuning": 168, "closed": 336}  # pieces that have to be searched: two weeks and four weeks of 12 a day
SPARE = 1.5  # more places are drawn, in order, for the pieces that cannot be lined up


def turn(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def apart(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Metres between two places."""
    (x, y), (u, v) = np.radians(a), np.radians(b)
    h = np.sin((v - y) / 2) ** 2 + np.cos(y) * np.cos(v) * np.sin((u - x) / 2) ** 2
    return float(2 * DEGREE * np.degrees(np.arcsin(np.sqrt(h))))


def cover(index: dict[str, np.ndarray], place: tuple[float, float]) -> list[Shot]:
    """The photos that show a place, away from their edges and from the two great dust storms."""
    lon, lat = place
    near = (np.abs(index["center_latitude"] - lat) < 4) & (np.abs((index["center_longitude"] - lon + 180) % 360 - 180) < 2 / np.cos(np.radians(lat)))
    out = []
    for i in np.flatnonzero(near):
        shot = Shot.at(index, int(i))
        if any(a <= shot.day < b for a, b in STORMS):
            continue
        (column, line), _ = shot.find(place)
        if SIDE < column < WIDTH - SIDE and END < line < shot.lines - END and shot.lines >= TALL:
            out.append(shot)
    return out


def alike(a: Shot, b: Shot, place: tuple[float, float], limit: tuple[float, float]) -> float | None:
    """How different the light of two photos is, or nothing when it is too different."""
    high, side = abs(a.incidence - b.incidence), turn(a.sun_from(place), b.sun_from(place))
    return high / limit[0] + side / limit[1] if high <= limit[0] and side <= limit[1] else None


def choose(shots: list[Shot], place: tuple[float, float], *, before: float = np.inf, after: float = -np.inf) -> tuple[Shot, Shot, Shot] | str:
    """The earlier, the later and the third photo of a place, or why there are none. The pair is the one with the most similar light."""
    old, new = [s for s in shots if s.day <= before], [s for s in shots if s.day >= after]
    if not old:
        return "no photo before"
    if not new:
        return "no photo after"
    pairs = [(d, a, b) for b in new for a in old if b.day - a.day >= GAP and (d := alike(a, b, place, LIGHT)) is not None]
    if not pairs:
        return "no pair with the same light"
    _, a, b = min(pairs, key=lambda p: (p[0], p[1].name, p[2].name))
    thirds = [(d, s) for s in shots if s not in (a, b) and (d := alike(s, b, place, LOOSE)) is not None]
    if not thirds:
        return "no third photo"
    return a, b, min(thirds, key=lambda p: (p[0], p[1].name))[1]


def start(shot: Shot, place: tuple[float, float], lot: float) -> int:
    """The first line of the piece. The lot, from 0 to 1, says how far down the piece the place is."""
    line = shot.find(place)[0][1]
    return int(np.clip(line - END - lot * (TALL - 2 * END), 0, shot.lines - TALL))


def daubar(path: Path) -> list[dict[str, str]]:
    """The table of Daubar and others (2022), by the letter of the column."""
    space = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(path) as z:
        words = ["".join(t.text or "" for t in s.iter(space + "t")) for s in ElementTree.fromstring(z.read("xl/sharedStrings.xml"))]
        rows = list(ElementTree.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(space + "row"))[1:]
    value = lambda c: words[int(c.find(space + "v").text)] if c.get("t") == "s" else c.find(space + "v").text  # noqa: E731
    return [{re.sub(r"\d", "", c.get("r")): value(c) for c in row if c.find(space + "v") is not None} for row in rows]


def middle(found: tuple[Shot, Shot, Shot], place: tuple[float, float], lot: float) -> tuple[float, float]:
    """Longitude and latitude of the middle of a piece."""
    return ground_of(found[1], start(found[1], place, lot), TALL)[0]


def opened(folder: Path) -> list[tuple[float, float]]:
    """The middles of the pieces that were opened before this draw. They can only be in the tuning part."""
    with (folder / "mars-opened.csv").open(encoding="utf8") as f:
        return [(float(r["lon"]), float(r["lat"])) for r in csv.DictReader(f)]


def groups(places: list[tuple[float, float]], middles: list[tuple[float, float]] | None = None) -> list[int]:
    """Places closer than TOGETHER, or with pieces closer than CLEAR, also through others, get the same number."""
    of = list(range(len(places)))
    for i, a in enumerate(places):
        for j in range(i):
            if of[i] != of[j] and (apart(a, places[j]) < TOGETHER or (middles and apart(middles[i], middles[j]) < CLEAR)):
                of = [of[j] if g == of[i] else g for g in of]
    return of


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf8", newline="") as f:
        table = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        table.writeheader()
        table.writerows(rows)


def photos(found: tuple[Shot, Shot, Shot] | str, place: tuple[float, float], lot: float) -> dict:
    if isinstance(found, str):
        return dict.fromkeys(("before", "after", "third", "first_line", "middle_lat", "middle_lon"), "")
    lon, lat = middle(found, place, lot)
    return {
        "before": found[0].name, "after": found[1].name, "third": found[2].name, "first_line": start(found[1], place, lot),
        "middle_lat": round(lat, 4), "middle_lon": round(lon % 360, 4),
    }  # fmt: skip


def main() -> None:
    index = read_index(CATALOG)
    rng = np.random.default_rng(SEED)
    seen = opened(HUNTS)
    known, middles = [], []
    for row in daubar(CATALOG / "daubar.xlsx"):
        place = (float(row["C"]) % 360, float(row["B"]))
        found: tuple[Shot, Shot, Shot] | str
        if abs(place[1]) > BAND:
            found = "too far from the equator"
        elif row.get("L") not in ("dark", "dual"):
            found = "no dark soil around it"
        else:
            try:  # Excel counts days from 1900
                before, after = (float(row[c]) - 25569 for c in "PS")
            except (KeyError, ValueError):
                found = "no dates"
            else:
                found = choose(cover(index, place), place, before=before + 1, after=after)
        lot = float(rng.random())
        if not isinstance(found, str):
            middles.append(middle(found, place, lot))
        known.append({"site": row["A"], "lat": place[1], "lon": place[0], "tone": row.get("L", ""), "diameter_m": row.get("M", ""), "part": found if isinstance(found, str) else "", **photos(found, place, lot)})
    usable = [r for r in known if not r["part"]]
    group = groups([(r["lon"], r["lat"]) for r in usable], middles)
    first = {g for g, m in zip(group, middles, strict=True) if any(apart(m, s) < CLEAR for s in seen)}
    order = sorted((int(g) for g in rng.permutation(sorted(set(group)))), key=lambda g: g not in first)
    left = dict(KNOWN)
    for g in order:  # a whole group at a time, to the first part where it still fits
        mine = [r for r, h in zip(usable, group, strict=True) if h == g]
        part = next((p for p, n in left.items() if len(mine) <= n and (g not in first or p == "tuning")), "left over")
        if part in left:
            left[part] -= len(mine)
        for r in mine:
            r["part"] = part
    write(HUNTS / "mars-known.csv", known)
    print(Counter(r["part"] for r in known))

    taken = [(r["lon"], r["lat"]) for r in known]
    middles += seen
    drawn, why = [], Counter()
    need = {p: int(n * SPARE) for p, n in RANDOM.items()}
    while len(drawn) < sum(need.values()):
        place = (round(float(rng.uniform(0, 360)), 4), round(float(np.degrees(np.arcsin(rng.uniform(-1, 1) * np.sin(np.radians(BAND))))), 4))
        lot = float(rng.random())
        near = any(abs(s[1] - place[1]) < 1 and apart(s, place) < FAR for s in taken)
        found = "too close to another place" if near else choose(cover(index, place), place, after=NEW)
        if not isinstance(found, str) and any(apart(middle(found, place, lot), m) < CLEAR for m in middles):
            found = "too close to another place"
        why[found if isinstance(found, str) else "drawn"] += 1
        if not isinstance(found, str):
            taken.append(place)
            middles.append(middle(found, place, lot))
            drawn.append({"part": "", "order": 0, "lat": place[1], "lon": place[0], **photos(found, place, lot)})
    parts = [(p, i + 1) for p, n in need.items() for i in range(n)]
    for row, (part, i) in zip(drawn, parts, strict=True):
        row["part"], row["order"] = part, i
    write(HUNTS / "mars-random.csv", drawn)
    print(why)


if __name__ == "__main__":
    main()
