"""The answer key for the hunt: new craters the LROC team published, found again without being told where.

    uv run python -m worlds.known plan            who plays which part, from the archive's tables only
    uv run python -m worlds.known run develop     searches the pieces of ground of one part
    uv run python -m worlds.known run blind
    uv run python -m worlds.known list2           writes hunts/known2.csv: closed craters with sharp photos
    uv run python -m worlds.known run blind2      the second blind test, and still2 for its quiet ground

The list is Speyerer et al. 2016, https://doi.org/10.1038/nature19829, 222 craters. A shuffle with a fixed
seed gives the first 3 pairs that fit the light rule to development, the next 12 to the blind test, and
keeps the rest closed for a second blind test, in case the first one fails.
"""

from __future__ import annotations

import csv
import io
import json
import struct
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np

from .pairs import HERE, MOON, Pair, Photo, ask, brief, look, lookup, turn_between
from .change import is_event

LIST = "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/EXTRAS/SHAPEFILE/GLOBAL_NEW_CRATERS/GLOBAL_NEW_CRATERS_180.ZIP"
SMALLEST = 5.0  # metres: below this a crater is about 3 pixels wide in most photos
SEED = 20261227
NEAR = 700.0  # metres: how far a hit may be from the published place, since the archive rounds the corners
INSIDE = 300.0  # metres: a photo shows a place for sure only this far from its edges, since the archive rounds the corners
SHARES = {"develop": 3, "blind": 12, "develop2": 9}


def published() -> list[dict]:
    """The list of the LROC team: lat, lon, before_img, after_img, diam_m."""
    keep = HERE / "cache" / "list" / "new-craters.zip"
    if not keep.exists():
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_bytes(ask(LIST))
    with zipfile.ZipFile(io.BytesIO(keep.read_bytes())) as box:
        raw = box.read(next(n for n in box.namelist() if n.upper().endswith(".DBF")))
    count, start, width = struct.unpack("<IHH", raw[4:12])
    fields, at = [], 32
    while raw[at] != 13:
        fields.append((raw[at : at + 11].split(b"\0")[0].decode(), raw[at + 16]))
        at += 32
    rows = []
    for i in range(count):
        cells, at = {}, start + i * width + 1
        for name, size in fields:
            cells[name] = raw[at : at + size].decode("latin1").strip()
            at += size
        rows.append({k: v if k.endswith("img") else float(v) for k, v in cells.items()})
    return rows


def same_light(pair: Pair) -> bool:
    """The rule for every pair of the hunt: the Sun in about the same place, both cameras looking down."""
    a, b = pair.before, pair.after
    return (
        max(a.incidence, b.incidence) <= 55
        and abs(a.incidence - b.incidence) <= 5
        and turn_between(a.sun_from, b.sun_from) <= 15
        and max(a.emission, b.emission) <= 5
    )


def plan() -> dict[str, list[dict]]:
    rows = [r for r in published() if r["diam_m"] >= SMALLEST]
    names = sorted({r[k] for r in rows for k in ("before_img", "after_img")})
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lookup, names))
    order = np.random.default_rng(SEED).permutation(len(rows))
    fit: list[dict] = []
    for r in (rows[i] for i in order):
        pair = Pair(lookup(r["before_img"]), lookup(r["after_img"]))
        try:
            r["piece"] = pair.around(r["lon"], r["lat"])
        except ValueError:
            continue
        twice = any(np.hypot(r["lat"] - q["lat"], r["lon"] - q["lon"]) < 0.05 for q in fit)
        if same_light(pair) and not twice:
            fit.append(r)
    parts, at = {}, 0
    for name, size in SHARES.items():
        parts[name] = fit[at : at + size]
        at += size
    return parts | {"closed": fit[at:]}


def shows(photo: Photo, lon: float, lat: float) -> bool:
    """Whether the place is in the photo, at least INSIDE metres from its edges."""
    about = photo.middle
    spot = np.array([((lon - about[0] + 180) % 360 - 180) * MOON * np.cos(np.radians(about[1])), (lat - about[1]) * MOON, 1])
    column, line, _ = np.linalg.inv(photo.ground(about)) @ spot
    side, end = INSIDE / photo.across, INSIDE / photo.down
    return bool(side <= column <= photo.samples - side and end <= line <= photo.lines - end)


def second() -> list[dict]:
    """The first 12 closed craters that sharp photos show before and after, each with the pair the second hunt would take."""
    from .choose import days, photos_at, sharp

    out = []
    for r in plan()["closed"]:
        listed = lookup(r["before_img"]).date, lookup(r["after_img"]).date
        photos, pairs = [p for p in sharp(photos_at(r["lon"], r["lat"])) if shows(p, r["lon"], r["lat"])], []
        for a in (p for p in photos if p.date <= listed[0]):
            for b in (p for p in photos if p.date >= listed[1]):
                pair = Pair(a, b)
                try:
                    pairs.append((days(pair), pair.name, pair, pair.around(r["lon"], r["lat"]))) if same_light(pair) else None
                except ValueError:
                    continue
        if pairs:
            _, _, pair, piece = max(pairs, key=lambda q: q[:2])
            out.append(r | {"before_img": pair.before.name, "after_img": pair.after.name, "piece": piece})
    return out[:12]


def away(pair: Pair, change: dict, lon: float, lat: float) -> int:
    """Metres from a change to a published place."""
    about = pair.after.middle
    east, north, _ = pair.after.ground(about) @ np.array([change["column"], change["line"], 1.0])
    x = ((lon - about[0] + 180) % 360 - 180) * MOON * np.cos(np.radians(about[1]))
    return round(float(np.hypot(east - x, north - (lat - about[1]) * MOON)))


def still(part: str) -> list[dict]:
    """One piece of ground from each pair in hunts/still.csv: photos taken about five months apart."""
    with (HERE / "hunts" / ("still2.csv" if part == "still2" else "still.csv")).open(encoding="utf8") as f:
        rows = [r for r in csv.DictReader(f) if r["part"] == part]
    for r in rows:
        there = Pair(lookup(r["before_img"]), lookup(r["after_img"])).pieces()
        r["piece"] = there[len(there) // 2]
    return rows


def check(row: dict) -> dict:
    """Looks at one piece. The published place is used only afterwards, to tell the crater from the rest."""
    out = row | look(row["before_img"], row["after_img"], 0, tuple(row["piece"]))
    events = [c for c in out.get("changes", []) if is_event(c)]
    if "diam_m" in row and "refused" not in out:
        pair = Pair(lookup(row["before_img"]), lookup(row["after_img"]))
        for c in out["changes"]:
            c["away_m"] = away(pair, c, row["lon"], row["lat"])
        out["away_m"] = min((c["away_m"] for c in events), default="")
        out["found"] = out["away_m"] != "" and out["away_m"] <= NEAR
        events = [c for c in events if c["away_m"] > NEAR]
    return out | {"extra": len(events)}


def run(part: str) -> list[dict]:
    rows = still(part) if part.startswith("still") else second() if part == "blind2" else plan()[part]
    for row in rows:
        pair = Pair(lookup(row["before_img"]), lookup(row["after_img"]))
        for strip in pair.strips([tuple(row["piece"])]):
            strip.download()
    with ProcessPoolExecutor(4) as pool:
        out = list(pool.map(check, rows))
    (HERE / "cache" / f"known-{part}.json").write_text(json.dumps(out))
    with (HERE / "hunts" / f"checked-{part}.csv").open("w", encoding="utf8", newline="") as f:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(["before_img", "after_img", "diam_m", "found", "away_m", "extra", "km2", "match", "error_m", "refused", "strongest: score/halo/light, > is an event"])
        for r in out:
            table.writerow([r.get(k, "") for k in ("before_img", "after_img", "diam_m", "found", "away_m", "extra", "km2", "match", "error_m", "refused")] + [brief(r.get("changes", []))])
    if part in ("blind2", "still2"):
        tidy(out, part)
    return out


def tidy(out: list[dict], part: str) -> None:
    """A sharp picture of each crater that was found, and then the downloads go."""
    from .choose import light
    from .third import picture

    for n, r in enumerate(out, 1):
        a, b = lookup(r["before_img"]), lookup(r["after_img"])
        hits = [c for c in r.get("changes", []) if is_event(c) and c.get("away_m", NEAR + 1) <= NEAR]
        if hits:
            spot = {k: str(v) for k, v in (r | min(hits, key=lambda c: c["away_m"])).items()}
            try:
                picture(spot, [(light(a, b), a), (0.0, b)], HERE / "cache" / "events" / part / f"{n}.png")
            except (ValueError, IndexError, KeyError, RuntimeError, OSError) as error:
                print(f"  {n} has no picture: {str(error)[:120]}")
        for strip in Pair(a, b).strips([tuple(r["window"])]):
            strip.path.unlink(missing_ok=True)


def passed() -> bool:
    """The second blind test, as hunts/sharp-pairs.md says. The second hunt does not start without it."""
    tables = []
    for part in ("blind2", "still2"):
        keep = HERE / "hunts" / f"checked-{part}.csv"
        if not keep.exists():
            return False
        with keep.open(encoding="utf8") as f:
            tables.append(list(csv.DictReader(f)))
    craters, quiet = tables
    return (
        sum(r["found"] == "True" for r in craters) >= 9
        and sum(int(r["extra"]) for r in quiet) <= 2
        and sum(bool(r["refused"]) for r in quiet) <= 2
    )


def main() -> None:
    if sys.argv[1] == "plan":
        for part, rows in (plan() | {p: still(p) for p in ("still-develop", "still-blind")}).items():
            print(part, len(rows))
            for r in rows:
                a, b = lookup(r["before_img"]), lookup(r["after_img"])
                what = f"{r['diam_m']:4.1f} m  {r['lat']:8.3f} {r['lon']:9.3f}" if "diam_m" in r else "nothing expected"
                print(f"  {what}  {r['before_img']} {a.date}  {r['after_img']} {b.date}  Sun {a.incidence:.0f}/{b.incidence:.0f}, {turn_between(a.sun_from, b.sun_from):.0f} turned")
        return
    if sys.argv[1] == "list2":
        with (HERE / "hunts" / "known2.csv").open("w", encoding="utf8", newline="") as f:
            names = ["before_img", "after_img", "diam_m", "lat", "lon"]
            csv.writer(f, lineterminator="\n").writerows([names, *([r[k] for k in names] for r in second())])
        return
    out = run(sys.argv[2])
    for r in out:
        size = f"{r['diam_m']:4.1f} m found {r['found']!s:5}" if "found" in r else "still"
        print(size, f"refused: {r['refused']}" if "refused" in r else f"extra {r['extra']}  {r['km2']:4.1f} km2 match {r['match']:.2f} error {r['error_m']:.2f} m  {brief(r['changes'])}")
    total = sum(r.get("km2", 0) for r in out)
    print(f"found {sum(r.get('found', False) for r in out)} of {sum('diam_m' in r for r in out)}, extra {sum(r['extra'] for r in out)} in {total:.0f} km2")


if __name__ == "__main__":
    main()
