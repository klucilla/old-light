"""The answer key for the hunt: new craters the LROC team published, found again without being told where.

    uv run python -m worlds.known plan            who plays which part, from the archive's tables only
    uv run python -m worlds.known run develop     searches the pieces of ground of one part
    uv run python -m worlds.known run blind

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

from .pairs import GRID, HERE, MOON, Pair, ask, hits, look, lookup, turn_between

LIST = "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/EXTRAS/SHAPEFILE/GLOBAL_NEW_CRATERS/GLOBAL_NEW_CRATERS_180.ZIP"
SMALLEST = 5.0  # metres: below this a crater is about 3 pixels wide in most photos
SEED = 20261227
NEAR = 700.0  # metres: how far a hit may be from the published place, since the archive rounds the corners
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


def check(row: dict) -> dict:
    pair = Pair(lookup(row["before_img"]), lookup(row["after_img"]))
    result = look(row["before_img"], row["after_img"], 0, tuple(row["piece"]))
    about = pair.after.middle
    out = {k: row[k] for k in ("lat", "lon", "before_img", "after_img", "diam_m")} | result
    if "refused" in result:
        return out | {"found": False}
    for side in ("forward", "backward"):
        for s in result[side]:
            east, north, _ = pair.after.ground(about) @ np.array([s["column"], s["line"], 1.0])
            s["away_m"] = round(float(np.hypot(east - ((row["lon"] - about[0] + 180) % 360 - 180) * MOON * np.cos(np.radians(about[1])), north - (row["lat"] - about[1]) * MOON)))
    near = [s for s in hits(result["forward"]) if s["away_m"] <= NEAR]
    return out | {"found": bool(near), "extra": len(hits(result["forward"])) - bool(near), "reverse": len(hits(result["backward"]))}


def run(part: str) -> list[dict]:
    rows = plan()[part]
    for row in rows:
        pair = Pair(lookup(row["before_img"]), lookup(row["after_img"]))
        for strip in pair.strips([tuple(row["piece"])]):
            strip.download()
    with ProcessPoolExecutor(4) as pool:
        out = list(pool.map(check, rows))
    keep = HERE / "cache" / f"known-{part}.json"
    keep.write_text(json.dumps(out))
    return out


def main() -> None:
    if sys.argv[1] == "plan":
        for part, rows in plan().items():
            print(part, len(rows))
            for r in rows:
                a, b = lookup(r["before_img"]), lookup(r["after_img"])
                print(f"  {r['diam_m']:4.1f} m  {r['lat']:8.3f} {r['lon']:9.3f}  {r['before_img']} {a.date}  {r['after_img']} {b.date}  Sun {a.incidence:.0f}/{b.incidence:.0f}, {turn_between(a.sun_from, b.sun_from):.0f} turned")
        return
    total = 0.0
    out = run(sys.argv[2])
    for r in out:
        if "refused" in r:
            print(f"{r['diam_m']:4.1f} m refused: {r['refused']}")
            continue
        total += r["km2"]
        top = " ".join(f"{s['score']:.1f}/{s['fade']:.2f}@{s['away_m']}" for s in r["forward"][:4])
        print(f"{r['diam_m']:4.1f} m found {r['found']!s:5} extra {r['extra']} reverse {r['reverse']}  {r['km2']:.1f} km2 match {r['match']:.2f} error {r['error_m']:.2f} m  {top} | back {' '.join(f'''{s['score']:.1f}/{s['fade']:.2f}''' for s in r['backward'][:3])}")
    print(f"found {sum(r['found'] for r in out)} of {len(out)}, {total:.0f} km2, grid {GRID} m")


if __name__ == "__main__":
    main()
