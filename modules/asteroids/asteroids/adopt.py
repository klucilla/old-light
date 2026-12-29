"""The "Adopt" question: does a named near-Earth asteroid show up in old photos, taken before anybody had reported it?

    python -m asteroids.adopt choose     draw the asteroids, from lists only
    python -m asteroids.adopt look       download the cuts and add them up
    python -m asteroids.adopt key        the same code on 2021 DG1, already found by others (arXiv 2510.07588)

The rule is in hunts/adopt-10.md.
"""

import hashlib
import http.client
import io
import itertools
import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

from .disk import disk
from .exposures import CAMERA, FILTERS, centres, plane, square, table
from .fetch import CACHE, IBE
from .stack import smooth

WORK = CACHE / "adopt"
HUNTS = CACHE.parent / "hunts"
CUTS = WORK / os.environ.get("CUTS", "cuts")  # twice.py gives its second run a folder of its own
SBDB, HORIZONS = "https://ssd-api.jpl.nasa.gov/sbdb.api", "https://ssd.jpl.nasa.gov/api/horizons.api"

# --- the rule, fixed before any photo ---
SEED = 1801
WANTED = 10
FIRST_SEEN = "2018-09"  # the archive begins in March 2018, and we want some months of photos before
ORBIT_CODES = "01234"  # JPL's condition code, 0 is the best orbit and 9 the worst
REACH = 3.0  # arcseconds: the long half axis of JPL's 3 sigma ellipse, at every photo used
FASTEST = 120.0  # arcseconds per hour: 1 arcsecond in a 30 second photo
COLOUR = {"zg": 0.3, "zr": -0.2, "zi": -0.35}  # magnitude in the filter, minus V, of a common asteroid
EACH, PHOTOS, TOTAL, MOST = 2.0, 5, 10.0, 60  # expected signal of a photo we use, fewest photos, expected signal of the sum, most photos
BAD = 33554432  # the archive's own mark for a photo that is not usable
SEEN, WITHOUT_BEST = 5.0, 4.0  # signal of the sum, and of the sum without its strongest photo
SAMPLES = 300  # orbits drawn from JPL's own errors, to follow each through all the photos
SIDE = 120  # arcseconds of each cut
SHIFTS = [(dx, dy) for dx in range(-45, 46, 15) for dy in range(-45, 46, 15) if max(abs(dx), abs(dy)) >= 15]  # 48 empty places

PAUSES = 1, 2, 5, 10, 20, 30, 60  # minutes, when the archive does not answer. Then once an hour
KNOWN = (f"{IBE}/data/ztf/products/sci/2018/0820/486435/ztf_20180820486435_000510_zr_c13_o_q2_scimrefdiffimg.fits.fz?center=81.044045,14.722493&size=120arcsec&gzip=false",
         "ef231988bfcf04f2ffec820373e2c8c9f5106ea04124652d5e87ab0d5f4933f0")  # fmt: skip


def ask(url: str, params: dict | None = None) -> str:
    for attempt in range(6):
        try:
            full = url + ("?" + urllib.parse.urlencode(params) if params else "")
            with urllib.request.urlopen(urllib.request.Request(full, headers={"User-Agent": "python"}), timeout=120) as answer:
                return answer.read().decode("utf8")
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 5:
                raise
            time.sleep(3 * (attempt + 1))
    raise AssertionError


def body(name: str) -> str:
    return f"'{name};'" if name.isdigit() else f"'DES={name};'"


def horizons(jd, **target) -> np.ndarray:
    """One row a moment, seen from Palomar: RA, Dec, speed in RA and Dec, V, half axes of the 3 sigma ellipse (or nan)."""
    rows = []
    for k in range(0, len(jd), 40):
        times = " ".join(f"'{t:.7f}'" for t in jd[k : k + 40])
        text = ask(HORIZONS, {
            "format": "text", **target, "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'", "CENTER": "'I41@399'",
            "TLIST": times, "QUANTITIES": "'1,3,9,36,37'", "ANG_FORMAT": "'DEG'", "CSV_FORMAT": "'YES'", "CAL_FORMAT": "'JD'",
            "EXTRA_PREC": "'YES'",
        })
        if "$$SOE" not in text:
            raise RuntimeError(text[-600:])
        for line in text[text.find("$$SOE") + 5 : text.find("$$EOE")].strip().splitlines():
            c = [x.strip() for x in line.split(",")]
            number = lambda i: float(c[i]) if i < len(c) and c[i].replace(".", "").replace("-", "").isdigit() else float("nan")  # noqa: E731
            rows.append([number(i) for i in (3, 4, 5, 6, 7, 11, 12)])
    return np.array(rows)


class Orbit:
    """JPL's orbit and its errors."""

    NAMES = {"e": "EC", "q": "QR", "tp": "TP", "node": "OM", "peri": "W", "i": "IN"}

    def __init__(self, name: str):
        self.name = name
        c = json.loads(ask(SBDB, {"des": name, "cov": "mat", "full-prec": 1}))["orbit"]["covariance"]
        self.epoch = float(c["epoch"])
        self.labels = c["labels"][:6]
        by = {e["label"]: float(e["value"]) for e in c["elements"]}
        self.middle = np.array([by[k] for k in self.labels])
        self.errors = np.array([[float(x) for x in row[:6]] for row in c["data"][:6]])

    def where(self, jd, step=None) -> np.ndarray:
        """RA and Dec of the orbit moved by `step`, with all the planets pulling."""
        value = self.middle + (0 if step is None else step)
        return horizons(jd, COMMAND="';'", OBJECT="'x'", EPOCH=f"'{self.epoch}'", ECLIP="'J2000'",
                        **{self.NAMES[k]: f"'{v:.15g}'" for k, v in zip(self.labels, value)})[:, :2]  # fmt: skip

    def spread(self, jd, n=SAMPLES) -> tuple[np.ndarray, np.ndarray]:
        """The middle orbit, and how far each of `n` orbits is from it, in arcseconds east and north."""
        centre = self.where(jd)
        size = np.sqrt(np.diag(self.errors))
        slopes = [offsets(self.where(jd, np.where(np.arange(6) == k, size, 0)), centre) / size[k] for k in range(6)]
        draw = np.random.default_rng(SEED).multivariate_normal(np.zeros(6), self.errors, n - 1, method="svd")
        draw = np.vstack([np.zeros(6), draw])
        return centre, np.einsum("sk,kjx->sjx", draw, np.array(slopes))


def offsets(a, b) -> np.ndarray:
    """From b to a, in arcseconds east and north."""
    east = (a[..., 0] - b[..., 0] + 180) % 360 - 180
    return np.stack([east * np.cos(np.radians(b[..., 1])), a[..., 1] - b[..., 1]], -1) * 3600


# --- choosing, from lists only ---


def risky() -> set[str]:
    """Names in NASA's Sentry and in ESA's risk list. We leave these to the people whose job they are."""
    nasa = {d["des"].replace(" ", "") for d in json.loads(ask("https://ssd-api.jpl.nasa.gov/sentry.api"))["data"]}
    esa = ask("https://neo.ssa.esa.int/PSDB-portlet/download", {"file": "esa_risk_list"}).splitlines()[4:]
    return nasa | {line.split("|")[0].split()[0] for line in esa if line.strip()}


def candidates() -> list[dict]:
    fields = "pdes,name,H,first_obs,condition_code"
    d = json.loads(ask("https://ssd-api.jpl.nasa.gov/sbdb_query.api", {"fields": fields, "sb-group": "neo", "sb-kind": "a"}))
    rows = [dict(zip(d["fields"], r)) for r in d["data"]]
    out = risky()
    rows = [r for r in rows if (r["first_obs"] or "") >= FIRST_SEEN and len(r["first_obs"]) == 10 and str(r["condition_code"]) in ORBIT_CODES]
    # The name of a new asteroid begins with the year it was found. An older name means that JPL leaves older reports out of its orbit
    rows = [r for r in rows if r["pdes"][:4].isdigit() and r["pdes"][4:5] == " " and r["pdes"][:4] >= r["first_obs"][:4]]
    rows = sorted((r for r in rows if r["pdes"].replace(" ", "") not in out), key=lambda r: r["pdes"])
    random.Random(SEED).shuffle(rows)
    return rows


def path(r: dict) -> np.ndarray:
    """Every 4 days, from the first photo of the archive to the day before the first report: JD, then what `horizons` gives."""
    file = WORK / r.get("paths", "paths") / f"{r['pdes'].replace(' ', '_')}.npy"
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        text = ask(HORIZONS, {
            "format": "text", "COMMAND": body(r['pdes']), "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'",
            "CENTER": "'I41@399'", "START_TIME": "'2018-03-20'", "STOP_TIME": f"'{r['first_obs']}'", "STEP_SIZE": "'4d'",
            "QUANTITIES": "'1,3,9,36,37'", "ANG_FORMAT": "'DEG'", "CSV_FORMAT": "'YES'", "CAL_FORMAT": "'JD'",
        })
        rows = []
        for line in text[text.find("$$SOE") + 5 : text.find("$$EOE")].strip().splitlines() if "$$SOE" in text else []:
            c = [x.strip() for x in line.split(",")]
            try:
                rows.append([float(c[0])] + [float(c[i]) for i in (3, 4, 5, 6, 7, 11)])
            except ValueError:
                continue
        np.save(file, np.array(rows).reshape(-1, 7))
    return np.load(file)


def photos_of(r: dict, t: dict, middle: np.ndarray, most: int = MOST) -> list[dict]:
    """The photos the rule allows for one asteroid, from the archive's list. No photo is opened."""
    p = path(r)
    if not len(p):
        return []
    fine = (p[:, 5] < 22) & (p[:, 6] < 2 * REACH) & (np.hypot(p[:, 3], p[:, 4]) < 2 * FASTEST) & (p[:, 2] > -32)
    if not fine.any():
        return []
    near = np.clip(np.searchsorted((p[1:, 0] + p[:-1, 0]) / 2, t["obsjd"]), 0, len(p) - 1)  # the closest moment of the path
    use = fine[near] & (np.abs(t["obsjd"] - p[near, 0]) <= 2.1) & (t["infobits"] < BAD) & (t["obsjd"] < jd_of(r["first_obs"]) - 1)
    q, hours = p[near[use]], (t["obsjd"][use] - p[near[use], 0]) * 24
    x, y = plane(*shifted(q[:, 1], q[:, 2], q[:, 3] * hours, q[:, 4] * hours), *middle[use].T)
    rows = np.flatnonzero(use)[(np.abs(x) < 5) & (np.abs(y) < 5)]  # generous: the path is refined below
    if not len(rows):
        return []
    jd = t["obsjd"][rows] + t["exptime"][rows] / 172800
    now = horizons(jd, COMMAND=body(r['pdes']))
    x, y = plane(now[:, 0], now[:, 1], *middle[rows].T)
    where = square(x, y, 0.03)
    colour = np.array([COLOUR[k] for k in FILTERS])[t["filter"][rows]]
    signal = 5 * 10 ** (0.4 * (t["maglimit"][rows] - now[:, 4] - colour))
    ok = (where >= 0) & (now[:, 5] <= REACH) & (np.hypot(now[:, 2], now[:, 3]) <= FASTEST) & (signal >= EACH) & (t["exptime"][rows] <= 60)
    best = np.flatnonzero(ok)[np.argsort(-signal[ok], kind="stable")][:most]
    return [{"filefracday": str(t["filefracday"][rows[k]]), "field": int(t["field"][rows[k]]), "filtercode": list(FILTERS)[t["filter"][rows[k]]],
             "ccdid": CAMERA[where[k]]["ccd"], "qid": CAMERA[where[k]]["quadrant"], "imgtypecode": "o", "seeing": float(t["seeing"][rows[k]]),
             "maglimit": float(t["maglimit"][rows[k]]), "jd": float(jd[k]), "V": float(now[k, 4]), "expected": float(signal[k]),
             "ra": float(now[k, 0]), "dec": float(now[k, 1])} for k in sorted(best)]  # fmt: skip


def jd_of(day: str) -> float:
    return float(np.datetime64(day, "D").astype(int)) + 2440587.5


def choose() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    order = candidates()
    print(len(order), "asteroids in the draw", flush=True)
    kept, looked, some = [], 0, 0
    t = table()
    middle = centres(t)
    with ThreadPoolExecutor(3) as pool:
        for r, photos in zip(order, pool.map(lambda r: photos_of(r, t, middle), order)):
            looked += 1
            total = sum(x["expected"] ** 2 for x in photos) ** 0.5
            some += bool(photos)
            if photos:
                print(looked, r["pdes"], len(photos), round(total, 1), flush=True)
            if len(photos) >= PHOTOS and total >= TOTAL:
                kept.append({**r, "expected": total, "photos": photos})
                (WORK / "chosen.json").write_text(json.dumps({"drawn": looked, "with_photos": some, "pool": len(order), "kept": kept}, indent=1), "utf8")
                if len(kept) == WANTED:
                    pool.shutdown(wait=False, cancel_futures=True)
                    break
    for r in kept:
        nights = {x["filefracday"][:8] for x in r["photos"]}
        print(f"| {r['pdes']} | {r['H']} | {r['first_obs']} | {len(r['photos'])} | {len(nights)} | {min(nights)} to {max(nights)} |"
              f" {min(x['V'] for x in r['photos']):.1f} to {max(x['V'] for x in r['photos']):.1f} | {r['expected']:.0f} |")


# --- looking ---


def opened(url: str, longest: float = 60) -> bytes:
    """What the archive sends. A page that says it is closed is not a photo, and neither is half of one."""
    with urllib.request.urlopen(url, timeout=longest) as answer:
        data = answer.read()
    if ".fits" in url and (data[:6] != b"SIMPLE" or len(data) % 2880):
        raise ConnectionError("what came is not a whole photo")
    return data


def awake() -> bool:
    """The archive still sends a photo that we know it has, byte for byte."""
    try:
        return hashlib.sha256(opened(KNOWN[0])).hexdigest() == KNOWN[1]
    except (OSError, http.client.HTTPException):
        return False


def patient(url: str) -> bytes:
    """Nothing when the archive has no such photo, and only while it is awake. With no answer it waits longer each time, and never gives up."""
    for turn in itertools.count():
        try:
            return opened(url)
        except urllib.error.HTTPError as e:
            why = e.code
            if why == 404 and awake():
                return b""
            if 400 <= why < 500 and why not in (404, 408, 429):
                raise  # the question is wrong, and waiting does not help
        except (OSError, http.client.HTTPException) as e:
            why = e
        pause = PAUSES[min(turn, len(PAUSES) - 1)]
        print(f"the archive did not answer ({why}). Next try in {pause} minutes", flush=True)
        time.sleep(pause * 60)


def keep(file: Path, data: bytes) -> None:
    """The whole file or none: a run that is stopped in the middle leaves no half photo behind."""
    file.parent.mkdir(parents=True, exist_ok=True)
    part = file.with_suffix(".part")
    part.write_bytes(data)
    part.replace(file)


def address(x: dict, ra: float, dec: float, side: int = SIDE) -> str:
    day = x["filefracday"]
    name = f"ztf_{day}_{int(x['field']):06d}_{x['filtercode']}_c{int(x['ccdid']):02d}_{x['imgtypecode']}_q{x['qid']}_scimrefdiffimg.fits.fz"
    return f"{IBE}/data/ztf/products/sci/{day[:4]}/{day[4:8]}/{day[8:]}/{name}?center={ra:.6f},{dec:.6f}&size={side}arcsec&gzip=false"


def cut(x: dict, ra: float, dec: float, side: int = SIDE):
    """A square of the archive's difference photo, or None when the archive has none."""
    file = CUTS / f"{x['filefracday']}-{x['ccdid']}-{x['qid']}-{ra:.4f}{dec:+.4f}-{side}.fits"
    if not file.exists():
        keep(file, patient(address(x, ra, dec, side)))
    return picture(disk(file))


def picture(data: bytes):
    if not data:
        return None
    with fits.open(io.BytesIO(data)) as hdus:
        hdu = next(h for h in hdus if h.data is not None)
        return np.asarray(hdu.data, float), hdu.header.copy()


class Cut:
    """One photo, ready to be asked for the light at any place: every pixel says how bright a dot centred there would be."""

    def __init__(self, x: dict, data: np.ndarray, header):
        self.wcs = WCS(header)
        self.hole = ~(data > -1000)  # the archive marks saturated stars with a huge negative number
        sky = np.median(data[~self.hole])
        clean = np.where(self.hole, 0, data - sky)
        self.sigma = max(float(x["seeing"]), 1.5) / 2.355 / 1.0125  # pixels
        # A gauss in, its own height out: flux of the dot
        self.flux = self.gather(clean)
        self.near_hole = smooth(self.hole.astype(float), self.sigma)
        # Only where there is a measurement. The holes are filled with zeros, and with many of them the photo passed for a quiet one
        measured = self.flux[self.near_hole <= 0.05]
        self.noise = 1.4826 * float(np.median(np.abs(measured - np.median(measured)))) if measured.size >= 500 else np.inf  # inf: it weighs nothing
        self.data = clean
        self.zero = float(header["MAGZP"])
        self.model = 10 ** (0.4 * (self.zero - x["V"] - COLOUR[x["filtercode"]]))  # counts we expect

    def gather(self, a) -> np.ndarray:
        """Turns counts a pixel into counts of a dot centred on each pixel."""
        k = np.exp(-0.5 * (np.arange(-3, 4) / self.sigma) ** 2)
        return smooth(a, self.sigma) * k.sum() ** 4 / (k**2).sum() ** 2

    def at(self, ra, dec) -> tuple[np.ndarray, np.ndarray]:
        x, y = self.wcs.world_to_pixel_values(ra, dec)
        ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
        h, w = self.flux.shape
        out = (ix < 0) | (iy < 0) | (ix >= w - 1) | (iy >= h - 1)
        ix, iy = np.where(out, 0, ix), np.where(out, 0, iy)
        fx, fy = x - ix, y - iy
        corner = [(iy, ix, (1 - fy) * (1 - fx)), (iy, ix + 1, (1 - fy) * fx), (iy + 1, ix, fy * (1 - fx)), (iy + 1, ix + 1, fy * fx)]
        light = sum(self.flux[j, i] * share for j, i, share in corner)
        hole = out | (sum(self.near_hole[j, i] * share for j, i, share in corner) > 0.05)
        return np.where(hole, 0, light), hole

    def plant(self, ra, dec, flux) -> None:
        """Adds a fake dot of this many counts."""
        x, y = self.wcs.world_to_pixel_values(ra, dec)
        yy, xx = np.mgrid[: self.data.shape[0], : self.data.shape[1]]
        dot = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 2 / self.sigma**2) / (2 * np.pi * self.sigma**2)
        self.flux = self.flux + self.gather(dot * flux)


def shifted(ra, dec, east, north):
    return ra + east / 3600 / np.cos(np.radians(dec)), dec + north / 3600


def together(cuts: list[Cut], centre, spread, shift=(0, 0)) -> dict:
    """The best of the drawn orbits: signal of the sum, without the strongest photo, and the brightness compared with the forecast."""
    light, model, noise = [], [], []
    for j, c in enumerate(cuts):
        ra, dec = shifted(centre[j, 0], centre[j, 1], spread[:, j, 0] + shift[0], spread[:, j, 1] + shift[1])
        f, hole = c.at(ra, dec)
        light.append(np.where(hole, 0, f))
        model.append(np.where(hole, 0, c.model))
        noise.append(np.full(len(f), c.noise))
    light, model, noise = map(np.array, (light, model, noise))
    top, bottom = light * model / noise**2, model**2 / noise**2
    signal = top.sum(0) / np.sqrt(np.maximum(bottom.sum(0), 1e-9))
    b = int(np.argmax(signal))
    share = top[:, b]
    rest = [(share.sum() - share[k]) / np.sqrt(max(bottom[:, b].sum() - bottom[k, b], 1e-9)) for k in range(len(cuts))]
    return {"signal": float(signal[b]), "rest": float(min(rest)), "ratio": float(share.sum() / max(bottom[:, b].sum(), 1e-9)),
            "sample": b, "photos": [round(float(v), 2) for v in light[:, b] / noise[:, b]]}  # fmt: skip


def seen(r: dict) -> bool:
    return r["signal"] >= SEEN and r["rest"] >= WITHOUT_BEST


def one(r: dict) -> dict:
    orbit = Orbit(r["pdes"])
    cuts, used = [], []
    with ThreadPoolExecutor(3) as pool:
        all_cuts = list(pool.map(lambda x: cut(x, x["ra"], x["dec"]), r["photos"]))
    for x, got in zip(r["photos"], all_cuts):
        if got is not None and np.mean(got[0] > -1000) > 0.5:  # the archive has no difference photo there, or mostly holes
            cuts.append(Cut(x, *got))
            used.append(x)
    centre, spread = orbit.spread(np.array([x["jd"] for x in used]))
    ours = together(cuts, centre, spread)
    empty = [together(cuts, centre, spread, s) for s in SHIFTS]
    # Fakes of the expected brightness, on one drawn orbit each, at every second empty place
    rng, fakes = np.random.default_rng(SEED + 1), []
    before = [c.flux for c in cuts]
    for s in SHIFTS[::2]:
        k = int(rng.integers(SAMPLES))
        for j, c in enumerate(cuts):
            c.plant(*shifted(centre[j, 0], centre[j, 1], spread[k, j, 0] + s[0], spread[k, j, 1] + s[1]), c.model)
        fakes.append(together(cuts, centre, spread, s))
        for c, f in zip(cuts, before):
            c.flux = f
    return {
        "name": r["pdes"], "photos": len(cuts), "missing": len(r["photos"]) - len(cuts), "expected": r["expected"], **ours, "seen": seen(ours),
        "false": sum(map(seen, empty)), "empty": len(empty), "empty_max": max(e["signal"] for e in empty),
        "fakes_seen": sum(map(seen, fakes)), "fakes": len(fakes), "fake_signal": float(np.median([f["signal"] for f in fakes])),
        "jpl_against_orbit": float(np.hypot(*(offsets(np.array([[x["ra"], x["dec"]] for x in used]), centre).T)).max()),
    }


def look() -> None:
    chosen = json.loads((WORK / "chosen.json").read_text("utf8"))["kept"]
    out = []
    for r in chosen:
        file = WORK / f"result-{r['pdes'].replace(' ', '_')}.json"
        if not file.exists():
            file.write_text(json.dumps(one(r)), "utf8")
        out.append(json.loads(file.read_text("utf8")))
        print(json.dumps(out[-1]), flush=True)
    (WORK / "result.json").write_text(json.dumps(out, indent=1), "utf8")
    print(sum(o["seen"] for o in out), "of", len(out), "show up;", sum(o["false"] for o in out), "false in", sum(o["empty"] for o in out))


# --- the answer key: an asteroid whose place was off by a degree, already found by others ---


def key(name: str = "2021 DG1", since: str = "2018-07-20", until: str = "2018-10-20", nights: int = 8) -> dict:
    """Follows the one direction in which the orbit is badly known, and adds up the photos for each orbit along it."""
    orbit = Orbit(name)
    size = np.sqrt(np.diag(orbit.errors))
    values, vectors = np.linalg.eigh(orbit.errors / np.outer(size, size))
    weak = np.sqrt(values[-1]) * vectors[:, -1] * size
    t = table()
    use = (t["obsjd"] > jd_of(since)) & (t["obsjd"] < jd_of(until)) & (t["infobits"] < BAD) & (t["exptime"] <= 60)
    t = {k: v[use] for k, v in t.items()}
    middle = centres(t)
    days = np.arange(jd_of(since), jd_of(until) + 1, 2.0)
    steps = np.arange(-3, 3.01, 0.5)
    rough = np.array([orbit.where(days, u * weak) for u in steps])
    # Photos where the asteroid may be, with the share of the drawn orbits inside
    jd = t["obsjd"] + t["exptime"] / 172800
    follow = lambda k: (np.interp(jd, days, np.unwrap(rough[k, :, 0], period=360)), np.interp(jd, days, rough[k, :, 1]))  # noqa: E731
    share = np.mean([square(*plane(*follow(k), *middle.T), 0.03) >= 0 for k in range(len(steps))], 0)
    V = np.interp(jd, days, horizons(days, COMMAND=body(name))[:, 4])
    signal = 5 * 10 ** (0.4 * (t["maglimit"] - V - np.array([COLOUR[k] for k in FILTERS])[t["filter"]]))
    long = np.array([np.hypot(*(offsets(rough[-1, j], rough[0, j]))) for j in range(len(days))])
    worth = share * signal / np.sqrt(np.interp(jd, days, long))
    chosen = []
    for k in np.argsort(-worth):  # the best photo of each of the best nights
        if share[k] > 0.8 and all(abs(jd[k] - jd[o]) > 0.5 for o in chosen):
            chosen.append(k)
        if len(chosen) == nights:
            break
    chosen = sorted(chosen, key=lambda k: jd[k])
    when = jd[chosen]
    clones = np.array([orbit.where(when, u * weak) for u in steps])
    centre = clones[len(steps) // 2]
    curve = np.array([[np.polyfit(steps, offsets(clones[:, j], centre[j])[:, i], 6) for i in range(2)] for j in range(len(when))])
    reach = max(np.hypot(*(offsets(clones[-1, j], clones[0, j]))) for j in range(len(when)))
    u = np.linspace(-3, 3, int(reach))  # about one arcsecond
    line = np.array([[np.polyval(curve[j, i], u) for i in range(2)] for j in range(len(when))]).transpose(2, 0, 1)
    tops, bottoms = [], []
    for j, k in enumerate(chosen):
        east, north = line[:, j].T
        ra, dec = shifted(centre[j, 0], centre[j, 1], east, north)
        where = square(*plane(ra, dec, *middle[k]), 0.012)
        light, model, noise = (np.zeros((7, len(u))) for _ in range(3))
        noise += 1
        run = np.r_[0, np.cumsum(np.hypot(np.diff(east), np.diff(north)))]
        x = {"filefracday": str(t["filefracday"][k]), "field": int(t["field"][k]), "filtercode": list(FILTERS)[t["filter"][k]],
             "imgtypecode": "o", "seeing": float(t["seeing"][k]), "V": float(V[k])}  # fmt: skip
        across = np.array([-(north[-1] - north[0]), east[-1] - east[0]]) / np.hypot(east[-1] - east[0], north[-1] - north[0])
        for piece in range(int(run[-1] // 240) + 1):
            here = (run >= piece * 240) & (run < (piece + 1) * 240)
            if not here.any() or np.bincount(where[here] + 1)[0] > 0.5 * here.sum():
                continue
            square_ = int(np.median(where[here][where[here] >= 0]))
            m = int(np.flatnonzero(here).mean())
            got = cut({**x, "ccdid": CAMERA[square_]["ccd"], "qid": CAMERA[square_]["quadrant"]}, ra[m], dec[m], 300)
            if got is None or min(got[0].shape) < 30 or np.mean(got[0] > -1000) < 0.5:
                continue
            c = Cut(x, *got)
            for i, side in enumerate(range(-3, 4)):
                f, hole = c.at(*shifted(ra[here], dec[here], side * across[0], side * across[1]))
                light[i, here], model[i, here], noise[i, here] = np.where(hole, 0, f), np.where(hole, 0, c.model), c.noise
        tops.append(light * model / noise**2)
        bottoms.append(model**2 / noise**2)
        print(x["filefracday"], x["filtercode"], round(float(signal[k]), 1), "covered", round(float((model[3] > 0).mean()), 2), flush=True)
    top, bottom = np.array(tops), np.array(bottoms)
    # Second try: a flaw in one photo reached a signal of 571 and hid all the rest. Now no photo decides alone:
    # each one counts up to a signal of 10, and the strongest is left out of the sum
    alone = top / np.sqrt(np.maximum(bottom, 1e-9))
    top = top * np.minimum(1, 10 / np.maximum(alone, 1e-9))

    def calm(a, b):
        best = np.argmax(a / np.sqrt(np.maximum(b, 1e-9)), 0)[None]
        rest = lambda v: v.sum(0) - np.take_along_axis(v, best, 0)[0]  # noqa: E731
        return rest(a) / np.sqrt(np.maximum(rest(b), 1e-9))

    total = calm(top, bottom)
    at = np.unravel_index(np.argmax(total), total.shape)
    single = top[:, at[0], at[1]] / np.sqrt(np.maximum(bottom[:, at[0], at[1]], 1e-9))
    rng, control = np.random.default_rng(SEED), []
    for _ in range(20):  # the same photos, each slid along the line by its own amount: no orbit can join them
        slide = rng.integers(200, len(u) - 200, len(top))
        a, b = (np.array([np.roll(v[j], slide[j], -1) for j in range(len(v))]) for v in (top, bottom))
        control.append(float(calm(a, b).max()))
    return {"name": name, "photos": len(top), "tried": int(total.size), "signal": float(total.max()), "step": float(u[at[1]]), "side": int(at[0]) - 3,
            "each": [round(float(v), 1) for v in single], "slid": [round(v, 1) for v in sorted(control)[::-1]]}  # fmt: skip


if __name__ == "__main__":
    if sys.argv[1] == "key":
        print(json.dumps(key(*sys.argv[2:5])))
    else:
        {"choose": choose, "look": look}[sys.argv[1]]()
