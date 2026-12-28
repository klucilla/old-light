"""The look at the plates that hunts/2026-12-500-stars.md asks for: the odd plate next to a normal night of the same camera.

uv run --group build python -X utf8 -m stars.look <file with one Gaia number per line> <folder for the pictures>
"""
import base64
import csv
import gzip
import io
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import api, hunt
from .sweep import HERE, stars, year

SIDE = 220  # pixels of a picture, enlarged twice. About five arcminutes


def cut(star: dict, row: dict[str, str]) -> Image.Image:
    from astropy.io import fits

    plate = f"{row['series']}{int(row['plate_number']):05d}"
    answer = api.ask("cutout", plate_id=plate, solution_number=int(row["solution_number"]),
                     center_ra_deg=round(float(star["ra_deg"]), 5), center_dec_deg=round(float(star["dec_deg"]), 5))
    a = fits.open(io.BytesIO(gzip.decompress(base64.b64decode(answer))))[0].data.astype(float)[::-1]
    y, x = a.shape[0] // 2, a.shape[1] // 2
    a = a[y - SIDE // 2: y + SIDE // 2, x - SIDE // 2: x + SIDE // 2]
    low, high = np.nanpercentile(a, 20), np.nanpercentile(a, 99.7)
    return Image.fromarray(np.uint8(255 - np.clip((np.nan_to_num(a, nan=low) - low) / max(high - low, 1), 0, 1) * 235))


def sheet(entry: dict, found: list[dict], most: int = 40) -> Image.Image:
    star = entry["star"]
    # A plate can have two rows, with and without the star. The picture must come from the row that gave the state
    rows = {(f"{r['series']}{int(r['plate_number']):05d}", bool(r["magcal_magdep"])): r for r in api.lightcurve(star) if r["date_jd"]}
    p = hunt.read(api.lightcurve(star))
    mid, _ = hunt.normal(p)
    state = hunt.states(p)
    tiles = []
    for e in found[:most]:
        on = np.flatnonzero(np.isin(p.plate, e["plates"].split()) & (state == (-1 if e["kind"] == "disappearance" else 1)))
        depth = np.where(np.isnan(p.mag[on]), p.limit[on], p.mag[on])
        i = on[np.argmax(depth) if e["kind"] == "disappearance" else np.argmin(depth)]
        same = np.flatnonzero((p.series == p.series[i]) & (state == 0))
        j = same[np.argmin(np.abs(p.limit[same] - p.limit[i]) + np.abs(p.jd[same] - p.jd[i]) / 3650)]
        for k, word in ((i, e["kind"][:9]), (j, "normal")):
            seen = f"{p.mag[k]:.1f}" if np.isfinite(p.mag[k]) else f"none, limit {p.limit[k]:.1f}"
            try:
                tile = cut(star, rows[p.plate[k], bool(np.isfinite(p.mag[k]))]).resize((SIDE * 2, SIDE * 2))
            except Exception as error:
                tile = Image.new("L", (SIDE * 2, SIDE * 2), 200)
                seen += f" ({type(error).__name__})"
            d = ImageDraw.Draw(tile)
            c = SIDE
            for a, b in (((c - 60, c), (c - 30, c)), ((c + 30, c), (c + 60, c))):
                d.line([a, b], 0, 2)
            d.rectangle((0, 0, SIDE * 2, 14), 255)
            d.text((3, 1), f"{word} {p.plate[k]} {year(p.jd[k]):.2f} mag {seen} usual {mid:.1f}", 0)
            tiles.append(tile)
    wide = 6
    out = Image.new("L", (wide * SIDE * 2, -(-len(tiles) // wide) * (SIDE * 2)), 255)
    for n, tile in enumerate(tiles):
        out.paste(tile, (n % wide * SIDE * 2, n // wide * SIDE * 2))
    return out


if __name__ == "__main__":
    wanted = Path(sys.argv[1]).read_text().split()
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    every = {s["gaia"]: s for s in stars()}
    events: dict[str, list[dict]] = {}
    with open(HERE / "events.csv", encoding="utf8") as f:
        for r in csv.DictReader(f):
            if r["where"] == "plates" and r["plates_at_fault"] == "False":
                events.setdefault(r["gaia_dr4"], []).append(r)

    def one(name: str) -> None:
        if name in events:
            sheet(every[name], events[name]).save(folder / f"{name}.png")
            print(name, len(events[name]), "events", flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, wanted))
