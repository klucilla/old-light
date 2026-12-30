"""The answer key: which stars are in it, and where the limits come from.

Both lists were fixed before we looked at any of their plate curves.
- Ten variables, all in the AAVSO catalogue VSX, one or two for each way a star can change.
- Ten stable stars, picked by rule from the photometric standards of Landolt (1992).
- The limits come from other stars: everything in one field around T Coronae Borealis.
"""
import csv
import http.client
import json
import re
from pathlib import Path

import numpy as np

from . import api, curve, daily

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tests" / "data"
KEEP = ("date_jd", "series", "magcal_magdep", "magcal_local_rms", "aflags")

# name, RA, Dec (VSX, J2000), kind
VARIABLES = [
    ("SS Cyg", 325.67834, 43.58608, "dwarf nova"),
    ("U Gem", 118.77171, 22.00133, "dwarf nova"),
    ("Z Cam", 126.30492, 73.11086, "dwarf nova"),
    ("SU Tau", 87.26554, 19.07275, "R CrB star, fades without warning"),
    ("AG Dra", 240.42087, 66.80283, "symbiotic star"),
    ("Z And", 353.41650, 48.81833, "symbiotic star"),
    ("RW Aur", 76.95654, 30.40144, "young star"),
    ("RU Her", 242.56046, 25.07064, "Mira, pulses in 486 days"),
    ("X Ari", 47.12867, 10.44589, "RR Lyrae, pulses in 16 hours"),
    ("W Vir", 201.50829, -3.37872, "Cepheid, pulses in 17 days"),
]
# This list does not change, so any copy of VizieR serves, if its answer is whole. In this order: Harvard, France, South Africa, China
COPIES = [*daily.VIZIER, daily.SPARE, "http://vizier.china-vo.org/viz-bin/asu-tsv"]
LANDOLT = "?-source=II/183A/table2&-out.max=unlimited&-out.all&-oc.form=d"  # as it is: VizieR reads "-out.all=" as another thing
STANDARDS, LAST = 526, ("PG2349+002", "13.277")  # how many stars the table has, and its last one, with its V magnitude
FIELD = (239.87567, 25.92017)  # T Coronae Borealis


def _degrees(text: str) -> float:
    d, m, s = (float(x) for x in re.split(r"[: ]+", text.strip().lstrip("+-")))
    return (d + m / 60 + s / 3600) * (-1 if text.strip().startswith("-") else 1)


def in_plates(ra: float, dec: float, b: float) -> bool:
    """True when Harvard's catalogue has a star of that brightness at that place."""
    try:
        return abs(float(api.star(ra, dec)["stdmag"]) - b) < 0.3
    except LookupError:
        return False


def whole(text: str) -> bool:
    """Does the answer have every star of Landolt (1992), to the last one?"""
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    rows = list(csv.DictReader([lines[0], *lines[3:]], delimiter="\t")) if len(lines) > 3 else []
    return "#Name: II/183A/table2" in text and len(rows) == STANDARDS and (rows[-1].get("Star", "").strip(), (rows[-1].get("Vmag") or "").strip()) == LAST


def standards() -> str:
    """The list of Landolt, from the file kept here or, without one, from the first copy of VizieR that sends all of it."""
    file = ROOT / "raw" / "landolt1992.tsv"
    if file.exists():
        return file.read_text("utf8")
    for base in COPIES:
        try:
            text = daily.get(base + LANDOLT, timeout=75, tries=1).decode("utf-8", "replace")
        except (OSError, http.client.HTTPException):
            continue
        if whole(text):
            file.parent.mkdir(exist_ok=True)
            file.write_text(text, encoding="utf8", newline="\n")
            return text
    raise LookupError("no copy of VizieR sent the whole list of Landolt")


def stable(count: int = 10) -> list[tuple[str, float, float, str]]:
    """B from 9.5 to 12.5, colour of a normal star, at least 10 nights. The steadiest first, one per 0.5 degree.
    Skips a star that Harvard's catalogue does not have at that place."""
    lines = [l for l in standards().splitlines() if l and not l.startswith("#")]
    rows = list(csv.DictReader([lines[0], *lines[3:]], delimiter="\t"))
    pool = []
    for r in rows:
        try:
            v, bv, e, nights = float(r["Vmag"]), float(r["B-V"]), float(r["e_Vmag"]), int(r["Nd"])
        except ValueError:
            continue
        if 9.5 <= v + bv <= 12.5 and 0.2 <= bv <= 1.2 and nights >= 10:
            pool.append((e, r["Star"].strip(), v + bv, _degrees(r["RAJ2000"]) * 15, _degrees(r["DEJ2000"]), nights))
    out: list[tuple[str, float, float, str]] = []
    for e, name, b, ra, dec, nights in sorted(pool):
        ra, dec = round(ra, 5), round(dec, 5)
        if all(abs(ra - o[1]) > 0.5 or abs(dec - o[2]) > 0.5 for o in out) and in_plates(ra, dec, b):
            out.append((name, ra, dec, f"standard star, steady to {e:.4f} mag in {nights} nights"))
        if len(out) == count:
            break
    return out


def learn(count: int = 60) -> dict:
    """The limits: how much ordinary stars seem to change, from stars that are not in the key."""
    # Nine boxes of 40 arcminutes around T CrB. Larger boxes time out.
    ra, dec, step = *FIELD, 2 / 3
    boxes = [(ra + i * step / np.cos(np.radians(dec)), dec + j * step) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    found = api.many([lambda b=b: api.catalog(round(b[0], 5), round(b[1], 5), 1200) for b in boxes])
    near = {e["ref_number"]: e for box in found for e in box if e["ref_text"].startswith("APASS") and e["stdmag"]}.values()
    # Same brightness as the key, and not T CrB itself
    pool = [e for e in near if 9.5 <= float(e["stdmag"]) <= 12.5 and int(e["num_matches"] or 0) > 300
            and np.hypot((float(e["ra_deg"]) - ra) * np.cos(np.radians(dec)), float(e["dec_deg"]) - dec) > 1 / 60]
    pool = sorted(pool, key=lambda e: int(e["ref_number"]))[:count]
    curves = [curve.read(r).good() for r in api.many([lambda e=e: api.lightcurve(e) for e in pool])]
    curves = [c for c in curves if len(c) >= 100]
    limits = {}
    for name, f in (("spread", curve.spread), ("drift", curve.drift)):
        x = np.array([f(c) for c in curves])
        mid = np.median(x)
        limits[name] = round(float(mid + 5 * 1.4826 * np.median(np.abs(x - mid))), 3)
        print(f"{name}: median {mid:.3f}, largest {x.max():.3f}, limit {limits[name]}")
    return {**limits, "stars": len(curves)}


def write(name: str, rows: list[dict[str, str]]) -> None:
    with open(DATA / f"{name.replace(' ', '_')}.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, KEEP, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            if r["magcal_magdep"] and float(r["magcal_magdep"]) < 90:
                w.writerow({**r, "date_jd": f"{float(r['date_jd']):.4f}", **{k: f"{float(r[k]):.3f}" if r[k] else "" for k in KEEP[2:4]}})


def load(name: str) -> curve.Curve:
    with open(DATA / f"{name.replace(' ', '_')}.csv", encoding="utf8") as f:
        return curve.read(list(csv.DictReader(f)))


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    known = [(*s, True) for s in VARIABLES] + [(*s, False) for s in stable()]
    limits = learn()
    (DATA / "limits.json").write_text(json.dumps(limits, indent=2) + "\n", "utf8")
    entries = api.many([lambda s=s: api.star(s[1], s[2]) for s in known])
    curves = api.many([lambda e=e: api.lightcurve(e) for e in entries])
    out = []
    for (name, ra, dec, kind, changes), entry, rows in zip(known, entries, curves):
        write(name, rows)
        out.append({"name": name, "ra": ra, "dec": dec, "kind": kind, "changes": changes, "entry": entry["ref_text"]})
    (DATA / "stars.json").write_text(json.dumps(out, indent=2) + "\n", "utf8")
    # T Coronae Borealis goes along: the explosion must show up on the right day
    write("T CrB", api.lightcurve(api.star(*FIELD)))
    report()


def report() -> None:
    limits = json.loads((DATA / "limits.json").read_text("utf8"))
    print(f"\n{'star':14}{'points':>7}{'spread':>8}{'drift':>7}  found    known")
    for s in json.loads((DATA / "stars.json").read_text("utf8")):
        v = curve.verdict(load(s["name"]), limits)
        words = ["steady ", "changes"]
        print(f"{s['name']:14}{v['points']:7}{v['spread']:8.2f}{v['drift']:7.2f}  {words[v['changed']]}  {words[s['changes']]}"
              f"{'' if v['changed'] == s['changes'] else '   <- wrong'}")


if __name__ == "__main__":
    main()
