"""Applies the rule of hunts/2026-12-500-stars.md to the curves that sweep.py downloaded, and writes the tables.

uv run python -X utf8 -m stars.report
"""
import csv
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import api, gaia, hunt
from .sweep import EMPTY, HERE, plates, stars, year


# The curves of these three were on the screen before the rule was written, for the first scene. They do not count as found by the hunt
SEEN = {"APASS_J155930.2+255513": "T CrB", "APASS_J160141.0+664810": "AG Dra", "T364520661": "Z And"}


def number(rows: list[dict[str, str]], key: str) -> np.ndarray:
    return np.array([float(r[key] or "nan") for r in rows])


def try_plates(entry) -> hunt.Plates | None:
    try:
        p = plates(entry)
    except Exception:
        return None
    return p if p.good.sum() >= 20 else None


def ghosts(entry) -> tuple[int, int, int]:
    """In a place without a star: plates that cover it, plates that show something, and false explosions."""
    rows = [r for r in api.lightcurve(entry) if r["date_jd"] and r["series"] not in hunt.FILTERED]
    seen = hunt.curve.read(rows).good()
    pairs = sum(1 for i in range(len(seen) - 1) for j in range(i + 1, len(seen))
                if seen.jd[j] - seen.jd[i] <= hunt.BRIGHT_GAP and seen.series[i] != seen.series[j])
    return len(rows), len(seen), int(pairs > 0)


def fit(colour: np.ndarray, gap: np.ndarray) -> np.ndarray:
    """A curve through the middle of the points. Odd stars weigh little."""
    weight = np.ones(len(gap))
    for _ in range(30):
        line = np.polyfit(colour, gap, 2, w=np.sqrt(weight))
        weight = 1 / np.maximum(np.abs(gap - np.polyval(line, colour)), 0.02)
    return line


def main() -> None:
    chosen = stars()
    table, found = [], []
    for s in chosen:
        name = s["star"]["ref_text"]
        row = {"gaia_dr4": s["gaia"], "harvard": name, "ra": s["star"]["ra_deg"], "dec": s["star"]["dec_deg"], "class": s["class"], "bp": s["bp"], "rp": s["rp"], "seen_before": SEEN.get(name, "")}
        p = try_plates(s["star"])
        if p is not None:
            mid, step = hunt.normal(p)
            row |= {"plates": len(p.jd), "good": int(p.good.sum()), "first": round(year(p.jd[0]), 1), "last": round(year(p.jd[-1]), 1),
                    "usual_b": round(mid, 2), "step": round(step, 2)}
            for e in hunt.events(p):
                if e.kind != "weak" or e.size >= 2:
                    found.append({"gaia_dr4": s["gaia"], "where": "plates", "event": e, "star": s})
        visits = []
        try:
            visits = gaia.visits(s["gaia"])
        except Exception:
            row["gaia_lost"] = 1
        if visits:
            jd, bp, g = number(visits, "bp_obs_time") + 2455197.5, number(visits, "bp_mag"), number(visits, "g_mag")
            row |= {"gaia_nights": len(np.unique(np.floor(jd[np.isfinite(bp)]))), "gaia_bp": round(float(np.nanmedian(bp)), 2)}
            found += [{"gaia_dr4": s["gaia"], "where": "gaia", "event": e, "star": s} for e in hunt.modern(jd, bp, g)]
        table.append(row)

    # Plates against Gaia
    both = [r for r in table if "usual_b" in r and r["rp"] is not None]
    colour = np.array([r["bp"] - r["rp"] for r in both])
    gap = np.array([r["usual_b"] - r["bp"] for r in both])
    line = fit(colour, gap)
    away = gap - np.polyval(line, colour)
    cut = max(1.0, 4 * 1.4826 * float(np.median(np.abs(away))))
    for r, a in zip(both, away):
        r["against_gaia"] = round(float(a), 2)
    print(f"plates against Gaia: scatter {1.4826 * np.median(np.abs(away)):.2f}, cut {cut:.2f}, over it {(np.abs(away) > cut).sum()} of {len(both)}")

    # First veto: the neighbours on the same plates
    wanted = {e["ref_number"]: e for f in found if f["where"] == "plates" for e in f["star"]["neighbours"]}
    with ThreadPoolExecutor(4) as pool:
        near = dict(zip(wanted, pool.map(try_plates, wanted.values())))
    out = []
    for f in found:
        e, s = f["event"], f["star"]
        others = [near[n["ref_number"]] for n in s["neighbours"] if near.get(n["ref_number"]) is not None] if f["where"] == "plates" else []
        out.append({"gaia_dr4": s["gaia"], "class": s["class"], "where": f["where"], "kind": e.kind, "start": round(year(e.start), 3), "end": round(year(e.end), 3),
                    "nights": e.nights, "missing": e.missing, "size": e.size, "neighbours": len(others),
                    "plates_at_fault": bool(others) and hunt.shared(e, others), "plates": " ".join(e.plates[:12])})

    # False alarm: one ordinary neighbour of each star, places without a star, planted events
    ordinary = [(s, p) for s in chosen if s["neighbours"] and (p := try_plates(s["neighbours"][0])) is not None]
    alarm, weak, vetoed = [], 0, 0
    for s, p in ordinary:
        for e in hunt.events(p):
            if e.kind == "weak":
                weak += e.size >= 2
                continue
            others = [q for n in s["neighbours"][1:] if (q := try_plates(n)) is not None]
            fault = bool(others) and hunt.shared(e, others)
            vetoed += fault
            if not fault:
                alarm.append({"harvard": s["neighbours"][0]["ref_text"], "kind": e.kind, "start": round(year(e.start), 3), "end": round(year(e.end), 3),
                              "nights": e.nights, "size": e.size, "plates": " ".join(e.plates[:12])})
    empty = []
    for s in [s for s in chosen if s["void"]][:EMPTY]:
        try:
            empty.append(ghosts(s["void"]))
        except Exception:
            pass
    rng = np.random.default_rng(1946)
    planted = {}
    for change, days in ((-1.5, 60), (-3, 60), (-3, 365), (1.5, 365), (3, 365), (3, 1825)):
        hit = asked = 0
        for _, p in ordinary[:200]:
            for start in rng.uniform(p.jd[0], p.jd[-1] - days, 3):
                want = "explosion" if change < 0 else "disappearance"
                asked += 1
                hit += any(e.kind == want and e.end >= start and e.start <= start + days for e in hunt.events(hunt.plant(p, start, days, change)))
        planted[f"{change:+} mag, {days} days"] = [hit, asked]
    numbers = {
        "stars": len(chosen), "with_plates": sum("good" in r for r in table), "with_gaia": sum("gaia_bp" in r for r in table),
        "events": dict(Counter(f"{f['where']} {f['kind']}{' (plates at fault)' if f['plates_at_fault'] else ''}" for f in out)),
        "stars_with_events": len({f["gaia_dr4"] for f in out if f["kind"] != "weak" and not f["plates_at_fault"]}),
        "ordinary_stars": len(ordinary), "ordinary_with_false_events": len({a["harvard"] for a in alarm}),
        "ordinary_events_thrown_out_by_neighbours": vetoed, "ordinary_weak_over_2_mag": weak,
        "empty_places": len(empty), "empty_plates": sum(e[0] for e in empty), "empty_plates_with_something": sum(e[1] for e in empty),
        "empty_false_explosions": sum(e[2] for e in empty), "planted_found": planted, "against_gaia_cut": round(cut, 2),
    }
    for file, rows in (("table", table), ("events", out), ("false-alarms", alarm)):
        names = list(dict.fromkeys(k for r in rows for k in r))
        with open(HERE / f"{file}.csv", "w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, names, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    text = json.dumps(numbers, indent=2, default=int)  # NumPy counts are not plain numbers
    (HERE / "numbers.json").write_text(text + "\n", "utf8")
    print(text)


if __name__ == "__main__":
    main()
