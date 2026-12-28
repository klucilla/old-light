"""One position a photo: where a known asteroid is in each old photo, with nothing added up.

    uv run --group build python -m asteroids.alone "2019 BJ5"     # the proof, first and alone
    uv run --group build python -m asteroids.alone second         # the second proof: draws three numbered asteroids and measures them
    uv run --group build python -m asteroids.alone "2025 DD1"     # only if the proof passes

The rule is in hunts/2025-dd1.md. Writes hunts/<name>-positions.csv.
"""

import csv
import datetime
import io
import json
import random
import sys

import numpy as np
from astropy.io import fits

from .adopt import BAD, CUTS, HUNTS, SHIFTS, WORK, Cut, ask, body, centres, cut, horizons, offsets, patient, photos_of, shifted
from .disk import disk
from .exposures import FILTERS, table
from .fetch import IBE

CIRCLE, LEAST, ABSENT, SLIDE, BOX = 5.0, 5.0, 3.0, 1.5, 4  # arcseconds, signal, signal, pixels, pixels
AWAY, DAY, WITHIN, SIDE = 10.0, 1.0, 60.0, 120  # arcseconds, days, days, arcseconds
PIXEL = 1.0125


def plain(x: dict, ra: float, dec: float):
    """The same square of the photo itself, with nothing subtracted, or None."""
    file = CUTS / f"plain-{x['filefracday']}-{x['ccdid']}-{x['qid']}-{ra:.4f}{dec:+.4f}-{SIDE}.fits"
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        day = x["filefracday"]
        name = f"ztf_{day}_{int(x['field']):06d}_{x['filtercode']}_c{int(x['ccdid']):02d}_o_q{x['qid']}_sciimg.fits"
        file.write_bytes(patient(f"{IBE}/data/ztf/products/sci/{day[:4]}/{day[4:8]}/{day[8:]}/{name}?center={ra:.6f},{dec:.6f}&size={SIDE}arcsec&gzip=false"))
    data = disk(file)
    if not data:
        return None
    with fits.open(io.BytesIO(data)) as hdus:
        hdu = next(h for h in hdus if h.data is not None)
        return np.asarray(hdu.data, float), hdu.header.copy()


def ready(x: dict, got) -> Cut:
    """The dot is as wide as the header of this very photo says."""
    c = Cut({**x, "seeing": got[1]["SEEING"] * PIXEL}, *got)
    return c


def moment(text: str) -> float:
    return datetime.datetime.fromisoformat(text).replace(tzinfo=datetime.timezone.utc).timestamp() / 86400 + 2440587.5


def peak(c: Cut, ra: float, dec: float):
    """The strongest pixel of the circle that beats its eight neighbors: column, row and signal. None without one."""
    h, w = c.flux.shape
    yy, xx = np.mgrid[1 : h - 1, 1 : w - 1]
    x0, y0 = c.wcs.world_to_pixel_values(ra, dec)
    f = c.flux
    around = np.max([f[1 + j : h - 1 + j, 1 + i : w - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j], 0)
    ok = (np.hypot(xx - x0, yy - y0) * PIXEL <= CIRCLE) & (f[1:-1, 1:-1] > around)
    if not ok.any():
        return None
    j, i = np.unravel_index(np.argmax(np.where(ok, f[1:-1, 1:-1], -np.inf)), ok.shape)
    return i + 1, j + 1, float(f[j + 1, i + 1] / c.noise)


def fit(c: Cut, i: int, j: int):
    """A round Gaussian of the known width, on the pixels within 4 of the peak: its center, or None if it does not settle."""
    h, w = c.data.shape
    yy, xx = np.mgrid[max(0, j - BOX) : min(h, j + BOX + 1), max(0, i - BOX) : min(w, i + BOX + 1)]
    near = np.hypot(xx - i, yy - j) <= BOX
    if c.hole[yy, xx][near].any():
        return None, "a hole touches it"
    x, y, v = float(i), float(j), c.data[yy, xx][near]
    xx, yy = xx[near], yy[near]
    for _ in range(50):
        g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 2 / c.sigma**2)
        (height, sky), *_ = np.linalg.lstsq(np.stack([g, np.ones_like(g)], 1), v, rcond=None)
        slope = np.stack([g, np.ones_like(g), height * g * (xx - x) / c.sigma**2, height * g * (yy - y) / c.sigma**2], 1)
        step = np.linalg.lstsq(slope, v - height * g - sky, rcond=None)[0][2:]
        x, y = x + np.clip(step[0], -0.5, 0.5), y + np.clip(step[1], -0.5, 0.5)
        if np.hypot(x - i, y - j) > SLIDE:
            return None, "the fit walks away"
        if np.hypot(*step) < 1e-4:
            return (x, y), ""
    return None, "the fit does not settle"


def signal_at(c: Cut, ra: float, dec: float) -> tuple[float, bool]:
    light, hole = c.at(np.array(ra), np.array(dec))
    return float(light / c.noise), bool(hole)


def other(x: dict, t: dict, name: str, ra: float, dec: float):
    """The closest photo in time of the same square and filter, at least a day away and as deep, with the asteroid elsewhere, and its signal there."""
    k0 = int(np.flatnonzero(t["filefracday"].astype(str) == x["filefracday"])[0])
    gap = np.abs(t["obsjd"] - t["obsjd"][k0])
    use = (t["field"] == x["field"]) & (t["filter"] == FILTERS[x["filtercode"]]) & (gap >= DAY) & (gap <= WITHIN) & (t["infobits"] < BAD)
    rows = np.flatnonzero(use & (t["maglimit"] >= t["maglimit"][k0]))
    rows = rows[np.argsort(gap[rows], kind="stable")]
    for a in range(0, len(rows), 10):
        some = rows[a : a + 10]
        where = horizons(t["obsjd"][some] + t["exptime"][some] / 172800, COMMAND=body(name))[:, :2]
        for k, far in zip(some, np.hypot(*offsets(where, np.array([ra, dec])).T)):
            if far < AWAY:
                continue
            o = {**x, "filefracday": str(t["filefracday"][k])}
            got = plain(o, ra, dec)
            if got is None:
                continue
            s, hole = signal_at(ready(o, got), ra, dec)
            if not hole:
                return o["filefracday"], s, float(gap[k])
    return None


def one(x: dict, t: dict, name: str) -> tuple[dict, int, int]:
    row = {"asteroid": name, "file": x["filefracday"], "field": x["field"], "filter": x["filtercode"], "ccd": x["ccdid"], "quadrant": x["qid"]}
    got = cut(x, x["ra"], x["dec"])
    if got is None or np.mean(got[0] > -1000) <= 0.5:
        return {**row, "result": "no usable difference photo"}, 0, 0
    c, h = ready(x, got), got[1]
    start, end = moment(h["SHUTOPEN"]), moment(h["SHUTCLSD"])
    middle = (start + end) / 2
    ra, dec = horizons(np.array([middle]), COMMAND=body(name))[0, :2]
    k0 = int(np.flatnonzero(t["filefracday"].astype(str) == x["filefracday"])[0])
    utc = datetime.datetime(1970, 1, 1) + datetime.timedelta(days=middle - 2440587.5)
    listed = float(t["obsjd"][k0] + t["exptime"][k0] / 172800)
    row |= {"utc_middle": utc.isoformat(timespec="milliseconds"), "list_minus_shutter_s": round((listed - middle) * 86400, 2), "seeing_arcsec": round(h["SEEING"] * PIXEL, 2)}
    row["exposure"] = "yes" if abs(start - h["OBSMJD"] - 2400000.5) * 86400 <= 2 and abs((end - start) * 86400 - h["EXPTIME"]) <= 1 else "no"
    empty = [peak(c, *shifted(ra, dec, *s)) for s in SHIFTS]
    whole = [c.at(*map(np.array, shifted(ra, dec, *s)))[1] for s in SHIFTS]
    loud, places = sum(p is not None and p[2] >= LEAST and not w for p, w in zip(empty, whole)), sum(not w for w in whole)
    p = peak(c, ra, dec)
    row["signal"] = round(p[2], 2) if p else ""
    if not p or p[2] < LEAST:
        return {**row, "result": "no peak of 5"}, loud, places
    at, why = fit(c, *p[:2])
    if at is None:
        return {**row, "result": why}, loud, places
    here = tuple(float(v) for v in c.wcs.pixel_to_world_values(*at))
    away = offsets(np.array(here), np.array([ra, dec]))
    error = [float(np.hypot(c.sigma * PIXEL / p[2], h[k] * 3600)) for k in ("ASTRRMS1", "ASTRRMS2")]
    row |= {"ra": f"{here[0]:.6f}", "dec": f"{here[1]:+.6f}", "error_east": round(error[0], 3), "error_north": round(error[1], 3),
            "from_jpl_east": round(float(away[0]), 3), "from_jpl_north": round(float(away[1]), 3)}  # fmt: skip
    self_ = plain(x, *here)
    row["coverage"] = "yes" if self_ is not None and not (at_self := signal_at(ready(x, self_), *here))[1] else "no"
    row["plain_signal"] = round(at_self[0], 2) if self_ is not None else ""
    row["signal_ok"] = "yes" if self_ is not None and at_self[0] >= LEAST else "no"
    o = other(x, t, name, *here)
    row |= {"other_file": o[0], "other_days": round(o[2], 1), "other_signal": round(o[1], 2)} if o else {}
    row["moving"] = "not decided" if o is None else "yes" if o[1] < ABSENT else "no"
    good = all(row[k] == "yes" for k in ("exposure", "coverage", "signal_ok", "moving"))
    return {**row, "result": "good" if good else "a position, but a step is not passed"}, loud, places


COLUMNS = ("asteroid file field filter ccd quadrant utc_middle list_minus_shutter_s seeing_arcsec signal ra dec error_east error_north from_jpl_east from_jpl_north "
           "exposure coverage plain_signal signal_ok other_file other_days other_signal moving result").split()  # fmt: skip


def second() -> None:
    """Three numbered asteroids by lot, chosen from lists only, then measured like the others."""
    file = WORK / "proof.json"
    if not file.exists():
        d = json.loads(ask("https://ssd-api.jpl.nasa.gov/sbdb_query.api", {"fields": "pdes,H,condition_code", "sb-ns": "n", "sb-kind": "a", "sb-class": "MBA",
                           "sb-cdata": json.dumps({"AND": ["H|RG|15|16", "condition_code|EQ|0"]})}))  # fmt: skip
        names = sorted((row[0] for row in d["data"]), key=int)
        random.Random(1802).shuffle(names)
        t, kept = table(), []
        middle = centres(t)
        for n, name in enumerate(names, 1):
            photos = [x for x in photos_of({"pdes": name, "first_obs": "2019-03-01"}, t, middle) if 5 <= x["expected"] <= 15]
            if photos:
                error = horizons(np.array([x["jd"] for x in photos]), COMMAND=body(name))[:, 5]
                photos = [x for x, e in zip(photos, error) if e <= 0.03]
            print(n, "of", len(names), name, len(photos), "photos", flush=True)
            if len(photos) >= 12:
                kept.append({"pdes": name, "photos": sorted(photos, key=lambda x: x["jd"])[:12]})
            if len(kept) == 3:
                break
        file.write_text(json.dumps(kept), "utf8")
    for r in json.loads(file.read_text("utf8")):
        main(r["pdes"])


def slug(name: str) -> str:
    return name.replace(" ", "-").lower()


def main(name: str, folder=HUNTS) -> None:
    lists = json.loads((WORK / "chosen.json").read_text("utf8"))["kept"]
    if (WORK / "proof.json").exists():
        lists += json.loads((WORK / "proof.json").read_text("utf8"))
    r = next(r for r in lists if r["pdes"] == name)
    t, rows, loud, places = table(), [], 0, 0
    for x in r["photos"]:
        row, a, b = one(x, t, name)
        rows.append(row)
        loud, places = loud + a, places + b
        print({k: row.get(k) for k in ("file", "filter", "signal", "from_jpl_east", "from_jpl_north", "error_east", "plain_signal", "other_signal", "result")}, flush=True)
    with (folder / f"{slug(name)}-positions.csv").open("w", newline="", encoding="utf8") as out:
        w = csv.DictWriter(out, COLUMNS, restval="", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    has = [r for r in rows if "ra" in r]
    d = np.array([[r["from_jpl_east"], r["from_jpl_north"]] for r in has]).reshape(-1, 2)
    e = np.array([[r["error_east"], r["error_north"]] for r in has]).reshape(-1, 2)
    far = int((np.abs(d) > 3 * e).any(1).sum())
    print(f"{name}: {len(has)} of {len(rows)} photos have a position, {sum(r['result'] == 'good' for r in rows)} good; mean from JPL {d.mean(0).round(3)}, median {np.median(d, 0).round(3)}; {far} beyond 3 errors")
    print(f"empty places with a peak of 5: {loud} of {places}")
    if len(has) >= 5 and (np.abs(d.mean(0)) < 0.15).all() and far <= 1:
        print("the proof would pass")
    else:
        print("the proof would not pass")


if __name__ == "__main__":
    second() if sys.argv[1] == "second" else main(sys.argv[1])
