"""The answer key again, from the raw answers and the text of the rule, with no function of stars/applause.py or stars/applause_search.py. From modules/stars:

    uv run python -X utf8 hunts/2026-12-applause/key_count.py <folder of the artifact>

It writes key-result.csv beside itself: for each of the 200 stars, how many plates measured it, how many of them count, its good points, and why the other measurements do not serve. No brightness.
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from stars.disk import SUMS, disk  # past the memory of Windows

HERE, FROM = Path(__file__).resolve().parent, Path(sys.argv[1])
WHY = ["far", "no_brightness", "model", "edge", "blended", "below_limit", "burnt"]


def load(kind: str) -> list[dict]:
    return [r for f in sorted(FROM.glob(f"{kind}-*.json")) for r in json.loads(disk(f))]


def near(ra: float, dec: float, s: dict, year: float) -> float:
    """Arcseconds from where the star was in that year."""
    t, d = year - 2016, np.radians(float(s["dec"]))
    x = (((ra - float(s["ra"]) + 180) % 360) - 180) * np.cos(d) * 3600 - float(s["pmra"]) * t / 1000
    return float(np.hypot(x, (dec - float(s["dec"])) * 3600 - float(s["pmdec"]) * t / 1000))


dates, terms = defaultdict(list), defaultdict(list)
for r in load("all-exposure"):
    if r["jd_mid"] and r["year_mid"]:
        dates[r["plate_id"]].append(float(r["year_mid"]))
for r in load("all-process"):
    if r["color_term"] and r["faint_limit"]:
        terms[r["plate_id"]].append(float(r["color_term"]))
plates = {r["plate_id"]: (median(dates[r["plate_id"]]), (r["observatory"], r["telescope"])) for r in load("all-plate")
          if r["numexp"] == "1" and not r["prism"].strip() and not r["grating"].strip() and dates[r["plate_id"]] and terms[r["plate_id"]] and 1.375 <= median(terms[r["plate_id"]]) < 2.225}

with (HERE / "key.csv").open(encoding="utf8") as f:
    stars = list(csv.DictReader(f))
curves = {int(f.name.split("-curve-")[1].split("-")[0]): json.loads(disk(f)) for f in FROM.glob("key-*-curve-*.json")}
if sorted(curves) != list(range(0, len(stars), 2)):
    sys.exit("some star was not asked")
out, total = [], Counter()
for k, s in enumerate(stars):
    why, good, seen, counted = Counter(), {}, set(), set()
    for r in curves[k - k % 2]:
        place = (float(r["ra_icrs"]), float(r["dec_icrs"]))
        reach = 10 + float(np.hypot(float(s["pmra"]), float(s["pmdec"]))) * 0.06
        if near(*place, s, 1950) > reach + 0.1:
            continue  # it belongs to the other star of the question
        seen.add(r["plate_id"])
        if r["plate_id"] not in plates:
            why["plate"] += 1
            continue
        year, scope = plates[r["plate_id"]]
        counted.add(r["plate_id"])
        flags, limit = int(r["sextractor_flags"] or 0), r["phot_range_flags"]
        bad = {"far": near(*place, s, year) > 3, "no_brightness": not r["natmag"], "model": not float(r["model_prediction"] or 0) >= 0.8, "edge": int(r["annular_bin"] or 9) >= 9,
               "blended": bool(flags & 2 or flags & 8 or flags > 15), "below_limit": limit == "2", "burnt": bool(flags & 4) or limit == "1"}
        for w in WHY:
            why[w] += bad[w]
        if not any(bad.values()):
            why["serve"] += 1
            good[r["plate_id"]] = scope
    scopes = Counter(good.values())
    points = sum(n for n in scopes.values() if n >= 5)  # a telescope with fewer than 5 good points is not used
    total += why
    out.append({"gaia_dr3": s["id"], "name": s["name"], "type": s["type"], "plates": len(seen), "plates_that_count": len(counted), "good_points": points, "searchable": int(points >= 20), "measurements_that_serve": why["serve"]} | {w: why[w] for w in WHY})
with (HERE / "key-result.csv").open("w", encoding="utf8", newline="") as f:
    w = csv.DictWriter(f, out[0], lineterminator="\n")
    w.writeheader()
    w.writerows(out)
print(f"{len(plates)} plates count. {len(out)} stars asked, {sum(r['plates'] > 0 for r in out)} measured, {sum(r['plates_that_count'] >= 20 for r in out)} on 20 plates that count, {sum(r['searchable'] for r in out)} with 20 good points: " + ", ".join(r["name"] for r in sorted(out, key=lambda r: -r["good_points"]) if r["searchable"]))
print("measurements:", dict(total))
print(f"{len(SUMS)} files read from the disk")
