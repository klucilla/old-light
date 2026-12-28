"""A test with numbers for each weak event: one plate, one camera, two magnitudes or more. The eye tires, this does not.

uv run --group build python -X utf8 -m stars.flash

The odd plate is compared with a normal plate of the same camera, 20 arcminutes wide. A flash passes when
  - the field fits: at least 5 stars are on both plates, and at least 60% of the clear images of the odd plate are on the normal one
  - the image is on the star: within 5 arcseconds, or a quarter of its own width
  - only this star changed: it grew at least 3 times more than the typical star, and more than any other
The same test runs on the ordinary neighbours, so we know how often it is fooled.
"""
import base64
import csv
import gzip
import io
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import api, hunt
from .sweep import HERE, stars, year

MATCH = 14  # arcseconds between two images of one star


def field(star: dict, row: dict[str, str]) -> np.ndarray:
    """Images on 20 arcminutes of a plate: place in arcseconds from the star, light, size and strength over the noise."""
    from astropy.io import fits
    from astropy.wcs import WCS
    from scipy import ndimage

    ra, dec = round(float(star["ra_deg"]), 5), round(float(star["dec_deg"]), 5)
    answer = api.ask("cutout", plate_id=f"{row['series']}{int(row['plate_number']):05d}", solution_number=int(row["solution_number"]), center_ra_deg=ra, center_dec_deg=dec)
    page = fits.open(io.BytesIO(gzip.decompress(base64.b64decode(answer))))[0]
    a, w = page.data.astype(float), WCS(page.header)
    sky = np.nanmedian(a)
    a = np.nan_to_num(a, nan=sky) - sky
    soft = ndimage.gaussian_filter(a, 2.5)
    noise = 1.4826 * np.median(np.abs(soft - np.median(soft)))
    spots, count = ndimage.label(soft > 4 * noise)
    if not count:
        return np.zeros((0, 5))
    which = np.arange(1, count + 1)
    area, light, peak = ndimage.sum(np.ones_like(a), spots, which), ndimage.sum(a, spots, which), ndimage.maximum(soft, spots, which) / noise
    middle = np.array(ndimage.center_of_mass(np.clip(soft, 0, None), spots, which))
    place = w.all_pix2world(middle[:, ::-1], 0)
    x, y = (place[:, 0] - ra) * np.cos(np.radians(dec)) * 3600, (place[:, 1] - dec) * 3600
    return np.column_stack([x, y, light, np.sqrt(area / np.pi) * 2 * 1.44, peak])[(area > 30) & (light > 0)]


def flash(star: dict, plate: str) -> dict:
    raw = [r for r in api.lightcurve(star) if r["date_jd"]]
    rows = {(f"{r['series']}{int(r['plate_number']):05d}", bool(r["magcal_magdep"])): r for r in raw}
    p = hunt.read(raw)
    state = hunt.states(p)
    i = next(k for k in range(len(p.jd)) if p.plate[k] == plate and state[k] == 1)
    same = np.flatnonzero((p.series == p.series[i]) & (state == 0))
    j = same[np.argmin(np.abs(p.limit[same] - p.limit[i]) + np.abs(p.jd[same] - p.jd[i]) / 3650)]
    odd, usual = field(star, rows[plate, True]), field(star, rows[p.plate[j], True])
    out = {"plate": plate, "year": round(year(p.jd[i]), 2), "mag": round(float(p.mag[i]), 1), "usual": round(hunt.normal(p)[0], 1), "against": p.plate[j]}
    if len(odd) < 3 or len(usual) < 3:
        return out | {"answer": "too few images"}
    away = np.hypot(odd[:, None, 0] - usual[None, :, 0], odd[:, None, 1] - usual[None, :, 1])
    near, partner = away.min(1), away.argmin(1)
    me = np.argmin(np.hypot(odd[:, 0], odd[:, 1]))
    off = float(np.hypot(*odd[me, :2]))
    twin = near < MATCH
    grew = odd[:, 2] / usual[partner, 2]
    others = twin & (np.arange(len(odd)) != me)
    clear = (odd[:, 4] > 10) & (np.arange(len(odd)) != me)
    fit = float(twin[clear].mean()) if clear.any() else 0.0
    out |= {"off": round(off, 1), "matched": int(others.sum()), "fit": round(fit, 2)}
    if others.sum() < 5 or fit < 0.6:
        return out | {"answer": "the field does not fit"}
    if off > max(5, odd[me, 3] / 4):
        return out | {"answer": "not on the star"}
    mine = grew[me] / np.median(grew[others]) if twin[me] else np.inf  # the star is too faint for the other plate
    top = float(np.max(grew[others & (odd[:, 4] > 10)], initial=0) / np.median(grew[others]))
    out |= {"grew": round(float(mine), 1), "next": round(top, 1)}
    return out | {"answer": "PASS" if mine > 3 and mine > top else "others changed too"}


def main() -> None:
    chosen = stars()
    jobs = []
    known = {r["gaia_dr4"]: r for r in csv.DictReader(open(HERE / "table.csv", encoding="utf8"))}
    entry = {s["gaia"]: s["star"] for s in chosen}
    for r in csv.DictReader(open(HERE / "events.csv", encoding="utf8")):
        k = known[r["gaia_dr4"]]
        if r["kind"] == "weak" and r["plates_at_fault"] == "False" and not k["verdict"].startswith("listed: a kind") and not k["seen_before"]:
            jobs.append(("hunt", r["gaia_dr4"], k["vsx_name"], entry[r["gaia_dr4"]], r["plates"].split()[0]))
    for s in chosen:
        if not s["neighbours"]:
            continue
        try:
            p = hunt.read(api.lightcurve(s["neighbours"][0]))
            found = hunt.events(p) if p.good.sum() >= 20 else []
        except Exception:
            continue
        others = None
        for e in found:
            if e.kind == "weak" and e.size >= 2:
                if others is None:
                    others = [q for n in s["neighbours"][1:] if (q := hunt.read(api.lightcurve(n))).good.sum() >= 20]
                if not (others and hunt.shared(e, others)):
                    jobs.append(("ordinary", s["neighbours"][0]["ref_text"], "", s["neighbours"][0], e.plates[0]))
    print(Counter(j[0] for j in jobs), flush=True)

    def run(job) -> dict:
        side, name, listed, star, plate = job
        try:
            answer = flash(star, plate)
        except Exception as error:
            answer = {"plate": plate, "answer": f"no picture ({type(error).__name__})"}
        return {"side": side, "star": name, "vsx": listed} | answer

    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(run, jobs))
    names = ["side", "star", "vsx", "plate", "year", "mag", "usual", "against", "off", "matched", "fit", "grew", "next", "answer"]
    with open(HERE / "flashes.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, names, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for side in ("hunt", "ordinary"):
        print(side, Counter(r["answer"] for r in rows if r["side"] == side))
    for r in rows:
        if r["answer"] == "PASS":
            print(r)


if __name__ == "__main__":
    main()
