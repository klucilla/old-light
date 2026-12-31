"""Reads the photos of other telescopes that asteroids/ssois.py listed, and answers: saw it, should have seen it and did not, or cannot tell.

    python -m asteroids.elsewhere try        the photos that do not enter: only their stars, empty places and fakes
    python -m asteroids.elsewhere get        download the 60
    python -m asteroids.elsewhere second     another photo of the same field, where the catalogue is too shallow
    python -m asteroids.elsewhere measure 1  the first run, and then 2, in another process
    python -m asteroids.elsewhere answer     compare the two and write hunts/2026-12-ssois-answers.csv
    python -m asteroids.elsewhere sums       where each photo came from, its fingerprint, and a sample asked for again

The rule is in hunts/2026-12-ssois.md, and was public before any photo was opened. The names in capitals below are its limits.
"""

import csv
import hashlib
import io
import json
import math
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from collections import Counter
from pathlib import Path

import numpy as np

from . import ssois
from .disk import disk
from .ssois import AGENT, COLOUR, HUNTS, NOIRLAB, WORK, ask, kept, kept_part, mjd, path, slug

CUTS = WORK / "cuts"
CEILING = 10e9  # bytes, of everything this test downloads
SEEN, ALONE = 5.0, 7.0  # signal of one photo, and of one photo with no other to back it
AROUND = 1.0  # arcseconds beyond JPL's 3 sigma
BESIDE, BRIGHT, FAR = 1.5, 17.0, 10.0  # a fixed source this close beyond the circle, or brighter than this up to so many arcseconds
OFF = 1.5  # magnitudes from the prediction
MARGIN, FAKES, BACK = 1.0, 100, 0.90  # how much fainter the fakes are, how many, and the share that has to come back
EMPTY, FEW, FALSE = 200, 100, 3  # empty places, the fewest that will do, and the false ones that cancel a photo
CLEAR_OF_IT = 20.0  # arcseconds from the asteroid to an empty place
SQUARE = 120.0  # arcseconds: the scatter is measured in a square of this side
STARS_IN, MAP, FEWEST = 180.0, 0.3, 5  # arcseconds: the stars that correct the map, how well they have to fit, and how many at least
DEEPER = 0.5  # magnitudes: how much deeper than the asteroid the catalogue goes
SEED = 1801
ASK_NSC = False  # only `get` asks: the two runs read what is on the disk
BAND = {"u": "g", "g": "g", "r": "r", "i": "i", "z": "z", "VR": "r", "w": "r", "GRI": "r"}  # the filter of the catalogue nearest to ours


# --- getting the photos ---


def lines() -> list[dict]:
    with open(HUNTS / "2026-12-ssois-photos.csv", encoding="utf8") as f:
        return list(csv.DictReader(f))


def spent() -> int:
    return sum(f.stat().st_size for f in CUTS.rglob("*") if f.is_file())


def download(url: str, file: Path, wait=time.sleep) -> Path:
    """One at a time. Stops at the ceiling, and at a refusal."""
    if file.exists():
        return file
    file.parent.mkdir(parents=True, exist_ok=True)
    room = CEILING - spent()
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=600) as answer:
                part, size = file.with_suffix(".part"), 0
                with part.open("wb") as out:
                    while block := answer.read(1 << 20):
                        size += len(block)
                        if size > room:
                            raise SystemExit("the ceiling of 10 GB")
                        out.write(block)
            part.replace(file)
            time.sleep(1)
            return file
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 429):
                raise RuntimeError(f"{url.split('?')[0]}: {e.code}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        wait(20 * 2**attempt)
    raise RuntimeError(f"{url.split('?')[0]}: no answer")


def listed(line: dict) -> dict:
    """The row of SSOIS behind a line of our list."""
    for r in ssois.ssois(line["asteroid"]):
        name = r["Image"].split()[0]
        if r["Telescope/Instrument"] == line["telescope"] and (name == line["file"] or name == line["file"].split(".")[0]):
            return r
    raise LookupError(line["file"])


def fetch(line: dict) -> list[Path]:
    """The photo, and its mask when that is another file."""
    if here_already(line):
        return names(line)
    return [download(json.loads(ask(url))["url"] if url.startswith(ssois.LCO) else url, file) for url, file in wanted(line)]


def wanted(line: dict) -> list[tuple[str, Path]]:
    """The address of each file. LCO gives a new one each time, so there it is the address that gives it."""
    folder = CUTS / slug(line["asteroid"])
    row = {"Image": f"{line['file']} {line['md5']}"} if "md5" in line else listed(line)
    if line["camera"] == "DECam":
        md5 = row["Image"].split()[1]
        chips = json.loads((WORK / f"noirlab/{md5}.json").read_text(encoding="utf8"))[1:]
        n = next(c["hdu:hdu_idx"] for c in chips if c["hdu:EXTNAME"] == line["chip"]) + 1  # the archive counts from the first chip, and the file from its header
        stem = f"{line['file'].split('.')[0]}.{line['chip']}"
        want = line["file"].replace("_ooi_", "_ood_")
        night = chips[0]["archive_filename"].split("/pipe/")[1][:8]
        night = f"{night[:4]}-{night[4:6]}-{night[6:]}"
        text = kept(f"masks/{md5}.json", lambda: ask(f"{NOIRLAB}/adv_search/find/?limit=20", send={
            "outfields": ["md5sum", "archive_filename", "prod_type"],
            "search": [["instrument", "decam"], ["proc_type", "instcal"], ["prod_type", "dqmask"], ["caldat", night, night], ["archive_filename", want, "contains"]]}))  # fmt: skip
        mask = next(m["md5sum"] for m in json.loads(text)[1:] if m["archive_filename"].endswith(want))
        return [(f"{NOIRLAB}/retrieve/{m}/?hdus=0,{n}", folder / f"{stem}.{kind}.fits") for m, kind in ((md5, "photo"), (mask, "mask"))]
    if line["camera"] == "MegaCam":
        url = f"https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/data/pub/CFHT/{line['file']}?" + urllib.parse.urlencode({"cutout": f"[{line['chip']}]"})
        return [(url, folder / f"{line['file'].split('.')[0]}.{line['chip']}.photo.fits")]
    n = re.search(r"frames/(\d+)", row["Datalink"])[1]
    return [(f"{ssois.LCO}/{n}/", folder / line["file"])]


def same(a: bytes, b: bytes) -> str:
    if a == b:
        return "the same bytes"
    from astropy.io import fits

    one, two = fits.open(io.BytesIO(a)), fits.open(io.BytesIO(b))
    pixels = len(one) == len(two) and all((x.data is None and y.data is None) or (x.data is not None and y.data is not None and x.data.tobytes() == y.data.tobytes()) for x, y in zip(one, two, strict=True))
    return "the same pixels" if pixels else "NOT THE SAME"


def sums() -> None:
    """The fingerprint and the address of every photo and mask on the disk, and a sample asked for again and compared: 12 of DECam and 2 of LCO, drawn by lot, and all of MegaCam, where CADC writes the hour of the download inside the file."""
    with open(HUNTS / "2026-12-ssois-fields.csv", encoding="utf8") as f:
        every = {str(file): (url, file, line["camera"]) for line in [x for x in lines() if x["enters"]] + attempts() + list(csv.DictReader(f)) for url, file in wanted(line)}
    lost = {str(f) for f in CUTS.rglob("*") if f.is_file()} ^ set(every)
    if lost:
        raise SystemExit(f"files without an address, or the other way round: {lost}")
    lot, rows = random.Random(SEED), []
    again = {k for c in {x[2] for x in every.values()} for k in lot.sample(sorted(k for k, x in every.items() if x[2] == c), {"DECam": 12, "MegaCam": sum(x[2] == c for x in every.values())}.get(c, 2))}
    for k, (url, file, _) in sorted(every.items()):
        data = disk(file)
        row = {"file": file.relative_to(CUTS).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "url": url, "asked_again": ""}
        if k in again:
            where = json.loads(ask(url))["url"] if url.startswith(ssois.LCO) else url
            with urllib.request.urlopen(urllib.request.Request(where, headers={"User-Agent": AGENT}), timeout=300) as answer:
                row["asked_again"] = same(data, answer.read())
            print(row["file"], row["asked_again"], flush=True)
        rows.append(row)
    ssois.write(HUNTS / "2026-12-ssois-sums.csv", list(rows[0]), rows)


# --- the catalogues ---


def table(text: str) -> list[dict]:
    if not text or text.lstrip().startswith("<"):
        raise RuntimeError(f"a catalogue answered something else: {text[:200]}")
    return list(csv.DictReader(text.splitlines()))


def good(text: str) -> str:
    table(text)
    return text


def once(url: str, params: dict) -> str:
    """This server is often full. One try of four minutes, and we go on without it: running again asks again."""
    request = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=240) as answer:
        return answer.read().decode("utf8")


def number(text) -> float:
    try:
        v = float(text)
        return v if -5 < v < 40 else math.nan
    except (TypeError, ValueError):
        return math.nan


def sources(ra: float, dec: float, radius: float, when: float, deeper=False) -> dict:
    """Fixed sources in a circle (degrees): Gaia moved to the date, Pan-STARRS and the NOIRLab catalogue."""
    key = f"{ra:.3f}{dec:+.3f}-{radius:.2f}"
    gaia = table(kept(f"stars/gaia-{key}.csv", lambda: good(ask("https://gea.esac.esa.int/tap-server/tap/sync", {
        "REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv",
        "QUERY": f"SELECT ra,dec,phot_g_mean_mag,pmra,pmdec FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.5f},{dec:.5f},{radius}))"}))))  # fmt: skip
    years = (when - 57388.5) / 365.25  # Gaia's places are of 2016.0
    move = lambda r, k: float(r[k] or 0) / 3.6e6 * years  # noqa: E731
    out = {"gaia": np.array([(float(r["ra"]) + move(r, "pmra") / math.cos(math.radians(dec)), float(r["dec"]) + move(r, "pmdec"), number(r["phot_g_mean_mag"])) for r in gaia])}
    fixed, silent = {}, []
    if dec > -30:
        text = kept(f"stars/ps1-{key}.csv", lambda: good(ask("https://catalogs.mast.stsci.edu/api/v0.1/panstarrs/dr2/mean.csv", {
            "ra": f"{ra:.5f}", "dec": f"{dec:.5f}", "radius": radius, "nDetections.gte": 3, "pagesize": 50000,
            "columns": "[raMean,decMean,nDetections,gMeanPSFMag,rMeanPSFMag,iMeanPSFMag,zMeanPSFMag]"})))  # fmt: skip
        fixed["Pan-STARRS"] = np.array([[float(r["raMean"]), float(r["decMean"]), *(number(r[f"{b}MeanPSFMag"]) for b in "griz")] for r in table(text)]).reshape(-1, 6)
    nsc = WORK / f"stars/nsc-{key}.csv"
    if (dec <= -30 or deeper) and ASK_NSC and not nsc.exists():
        try:
            kept(f"stars/nsc-{key}.csv", lambda: good(once("https://datalab.noirlab.edu/tap/sync", {
                "REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv",
                "QUERY": f"SELECT ra,dec,ndet,deltamjd,gmag,rmag,imag,zmag FROM nsc_dr2.object WHERE 't'=q3c_radial_query(ra,dec,{ra:.5f},{dec:.5f},{radius}) AND ndet>=2 AND deltamjd>=1"})))  # fmt: skip
        except (RuntimeError, OSError) as e:
            print("NSC:", str(e)[:80], flush=True)
    if nsc.exists():
        fixed["NSC"] = np.array([[float(r["ra"]), float(r["dec"]), *(number(r[f"{b}mag"]) for b in "griz")] for r in table(nsc.read_text(encoding="utf8"))]).reshape(-1, 6)
    elif dec <= -30:
        silent.append("the NOIRLab catalogue did not answer")
    return out | {"fixed": {k: v for k, v in fixed.items() if len(v)}, "silent": silent}


def reach(rows: np.ndarray, band: str) -> float:
    """How deep a catalogue goes here: where its counts are highest, in steps of 0.25 magnitude."""
    m = rows[:, 2 + "griz".index(band)]
    m = m[np.isfinite(m)]
    if len(m) < 50:
        return -math.inf
    n, edges = np.histogram(m, np.arange(14, 27, 0.25))
    return float(edges[n.argmax()] + 0.125)


# --- the photo ---


class Photo:
    def __init__(self, line: dict, read=disk):
        from astropy.io import fits
        from astropy.wcs import WCS

        self.line = line
        files = fetch(line)
        with fits.open(io.BytesIO(read(files[0]))) as h:
            top = h[0].header
            if line["camera"].startswith("LCO"):
                chip, bad = h["SCI"], np.asarray(h["BPM"].data) != 0
            else:
                chip = next(x for x in h if x.data is not None)
                bad = None
                name = str(chip.header.get("EXTNAME", ""))
                if line["camera"] == "DECam" and name != line["chip"] or line["camera"] == "MegaCam" and not re.search(rf"ccd0*{int(line['chip']) - 1}$", name):
                    raise RuntimeError(f"the chip that came is {name}, not {line['chip']}")
            head, a = chip.header, np.asarray(chip.data, float)
        if line["camera"] == "DECam":
            with fits.open(io.BytesIO(read(files[1]))) as h:
                m = next(x for x in h if x.data is not None)
                if m.header["EXTNAME"] != line["chip"]:
                    raise RuntimeError("the mask is of another chip")
                bad = np.asarray(m.data) != 0
                version = re.match(r"V(\d+)\.(\d+)", str(top.get("PLVER", "")))
                if version and tuple(map(int, version.groups())) >= (3, 5):  # before that the codes were added up, and 7 meant something else
                    bad &= np.asarray(m.data) != 7  # 7: in this photo and not in the others, which is what an asteroid is
        elif line["camera"] == "MegaCam":
            bad = a == 0
        self.good = ~bad & np.isfinite(a)
        self.head, self.top, self.wcs = head, top, WCS(head)
        self.data = np.where(self.good, a - sky(np.where(self.good, a, np.nan)), 0.0)
        self.pixel = float(np.sqrt(np.abs(np.linalg.det(self.wcs.pixel_scale_matrix)))) * 3600
        self.shape = self.data.shape
        self.t = mjd(line["date"])
        self.turn = np.array([[1.0, 0, 0], [0, 1, 0]])  # pixels of the map of the photo to its real pixels
        self.local = self.turn
        self._maps: dict = {}

    # places

    def raw(self, ra, dec) -> np.ndarray:
        return np.stack(self.wcs.all_world2pix(np.atleast_1d(ra), np.atleast_1d(dec), 0, quiet=True), 1)

    def at(self, ra, dec, near=False) -> np.ndarray:
        p = self.raw(ra, dec)
        m = self.local if near else self.turn
        return p @ m[:, :2].T + m[:, 2]

    def edge(self, p) -> float:
        return min(p[0], p[1], self.shape[1] - 1 - p[0], self.shape[0] - 1 - p[1]) * self.pixel

    # adding up

    def shape_of(self, sigma: float, trail: np.ndarray) -> np.ndarray:
        """A dot of width sigma, drawn along the trail (pixels). Its sum is 1."""
        r = int(math.ceil(4.5 * sigma + np.hypot(*trail) / 2)) + 1
        y, x = np.mgrid[-r : r + 1, -r : r + 1].astype(float)
        steps = np.linspace(-0.5, 0.5, max(1, int(np.hypot(*trail) * 4)) * 2 + 1) if np.hypot(*trail) > 0.05 else [0.0]
        k = sum(np.exp(-((x - s * trail[0]) ** 2 + (y - s * trail[1]) ** 2) / 2 / sigma**2) for s in steps)
        return k / k.sum()

    def added(self, sigma: float, trail=(0.0, 0.0)) -> np.ndarray:
        """The light under the shape, centred on each pixel."""
        key = (round(sigma, 4), *np.round(trail, 4))
        if key not in self._maps:
            self._maps[key] = convolve(self.data, self.shape_of(sigma, np.array(trail)))
        return self._maps[key]

    def scatter(self, a: np.ndarray, p) -> float:
        half = SQUARE / 2 / self.pixel
        x0, x1 = (int(np.clip(v, 0, self.shape[1])) for v in (p[0] - half, p[0] + half + 1))
        y0, y1 = (int(np.clip(v, 0, self.shape[0])) for v in (p[1] - half, p[1] + half + 1))
        v = a[y0:y1, x0:x1][self.good[y0:y1, x0:x1]]
        return 1.4826 * float(np.median(np.abs(v - np.median(v)))) if len(v) > 500 else math.nan

    # what the stars teach

    def learn(self, stars: dict, ra: float, dec: float) -> None:
        g = stars["gaia"]
        p = self.raw(g[:, 0], g[:, 1])
        ok = (g[:, 2] > 15.5) & (g[:, 2] < 20.5) & np.isfinite(p).all(1)
        ok &= (p[:, 0] > 20) & (p[:, 1] > 20) & (p[:, 0] < self.shape[1] - 21) & (p[:, 1] < self.shape[0] - 21)
        g, p = g[ok], p[ok]
        if len(g) > 1:  # alone up to 6 arcseconds
            d = np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)) + np.eye(len(p)) * 1e9
            g, p = g[d.min(1) > 6 / self.pixel], p[d.min(1) > 6 / self.pixel]
        self.sigma = self.zero = math.nan
        self.error, self.used = math.inf, 0
        if len(g) < FEWEST:
            return
        first = 1.2 / 2.355 / self.pixel
        shift = self.vote(self.added(first), p)
        found, keep = self.dots(self.added(first), p + shift, 1.5 / self.pixel)
        if keep.sum() < FEWEST:
            return
        # the sharpness that gives these stars the best signal over an even grain: with the real scatter, a sky full of stars would always choose the sharpest
        widths = first * np.geomspace(0.5, 3.2, 20)
        some = found[keep][:150].round().astype(int)
        shapes = [self.shape_of(w, np.zeros(2)) for w in widths]
        gain = [np.median(convolve(self.data, k)[some[:, 1], some[:, 0]]) / math.sqrt((k**2).sum()) for k in shapes]
        self.sigma = float(widths[int(np.argmax(gain))])
        self.fwhm = self.sigma * 2.355 * self.pixel
        found, keep = self.dots(self.added(self.sigma), p + shift, 1.5 / self.pixel)
        self.turn, _, _ = fit(p[keep], found[keep], self.pixel)
        here = np.hypot(*(p - self.raw(ra, dec)[0]).T) * self.pixel < STARS_IN
        if (here & keep).sum() < 10:
            here[:] = True
        self.local, self.error, self.used = fit(p[here & keep], found[here & keep], self.pixel)

    def vote(self, a, p) -> np.ndarray:
        """The one shift that most stars agree on, up to 5 arcseconds."""
        r = int(5 / self.pixel)
        total = np.zeros((2 * r + 1, 2 * r + 1))
        for x, y in p.round().astype(int):
            if r <= x < self.shape[1] - r and r <= y < self.shape[0] - r:
                cut = a[y - r : y + r + 1, x - r : x + r + 1]
                total += np.clip(cut / max(cut.max(), 1e-9), 0, 1)
        y, x = np.unravel_index(total.argmax(), total.shape)
        return np.array([x - r, y - r], float)

    def dots(self, a, p, radius) -> tuple[np.ndarray, np.ndarray]:
        out, keep = np.array(p, float), np.zeros(len(p), bool)
        for k, q in enumerate(p):
            top = self.peak(a, q, radius)
            if top and self.whole(top[:2], 2 * self.pixel):
                out[k], keep[k] = top[:2], True
        return out, keep

    def peak(self, a, p, radius):
        """The highest point up to `radius` pixels from p, to a fraction of a pixel: x, y, value there."""
        x, y = np.meshgrid(np.arange(math.floor(p[0] - radius), math.ceil(p[0] + radius) + 1), np.arange(math.floor(p[1] - radius), math.ceil(p[1] + radius) + 1))
        near = (np.hypot(x - p[0], y - p[1]) <= radius) & (x > 0) & (y > 0) & (x < self.shape[1] - 1) & (y < self.shape[0] - 1)
        if not near.any():
            return None
        x, y = x[near], y[near]
        k = int(a[y, x].argmax())
        x, y = int(x[k]), int(y[k])
        dx = parabola(a[y, x - 1], a[y, x], a[y, x + 1])
        dy = parabola(a[y - 1, x], a[y, x], a[y + 1, x])
        return x + dx, y + dy, float(a[y, x])

    def whole(self, p, radius: float) -> bool:
        """No bad or missing pixel up to `radius` arcseconds."""
        r = radius / self.pixel
        y0, y1, x0, x1 = (int(v) for v in (p[1] - r, p[1] + r + 2, p[0] - r, p[0] + r + 2))
        if y0 < 0 or x0 < 0 or y1 > self.shape[0] or x1 > self.shape[1]:
            return False
        y, x = np.mgrid[y0:y1, x0:x1]
        return bool(self.good[y0:y1, x0:x1][np.hypot(x - p[0], y - p[1]) <= r].all())

    def scale(self, stars: dict) -> str:
        """The zero point: the magnitude of one count. From the stars of the chip, or from the archive."""
        self.archive = self.of_archive() - self.rest_of_light(stars["gaia"])
        colour = self.line["filter"]
        flux = lambda p: self.added(self.sigma)[p[:, 1].round().astype(int), p[:, 0].round().astype(int)] / (self.shape_of(self.sigma, np.zeros(2)) ** 2).sum()  # noqa: E731
        if colour in "griz":
            for name, c in stars["fixed"].items():
                m = c[:, 2 + "griz".index(colour)]
                p = self.at(c[:, 0], c[:, 1])
                ok = (m > 16.5) & (m < 21) & (p > 20).all(1) & (p[:, 0] < self.shape[1] - 21) & (p[:, 1] < self.shape[0] - 21)
                m, p = m[ok], p[ok]
                p = p[(np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)) * self.pixel < 6).sum(1) == 1] if len(p) > 1 else p
                m = np.array([v for v, q in zip(m, self.at(c[ok, 0], c[ok, 1])) if len(p) and (np.abs(p - q).sum(1) < 1e-6).any()])
                clean = np.array([self.whole(q, 2 * self.pixel) for q in p], bool) if len(p) else np.zeros(0, bool)
                f = flux(p[clean]) if clean.any() else np.zeros(0)
                if (f > 0).sum() >= 10:
                    each = m[clean][f > 0] + 2.5 * np.log10(f[f > 0])
                    self.zero = float(np.median(each))
                    self.spread = 1.4826 * float(np.median(np.abs(each - self.zero)))
                    return name
        self.zero = self.archive
        return "archive" if math.isfinite(self.zero) else ""

    def written(self) -> str:
        """The sharpness the archive wrote, in arcseconds."""
        h = {**self.top, **self.head}
        v = {"DECam": float(h.get("FWHM") or 0) * self.pixel, "MegaCam": float(h.get("IQFINAL") or h.get("SEEING") or 0)}.get(self.line["camera"], float(h.get("L1FWHM") or 0))
        return f"{v:.2f}" if v > 0 else ""

    def rest_of_light(self, gaia) -> float:
        """The archives count all the light of a star, up to 3 arcseconds. Our shape counts its core. The difference, in magnitudes, from the stars."""
        g = gaia[(gaia[:, 2] > 16.5) & (gaia[:, 2] < 19)]
        p, every = self.at(g[:, 0], g[:, 1]), self.at(gaia[:, 0], gaia[:, 1])
        n = int(6 / self.pixel)
        y, x = np.mgrid[-n : n + 1, -n : n + 1]
        far = np.hypot(x, y) * self.pixel
        weight, a, out = (self.shape_of(self.sigma, np.zeros(2)) ** 2).sum(), self.added(self.sigma), []
        for q in p:
            i, j = q.round().astype(int)
            if (np.hypot(*(every - q).T) * self.pixel < 6).sum() > 1 or not self.whole(q, 3):
                continue
            cut = self.data[max(j - n, 0) : j + n + 1, max(i - n, 0) : i + n + 1]
            if cut.shape == far.shape and a[j, i] > 0:
                light = cut[far < 3].sum() - np.median(cut[far > 4.5]) * (far < 3).sum()
                if light > 0:
                    out.append(2.5 * math.log10(light * weight / a[j, i]))
        return float(np.median(out)) if len(out) >= FEWEST else math.nan

    def of_archive(self) -> float:
        h = {**self.top, **self.head}
        if self.line["camera"] == "DECam" and h.get("MAGZERO"):
            return float(h["MAGZERO"])
        if self.line["camera"] == "MegaCam" and h.get("PHOT_C"):
            return float(h["PHOT_C"]) + 2.5 * math.log10(float(h["EXPTIME"])) + float(h.get("PHOT_K", 0)) * (float(h["AIRMASS"]) - 1)
        return float(h["L1ZP"]) if h.get("L1ZP") else math.nan


def stars_of(ph: Photo, deeper=False) -> dict:
    middle = ph.wcs.all_pix2world([[ph.shape[1] / 2, ph.shape[0] / 2]], 0)[0]
    return sources(float(middle[0]), float(middle[1]), round(math.hypot(*ph.shape) / 2 * ph.pixel / 3600 + 0.01, 2), ph.t, deeper)


def depth(stars: dict, band: str) -> float:
    """How deep the catalogues go for a photo of this band. A redder band serves too: a star is hardly ever fainter there, so one that the photo shows is in it."""
    return max([reach(c, b) for c in stars["fixed"].values() for b in "griz"["griz".index(band) :]], default=-math.inf)


def lacks(line: dict, stars: dict) -> bool:
    """The catalogues do not go deep enough for this asteroid. Known from the prediction and the catalogues, before any measure."""
    band = BAND[line["filter"]]
    there = path(line["asteroid"], line["site"], [mjd(line["date"]) + 2400000.5])[0]
    return depth(stars, band) < there["V"] + COLOUR[band] + DEEPER


def sky(a: np.ndarray, box=64) -> np.ndarray:
    """The median of each square of 64 pixels, joined by straight lines."""
    rows, columns = (max(2, n // box) for n in a.shape)
    level = np.empty((rows, columns))
    ys, xs = np.linspace(0, a.shape[0], rows + 1).astype(int), np.linspace(0, a.shape[1], columns + 1).astype(int)
    whole = np.nanmedian(a)
    for j in range(rows):
        for i in range(columns):
            v = a[ys[j] : ys[j + 1], xs[i] : xs[i + 1]]
            v = v[np.isfinite(v)]
            level[j, i] = np.median(v) if len(v) > 200 else whole
    y, x = (ys[:-1] + ys[1:]) / 2, (xs[:-1] + xs[1:]) / 2
    wide = np.stack([np.interp(np.arange(a.shape[1]), x, row) for row in level])
    j = np.clip(np.searchsorted(y, np.arange(a.shape[0])) - 1, 0, rows - 2)
    f = np.clip((np.arange(a.shape[0]) - y[j]) / (y[j + 1] - y[j]), 0, 1)[:, None]
    return wide[j] * (1 - f) + wide[j + 1] * f


def convolve(a: np.ndarray, k: np.ndarray) -> np.ndarray:
    """The same size as `a`. The shape is the same upside down, so adding up under it and this are one thing."""
    r = k.shape[0] // 2
    size = [n + 2 * r for n in a.shape]
    size = [next(m for m in range(n, 2 * n) if smooth_number(m)) for n in size]
    out = np.fft.irfft2(np.fft.rfft2(a, size) * np.fft.rfft2(k, size), size)
    return out[r : r + a.shape[0], r : r + a.shape[1]]


def smooth_number(n: int) -> bool:
    for f in (2, 3, 5, 7):
        while n % f == 0:
            n //= f
    return n == 1


def parabola(a, b, c) -> float:
    d = a + c - 2 * b
    return float(np.clip(0.5 * (a - c) / d, -0.5, 0.5)) if d < 0 else 0.0


def fit(a: np.ndarray, b: np.ndarray, pixel: float) -> tuple[np.ndarray, float, int]:
    """Shift, turn and scale that take a to b, how far half of the stars stay from it (arcseconds), and how many stars."""
    keep = np.ones(len(a), bool)
    m, off = np.array([[1.0, 0, 0], [0, 1, 0]]), np.full(len(a), math.inf)
    for _ in range(6):
        if keep.sum() < 3:
            return m, math.inf, int(keep.sum())
        mid = a[keep].mean(0)
        x, y = (a[keep] - mid).T
        rows = np.r_[np.c_[x, -y, np.ones(len(x)), np.zeros(len(x))], np.c_[y, x, np.zeros(len(x)), np.ones(len(x))]]
        p, q, u, v = np.linalg.lstsq(rows, np.r_[b[keep, 0], b[keep, 1]], rcond=None)[0]
        turn = np.array([[p, -q], [q, p]])
        m = np.c_[turn, np.array([u, v]) - turn @ mid]
        off = np.hypot(*(a @ m[:, :2].T + m[:, 2] - b).T) * pixel
        new = off < max(3 * float(np.median(off[keep])), 0.15)
        if (new == keep).all():
            break
        keep = new
    return m, float(np.median(off)), int(keep.sum())


# --- one place ---


class Look:
    """Everything that has to be equal for the asteroid, for the empty places and for the fakes."""

    def __init__(self, photo: Photo, stars: dict, there: dict, line: dict):
        self.photo, self.there = photo, there
        self.radius = there["error"] + AROUND  # arcseconds
        seconds = float(line["exposure_s"])
        ra, dec = there["ra"], there["dec"]
        step = np.array([there["east"] / math.cos(math.radians(dec)), there["north"]]) * seconds / 3600 / 3600
        a, b = photo.at(ra - step[0] / 2, dec - step[1] / 2, True)[0], photo.at(ra + step[0] / 2, dec + step[1] / 2, True)[0]
        self.trail = b - a
        self.whole, self.half = photo.shape_of(photo.sigma, self.trail), photo.shape_of(photo.sigma / 2, self.trail)
        self.big, self.small = photo.added(photo.sigma, self.trail), photo.added(photo.sigma / 2, self.trail)
        self.weight = float((self.whole**2).sum())
        self.ratio = math.sqrt(float((self.half**2).sum()) / self.weight)
        self.expected = there["V"] + COLOUR[line["filter"]]
        rows = [np.c_[stars["gaia"][:, :2], stars["gaia"][:, 2]]] + [np.c_[c[:, :2], np.nanmin(np.c_[c[:, 2:], np.full(len(c), 40.0)], 1)] for c in stars["fixed"].values()]
        self.fixed = np.concatenate(rows)
        self.dots = photo.at(self.fixed[:, 0], self.fixed[:, 1])
        near = photo.at(self.fixed[:, 0], self.fixed[:, 1], True)
        self.near = near

    def free(self, p, near=False) -> str:
        """Why this place is not clear, or nothing."""
        d = np.hypot(*((self.near if near else self.dots) - p).T) * self.photo.pixel
        if (d < self.radius + BESIDE).any():
            return "a fixed source is there"
        if ((d < FAR) & (self.fixed[:, 2] < BRIGHT)).any():
            return "a bright star is beside it"
        if not self.photo.whole(p, self.photo.fwhm):
            return "a bad pixel is there"
        return ""

    def look(self, p, big=None, small=None, corner=(0, 0), fainter=0.0) -> dict:
        """The strongest point of the circle, and whether it would be `saw it`. `big` and `small` are pieces of the sums with a fake inside, that begin at `corner`."""
        ph = self.photo
        noise = ph.scatter(self.big, p)
        noise_small = noise * self.ratio  # the same grain seen by the two filters: only the shape decides, not how full of stars the field is
        a, b = (self.big, self.small) if big is None else (big, small)
        q = np.asarray(p, float) - corner
        r = self.radius / ph.pixel
        x, y = np.meshgrid(np.arange(math.floor(q[0] - r), math.ceil(q[0] + r) + 1), np.arange(math.floor(q[1] - r), math.ceil(q[1] + r) + 1))
        inside = np.hypot(x - q[0], y - q[1]) <= r
        x, y = x[inside], y[inside]
        tops = np.max([a[y + j, x + i] for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j], 0) <= a[y, x]  # a dot goes down on all sides
        k = int(np.where(tops, a[y, x], -np.inf).argmax()) if tops.any() else int(a[y, x].argmax())
        slope = float(a[y, x].max()) / noise >= SEEN  # something bright enough is in the circle, a dot or not
        x, y = int(x[k]), int(y[k])
        signal = float(a[y, x]) / noise
        narrow = float(b[y - 1 : y + 2, x - 1 : x + 2].max()) / noise_small
        spot = np.array([x, y]) + corner
        light = float(a[y, x]) / self.weight
        mag = ph.zero - 2.5 * math.log10(light) if light > 0 else math.nan
        why = ("only the light of a neighbour" if slope and not (signal >= SEEN and tops[k]) else
               "no signal of 5" if not signal >= SEEN else
               "a bad pixel is there" if not ph.whole(spot, ph.fwhm) else
               "sharper than a star" if narrow > signal else
               "too far from the predicted brightness" if not abs(mag - self.expected) <= OFF else "")  # fmt: skip
        return {"signal": signal, "narrow": narrow, "away": float(np.hypot(*(spot - p))) * ph.pixel, "magnitude": mag, "why": why}

    def with_fake(self, p, fainter: float, rng) -> dict:
        """A fake of the predicted brightness plus `fainter`, put as far from p as JPL's error may put it."""
        ph = self.photo
        c = np.asarray(p) + rng.normal(size=2) * self.there["error"] / 3 / ph.pixel
        light = 10 ** (0.4 * (ph.zero - self.expected - fainter))
        r = self.whole.shape[0] + int(self.radius / ph.pixel) + 3
        x0, y0 = int(c[0]) - r, int(c[1]) - r
        y, x = np.mgrid[0 : 2 * r + 1, 0 : 2 * r + 1].astype(float)
        steps = np.linspace(-0.5, 0.5, 41)
        stamp = sum(np.exp(-((x + x0 - c[0] - s * self.trail[0]) ** 2 + (y + y0 - c[1] - s * self.trail[1]) ** 2) / 2 / ph.sigma**2) for s in steps)
        stamp *= light / stamp.sum()
        if x0 < 0 or y0 < 0 or x0 + 2 * r + 1 > ph.shape[1] or y0 + 2 * r + 1 > ph.shape[0]:
            return {"why": "at the edge"}
        cut = np.s_[y0 : y0 + 2 * r + 1, x0 : x0 + 2 * r + 1]
        return self.look(p, self.big[cut] + convolve(stamp, self.whole), self.small[cut] + convolve(stamp, self.half), (x0, y0))


def real_stars(look: Look, gaia) -> list[np.ndarray]:
    """Cuts of single, clean stars of the photo, without their sky, with 1 count in our filter: what a real dot looks like here."""
    ph, out = look.photo, []
    n = look.whole.shape[0] + int(look.radius / ph.pixel) + 3
    y, x = np.mgrid[-n : n + 1, -n : n + 1]
    far = np.hypot(x, y) * ph.pixel
    every = ph.at(gaia[:, 0], gaia[:, 1])
    dots = ph.added(ph.sigma)
    for q in every[(gaia[:, 2] > 16.5) & (gaia[:, 2] < 18.5)]:
        if (np.hypot(*(every - q).T) * ph.pixel < 8).sum() > 1 or not ph.whole(q, 4) or ph.edge(q) < (n + 2) * ph.pixel:
            continue
        i, j = q.round().astype(int)
        cut = ph.data[j - n : j + n + 1, i - n : i + n + 1]
        ring = (far > 4) & (far < 6)
        cut = np.where(far < 4, cut - np.median(cut[ring]), 0.0)
        out.append(cut * look.weight / dots[j, i])
    return out[:40]


def like_stars(look: Look, places, stars, signal: float) -> dict:
    """The same as the fakes, but with the real stars of the photo made fainter, to see whether our round shape is good enough."""
    ph, seen = look.photo, []
    for k, p in enumerate(places):
        star = stars[k % len(stars)]
        n = star.shape[0] // 2
        i, j = np.asarray(p).round().astype(int)
        cut = np.s_[j - n : j + n + 1, i - n : i + n + 1]
        light = signal * ph.scatter(look.big, p) / look.weight
        look.expected = ph.zero - 2.5 * math.log10(light)
        seen.append(look.look(p, look.big[cut] + convolve(star * light, look.whole), look.small[cut] + convolve(star * light, look.half), (i - n, j - n)))
    return Counter(s["why"] or "back" for s in seen)


def empties(look: Look, target, rng, wanted=EMPTY) -> list[np.ndarray]:
    ph, out = look.photo, []
    side = max(ssois.EDGE / ph.pixel, look.whole.shape[0] + 4) + look.radius / ph.pixel  # room for a fake
    for _ in range(wanted * 60):
        if len(out) == wanted:
            break
        p = np.array([rng.uniform(side, ph.shape[1] - 1 - side), rng.uniform(side, ph.shape[0] - 1 - side)])
        if np.hypot(*(p - target)) * ph.pixel < CLEAR_OF_IT or any(np.hypot(*(p - q)) * ph.pixel < 2 * look.radius for q in out) or look.free(p):
            continue
        out.append(p)
    return out


def measure(line: dict, target=True) -> dict:
    """All the numbers of one photo. With target=False the asteroid's place is never read: that is the trial."""
    out = {k: line[k] for k in ("asteroid", "camera", "filter", "date", "file", "chip", "program", "when", "on_purpose", "reported", "in_filter")}
    there = path(line["asteroid"], line["site"], [mjd(line["date"]) + 2400000.5])[0]
    ph = Photo(line)
    out["megabytes"] = f"{sum(f.stat().st_size for f in fetch(line)) / 1e6:.1f}"
    stars = stars_of(ph)
    ph.learn(stars, *((there["ra"], there["dec"]) if target else ph.wcs.all_pix2world([[ph.shape[1] / 2, ph.shape[0] / 2]], 0)[0]))
    out |= {"map_as": f"{ph.error:.3f}", "map_stars": ph.used, "fwhm_as": f"{ph.fwhm:.2f}" if math.isfinite(ph.sigma) else "", "fwhm_archive": ph.written()}
    if not math.isfinite(ph.sigma) or ph.used < FEWEST or not ph.error <= MAP:
        return out | {"answer": "cannot tell", "why": "the map of the photo is not good enough"}
    out["scale"] = ph.scale(stars)
    if not out["scale"]:
        return out | {"answer": "cannot tell", "why": "no brightness scale"}
    out |= {"zero": f"{ph.zero:.3f}", "zero_archive": f"{ph.archive:.3f}" if math.isfinite(ph.archive) else ""}
    look = Look(ph, stars, there, line)
    if not target:  # these asteroids are too faint or not on the chip: the fakes get a brightness of their own, with a signal of about 15
        look.expected = ph.zero - 2.5 * math.log10(15 * 1.4826 * float(np.median(np.abs(look.big[ph.good]))) / look.weight)
        there = there | {"V": look.expected - COLOUR[line["filter"]]}
    p = ph.at(there["ra"], there["dec"], True)[0]
    if target and ph.edge(p) < ssois.EDGE:
        return out | {"answer": "cannot tell", "why": "too close to the edge, by the photo's own map"}
    rng = np.random.default_rng([SEED, zlib.crc32(f"{line['file']} {line['chip']}".encode())])
    places = empties(look, p, rng)
    seen = [look.look(q) for q in places]
    false = sum(not s["why"] for s in seen)
    back = [look.with_fake(q, MARGIN, rng) for q in places[:FAKES]]
    came = sum(not s["why"] for s in back)
    same = [look.with_fake(q, 0.0, rng) for q in places[:FAKES]]
    still = Look(ph, stars, there | {"east": 0.0, "north": 0.0}, line)
    dots = real_stars(still, stars["gaia"])
    for name, signal in (("stars_15", 15), ("stars_6", 6)):
        out[name] = like_stars(still, places[:FAKES], dots, signal)["back"] if len(dots) >= FEWEST else ""
    band = BAND[line["filter"]]
    deep = depth(stars, band)
    needs = there["V"] + COLOUR[band] + DEEPER
    out |= {"empty": len(places), "false": false, "highest_empty": f"{max([s['signal'] for s in seen], default=math.nan):.2f}", "fakes": len(back), "fakes_back": came,
            "fake_signal": f"{np.median([s.get('signal', math.nan) for s in back]):.2f}" if back else "",
            "lost": "; ".join(f"{n} {w}" for w, n in Counter(s["why"] for s in back if s["why"]).most_common()), "same_back": sum(not s["why"] for s in same), "same_signal": f"{np.median([s.get('signal', math.nan) for s in same]):.2f}" if same else "",
            "catalogue_to": f"{deep:.2f}" if math.isfinite(deep) else "", "needs": f"{needs:.2f}", "silent": "; ".join(stars["silent"])}  # fmt: skip
    if target:
        found = look.look(p)
        out |= {"signal": f"{found['signal']:.2f}", "narrow": f"{found['narrow']:.2f}", "away_as": f"{found['away']:.2f}", "magnitude": f"{found['magnitude']:.2f}"}
        here = limit(look, p)
        out["limit"] = f"{here:.2f}"
        if deep < needs:
            other, there_too = another(line, look, there, here)
            out |= {"other_photo": other, "signal_there": f"{there_too:.2f}" if other else ""}
            deep = math.inf if other and there_too < 3 else deep
        out |= verdict(found, look.free(p, True), len(places), false, len(back), came, out["scale"], deep >= needs)
    return out


def limit(look: Look, p) -> float:
    """The magnitude of a signal of 5 at this place."""
    return look.photo.zero - 2.5 * math.log10(5 * look.photo.scatter(look.big, p) / look.weight)


def another(line: dict, look: Look, there: dict, here: float) -> tuple[str, float]:
    """Another photo of the same field, without the asteroid: its file, and the signal it has at the same place. The rule says when we need it."""
    best = ("", math.nan)
    others = [x for x in lines() if x["file"] and alike(x, line)]
    for x in sorted(others + extra(line), key=lambda x: -abs(mjd(x["date"]) - mjd(line["date"]))):
        if not here_already(x):
            continue
        then = path(line["asteroid"], line["site"], [mjd(x["date"]) + 2400000.5])[0]
        away = math.hypot((then["ra"] - there["ra"]) * math.cos(math.radians(there["dec"])), then["dec"] - there["dec"]) * 3600
        if away < 10:
            continue
        try:
            ph = Photo(x)
            p = ph.raw(there["ra"], there["dec"])[0]
            if not np.isfinite(p).all() or ph.edge(p) < ssois.EDGE:
                continue
            stars = stars_of(ph)
            ph.learn(stars, there["ra"], there["dec"])
            if not ph.error <= MAP or not ph.scale(stars):
                continue
            again = Look(ph, stars, there, line)
            q = ph.at(there["ra"], there["dec"], True)[0]
            if not ph.whole(q, ph.fwhm) or limit(again, q) < here - (0.3 if x["filter"] == line["filter"] else 0):
                continue
        except (RuntimeError, StopIteration, LookupError):
            continue
        top = ph.peak(again.big, q, again.radius / ph.pixel)
        if top is None:
            continue
        best = (x["file"], top[2] / ph.scatter(again.big, q))
        break
    return best


def extra(line: dict) -> list[dict]:
    """Photos of the same field that are not in the list, asked for by hand when the list has none: hunts/2026-12-ssois-fields.csv."""
    file = HUNTS / "2026-12-ssois-fields.csv"
    if not file.exists():
        return []
    with open(file, encoding="utf8") as f:
        return [x for x in csv.DictReader(f) if alike(x, line)]


SERVES = {"GRI": ("GRI", "r")}  # nobody repeated these fields in GRI, and r is in the middle of it


def alike(x: dict, line: dict) -> bool:
    """The same asteroid and camera, another photo, and a filter that serves."""
    return (x["asteroid"], x["camera"]) == (line["asteroid"], line["camera"]) and x["file"] != line["file"] and x["filter"] in SERVES.get(line["filter"], (line["filter"],))


SECOND = ["asteroid", "camera", "filter", "date", "exposure_s", "site", "file", "chip", "limit", "program", "md5", "serves"]


def serves(line: dict, x: dict) -> bool:
    """Before any measure: this other photo has the place of the asteroid in it, away from the side, and the asteroid is 10 arcseconds or more from there."""
    then, there = (path(line["asteroid"], line["site"], [mjd(y["date"]) + 2400000.5])[0] for y in (x, line))
    if math.hypot((then["ra"] - there["ra"]) * math.cos(math.radians(there["dec"])), then["dec"] - there["dec"]) * 3600 < FAR:
        return False
    p = Photo(x).raw(there["ra"], there["dec"])[0]
    return bool(np.isfinite(p).all()) and Photo(x).edge(p) >= ssois.EDGE


def second_photos() -> None:
    """For each photo whose catalogue is too shallow and that has no other in hand: the first two of the archive, the nearest pointing first, that cover the place and go as deep (up to 0.3 magnitude) by their headers."""
    done = []
    every = [x for x in lines() if x["file"] and here_already(x)]
    for line in [r for r in lines() if r["enters"]]:
        if not lacks(line, stars_of(Photo(line))):
            continue
        there = path(line["asteroid"], line["site"], [mjd(line["date"]) + 2400000.5])[0]
        ours = float(line["limit"])
        if any(alike(x, line) and float(x["limit"] or 0) >= ours - 0.3 and serves(line, x) for x in every + done):
            continue
        got = []
        for x in candidates(line, there):
            if x["limit"] and float(x["limit"]) >= ours - 0.3:
                got.append({"filter": line["filter"]} | x | {k: line[k] for k in ("asteroid", "camera", "site")} | {"serves": line["file"]})
            if len(got) == 2:
                break
        done += got
        print(line["asteroid"], line["camera"], line["filter"], line["date"], "limit", line["limit"], "->", [(x["file"], x["chip"], x["limit"]) for x in got], flush=True)
        ssois.write(HUNTS / "2026-12-ssois-fields.csv", SECOND, done)


def candidates(line: dict, there: dict):
    where = {"ra": there["ra"], "dec": there["dec"]}
    night = mjd(line["date"])
    if line["camera"] == "DECam":
        ra, dec, wide = where["ra"], where["dec"], 1.1 / math.cos(math.radians(where["dec"]))
        text = kept(f"fields/{slug(line['file'])}.json", lambda: ask(f"{NOIRLAB}/adv_search/find/?limit=1000", send={
            "outfields": ["md5sum", "archive_filename", "ifilter", "exposure", "ra_center", "dec_center", "release_date", "dateobs_min"],
            "search": [["instrument", "decam"], ["proc_type", "instcal"], ["prod_type", "image"], ["ifilter", line["filter"] + " DECam", "contains"],
                       ["ra_center", ra - wide, ra + wide], ["dec_center", dec - 1.1, dec + 1.1], ["exposure", 60, 500]]}))  # fmt: skip
        found = [x for x in json.loads(text)[1:] if re.search(r"_ooi_\w+_v\d\.fits", x["archive_filename"]) and x["release_date"][:10] <= ssois.TODAY and not x["archive_filename"].endswith(line["file"])]
        found = [x for x in found if float(x["exposure"]) >= 0.6 * float(line["exposure_s"])]
        found.sort(key=lambda x: (math.hypot((x["ra_center"] - ra) * math.cos(math.radians(dec)), x["dec_center"] - dec), x["archive_filename"]))
        for x in found[:12]:
            head = ssois.decam({"Image": f"{Path(x['archive_filename']).name} {x['md5sum']}", "Telescope/Instrument": "CTIO-4m/DECam"}, where)
            if head.get("edge", -1) >= ssois.EDGE + 5 and "depth" in head:
                middle = np.datetime64(head["start"][:19]) + np.timedelta64(int(head["exposure"] / 2), "s")
                yield {"date": str(middle), "exposure_s": head["exposure"], "file": head["file"], "chip": head["chip"], "limit": f"{head['depth']:.1f}", "program": head["program"], "md5": x["md5sum"]}
        return
    seconds, names = float(line["exposure_s"]), SERVES.get(line["filter"], (line["filter"],))
    wanted = " or ".join(f"(p.energy_bandpassName like '{n if n != 'GRI' else 'gri'}.%' and p.time_exposure >= {seconds * (0.6 if n == line['filter'] else 1):.0f})" for n in names)
    query = ("select o.observationID, p.time_bounds_lower, p.time_exposure, p.dataRelease, o.proposal_id, p.energy_bandpassName from caom2.Observation o join caom2.Plane p on o.obsID=p.obsID "
             f"where o.collection='CFHT' and p.calibrationLevel=2 and ({wanted}) and INTERSECTS(CIRCLE('ICRS',{where['ra']:.5f},{where['dec']:.5f},0.01), p.position_bounds)=1")  # fmt: skip
    text = kept(f"fields/{slug(line['file'])}.tsv", lambda: ask(ssois.CADC, {"LANG": "ADQL", "FORMAT": "tsv", "QUERY": query}))
    rows = [x.split("\t") for x in text.splitlines()[1:] if x.strip()]
    for n, low, _, public, program, band in sorted(rows, key=lambda x: (-round(float(x[2]), -1), abs(float(x[1]) - night), x[0])):  # the longest first
        if public[:10] > ssois.TODAY or abs(float(low) - night) < 0.01:
            continue
        head = ssois.megacam({"Image": f"{n}p", "Image_target": ""}, where)
        if head.get("edge", -1) >= ssois.EDGE + 5:
            middle = np.datetime64("1858-11-17T00:00:00") + np.timedelta64(int(round((head["low"] + head["exposure"] / 2 / 86400) * 86400)), "s")
            yield {"date": str(middle), "exposure_s": head["exposure"], "file": head["file"], "chip": head["chip"], "limit": line["limit"], "program": program, "md5": "",
                   "filter": next((f for f in names if band.upper().startswith(f.upper() + ".")), line["filter"])}  # the header does not say how deep: the measure does


def names(line: dict) -> list[Path]:
    folder, stem = CUTS / slug(line["asteroid"]), line["file"].split(".")[0]
    if line["camera"].startswith("LCO"):
        return [folder / line["file"]]
    return [folder / f"{stem}.{line['chip']}.{k}.fits" for k in (("photo", "mask") if line["camera"] == "DECam" else ("photo",))]


def here_already(line: dict) -> bool:
    return all(f.exists() for f in names(line))


def verdict(found: dict, blocked: str, places: int, false: int, fakes: int, came: int, scale: str, deep: bool) -> dict:
    """The rule, in the order it is written."""
    if blocked:
        return {"answer": "cannot tell", "why": blocked}
    if places < FEW:
        return {"answer": "cannot tell", "why": f"only {places} empty places"}
    if false >= FALSE:
        return {"answer": "cannot tell", "why": f"{false} false alarms in {places}"}
    if not deep:
        return {"answer": "cannot tell", "why": "the catalogue does not go deep enough: needs another photo"}
    if not found["why"]:
        return {"answer": "saw it", "why": ""}
    if found["why"] != "no signal of 5":
        return {"answer": "cannot tell", "why": found["why"]}
    if scale == "archive":
        return {"answer": "cannot tell", "why": "nothing there, and the brightness scale is not from the stars"}
    if fakes < FAKES or came < BACK * fakes:
        return {"answer": "cannot tell", "why": f"nothing there, and only {came} of {fakes} fakes came back"}
    return {"answer": "should have seen it and did not", "why": ""}


TRY = [("DECam", "g"), ("DECam", "i"), ("DECam", "r"), ("MegaCam", "u"), ("MegaCam", "GRI"), ("DECam", "VR"), ("DECam", "z"), ("LCO 1 m", "r")]


def attempts() -> list[dict]:
    """For each camera and filter, the first photo of the list that opens and does not enter. All those of the LCO 2 m are only raw, so it has none."""
    out = []
    for cam, colour in TRY:
        for r in lines():
            if r["camera"] != cam or r["filter"] != colour or r["enters"] or "public" in r["why_not"] or "raw" in r["why_not"] or not r["error_as"]:
                continue
            if cam == "DECam" and colour in "iz" and path(r["asteroid"], r["site"], [mjd(r["date"]) + 2400000.5])[0]["dec"] <= -29:
                continue  # one of the south is enough: these two are to compare our brightness scale with the archive's
            if not r["file"]:  # it stayed out before anybody asked the archive about it
                row = min((x for x in ssois.ssois(r["asteroid"]) if x["Telescope/Instrument"] == r["telescope"]), key=lambda x: abs(float(x["MJD"]) - mjd(r["date"])))
                at = path(r["asteroid"], r["site"], [mjd(r["date"]) + 2400000.5])[0]
                head = ssois.HEADERS[cam](row, at)
                if "file" not in head or head["public"] > ssois.TODAY:
                    continue
                r |= {"file": head["file"], "chip": head["chip"]}
            out.append(r)
            break
        else:
            print("nothing to try for", cam, colour)
    return out


def order(some: list[dict]) -> list[dict]:
    """The strongest first, and one of each asteroid and camera before the second of any."""
    some = sorted(some, key=lambda r: -float(r["signal"]))
    first = {(r["asteroid"], r["camera"]): r for r in reversed(some)}
    return sorted(first.values(), key=lambda r: -float(r["signal"])) + [r for r in some if r not in first.values()]


FIELDS = ["role", "asteroid", "camera", "filter", "date", "file", "chip", "program", "when", "on_purpose", "reported", "answer", "why", "in_filter", "magnitude", "signal", "narrow", "away_as", "limit",
          "empty", "false", "highest_empty", "fakes", "fakes_back", "fake_signal", "lost", "same_back", "same_signal", "stars_15", "stars_6", "map_as", "map_stars", "fwhm_as", "fwhm_archive", "scale", "zero", "zero_archive", "catalogue_to", "needs",
          "other_photo", "signal_there", "silent", "megabytes"]  # fmt: skip


def run(which: str) -> None:
    """One whole measure, kept photo by photo."""
    file = WORK / f"run-{which}.json"
    done = json.loads(file.read_text(encoding="utf8")) if file.exists() else {}
    for line in order([r for r in lines() if r["enters"]]):
        key = f"{line['file']} {line['chip']}"
        if key in done:
            continue
        if not here_already(line):
            done[key] = {k: line[k] for k in FIELDS if k in line and k != "signal"} | {"answer": "cannot tell", "why": "not downloaded"}
        else:
            try:
                done[key] = measure(line)
            except RuntimeError as e:
                done[key] = {k: line[k] for k in FIELDS if k in line and k != "signal"} | {"answer": "cannot tell", "why": str(e)[:100]}
        file.write_text(json.dumps(done, indent=1), encoding="utf8")
        print(line["asteroid"], line["camera"], line["filter"], line["date"], {k: done[key].get(k) for k in ("answer", "why", "signal", "away_as", "magnitude", "in_filter", "false", "empty", "fakes_back")}, flush=True)


def answer() -> None:
    one, two = (json.loads((WORK / f"run-{n}.json").read_text(encoding="utf8")) for n in "12")
    if one != two:
        raise SystemExit(f"the two runs are not equal: {[k for k in one if one[k] != two.get(k)]}")
    rows = sorted(one.values(), key=lambda r: (r["asteroid"], r["date"], r["filter"]))
    for r in rows:
        r["role"] = "check" if r["on_purpose"] or r["reported"] else "answer"
    with open(HUNTS / "2026-12-ssois-trial.csv", encoding="utf8") as f:
        trial = [r | {"role": "trial", "answer": "not asked"} for r in csv.DictReader(f)]
    both = {(r["file"], r["chip"]) for r in rows} & {(r["file"], r["chip"]) for r in trial}
    if both:
        raise SystemExit(f"a photo of the trial is among the answers: {both}")
    ssois.write(HUNTS / "2026-12-ssois-answers.csv", FIELDS, [{f: r.get(f, "") for f in FIELDS} for r in rows + trial])
    groups: dict = {}
    for r in rows:
        groups.setdefault((r["asteroid"], r["camera"], r["role"]), []).append(r)
    for (a, c, k), x in groups.items():
        print(a, "|", c, "|", k, "|", together(x), "|", {v: sum(r["answer"] == v for r in x) for v in ("saw it", "should have seen it and did not", "cannot tell")})
    e, f = sum(int(r.get("empty") or 0) for r in rows), sum(int(r.get("false") or 0) for r in rows)
    print(f"{f} false in {e} empty places;", f"{sum(int(r.get('fakes_back') or 0) for r in rows)} of {sum(int(r.get('fakes') or 0) for r in rows)} fakes;", f"{spent() / 1e6:.0f} MB")


def together(rows: list[dict]) -> str:
    """One asteroid, one telescope: two photos that saw it, or one with a signal of 7."""
    yes = [float(r["signal"]) for r in rows if r["answer"] == "saw it"]
    if len(yes) >= 2 or yes and yes[0] >= ALONE:
        return "saw it"
    return "should have seen it and did not" if not yes and any(r["answer"].startswith("should") for r in rows) else "cannot tell"


def main() -> None:
    global ASK_NSC
    what = sys.argv[1]
    ASK_NSC = what == "get"
    only = sys.argv[2:]
    if what == "try":
        rows = []
        for line in [x for x in attempts() if not only or f"{x['camera']} {x['filter']}" in only]:
            t = time.time()
            rows.append(measure(line, target=False))
            print(json.dumps(rows[-1]), f"{time.time() - t:.0f} s", flush=True)
        if not only:
            fields = [f for f in FIELDS if any(r.get(f) not in (None, "") for r in rows)]
            ssois.write(HUNTS / "2026-12-ssois-trial.csv", fields, [{f: r.get(f, "") for f in fields} for r in rows])
        print(f"{spent() / 1e6:.0f} MB downloaded")
    elif what == "get":
        for line in order([r for r in lines() if r["enters"]]):
            try:
                fetch(line)
                photo = Photo(line)
                if lacks(line, stars_of(photo)):
                    print("needs another photo" if lacks(line, stars_of(photo, True)) else "the NOIRLab catalogue is enough", end=": ")
            except (RuntimeError, StopIteration) as e:
                print("NOT DOWNLOADED", line["file"], repr(e)[:200], flush=True)
            print(line["asteroid"], line["file"], line["chip"], f"{spent() / 1e6:.0f} MB", flush=True)
    elif what == "second":
        second_photos()
        with open(HUNTS / "2026-12-ssois-fields.csv", encoding="utf8") as f:
            for x in csv.DictReader(f):
                fetch(x)
                stars_of(Photo(x))
                print(x["file"], x["chip"], f"{spent() / 1e6:.0f} MB", flush=True)
    elif what == "measure":
        run(only[0])
    elif what == "sums":
        sums()
    elif what == "answer":
        answer()


if __name__ == "__main__":
    main()
