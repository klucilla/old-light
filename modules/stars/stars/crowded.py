"""Crowded places: could the plates of the large telescopes be used where two stars are too close for the small ones? The rule is in hunts/crowded.md.

    uv run python -X utf8 -m stars.crowded widths    # the typical width of a star in each series, from the curves saved here
    uv run python -X utf8 -m stars.crowded back      # how many stars of 28 December would come back. Only counts, no brightness
    uv run python -X utf8 -m stars.crowded known     # ten Miras that today's rule leaves out
    uv run python -X utf8 -m stars.crowded plate <plate> <solution> <ra> <dec> <file>    # the whole plate against the cutout
"""
import csv
import datetime as dt
import gzip
import json
import random
import statistics
import sys
from pathlib import Path

from . import api, daily, hunt, search
from .disk import disk

HUNTS = Path(__file__).resolve().parents[1] / "hunts"
WIDTHS, KNOWN = HUNTS / "crowded-widths.csv", HUNTS / "crowded-known.csv"
DAY, SEED, TEN, MOST = dt.date(2026, 12, 28), 1230, 10, 400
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


if __name__ == "__main__":
    api.AGENT, api.PAUSE = daily.AGENT, 2.0
    {"widths": widths, "back": back, "known": known}[sys.argv[1]]()
