"""Crowded places: could the plates of the large telescopes be used where two stars are too close for the small ones? The rule is in hunts/crowded.md.

    uv run python -X utf8 -m stars.crowded widths    # the typical width of a star in each series, from the curves saved here
    uv run python -X utf8 -m stars.crowded back      # how many stars of 28 December would come back. Only counts, no brightness
    uv run python -X utf8 -m stars.crowded known     # ten Miras that today's rule leaves out
    uv run --with fsspec --with aiohttp python -X utf8 -m stars.crowded plate    # the whole plate against the cutout. It reads only the part around the star
"""
import csv
import datetime as dt
import gzip
import json
import random
import statistics
import sys
from pathlib import Path

import numpy as np

from . import api, before, daily, hunt, search
from .disk import disk

HUNTS = Path(__file__).resolve().parents[1] / "hunts"
WIDTHS, KNOWN = HUNTS / "crowded-widths.csv", HUNTS / "crowded-known.csv"
DAY, SEED, TEN, MOST = dt.date(2026, 12, 28), 1230, 10, 400
LARGE = ("a", "h", "j", "ma", "mc")
TIMES, LEAST = 1.9, 100  # widths between two stars, and measurements for a width


def widths() -> None:
    all_ = {}
    for f in sorted(api.CACHE.glob("lightcurve-*.json.gz")):
        for r in api.table(json.loads(gzip.decompress(disk(f)))):
            if r["fwhm_deg"] and r["fwhm_pix"] and float(r["fwhm_pix"]) > 0:
                wide = float(r["fwhm_deg"]) * 3600
                all_.setdefault(r["series"], []).append((wide / float(r["fwhm_pix"]), wide))
    with WIDTHS.open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["series", "measurements", "pixel", "width"])
        for s, v in sorted(all_.items()):
            if len(v) >= LEAST:
                w.writerow([s, len(v), *(round(statistics.median(x[i] for x in v), 2) for i in (0, 1))])


def nearest(entry: dict, near: list[dict]) -> float:
    """Arcseconds to the closest star that today's rule minds, or 90."""
    ra, dec, mag = (float(entry[k]) for k in ("ra_deg", "dec_deg", "stdmag"))
    return min((daily.apart(ra, dec, float(e["ra_deg"]), float(e["dec_deg"])) for e in near
                if e["ref_number"] != entry["ref_number"] and e["stdmag"] and float(e["stdmag"]) <= mag + hunt.FAINTER), default=float(hunt.APART))


def series(away: float) -> set[str]:
    with WIDTHS.open(encoding="utf8") as f:
        return {r["series"] for r in csv.DictReader(f) if float(r["width"]) <= away / TIMES} - set(hunt.FILTERED)


def crowded(star: dict) -> tuple[dict, float] | None:
    """The star in Harvard's catalogue and how close its neighbour is, if that is the only thing against it."""
    near = api.catalog(star["ra"], star["dec"], 120)
    if search.place(star, near)[1] != "touches another star on the plates":
        return None
    entry = min(near, key=lambda e: daily.apart(star["ra"], star["dec"], float(e["ra_deg"]), float(e["dec_deg"])))
    return entry, nearest(entry, near)


def back() -> None:
    changed = search.moved(search.night(DAY))
    have = search.listed(changed)
    stars = [s for s in changed if s["oid"] not in have]
    out = []
    for s in stars:
        if found := crowded(s):
            entry, away = found
            ok = series(away)
            measured = {(r["series"], r["plate_number"]) for r in api.lightcurve(entry) if r["magcal_magdep"] and r["series"] in ok}
            out.append((away, len(measured)))
    print(f"{len(changed)} changed, {len(stars)} not in VSX, {len(out)} left out only because they touch another star")
    print(f"{sum(n >= search.PLATES for _, n in out)} of them have {search.PLATES} plates or more in the series that count")
    for lo, hi in ((0, 15), (15, 30), (30, 45), (45, 60), (60, 91)):
        some = [n for a, n in out if lo <= a < hi]
        print(f"neighbour at {lo} to {hi - 1 if hi == 91 else hi} arcseconds: {len(some)} stars, {sum(n >= search.PLATES for n in some)} would come back")


def known() -> None:
    miras = [s for s in daily.variables() if s["family"] == "mira" and s["max"] <= 13 and s["min"] - s["max"] >= 3]
    miras.sort(key=lambda s: s["vsx"])
    random.Random(SEED).shuffle(miras)
    whole, rows, tried = api.lightcurve, [], 0
    for s in miras:
        if len(rows) == TEN or tried == MOST:
            break
        tried += 1
        if not (found := crowded(s | {"usual": 0.0})):
            continue
        entry, away = found
        ok = series(away)
        api.lightcurve = lambda e, ok=ok: [r for r in whole(e) if r["series"] in ok]
        try:
            if int(hunt.read(api.lightcurve(entry)).good.sum()) < search.GOOD if any(r["date_jd"] for r in api.lightcurve(entry)) else True:
                continue
            seen = search.judge(entry)
        finally:
            api.lightcurve = whole
        lead = seen["lead"] or {}
        rows.append({"name": s["name"], "vsx": s["vsx"], "ra": s["ra"], "dec": s["dec"], "neighbour": round(away, 1), "series": " ".join(sorted(ok)), "good": seen["good"], "events": seen["events"],
                     "opened": seen["opened"], "found": "yes" if lead else "no", "kind": lead.get("kind", ""), "plates": " ".join(lead.get("plates", []))})
        print(rows[-1], flush=True)
    if not rows:
        print(f"no Mira served, {tried} of {len(miras)} tried")
        return
    with KNOWN.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{sum(r['found'] == 'yes' for r in rows)} of {len(rows)} found, {tried} of {len(miras)} Miras tried")


def width(a: np.ndarray, x: float, y: float, scale: float) -> float | None:
    """Arcseconds across the image of a star, at half its height. The same way on both pictures."""
    half = int(45 / scale)
    i, j = round(y), round(x)
    box = a[max(0, i - half):i + half + 1, max(0, j - half):j + half + 1].astype(float)
    if box.shape != (2 * half + 1, 2 * half + 1):
        return None
    yy, xx = np.mgrid[-half:half + 1, -half:half + 1] * scale
    yy, xx = yy - (y - i) * scale, xx - (x - j) * scale
    for _ in range(3):  # to the middle of the image
        r = np.hypot(xx, yy)
        light = np.clip(box - np.median(box[(r > 32) & (r < 45)]), 0, None) * (r < 12)
        if not light.sum() > 0:
            return None
        xx, yy = xx - (light * xx).sum() / light.sum(), yy - (light * yy).sum() / light.sum()
    r, step = np.hypot(xx, yy), max(scale, 0.75)
    sky, noise = np.median(box[(r > 32) & (r < 45)]), np.std(box[(r > 32) & (r < 45)])
    ring = [np.median(box[(r >= k * step) & (r < (k + 1) * step)]) - sky for k in range(int(30 / step))]
    if not ring[0] >= 5 * noise:
        return None
    k = next((k for k, v in enumerate(ring) if v < ring[0] / 2), 0)
    return 2 * step * (k - 0.5 + (ring[k - 1] - ring[0] / 2) / (ring[k - 1] - ring[k])) if k else None


def plate() -> None:
    from astropy.io import fits

    with KNOWN.open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    star = next((r for r in rows if r["found"] == "yes"), rows[0])
    ra, dec = float(star["ra"]), float(star["dec"])
    entry, _ = crowded({"ra": ra, "dec": dec, "usual": 0.0})
    curve = [r for r in api.lightcurve(entry) if r["series"] in LARGE and r["magcal_magdep"] and r["x_image"]]
    shown = [r for r in curve if f"{r['series']}{int(r['plate_number']):05d}" in star["plates"].split()] or curve
    sized = []
    for r in sorted(shown, key=lambda r: float(r["date_jd"]))[:12]:
        name = f"{r['series']}{int(r['plate_number']):05d}"
        answer = api.get("mosaic_package", {"plate_id": name, "binning": 1})
        sized.append((answer["baseFitsSize"], name, answer["baseFitsUrl"], r))
    size, name, url, row = min(s for s in sized if s[0] <= 1.5e9)
    solution = int(row["solution_number"])
    print(star["name"], name, f"{size / 1e6:.0f} MB")
    field = [r for r in api.table(api.ask("platephot", refcat="apass", plate_id=name, solution_number=solution, center_ra_deg=round(ra, 5), center_dec_deg=round(dec, 5)))
             if r["x_image"] and r["magcal_magdep"] and r["fwhm_pix"] and float(r["fwhm_pix"]) > 0 and daily.apart(ra, dec, float(r["ra_deg"]), float(r["dec_deg"])) < 480]
    scale = statistics.median(float(r["fwhm_deg"]) * 3600 / float(r["fwhm_pix"]) for r in field)
    small = before.cutout({"plate": name, "solution": solution}, ra, dec)
    with fits.open(url, use_fsspec=True) as h:
        page = next(p for p in h if p.header.get("ZNAXIS1", p.header.get("NAXIS1", 0)) > 5000 or getattr(p, "shape", None) and len(p.shape) == 2)
        tall, wide = page.shape
        x, y, reach = float(row["x_image"]) - 1, float(row["y_image"]) - 1, int(540 / scale)
        x0, y0 = max(0, int(x) - reach), max(0, int(y) - reach)
        big = np.asarray(page.section[y0:min(tall, int(y) + reach), x0:min(wide, int(x) + reach)], float)
    out = []
    for r in sorted(field, key=lambda r: float(r["magcal_magdep"])):
        a = width(big, float(r["x_image"]) - 1 - x0, float(r["y_image"]) - 1 - y0, scale)
        dx, dy = (float(r["ra_deg"]) - ra) * np.cos(np.radians(dec)) * 3600, (float(r["dec_deg"]) - dec) * 3600
        b = width(small, before.BOX // 2 - dx / before.PIXEL, before.BOX // 2 + dy / before.PIXEL, before.PIXEL)
        if a and b:
            out.append((a, b))
        if len(out) == 30:
            break
    print(f"pixel {scale:.2f}, {len(out)} of {len(field)} stars measured on both")
    if out:
        print(f"whole plate {statistics.median(a for a, _ in out):.1f}, cutout {statistics.median(b for _, b in out):.1f}, ratio {statistics.median(a / b for a, b in out):.2f} arcseconds")


if __name__ == "__main__":
    api.AGENT, api.PAUSE = daily.AGENT, 2.0
    {"widths": widths, "back": back, "known": known, "plate": plate}[sys.argv[1]]()
