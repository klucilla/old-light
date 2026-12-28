"""Twenty new pieces of sky, on two nights in a row. The rule is in hunts/twenty-pieces.md.

uv run --group build --group gpu python -m asteroids.pieces plan      # the draw, from the archive's list. No photo
uv run --group build --group gpu python -m asteroids.pieces run       # downloads, searches and deletes, one square of the camera at a time
uv run --group build --group gpu python -m asteroids.pieces report    # joins the two nights and writes the table
"""

import csv
import datetime
import gzip
import io
import json
import random
import sys
import time
import urllib.parse
import warnings
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import fetch, gpu
from .adopt import patient
from .exposures import tap
from .night import CLIP
from .orbit import Dot, forecast, orbits
from .orbit import look as seen_from
from .second_night import CORE, ZERO, Patch
from .stack import plant, smooth
from .who_else import LOOSE, get

# ---- Fixed before any photo of these nights was downloaded ----
FIELDS = [467, 519, 570, 619]  # near the point opposite to the Sun, far from the Milky Way
NIGHTS = {"A": "20190209", "B": "20190210"}  # as the archive writes them (universal time)
SQUARES = 5  # squares of the camera: one a field, and a fifth from any of them. Four pieces in each
FEWEST = 45  # usable photos on each night
WEST, SOUTH, STEP = (18.0, 48.0), (-28.0, 8.0), 0.45  # pixels per hour (one pixel is 1.01 arcseconds)
SIGNAL, HALF = 7.0, 3.0  # in the whole night and in each half of it, on both nights
ONE = 4.0  # the most that a single photo may add, in its own noise: a reflection or a satellite cannot light up a track alone
STUCK, AROUND = (3.0, 0.15), 6  # a place that passes this signal in more than this share of the photos is a flaw: out it goes, with 6 pixels around
SIGMA = 0.80  # size of a star in pixels
COLUMNS, ROWS = 3, 4  # tiles of 640 pixels on the first night. A row of three is one piece
FIRST = (100, 420)  # pixel where they begin: what is there on the first night is still in the photo on the second
KNOWN = (10.0, 1.5)  # arcseconds and arcseconds per hour, to call a dot a known asteroid
JOIN = (10.0, 0.8, 0.8)  # arcseconds, arcseconds per hour and magnitudes, between the second night and an orbit that fits the first
LOST = (120.0, 15.0, 0.6)  # a known asteroid with a poor orbit: arcseconds off on both nights, by the same amount within this, and arcseconds per hour
REPORTS = (15.0, 30.0)  # days around the pair and arcseconds, to call a loose report the same thing
SHUFFLES, PLANTS, SLIDES, SEED = 4, 60, 20, 1802
EASY = 21.5  # magnitude of the known asteroids that must come back
REHEARSAL = (570, 20)  # field and square of the camera used to test the program. Not one of the drawn ones
# --------------------------------------------------------------

FOLDER, HUNTS = fetch.CACHE / "pieces", fetch.CACHE.parent / "hunts"
LEVELS = 10.0  # levels per unit of noise, in the bytes the card reads


def rows() -> list[dict]:
    file = FOLDER / "photos.csv"
    if not file.exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        text = tap(
            "SELECT field,rcid,ccdid,qid,filtercode,imgtypecode,obsjd,exptime,seeing,maglimit,infobits,filefracday,ra,dec "
            f"FROM ztf.ztf_current_meta_sci WHERE obsjd BETWEEN 2458523.6 AND 2458525.1 AND filtercode='zr' AND field IN ({','.join(map(str, FIELDS))})"
        )
        file.write_text(text, "utf8")
    out = [r for r in csv.DictReader(io.StringIO(file.read_text("utf8"))) if int(r["infobits"]) < 33554432]
    return sorted(out, key=lambda r: float(r["obsjd"]))


def night(all_rows, field, rcid, which) -> list[dict]:
    return [r for r in all_rows if int(r["field"]) == field and int(r["rcid"]) == rcid and r["filefracday"].startswith(NIGHTS[which])]


def drawn() -> list[tuple[int, int]]:
    """Five squares of the camera, by lot, among those with enough photos on both nights."""
    a = rows()
    count: dict[tuple, int] = {}
    for r in a:
        for w, day in NIGHTS.items():
            if r["filefracday"].startswith(day):
                key = int(r["field"]), int(r["rcid"]), w
                count[key] = count.get(key, 0) + 1
    able = [(f, q) for f in FIELDS for q in range(64) if min(count.get((f, q, w), 0) for w in NIGHTS) >= FEWEST]
    lot = random.Random(SEED)
    lot.shuffle(able)
    out = [next(s for s in able if s[0] == f) for f in FIELDS]
    return (out + [s for s in able if s not in out])[:SQUARES]


def plan() -> None:
    a = rows()
    for f, q in drawn():
        for w in NIGHTS:
            r = night(a, f, q, w)
            jd = np.array([float(x["obsjd"]) for x in r])
            print(
                f"field {f} CCD {r[0]['ccdid']} quadrant {r[0]['qid']} night {w}: {len(r)} photos in {np.ptp(jd) * 24:.1f} h, depth "
                f"{np.median([float(x['maglimit']) for x in r]):.2f}, RA {float(r[0]['ra']):.2f} Dec {float(r[0]['dec']):+.2f}"
            )


def file(r: dict):
    return FOLDER / f"{r['field']}-{r['rcid']}-{r['filefracday']}.fits.fz"


def download(r: dict) -> bool:
    if not file(r).exists():
        part = file(r).with_suffix(".part")
        part.write_bytes(patient(fetch.address(r, "scimrefdiffimg.fits.fz").split("?")[0]))
        part.replace(file(r))
    return file(r).stat().st_size > 0


class Tile(Patch):
    """One tile of one night, searched on the graphics card."""

    def bytes(self, raw=None) -> tuple[np.ndarray, float]:
        s = self.sigma[:, None, None]
        cube = ((self.raw if raw is None else raw) / s).astype("f4")
        still = np.median(cube, 0)
        spread = np.maximum(smooth(1.4826 * np.median(np.abs(cube - still), 0), 1.0), 1)
        z = np.clip((cube - still) / spread, -CLIP, CLIP) * self.good / spread * (np.median(self.sigma) / s)
        levels = np.clip(np.round(z * LEVELS), -127, 127)
        soft = smooth(levels[:, 100:-100, 100:-100].astype("f4"), SIGMA)
        each = 1.4826 * np.median(np.abs(soft - np.median(soft, (1, 2), keepdims=True)), (1, 2))
        self.flat, self.error = np.clip(cube - still, -CLIP * spread, CLIP * spread) * s, np.where(self.good, spread * s, 1e6)
        noise = float(np.sqrt((each**2).mean()))
        big = np.abs(smooth(levels.astype("f4"), SIGMA)) / noise
        # A moving dot stays on a pixel for 2 or 3 photos. The light that leaks from a very bright star stays there for dozens
        out = (big > STUCK[0]).mean(0) > STUCK[1]
        for axis in (0, 1):
            out = np.any([np.roll(out, k, axis) for k in range(-AROUND, AROUND + 1)], 0)
        self.lost = float(out.mean())
        for axis in (-1, -2):
            for far in (1, 2):  # the largest within 3 pixels, so that a whole star shrinks together
                big = np.maximum(big, np.maximum(np.roll(big, far, axis), np.roll(big, -far, axis)))
        return np.round(levels * np.minimum(1, ONE / np.maximum(big, 1e-6)) * ~out) + 128, noise

    def tracks(self, card, hours=None) -> list[dict]:
        found = card.search(self.hours if hours is None else hours, self.dx, self.dy, WEST, SOUTH, SIGNAL, STEP)
        edge = (self.size - CORE) / 2
        found = [h for h in found if edge <= h["x"] < self.size - edge and edge <= h["y"] < self.size - edge]
        return found if hours is not None else [self.measure(self.flat, self.error, h) for h in found]


def tiles(which: str):
    """Middle pixel of each tile. On the second night everything has moved about 890 pixels west and 290 north."""
    if which == "A":
        return [(row, FIRST[0] + (c + 0.5) * CORE, FIRST[1] + (row + 0.5) * CORE) for row in range(ROWS) for c in range(COLUMNS)]
    x, y = (np.arange(n) * (b - a - CORE) / (n - 1) + a + CORE / 2 for a, b, n in ((760, 2990, 4), (90, 2890, 5)))
    return [(-1, float(i), float(j)) for j in y for i in x]


def sky(path, points):
    """Sky places of some pixels of one photo."""
    from astropy.io import fits
    from astropy.wcs import WCS

    with warnings.catch_warnings(), fits.open(path) as opened:
        warnings.simplefilter("ignore")
        hdu = next(h for h in opened if h.header.get("NAXIS") == 2 and h.shape)
        return WCS(hdu.header).all_pix2world(points, 0)


def one(square: tuple[int, int], card) -> None:
    f, q = square
    saved = FOLDER / f"square-{f}-{q}.json"
    if saved.exists():
        return
    a, begin = rows(), time.time()
    photos = {w: night(a, f, q, w) for w in NIGHTS}
    with ThreadPoolExecutor(3) as pool:
        there = {w: list(pool.map(download, r)) for w, r in photos.items()}
    photos = {w: [x for x, ok in zip(r, there[w]) if ok] for w, r in photos.items()}
    print(f, q, "downloaded", round(time.time() - begin), "s", {w: len(r) for w, r in photos.items()}, flush=True)
    jd = {w: np.array([float(x["obsjd"]) + 15 / 86400 for x in r]) for w, r in photos.items()}
    middle = {w: (t[0] + t[-1]) / 2 for w, t in jd.items()}
    lag = (middle["B"] - middle["A"]) * 24
    # The fakes: the same ones on both nights, on a straight line
    g = np.random.default_rng([SEED, f, q])
    spot = np.c_[g.uniform(FIRST[0], FIRST[0] + COLUMNS * CORE, PLANTS), g.uniform(FIRST[1], FIRST[1] + ROWS * CORE, PLANTS)]
    ra, dec = sky(file(photos["A"][0]), spot).T
    fakes = [{"ra": float(ra[i]), "dec": float(dec[i]), "east": -float(e), "north": float(n), "mag": float(m)}
             for i, (e, n, m) in enumerate(zip(g.normal(33, 3, PLANTS), g.normal(12, 4, PLANTS), g.uniform(21.5, 23.3, PLANTS)))]  # fmt: skip
    out = {"field": f, "rcid": q, "middle": middle, "hours": {w: float(np.ptp(t) * 24) for w, t in jd.items()},
           "photos": {w: len(r) for w, r in photos.items()}, "tracks": {"A": [], "B": []}, "shuffled": {"A": 0, "B": 0}, "lost": {"A": [], "B": []}, "fakes": fakes}  # fmt: skip
    for w, r in photos.items():
        files = [file(x) for x in r]
        places = tiles(w)
        centres = sky(files[0], [p[1:] for p in places])
        for (piece, *_), (ra0, dec0) in zip(places, centres):
            t = Tile(files, middle[w], jd[w], float(ra0), float(dec0))
            levels, noise = t.bytes()
            loaded = gpu.Card(card, levels, noise)
            out["lost"][w].append(round(t.lost, 4))
            found = t.tracks(loaded)
            out["tracks"][w] += [{**h, "piece": piece} for h in found]
            for k in range(SHUFFLES):
                order = np.random.default_rng([SEED, k]).permutation(len(r))
                out["shuffled"][w] += len(t.tracks(loaded, t.hours[order]))
            raw, sown = t.raw.copy(), []
            for o in fakes:
                far = lag if w == "B" else 0
                d = o["dec"] + o["north"] * far / 3600
                x, y = t.pixel(o["ra"] + o["east"] * far / 3600 / np.cos(np.radians(d)), d)
                if max(abs(x - t.size / 2), abs(y - t.size / 2)) < CORE / 2:
                    plant(raw, t.hours, t.dx, t.dy, x, y, *t.speed(o["east"], o["north"]), 10 ** (0.4 * (ZERO - o["mag"])), SIGMA)
                    sown.append((o, x, y))
            if sown:
                levels, noise = t.bytes(raw)
                got = gpu.Card(card, levels, noise).search(t.hours, t.dx, t.dy, WEST, SOUTH, SIGNAL, STEP)
                for o, x, y in sown:
                    o[w] = max(o.get(w, 0), max((h["snr"] for h in got if np.hypot(h["x"] - x, h["y"] - y) < 6), default=0))
            print(f, q, w, piece, len(found), "tracks", out["shuffled"][w], "shuffled so far", f"{t.lost:.1%} out", round(time.time() - begin), "s", flush=True)
    saved.write_text(json.dumps(out), "utf8")
    for r in photos.values():
        for x in r:
            file(x).unlink()  # the photos of a finished square go away


def known(name: str, jd: float, ra: float, dec: float) -> list[dict]:
    """Every known asteroid around, from SkyBoT, with its speed."""
    got = []
    before = fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS
    for k, t in enumerate((jd - 1 / 24, jd, jd + 1 / 24)):
        fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS = FOLDER / f"known-{name}", round(ra, 3), round(dec, 3), 0.72
        fetch.CACHE.mkdir(parents=True, exist_ok=True)
        try:
            got.append({o["name"]: o for o in fetch.known(t)})
        finally:
            fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS = before
    a, m, b = got
    return [o | {"east": (b[n]["ra"] - a[n]["ra"]) * 1800 * np.cos(np.radians(o["dec"])), "north": (b[n]["dec"] - a[n]["dec"]) * 1800}
            for n, o in m.items() if n in a and n in b]  # fmt: skip


def second(name: str, jd: float, ra: float, dec: float) -> list[dict]:
    """The same question to NASA/JPL, which has asteroids that SkyBoT does not have yet."""
    file = FOLDER / f"jpl-{name}.json"
    if not file.exists():
        parts = lambda a: "-".join((f"{int(a):02d}", f"{int(a * 60 % 60):02d}", f"{a * 3600 % 60:05.2f}"))
        ask = {"sb-kind": "a", "mpc-code": "I41", "obs-time": f"{jd:.6f}", "mag-required": "false", "fov-ra-center": parts(ra / 15), "fov-dec-center": parts(dec),
               "fov-ra-hwidth": "0.55", "fov-dec-hwidth": "0.55", "two-pass": "true", "suppress-first-pass": "true"}  # fmt: skip
        file.write_bytes(get("https://ssd-api.jpl.nasa.gov/sb_ident.api?" + urllib.parse.urlencode(ask), 900))
    out = []
    for row in json.loads(file.read_text("utf8"))["data_second_pass"]:
        h, d = [float(x) for x in row[1].split(":")], row[2].replace("'", " ").replace('"', " ").split()
        sign = -1 if d[0].startswith("-") else 1
        out.append({"name": row[0].strip(), "ra": 15 * (h[0] + h[1] / 60 + h[2] / 3600), "dec": sign * (abs(float(d[0])) + float(d[1]) / 60 + float(d[2]) / 3600),
                    "east": float(row[7]), "north": float(row[8]), "V": float(row[6]) if row[6][:1].isdigit() else 99.0, "error": 0.0})  # fmt: skip
    return out


def poor(a: dict, b: dict, lists: dict) -> str:
    """A known asteroid that is off by the same small step on both nights, at the same speed."""
    here = {o["name"]: o for o in lists["B"]}
    for o in lists["A"]:
        n = here.get(o["name"])
        if n is None or max(apart(a, o)[0], apart(b, n)[0]) > LOST[0] or max(apart(a, o)[1], apart(b, n)[1]) > LOST[2]:
            continue
        step = [((h["ra"] - k["ra"]) * np.cos(np.radians(h["dec"])) * 3600, (h["dec"] - k["dec"]) * 3600) for h, k in ((a, o), (b, n))]
        if np.hypot(step[0][0] - step[1][0], step[0][1] - step[1][1]) < LOST[1]:
            return o["name"]
    return ""


def loose(pairs: list[dict]) -> None:
    """Has somebody reported the same thing without tying it to an orbit? Marks each pair with the report that fits."""
    file = FOLDER / "itf.txt.gz"
    if pairs and not file.exists():
        file.write_bytes(get(LOOSE))
    first = min((p["middle"]["A"] for p in pairs), default=0) - REPORTS[0]
    last = max((p["middle"]["B"] for p in pairs), default=0) + REPORTS[0]
    seen = defaultdict(list)
    if pairs:
        with gzip.open(file, "rt", encoding="latin1") as text:
            for line in text:
                if line[14] in "sSrRvV" or line[15:19] != "2019":
                    continue
                try:
                    jd = datetime.date(2019, int(line[20:22]), 1).toordinal() + 1721423.5 + float(line[23:32])
                    if not first < jd < last:
                        continue
                    ra = 15 * (int(line[32:34]) + int(line[35:37]) / 60 + float(line[38:44]) / 3600)
                    dec = (-1 if line[44] == "-" else 1) * (int(line[45:47]) + int(line[48:50]) / 60 + float(line[51:56]) / 3600)
                except ValueError:
                    continue
                seen[line[:12].strip(), line[77:80], round(jd)].append((jd, ra, dec))
    reports = [(name, *min(v), *max(v)) for name, v in seen.items()]
    for p in pairs:
        a, b = p["A"], p["B"]
        r, v, t0, *_ = orbits(dot_of(a, p["middle"]["A"]), n=1_000_000)
        ends = [seen_from(r, v, t0, p["middle"]["B"] + h / 24) for h in (-1, 0, 1)]
        c = np.cos(np.radians(b["dec"]))
        ok = (abs(ends[1][0] - b["ra"]) * 3600 * c < 3) & (abs(ends[1][1] - b["dec"]) * 3600 < 3)
        ok &= (abs((ends[2][0] - ends[0][0]) * 1800 * c - b["east"]) < JOIN[1]) & (abs((ends[2][1] - ends[0][1]) * 1800 - b["north"]) < JOIN[1])
        r, v, t0 = r[ok], v[ok], t0[ok]
        p["orbits"], p["loose"], p["asked"] = int(ok.sum()), "", 0
        if not ok.any():
            continue
        for (name, site, _), jd, ra, dec, jd2, ra2, dec2 in reports:
            if abs(ra - a["ra"]) > 8 or abs(dec - a["dec"]) > 5:
                continue
            x, c = seen_from(r, v, t0, jd), np.cos(np.radians(dec))
            away = np.maximum(abs(x[0] - ra) * 3600 * c, abs(x[1] - dec) * 3600)
            p["asked"] += bool(away.min() < 1800)
            near, hours = away < REPORTS[1], (jd2 - jd) * 24
            if near.any() and hours > 0.2:
                y, off = seen_from(r, v, t0, jd2), max(0.5, 1.5 / hours)
                near &= abs((y[0] - x[0]) - (ra2 - ra)) * 3600 * c / hours < off
                near &= abs((y[1] - x[1]) - (dec2 - dec)) * 3600 / hours < off
            if near.any():
                p["loose"] = f"{name} ({site})"


def apart(a: dict, b: dict) -> tuple[float, float]:
    return (np.hypot((a["ra"] - b["ra"]) * np.cos(np.radians(a["dec"])), a["dec"] - b["dec"]) * 3600, np.hypot(a["east"] - b["east"], a["north"] - b["north"]))


def alone(tracks: list[dict]) -> list[dict]:
    """Tiles overlap a little, so one dot may come twice."""
    out: list[dict] = []
    for h in sorted(tracks, key=lambda h: -h["snr"]):
        if all(apart(h, o)[0] > 5 for o in out):
            out.append(h)
    return out


def joins(cloud, h: dict, mag: float) -> bool:
    ra, dec, east, north, *_ = cloud
    near = (np.abs(ra - h["ra"]) * 3600 * np.cos(np.radians(h["dec"])) < JOIN[0]) & (np.abs(dec - h["dec"]) * 3600 < JOIN[0])
    return bool((near & (np.abs(east - h["east"]) < JOIN[1]) & (np.abs(north - h["north"]) < JOIN[1])).any()) and abs(mag - h["mag"]) < JOIN[2]


def dot_of(h: dict, jd: float) -> Dot:
    return Dot(jd, h["ra"], h["dec"], h["east"], h["north"], place_error=0.5, speed_error=max(0.3, min(h["speed_error"], 1.0)))


def report(squares=None) -> None:
    table, pairs_all, slid, key = [], [], 0, [0, 0]
    everything = rows()
    for f, q in squares or drawn():
        path = FOLDER / f"square-{f}-{q}.json"
        if not path.exists():
            print(f"{f}-{q}: not searched yet")
            continue
        s = json.loads(path.read_text("utf8"))
        t = {w: alone(s["tracks"][w]) for w in NIGHTS}
        lists, jpl = {}, {}
        for w in NIGHTS:
            ra, dec = (float(np.median([float(r[k]) for r in night(everything, f, q, w)])) for k in ("ra", "dec"))
            lists[w] = known(f"{f}-{q}-{w}", s["middle"][w], ra, dec)
            jpl[w] = second(f"{f}-{q}-{w}", s["middle"][w], ra, dec)
            lists[w] += [o for o in jpl[w] if all(apart(o, k)[0] > 5 for k in lists[w])]  # only what SkyBoT does not have
            for h in t[w]:
                near = [o for o in lists[w] if apart(h, o)[0] < max(KNOWN[0], min(o["error"] * 3, 60)) and apart(h, o)[1] < KNOWN[1]]
                h["known"] = min(near, key=lambda o: apart(h, o)[0])["name"] if near else ""
        free = {w: [h for h in t[w] if not h["known"]] for w in NIGHTS}
        # The answer key of the pairs: known asteroids seen on both nights, joined by the same rule without telling it the names
        for h in t["A"]:
            again = [o for o in t["B"] if h["known"] and o["known"] == h["known"]]
            if again:
                key[1] += 1
                cloud = forecast(dot_of(h, s["middle"]["A"]), s["middle"]["B"])
                key[0] += any(joins(cloud, o, h["mag"]) for o in again)
        g, pairs = np.random.default_rng([SEED, f, q, 7]), []
        if t["B"]:
            box = [(min(h[k] for h in t["B"]), max(h[k] for h in t["B"]) + 1e-9) for k in ("ra", "dec")]
        for h in free["A"]:
            cloud = forecast(dot_of(h, s["middle"]["A"]), s["middle"]["B"])
            if not len(cloud[0]):
                continue
            pairs += [(h, o) for o in free["B"] if joins(cloud, o, h["mag"])]
            for _ in range(SLIDES if free["B"] else 0):  # the dots of the second night, all slid by one random step, so no pair is real
                step = [g.uniform(0, b - a) for a, b in box]
                moved = [{**o, **{k: a + (o[k] - a + d) % (b - a) for k, d, (a, b) in zip(("ra", "dec"), step, box)}} for o in free["B"]]
                slid += sum(joins(cloud, o, h["mag"]) for o in moved)
        pairs_all += [{"field": f, "rcid": q, "piece": a["piece"] + 1, "A": a, "B": b, "middle": s["middle"], "poor": poor(a, b, jpl) or poor(a, b, lists)} for a, b in pairs]
        for w in NIGHTS:
            table += [{"field": f, "rcid": q, "night": w, "piece": h["piece"] + 1 if w == "A" else "", "known": h["known"],
                       **{k: round(h[k], d) for k, d in (("ra", 5), ("dec", 5), ("east", 2), ("north", 2), ("mag", 2), ("snr", 1))},
                       "pair": next((i for i, p in enumerate(pairs_all, 1) if p[w] is h), "")} for h in t[w]]  # fmt: skip
        gate = {}
        for w in NIGHTS:  # known asteroids that should be easy: bright, well known, well inside, at a speed we try
            place = t[w]
            here = []
            if place:
                inside = [(min(h[k] for h in place) + 0.02, max(h[k] for h in place) - 0.02) for k in ("ra", "dec")]
                here = [o for o in lists[w] if o["V"] < EASY and o["error"] < 10 and all(lo < o[k] < hi for k, (lo, hi) in zip(("ra", "dec"), inside))
                        and WEST[0] + 2 < -o["east"] < WEST[1] - 4 and SOUTH[0] + 2 < -o["north"] < SOUTH[1] - 2]  # fmt: skip
            gate[w] = f"{sum(any(h['known'] == o['name'] for h in place) for o in here)} of {len(here)}"
        reach = {}
        for lo in (21.5, 21.95, 22.4, 22.85):
            some = [o for o in s["fakes"] if lo <= o["mag"] < lo + 0.45]
            reach[lo] = f"{sum(min(o.get('A', 0), o.get('B', 0)) > 0 for o in some)} of {len(some)}"
        print(f"{f}-{q}: tracks", {w: len(t[w]) for w in NIGHTS}, "in no list", {w: len(free[w]) for w in NIGHTS}, "| shuffled", s["shuffled"], "| thrown away", {w: f"{np.mean(s['lost'][w]):.1%}" for w in NIGHTS},
              f"| known brighter than {EASY}", gate, "| fakes on both nights, by magnitude", reach, "| pairs", len(pairs), flush=True)  # fmt: skip
    loose(pairs_all)
    left = [p for p in pairs_all if not p["poor"] and not p["loose"]]
    for i, p in enumerate(pairs_all, 1):
        print(i, p["field"], p["rcid"], *({k: round(p[w][k], 4) for k in ("ra", "dec", "east", "north", "mag", "snr")} for w in NIGHTS),
              p["poor"] or p["loose"] or "in no list", p["orbits"], "orbits,", p["asked"], "loose reports within half a degree")  # fmt: skip
    print(f"answer key: {key[0]} of {key[1]} known asteroids seen on both nights are joined by the rule")
    print(f"{len(pairs_all)} pairs; {slid / SLIDES:.2f} expected by chance, from {SLIDES} slides of the second night")
    print(f"{sum(bool(p['poor']) for p in pairs_all)} are known asteroids with a poor orbit, {sum(bool(p['loose']) for p in pairs_all)} fit a loose report, {len(left)} in no list")
    (FOLDER / "pairs.json").write_text(json.dumps(pairs_all, indent=1), "utf8")
    lines = [{"pair": i, "field": p["field"], "rcid": p["rcid"], "piece": p["piece"], "poor_orbit": p["poor"], "loose_report": p["loose"],
              **{f"{k}_{w}": round(p[w][k], d) for w in NIGHTS for k, d in (("ra", 5), ("dec", 5), ("east", 2), ("north", 2), ("mag", 2), ("snr", 1))}}
             for i, p in enumerate(pairs_all, 1)]  # fmt: skip
    for name, what in (("twenty-pieces.csv", table), ("twenty-pieces-pairs.csv", lines)):
        if what:
            with ((FOLDER if squares else HUNTS) / name).open("w", newline="", encoding="utf8") as out:
                w = csv.DictWriter(out, what[0], lineterminator="\n")
                w.writeheader()
                w.writerows(what)


def run(squares=None) -> None:
    card = gpu.device()
    if card is None:
        raise SystemExit("No graphics card here")
    for square in squares or drawn():
        one(square, card)


def rehearse() -> None:
    """The whole path on one square that was not drawn. It counts for nothing: it is where the program was tested."""
    run([REHEARSAL])
    report([REHEARSAL])


if __name__ == "__main__":
    {"plan": plan, "run": run, "report": report, "rehearse": rehearse}[sys.argv[1]]()
