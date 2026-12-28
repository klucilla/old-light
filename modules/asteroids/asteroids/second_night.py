"""Looks for the candidate of 14 January 2020 on 19 December 2019. The plan is in hunts/second-night.md.

    uv run --group build python -m asteroids.second_night plan      # no photo needed
    uv run --group build python -m asteroids.second_night fetch     # resumes where it stopped
    uv run --group build python -m asteroids.second_night search    # real photos, then the controls
"""

import csv
import io
import json
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np

from . import fetch
from .measure import fit
from .night import CLIP, photos
from .orbit import CANDIDATE, look, orbits
from .stack import THRESHOLD, plant, search, smooth

# ---- Fixed before any photo of this night was downloaded ----
NIGHT, FIELD = "20191219", 564
QUADRANTS = [(16, 1), (15, 2)]  # the ones a possible orbit crosses and the archive does not flag
RA, DEC = (100.335, 101.745), (21.86, 22.36)  # degrees, middle of the night
WEST, SOUTH = (22.0, 45.0), (-15.0, 15.0)  # pixels per hour. Wide, so the known asteroids can be found too
OURS = (24.0, 42.0), (-3.6, 0.6)  # the speeds a possible orbit has, for the planted ones and the controls
STEP = 0.49  # the same half pixel at either end, for 4.24 hours instead of 2.95
SIGMA = 0.80  # size of a star in pixels: middle seeing 1.9 arcseconds
PLACE, SPEED = 30.0, 0.5  # arcseconds and arcseconds per hour, to an orbit that fits 14 January
BRIGHT, FAINT = 21.7, 23.3  # magnitudes. It was 22.5 on 14 January
SHUFFLES, PLANTS, SEED = 10, 40, 1219
# --------------------------------------------------------------

CORE, MARGIN, ZERO = 640, 110, 26.25
FOLDER = fetch.CACHE / NIGHT


def rows(ccd: int, quadrant: int) -> list[dict]:
    path = FOLDER / f"photos-{ccd}-{quadrant}.csv"
    if not path.exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        columns = "field,ccdid,qid,filtercode,imgtypecode,obsjd,exptime,seeing,maglimit,infobits,filefracday"
        where = f"field={FIELD} AND ccdid={ccd} AND qid={quadrant} AND filefracday>{NIGHT}000000 AND filefracday<{NIGHT}999999"
        ask = {"POS": f"{100.4 if ccd == 16 else 101.3},22.1", "WHERE": where, "COLUMNS": columns, "ct": "csv"}
        answer = fetch.get(f"{fetch.IBE}/search/ztf/products/sci", ask)
        if answer.lstrip().startswith(b"<"):
            raise RuntimeError(answer.decode("utf8", "replace"))
        path.write_bytes(answer)
    return sorted(csv.DictReader(io.StringIO(path.read_text("utf8"))), key=lambda r: float(r["obsjd"]))


def file(row: dict):
    return FOLDER / f"diff-{row['ccdid']}-{row['qid']}-{row['filefracday']}.fits.fz"


def download(row: dict) -> None:
    path = file(row)
    if not path.exists():
        part = path.with_suffix(".part")
        part.write_bytes(fetch.get(fetch.address(row, "scimrefdiffimg.fits.fz").split("?")[0]))
        part.replace(path)


def middle(r: list[dict]) -> tuple[float, np.ndarray]:
    jd = np.array([float(x["obsjd"]) for x in r]) + 15 / 86400
    return (jd[0] + jd[-1]) / 2, jd


class Patch:
    """The same piece of sky cut from every photo. `raw` is flux at one common zero point, `noise` its error."""

    def __init__(self, files, jd0, jd, ra, dec, size=CORE + 2 * MARGIN):
        from astropy.io import fits
        from astropy.wcs import WCS

        self.ra, self.dec, self.jd0, self.hours, self.size = ra, dec, jd0, (jd - jd0) * 24, size
        n, half = len(files), size // 2
        self.raw, self.good = np.zeros((n, size, size), "f4"), np.zeros((n, size, size), bool)
        self.dx, self.dy, self.sigma = np.zeros(n), np.zeros(n), np.zeros(n)
        arcs = np.array([[0, 0], [100, 0], [0, 100.0]])  # west, south
        d = dec - arcs[:, 1] / 3600
        points = np.c_[ra - arcs[:, 0] / 3600 / np.cos(np.radians(d)), d]
        for k, path in enumerate(files):
            with warnings.catch_warnings(), fits.open(path) as opened:
                warnings.simplefilter("ignore")
                hdu = next(h for h in opened if h.header.get("NAXIS") == 2 and h.shape)
                p = WCS(hdu.header).all_world2pix(points, 0)
                ix, iy = round(p[0, 0]), round(p[0, 1])
                self.dx[k], self.dy[k] = p[0, 0] - ix, p[0, 1] - iy
                height, width = hdu.shape
                y0, y1, x0, x1 = max(0, iy - half), min(height, iy + half), max(0, ix - half), min(width, ix + half)
                if y0 >= y1 or x0 >= x1:
                    self.sigma[k] = 1
                    continue
                a = np.asarray(hdu.section[y0:y1, x0:x1], "f4")
                ok = np.isfinite(a) & (a > -1000)
                level = np.median(a[ok])
                scale = 10 ** (0.4 * (ZERO - hdu.header["MAGZP"]))
                where = np.s_[k, y0 - iy + half : y1 - iy + half, x0 - ix + half : x1 - ix + half]
                self.raw[where], self.good[where] = np.where(ok, (a - level) * scale, 0), ok
                self.sigma[k] = 1.4826 * np.median(np.abs(a[ok] - level)) * scale
            if k == 0:
                self.matrix = np.c_[p[1] - p[0], p[2] - p[0]] / 100

    def ready(self, raw=None):
        """Takes out what does not move, and returns the photos for the search and for the measuring."""
        s = self.sigma[:, None, None]
        cube = ((self.raw if raw is None else raw) / s).astype("f4")
        still = np.median(cube, 0)
        spread = np.maximum(smooth(1.4826 * np.median(np.abs(cube - still), 0), 1.0), 1)
        p = photos(cube, self.good, still, spread, self.sigma, self.hours, self.dx, self.dy)
        flat = np.clip(cube - still, -CLIP * spread, CLIP * spread) * s
        return p, flat, np.where(self.good, spread * s, 1e6)

    def pixel(self, ra, dec):
        west = -(np.asarray(ra) - self.ra) * 3600 * np.cos(np.radians(np.asarray(dec)))
        south = -(np.asarray(dec) - self.dec) * 3600
        m = self.matrix
        return self.size // 2 + m[0, 0] * west + m[0, 1] * south, self.size // 2 + m[1, 0] * west + m[1, 1] * south

    def speed(self, east, north):
        return self.matrix @ np.array([-np.asarray(east), -np.asarray(north)])

    def measure(self, flat, noise, hit: dict) -> dict:
        start = [0, hit["x"], hit["y"], hit["vx"], hit["vy"]]
        try:
            p, e = fit(flat, noise, self.hours, self.dx, self.dy, *start[1:], SIGMA)
        except np.linalg.LinAlgError:  # too little of the track is on the chip: keep the place the search gave
            p, e = np.array(start, "f8"), np.full(5, np.inf)
        back = np.linalg.inv(self.matrix)
        west, south = back @ (p[1:3] - self.size // 2)
        east, north = -(back @ p[3:5])
        dec = self.dec - south / 3600
        ra = self.ra - west / 3600 / np.cos(np.radians(dec))
        return hit | {
            "ra": float(ra), "dec": float(dec), "east": float(east), "north": float(north), "signal": float(p[0] / e[0]),
            "mag": float(ZERO - 2.5 * np.log10(max(p[0], 1e-3))), "place_error": float(e[1]), "speed_error": float(e[3]),
        }

    def look(self, west, south, raw=None, shuffle=None, sign=1, floor=THRESHOLD) -> list[dict]:
        p, flat, noise = self.ready(raw)
        if sign < 0:
            p.signal, flat = -p.signal, -flat
        if shuffle is not None:
            p = p.shuffled(shuffle)
        border = (self.size - CORE) // 2
        hits = search(p, west, south, floor, border=border, step=STEP)
        return hits if shuffle is not None else [self.measure(flat, noise, h) for h in hits]


def family(jd: np.ndarray, n=3_000_000, dot=CANDIDATE):
    """Every orbit that fits 14 January: RA, Dec, speed east and north over the night, and whether all of it is covered."""
    r, v, t0, _, _ = orbits(dot, n=n)
    a, m, b = (look(r, v, t0, t) for t in (jd[0], (jd[0] + jd[-1]) / 2, jd[-1]))
    hours, c = (jd[-1] - jd[0]) * 24, np.cos(np.radians(m[1]))
    return np.c_[m[0], m[1], (b[0] - a[0]) * 3600 * c / hours, (b[1] - a[1]) * 3600 / hours]


def matches(found: dict, ours: np.ndarray) -> bool:
    """One and the same orbit must give this place and this speed."""
    c = np.cos(np.radians(found["dec"]))
    near = (np.abs(ours[:, 0] - found["ra"]) * 3600 * c < PLACE) & (np.abs(ours[:, 1] - found["dec"]) * 3600 < PLACE)
    same = (np.abs(ours[:, 2] - found["east"]) < SPEED) & (np.abs(ours[:, 3] - found["north"]) < SPEED)
    return bool((near & same).any()) and BRIGHT < found["mag"] < FAINT


def known(jd: float) -> dict:
    """Known asteroids around the searched area, seen from Palomar."""
    path = FOLDER / f"known-{jd:.6f}.json"
    if not path.exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        before = fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS
        fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS = FOLDER, 101.05, 22.1, 0.85
        try:
            fetch.known(jd)
        finally:
            fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS = before
    return {o["name"]: o for o in json.loads(path.read_text("utf8"))}


def catalogue(jd: np.ndarray, worst=60) -> list[dict]:
    a, m, b = (known(t) for t in (jd[0], (jd[0] + jd[-1]) / 2, jd[-1]))
    hours = (jd[-1] - jd[0]) * 24
    return [
        o | {
            "east": (b[k]["ra"] - a[k]["ra"]) * 3600 * np.cos(np.radians(o["dec"])) / hours,
            "north": (b[k]["dec"] - a[k]["dec"]) * 3600 / hours,
        }
        for k, o in m.items() if k in a and k in b and o["error"] < worst
    ]


def corners(ccd, quadrant):
    """Sky corners of the quadrant, from the archive's list. No photo needed."""
    path = FOLDER / f"corners-{ccd}-{quadrant}.json"
    if not path.exists():
        rows(ccd, quadrant)
        columns = ",".join(f"ra{i},dec{i}" for i in range(1, 5))
        where = f"field={FIELD} AND ccdid={ccd} AND qid={quadrant} AND filefracday>{NIGHT}000000 AND filefracday<{NIGHT}999999"
        ask = {"POS": f"{100.4 if ccd == 16 else 101.3},22.1", "WHERE": where, "COLUMNS": columns, "ct": "csv"}
        r = next(csv.DictReader(io.StringIO(fetch.get(f"{fetch.IBE}/search/ztf/products/sci", ask).decode())))
        path.write_text(json.dumps([[float(r[f"ra{i}"]), float(r[f"dec{i}"])] for i in range(1, 5)]))
    return np.array(json.loads(path.read_text()))


def inside(c, ra, dec, margin=0.003):
    ok, centre = np.ones(np.shape(ra), bool), c.mean(0)
    for a, b in zip(c, np.roll(c, -1, 0)):
        side = lambda x, y: (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])
        ok &= side(ra, dec) * np.sign(side(*centre)) > margin * np.hypot(*(b - a))
    return ok


def covered(ours, jd):
    """Is the whole track on one searched quadrant?"""
    half, c = (jd[-1] - jd[0]) * 12 / 3600, np.cos(np.radians(ours[:, 1]))
    out = np.zeros(len(ours), bool)
    for q in QUADRANTS:
        out |= np.all([inside(corners(*q), ours[:, 0] + s * half * ours[:, 2] / c, ours[:, 1] + s * half * ours[:, 3]) for s in (-1, 1)], 0)
    return out & (ours[:, 1] > DEC[0]) & (ours[:, 1] < DEC[1]) & (ours[:, 0] > RA[0]) & (ours[:, 0] < RA[1])


def plan() -> None:
    _, jd = middle(rows(*QUADRANTS[1]))
    ours = family(jd)
    ok = covered(ours, jd)
    p = lambda i: np.round(np.percentile(ours[:, i], [0, 50, 100]), 3)
    print(f"{len(jd)} photos in {(jd[-1] - jd[0]) * 24:.2f} h, {len(ours)} orbits. RA {p(0)}, Dec {p(1)}, east {p(2)}, north {p(3)}")
    print(f"covered from start to end: {ok.mean():.1%}")
    listed = catalogue(jd)
    pose = [o | {"mag": 22.5} for o in listed]
    here = [o for o in pose if covered(np.array([[o["ra"], o["dec"], o["east"], o["north"]]]), jd)[0]]
    print(f"known asteroids in the area: {len(here)}, that the match rule would take for ours: {sum(matches(o, ours) for o in here)}")
    # The speeds of every known asteroid around, at random places of the area
    g = np.random.default_rng(SEED)
    trials = [o | {"ra": g.uniform(*RA), "dec": g.uniform(*DEC)} for o in pose for _ in range(20)]
    print(f"chance that one unrelated asteroid passes the rule: {np.mean([matches(o, ours) for o in trials]):.2%}")


def tiles() -> list[tuple]:
    """Squares of sky that tile the area, quadrant by quadrant."""
    out, step = [], CORE * 1.0125 / 3600
    for ccd, quadrant in QUADRANTS:
        c = corners(ccd, quadrant)
        ra0, ra1 = max(RA[0], c[:, 0].min()), min(RA[1], c[:, 0].max())
        nx, ny = (int(np.ceil(x / step)) for x in ((ra1 - ra0) * np.cos(np.radians(22.1)), DEC[1] - DEC[0]))
        for i in range(nx):
            for j in range(ny):
                out.append((ccd, quadrant, ra0 + (i + 0.5) * step / np.cos(np.radians(22.1)), DEC[0] + (j + 0.5) * step))
    return out


def one(job) -> dict:
    """Everything for one square: the real search, the planted ones, the shuffles and the negative."""
    (ccd, quadrant, ra, dec), fakes = job
    saved = FOLDER / f"square-{ccd}-{quadrant}-{ra:.4f}-{dec:.4f}.json"
    if saved.exists():
        return json.loads(saved.read_text("utf8"))
    r = rows(ccd, quadrant)
    jd0, jd = middle(r)
    patch = Patch([file(x) for x in r], jd0, jd, ra, dec)
    out = {"tile": [ccd, quadrant, round(ra, 4), round(dec, 4)], "real": patch.look(WEST, SOUTH)}
    raw = patch.raw.copy()
    sown = []
    for f in fakes:
        x, y = patch.pixel(f[0], f[1])
        half = CORE / 2
        if abs(x - patch.size / 2) < half and abs(y - patch.size / 2) < half:
            vx, vy = patch.speed(f[2], f[3])
            plant(raw, patch.hours, patch.dx, patch.dy, x, y, vx, vy, 10 ** (0.4 * (ZERO - f[4])), SIGMA)
            sown.append({"x": float(x), "y": float(y), "mag": float(f[4])})
    got = patch.look(*OURS, raw=raw) if sown else []
    out["plants"] = [s | {"found": max((h["snr"] for h in got if np.hypot(h["x"] - s["x"], h["y"] - s["y"]) < 5), default=0)} for s in sown]
    out["shuffled"] = [h for i in range(SHUFFLES) for h in patch.look(*OURS, shuffle=SEED + i)]
    out["negative"] = patch.look(*OURS, sign=-1)
    saved.write_text(json.dumps(out), "utf8")
    return out


def hunt() -> None:
    _, jd = middle(rows(*QUADRANTS[1]))
    ours = family(jd)
    lanes = ours[covered(ours, jd)]
    g = np.random.default_rng(SEED)
    fakes = np.c_[lanes[g.choice(len(lanes), PLANTS, replace=False)], np.where(np.arange(PLANTS) % 2, 22.5, 23.0)]
    begin, done = time.time(), []
    with ProcessPoolExecutor(2) as pool:
        for out in pool.map(one, [(t, fakes) for t in tiles()]):
            done.append(out)
            real = [h for h in out["real"]]
            print(f"{out['tile']}: {len(real)} tracks, {len(out['shuffled'])} shuffled, {len(out['negative'])} negative, {time.time() - begin:.0f} s", flush=True)
    listed = catalogue(jd)
    # A square never keeps what is centred outside it, but two quadrants or a rounding may repeat one
    found: list[dict] = []
    for h in sorted((h for out in done for h in out["real"]), key=lambda h: -h["snr"]):
        if all(np.hypot((h["ra"] - o["ra"]) * 3334, (h["dec"] - o["dec"]) * 3600) > 5 for o in found):
            found.append(h)
    for h in found:
        near = [o for o in listed if np.hypot((h["ra"] - o["ra"]) * 3334, (h["dec"] - o["dec"]) * 3600) < 5 and np.hypot(h["east"] - o["east"], h["north"] - o["north"]) < 2]
        h["known"] = near[0]["name"] if near else None
        h["ours"] = matches(h, ours)
    here = [o for o in listed if o["V"] < 22 and covered(np.array([[o["ra"], o["dec"], o["east"], o["north"]]]), jd)[0]]
    names = {h["known"] for h in found}
    result = {
        "found": found,
        "gate": {"known brighter than 22": len(here), "found": sum(o["name"] in names for o in here), "missed": [o["name"] for o in here if o["name"] not in names]},
        "plants": [p for out in done for p in out["plants"]],
        "shuffled": [h for out in done for h in out["shuffled"]], "negative": [h for out in done for h in out["negative"]],
    }
    (FOLDER / "result.json").write_text(json.dumps(result, indent=1), "utf8")
    print("gate", result["gate"])
    for mag in (22.5, 23.0):
        p = [x for x in result["plants"] if x["mag"] == mag]
        print(f"planted at {mag}: {sum(x['found'] > 0 for x in p)} of {len(p)}")
    print(f"false alarms: {len(result['shuffled'])} in {SHUFFLES} shuffles, {len(result['negative'])} in the negative")
    print(f"tracks: {len(found)}, in no list: {sum(h['known'] is None for h in found)}, that pass for ours: {sum(h['ours'] for h in found)}")
    for h in found:
        if h["ours"] or h["known"] is None:
            print(h)


def main() -> None:
    what = sys.argv[1]
    if what == "plan":
        plan()
    elif what == "search":
        hunt()
    elif what == "fetch":
        jobs, begin = [r for q in QUADRANTS for r in rows(*q)], time.time()
        with ThreadPoolExecutor(2) as pool:
            for n, _ in enumerate(pool.map(download, jobs), 1):
                if n % 10 == 0:
                    print(f"{n}/{len(jobs)} in {time.time() - begin:.0f} s", flush=True)


if __name__ == "__main__":
    main()
