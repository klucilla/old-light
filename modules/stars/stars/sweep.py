"""Runs the hunt of hunts/2026-12-500-stars.md. Every download is cached, so it can stop and go on.

uv run python -X utf8 -m stars.sweep choose    the 500 stars, from catalogues only
uv run python -X utf8 -m stars.sweep curves    plates and Gaia, for the stars and for the ordinary neighbours
uv run python -X utf8 -m stars.report          events, false alarms and planted events
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from . import api, gaia, hunt

HERE = Path(__file__).resolve().parent.parent / "hunts" / "2026-12-500-stars"
COUNT, BOX = 500, 600  # stars, and arcseconds around each one
FIRST = ("CV", "SYST", "RCB", "N", "SN", "SDOR", "MICROLENSING")  # the kinds that explode or vanish
THEN = ("YSO", "BE|GCAS")  # young stars and Be stars, taken in turns until there are 500
BLUE, FAINT, LEAST = 8.0, 14.5, 100  # magnitude in B, and how many plates saw the star
COLUMNS = "source_id, ra, dec, pmra, pmdec, phot_bp_mean_mag, phot_rp_mean_mag, phot_variable_best_class, random_index"
EMPTY = 100  # places without a star that the plates could show


def year(jd: float) -> float:
    return 1900 + (jd - 2415020.5) / 365.25


def candidates() -> list[dict[str, str]]:
    def kind(names):
        listed = "in (" + ", ".join(f"'{n}'" for n in names) + ")" if len(names) > 1 else f"= '{names[0]}'"
        rows = gaia.query(f"select {COLUMNS} from gaiadr4.gaia_source "
                          f"where phot_bp_mean_mag < 15 and phot_variable_flag = 'VARIABLE' and phot_variable_best_class {listed}")
        return sorted(rows, key=lambda r: int(r["random_index"]))

    first, *rest = [kind(FIRST)] + [kind([n]) for n in THEN]
    return first + [r for pair in zip(*rest) for r in pair]


def usable(e: dict[str, str], near: list[dict[str, str]]) -> bool:
    return bool(e["stdmag"]) and BLUE <= float(e["stdmag"]) <= FAINT and int(e["num_matches"] or 0) >= LEAST and hunt.alone(e, near)


def look_up(g: dict[str, str]) -> dict | None:
    """The star in Harvard's catalogue, with one ordinary neighbour of the same brightness."""
    dec = float(g["dec"]) - 17.5 * float(g["pmdec"] or 0) / 3.6e6
    ra = float(g["ra"]) - 17.5 * float(g["pmra"] or 0) / 3.6e6 / np.cos(np.radians(dec))
    try:
        near = api.catalog(round(ra, 5), round(dec, 5), BOX)
    except Exception as error:  # the box may be too crowded for the server
        return {"skip": f"{type(error).__name__}"}
    away = lambda e: np.hypot((float(e["ra_deg"]) - ra) * np.cos(np.radians(dec)), float(e["dec_deg"]) - dec) * 3600
    here = [e for e in near if away(e) < 5 and e["stdmag"] and float(e["stdmag"]) < 90]
    if not here:
        return {"skip": "not in Harvard's catalogue"}
    star = max(here, key=lambda e: int(e["num_matches"] or 0))
    if not usable(star, near):
        return {"skip": "too bright, too faint, too few plates or too close to another star"}
    same = [e for e in near if away(e) > 60 and usable(e, near) and abs(float(e["stdmag"]) - float(star["stdmag"])) <= 1]
    same.sort(key=lambda e: (abs(float(e["stdmag"]) - float(star["stdmag"])), e["ref_number"]))
    void = [e for e in near if e["stdmag"] and 17.5 <= float(e["stdmag"]) < 90 and hunt.alone({**e, "stdmag": "13"}, near)]
    void.sort(key=lambda e: e["ref_number"])
    short = lambda e: {k: e[k] for k in ("ref_text", "ref_number", "gsc_bin_index", "ra_deg", "dec_deg", "stdmag", "num_matches")}
    return {"star": short(star), "neighbours": [short(e) for e in same[:4]], "void": short(void[0]) if void else None}


def choose() -> None:
    HERE.mkdir(parents=True, exist_ok=True)
    chosen, skipped, names = [], {}, set()
    pool = candidates()
    print(len(pool), "stars in the list")
    with ThreadPoolExecutor(4) as workers:
        for at in range(0, len(pool), 40):
            for g, found in zip(pool[at:at + 40], workers.map(look_up, pool[at:at + 40])):
                if "skip" in found or found["star"]["ref_number"] in names:
                    why = found.get("skip", "same entry twice")
                    skipped[why] = skipped.get(why, 0) + 1
                elif len(chosen) < COUNT:
                    names.add(found["star"]["ref_number"])
                    chosen.append({"gaia": g["source_id"], "class": g["phot_variable_best_class"], "bp": round(float(g["phot_bp_mean_mag"]), 3),
                                   "rp": round(float(g["phot_rp_mean_mag"]), 3) if g["phot_rp_mean_mag"] else None, **found})
            print(at + 40, len(chosen), skipped, flush=True)
            if len(chosen) == COUNT:
                break
    (HERE / "stars.json").write_text(json.dumps({"skipped": skipped, "stars": chosen}, indent=1) + "\n", "utf8")


def stars() -> list[dict]:
    return json.loads((HERE / "stars.json").read_text("utf8"))["stars"]


def plates(entry: dict[str, str]) -> hunt.Plates:
    return hunt.read(api.lightcurve(entry))


def curves() -> None:
    all_stars = stars()
    jobs = [("star", s["star"]) for s in all_stars] + [("neighbour", s["neighbours"][0]) for s in all_stars if s["neighbours"]]
    jobs += [("void", s["void"]) for s in all_stars if s["void"]][:EMPTY]
    lost = []

    def get(job):
        try:
            api.lightcurve(job[1])
        except Exception as error:
            lost.append((job[0], job[1]["ref_number"], repr(error)[:80]))

    def visits(s):
        try:
            gaia.visits(s["gaia"])
        except Exception as error:
            lost.append(("gaia", s["gaia"], repr(error)[:80]))

    with ThreadPoolExecutor(4) as harvard, ThreadPoolExecutor(3) as esa:
        slow = [esa.submit(visits, s) for s in all_stars]
        for n, _ in enumerate(harvard.map(get, jobs), 1):
            if n % 50 == 0:
                print(n, "of", len(jobs), "curves", len(lost), "lost", flush=True)
        for f in slow:
            f.result()
    print("done", len(jobs), "curves,", len(all_stars), "Gaia,", len(lost), "lost", lost[:20])


if __name__ == "__main__":
    {"choose": choose, "curves": curves}[sys.argv[1]]()
