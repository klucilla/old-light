"""Makes hunts/tess-films-list.csv, by the rule in hunts/tess-films.md. It reads lists only and opens no film.

    uv run --with tess-point python -m witness.tess_list

Three lists are kept in cache/tess/, as read on 27 December 2026:
bts.csv      the ZTF Bright Transient Survey, https://sites.astro.caltech.edu/ztf/bts/bts.php
orbits.csv   start and end of each TESS orbit, https://tess.mit.edu/public/files/TESS_orbit_times.csv
alerts.json  first alert and mean position of each ZTF object, from ALeRCE
"""
import csv
import json
from pathlib import Path

import numpy as np
from astropy.time import Time

from . import tns

CACHE = Path(__file__).parents[1] / "cache" / "tess"
LIST = Path(__file__).parents[1] / "hunts" / "tess-films-list.csv"


def day(text: str) -> float:
    return float(Time(text.strip().replace(" ", "T")).mjd)


def magnitude(row: dict) -> float:
    return float(row["peakmag"].strip(">")) if row["peakmag"] not in ("", "-") else 99.0


def main() -> None:
    from tess_stars2px import tess_stars2px_function_entry as which_pixels

    bts = [r for r in csv.DictReader(x for x in (CACHE / "bts.csv").read_text(encoding="utf8").splitlines() if x.strip())
           if r["IAUID"].startswith("SN") and r["type"].startswith("SN") and "impostor" not in r["type"].lower()]
    alerts = json.loads((CACHE / "alerts.json").read_text())
    start: dict[int, float] = {}
    end: dict[int, float] = {}
    for o in csv.DictReader((CACHE / "orbits.csv").read_text(encoding="utf8").splitlines()):
        if (o["Sector"] or "").strip().isdigit() and (o["Start of Orbit"] or "").strip() and (o["End of Orbit"] or "").strip():
            s = int(o["Sector"])
            start[s] = min(start.get(s, 1e9), day(o["Start of Orbit"]))
            end[s] = max(end.get(s, 0), day(o["End of Orbit"]))
    found = []
    for s in sorted(end):
        near = [(r, *alerts[r["ZTFID"]]) for r in bts if r["ZTFID"] in alerts and 0 < alerts[r["ZTFID"]][0] - end[s] < 12]
        if not near:
            continue
        out = which_pixels(np.arange(len(near)), np.array([x[2] for x in near]), np.array([x[3] for x in near]), trySector=s)
        for i, camera, ccd, column in zip(out[0], out[4], out[5], out[6]):
            if camera <= 0 or column < 0:
                continue
            row, _, ra, dec = near[int(i)]
            name = row["IAUID"][2:]
            first = tns.detections(tns.page(name, f"{tns.SITE}/object/{name}"))
            gap = round(day(first[0][0]) - end[s], 3) if first else -1
            if not 0 < gap <= 5:
                continue
            after = which_pixels(0, ra, dec, trySector=s + 1) if s + 1 in start else None
            early = round((day(first[0][0]) - start[s + 1]) * 24, 1) if after is not None and after[4][0] > 0 else 0
            found.append([name, row["type"], row["redshift"], row["peakmag"], round(ra, 5), round(dec, 5), s, camera, ccd, *first[0], gap, early if early > 1 else "", magnitude(row)])
    found.sort(key=lambda x: (x[0] != "2020cxd", x[-1] > 18, x[-1]))
    with LIST.open("w", encoding="utf8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("name,type,redshift,peak_mag,ra,dec,sector,camera,ccd,t0_utc,t0_from,film_ends_days_before_t0,next_film_starts_hours_before_t0".split(","))
        out.writerows(x[:-1] for x in found)
    print(len(found), "supernovas,", sum(x[-1] <= 18 for x in found), "of them up to magnitude 18")


if __name__ == "__main__":
    main()
