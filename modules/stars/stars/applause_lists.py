"""Who is looked at in APPLAUSE, before any curve: the ordinary stars and the answer key. The rule is in hunts/2026-12-applause.md.

    uv run --locked python -X utf8 -m stars.applause_lists ordinary
    uv run --locked python -X utf8 -m stars.applause_lists key

Only catalogues are asked: Gaia DR3 at the archive of ESA, and VSX. Nothing is asked from APPLAUSE, and no key is needed.
"""
import csv
import random
import re
import sys
import time

from . import applause, daily, gaia, search

SEED, REACH, EACH, CLOSE = 20270102, 1800, 8, 90  # of the draw, arcseconds from one of the 477, stars for each, and arcseconds to a neighbour
TERM, LIKE, FAINTER = 1.9, 1.0, 2.0  # the most common colour term, and magnitudes: as bright as, and too faint to matter
VSX = "max_mag <= 13 AND min_mag >= 3 AND variability_flag = 0"  # those that can be in the key
FIELDS = ["id", "ra", "dec", "pmra", "pmdec", "bp", "rp"]


def bright(s: dict) -> float:
    """On a plate with the usual colour term."""
    return s["rp"] + TERM * (s["bp"] - s["rp"])


def around(places: list[tuple[float, float, float]], reach: float) -> list[dict]:
    """Every star of Gaia DR3 near some places, each place with its own limit in G. One question for all."""
    where = " OR ".join(f"(CONTAINS(POINT(ra, dec), CIRCLE({a:.6f}, {d:.6f}, {reach / 3600:.6f})) = 1 AND phot_g_mean_mag < {g:.2f})" for a, d, g in places)
    rows = gaia.query(f"SELECT source_id, ra, dec, pmra, pmdec, phot_g_mean_mag, phot_bp_mean_mag, phot_rp_mean_mag FROM gaiadr3.gaia_source WHERE {where}")
    time.sleep(1)
    out = []
    for r in rows:
        v = [float(r[k]) if r[k] else None for k in ("ra", "dec", "pmra", "pmdec", "phot_g_mean_mag", "phot_bp_mean_mag", "phot_rp_mean_mag")]
        out.append(dict(zip(("ra", "dec", "pmra", "pmdec", "g", "bp", "rp"), v)) | {"id": r["source_id"]})
    return out


def alone(star: dict, near: list[dict], top: float | None = None) -> bool:
    """Nobody within 90 arcseconds, unless 2 magnitudes fainter. A neighbour with no colour counts with its white light.
    `top` is the brightest that a known variable gets. Most are so red that the brightness on a blue plate cannot be told from Gaia, and there the blue light of the neighbour is used."""
    for n in near:
        if n["id"] != star["id"] and abs(n["dec"] - star["dec"]) * 3600 < CLOSE and daily.apart(star["ra"], star["dec"], n["ra"], n["dec"]) < CLOSE:
            light = n["g"] if n["bp"] is None or n["rp"] is None else bright(n) if top is None else n["bp"]
            if light < (bright(star) if top is None else top) + FAINTER:
                return False
    return True


def whole(s: dict) -> bool:
    return None not in (s["bp"], s["rp"], s["pmra"], s["pmdec"])


def draw(targets: list[dict], near: dict[str, list[dict]], rng: random.Random) -> list[dict]:
    """Up to eight ordinary stars for each target: the first of each, in a drawn order, then the second of each, and so on."""
    order, picked = list(targets), {}
    rng.shuffle(order)
    for t in order:
        like = [s for s in sorted(near[t["id"]], key=lambda s: int(s["id"])) if whole(s) and abs(bright(s) - bright(t)) < LIKE and daily.apart(t["ra"], t["dec"], s["ra"], s["dec"]) < REACH - CLOSE
                and alone(s, near[t["id"]]) and not applause.ours(s, targets)]
        picked[t["id"]] = rng.sample(like, min(EACH, len(like)))
    out, seen = [], set()
    for n in range(EACH):
        for t in order:
            if n < len(picked[t["id"]]) and (s := picked[t["id"]][n])["id"] not in seen:
                seen.add(s["id"])
                out.append(s | {"near": t["id"]})
    return out


def write(name: str, rows: list[dict], more: list[str]) -> None:
    applause.LISTS.mkdir(exist_ok=True)
    with (applause.LISTS / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, FIELDS + more, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r | {"ra": f"{r['ra']:.6f}", "dec": f"{r['dec']:.6f}", "pmra": f"{r['pmra']:.2f}", "pmdec": f"{r['pmdec']:.2f}", "bp": f"{r['bp']:.3f}", "rp": f"{r['rp']:.3f}"})


def ordinary() -> None:
    with applause.STARS.open(encoding="utf8") as f:
        targets = [{"id": r["gaia_dr4"], "ra": float(r["ra"]), "dec": float(r["dec"]), "bp": float(r["bp"]), "rp": float(r["rp"])} for r in csv.DictReader(f) if r["searched"] == "1"]
    near, by = {}, sorted(targets, key=bright)
    for k in range(0, len(by), 5):
        part = by[k:k + 5]
        rows = around([(t["ra"], t["dec"], bright(t) + LIKE + FAINTER + 0.5) for t in part], REACH)
        for t in part:
            near[t["id"]] = [s for s in rows if abs(s["dec"] - t["dec"]) * 3600 < REACH and daily.apart(t["ra"], t["dec"], s["ra"], s["dec"]) < REACH and s["g"] < bright(t) + LIKE + FAINTER + 0.5]
        print(k + len(part), "places,", len(rows), "stars", flush=True)
    rows, known = draw(targets, near, random.Random(SEED)), {}
    print(len(rows), "drawn", flush=True)
    for s in rows:
        s["oid"] = s["id"]
    for k in range(0, len(rows), 90):  # small questions: here it is normal that VSX has almost none
        known |= search.listed(rows[k:k + 90])
        print(min(k + 90, len(rows)), "asked to VSX,", len(known), "there", flush=True)
    rows = [s for s in rows if s["id"] not in known]
    write("ordinary", rows, ["near"])
    print(len(rows), "ordinary stars, without", len(known), "that VSX has")


def key() -> None:
    day, targets = daily.nasa_edition(), applause.listed()
    names = [r for r in daily.chosen(daily.nasa(VSX)) if r["max"] <= 13]
    names = sorted((r for r in names if not applause.ours(r, targets)), key=lambda r: r["name"])
    print(len(names), "stars of VSX", day, flush=True)
    out = []
    for k in range(0, len(names), 50):
        part = names[k:k + 50]
        rows = around([(r["ra"], r["dec"], 21) for r in part], CLOSE + 10)
        for r in part:
            mine = [s for s in rows if abs(s["dec"] - r["dec"]) < 0.03 and daily.apart(r["ra"], r["dec"], s["ra"], s["dec"]) < CLOSE + 10]
            s = min((s for s in mine if whole(s)), key=lambda s: daily.apart(r["ra"], r["dec"], s["ra"], s["dec"]), default=None)
            if s and daily.apart(r["ra"], r["dec"], s["ra"], s["dec"]) < applause.NEAR and alone(s, mine, r["max"]):
                out.append(s | {"name": r["name"], "type": r["type"], "max": r["max"], "min": r["min"]})
        print(k + len(part), "names,", len(out), "alone", flush=True)
        if len(out) >= 200:
            break
    out = [r | {"vsx": day} for r in out[:200]]
    write("key", out, ["name", "type", "max", "min", "vsx"])
    print(len(out), "stars of the key:", ", ".join(f"{t} {sum(bool(re.match(t, r['type'])) for r in out)}" for t in ("M", "UG", "RCB", "ZAND", "N")))


if __name__ == "__main__":
    {"ordinary": ordinary, "key": key}[sys.argv[1]]()
