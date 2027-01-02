"""The account of the plates again, from the raw answers only, with no function of stars/applause.py. From modules/stars:

    uv run --with pandas --with astropy-healpix python -X utf8 hunts/2026-12-applause/recount.py <folder of the artifact>

It writes stars.csv beside itself: for each of the 477, how many plates cover it, measured it, are usable, and have a usual colour term. No brightness.
"""
import json
import re
import sys
from pathlib import Path

import astropy.units as u
import numpy as np
import pandas as pd
from astropy.coordinates import SkyCoord
from astropy_healpix import HEALPix

HERE, FROM = Path(__file__).resolve().parent, Path(sys.argv[1])
t = pd.read_csv(HERE.parent / "2026-12-500-stars" / "table.csv", usecols=["gaia_dr4", "ra", "dec", "searched"], dtype={"gaia_dr4": str})
t = t[t.searched == 1].reset_index(drop=True)


def load(kind: str) -> pd.DataFrame:
    parts = []
    for f in sorted(FROM.glob(f"{kind}-*.json")):
        q = pd.DataFrame(json.loads(f.read_text("utf8")))
        q.attrs["range"] = [int(x) for x in re.findall(r"\d+", f.stem)]
        parts.append(q)
    if kind in ("seen", "over"):  # was every star asked?
        asked = np.zeros(len(t), int)
        for q in parts:
            k, n = q.attrs["range"]
            asked[k:k + n] += 1
        assert asked.min() > 0, f"{kind}: {int((asked == 0).sum())} stars were never asked"
        print(f"{kind}: {len(parts)} answers, every star asked")
    for q in parts:
        q.attrs = {}
    return pd.concat(parts, ignore_index=True)


number = lambda s: pd.to_numeric(s.replace("", np.nan))
seen, over = load("seen"), load("over")
here = SkyCoord(t.ra.values * u.deg, t.dec.values * u.deg)
star, off, _ = SkyCoord(number(seen.ra_icrs).values * u.deg, number(seen.dec_icrs).values * u.deg).match_to_catalog_sky(here)
seen = pd.DataFrame({"plate": seen.plate_id.astype(int), "star": star, "off": off.arcsec})
pixel = HEALPix(nside=1024, order="nested").lonlat_to_healpix(here.ra, here.dec)
over = {k: set(g.plate_id.astype(int)) for k, g in over.groupby(over.healpix1024.astype(int))}

p = load("plate").drop_duplicates()
p = p.assign(plate=p.plate_id.astype(int)).set_index("plate")
y, c = load("year"), load("process").drop_duplicates()
p["year"] = number(y.year_mid).groupby(y.plate_id.astype(int)).median()
c = c.assign(term=number(c.color_term), limit=number(c.faint_limit)).dropna()
p["term"] = c.term.groupby(c.plate_id.astype(int)).median()
good = p[(p.numexp == "1") & (p.prism.str.strip() == "") & (p.grating.str.strip() == "") & p.term.notna() & p.year.notna()]

step = np.floor((good.term + 0.025) / 0.05 + 1e-9).astype(int).value_counts()
lo = hi = step.idxmax()
while step.get(lo - 1, 0) >= step.max() / 10:
    lo -= 1
while step.get(hi + 1, 0) >= step.max() / 10:
    hi += 1
lo, hi = round(float(lo * 0.05 - 0.025), 3), round(float(hi * 0.05 + 0.025), 3)
usual = good[(good.term >= lo) & (good.term < hi)]

rows = []
for k, s in t.iterrows():
    mine = set(seen.plate[(seen.star == k) & (seen.off <= 3)])
    a, b = mine & set(good.index), mine & set(usual.index)
    when = usual.year.loc[sorted(b)]
    rows.append({"gaia_dr4": s.gaia_dr4, "over": len(over.get(pixel[k], ())), "seen": len(mine), "usable": len(a), "in_range": len(b), "first": f"{when.min():.2f}" if b else "",
                 "last": f"{when.max():.2f}" if b else "", "observatories": usual.observatory.loc[sorted(b)].nunique()})
r = pd.DataFrame(rows)
r.to_csv(HERE / "stars.csv", index=False, lineterminator="\n")
shown = set(seen.plate[seen.off <= 3])
print(f"{len(t)} stars, {(r.seen > 0).sum()} measured at least once, {(r.usable >= 20).sum()} with 20 usable plates or more")
print(f"{len(p)} plates cover them, {len(good)} usable, {len(shown & set(good.index))} of these measured one of the stars")
print(f"range of the colour term: {lo} to {hi}. Inside: {len(usual)} plates, {len(shown & set(usual.index))} measured one of the stars")
print(f"inside the range: {(r.in_range > 0).sum()} stars with a plate, {(r.in_range >= 20).sum()} with 20 or more, median {r.in_range.median():.0f}, {((r.usable >= 20) & (r.in_range < 20)).sum()} lost the 20")
print("observatories inside the range:", usual.observatory.value_counts().to_dict())
print("decades inside the range:", (usual.year // 10 * 10).astype(int).value_counts().sort_index().to_dict(), f"from {usual.year.min():.1f} to {usual.year.max():.1f}")
print("decades of all the usable:", (good.year // 10 * 10).astype(int).value_counts().sort_index().to_dict())
print("faint limit inside the range, 5, 25, 50, 75 and 95 in 100:", usual.index.map(c.limit.groupby(c.plate_id.astype(int)).median()).to_series().quantile([.05, .25, .5, .75, .95]).round(1).tolist())
