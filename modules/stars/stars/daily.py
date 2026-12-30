"""The daily story of a star: one that changed this week in the alerts, and what the glass plates of Harvard saw it do.

    uv run --locked python -X utf8 -m stars.daily --day 2026-12-29 --state <folder> --out <empty folder>

The contract with the robot is docs/daily.md. Only stars that VSX already lists as variable: this tells a story, it does
not search for anything new. Ends with 0 (a story in --out), 3 (nothing good today) or 1 (the last line says why).
"""
import argparse
import datetime as dt
import gzip
import http.client
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

from . import api, before, curve

AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
ARCHIVE = Path(__file__).resolve().parent.parent / "daily" / "archive"
TIME = 390  # seconds. The robot stops everything at 720, and one last question can take a while
CAMERA = "ztf"
FAST = 0.5  # magnitudes: the same for the stars that flicker every night, all but the red ones that pulse
SAME = 2  # arcseconds between VSX and another list for the two to mean the same star
WEEK, LEAST, SURE = 7, 0.15, 0.1  # days, magnitudes, and the largest error of a measure: what "changed this week" means, in the same filter
AMPLITUDE = 3.0  # magnitudes between the brightest and the faintest in VSX. Less than this does not show on a plate
STEP = 2.5  # magnitudes between the two plates: ten times the light
CLEAR, RATIO, ROUND = 12, 4, 0.7  # the bright star on the plate: units of noise, times stronger than on the other plate, width over length
HOLES = 0.05  # the largest part of an alert photo that may be missing
PAIRS = 3  # pairs of plates opened for each star
WIDE, TALL, VIEW = 900, 560, 12.0  # pixels, and arcminutes across the photo
LENS, INSIDE = 172, 63.0  # pixels of radius, and arcseconds across the circle: an alert photo has 63
FAMILIES = [("mira", r"M$"), ("dwarf", r"UG"), ("nova", r"N[ABCR]?([:/+|]|$)"), ("pair", r"ZAND"), ("soot", r"RCB")]

VIZIER = ["https://vizier.cfa.harvard.edu/viz-bin/asu-tsv", "https://vizier.cds.unistra.fr/viz-bin/asu-tsv"]
SPARE, SPARE_FROM = "https://vizier.idia.ac.za/viz-bin/asu-tsv", "2026-10-18"  # South Africa: asked only when all the others fail, and only good with this edition of VSX or a newer one
NASA, NASA_PAGE = "https://heasarc.gsfc.nasa.gov/xamin/vo/tap/sync", "https://heasarc.gsfc.nasa.gov/W3Browse/all/aavsovsx.html"  # the same list, kept by NASA. The proof is in hunts/2026-12-vsx-nasa.md
FIELD = ("CDS/P/DSS2/color", 1975, 1998)  # the colour photo around the circle of "now", and the years of its plates. The one of ZTF has seams and holes

HARVARD = "This work has made use of data provided by Digital Access to a Sky Century @ Harvard (DASCH), which has been partially supported by NSF grants AST-0407380, AST-0909073, and AST-1313370. Work on DASCH Data Release 7 received support from the Smithsonian American Women\u2019s History Initiative Pool."
ZTF = "Based on observations obtained with the Samuel Oschin Telescope 48-inch and the 60-inch Telescope at the Palomar Observatory as part of the Zwicky Transient Facility project. ZTF is supported by the National Science Foundation under Grants No. AST-1440341 and AST-2034437 and a collaboration including current partners Caltech, IPAC, the Oskar Klein Center at Stockholm University, the University of Maryland, University of California, Berkeley, the University of Wisconsin at Milwaukee, University of Warwick, Ruhr University, Cornell University, Northwestern University and Drexel University. Operations are conducted by COO, IPAC, and UW."
DSS = "The Digitized Sky Surveys were produced at the Space Telescope Science Institute under U.S. Government grant NAG W-2166. The images of these surveys are based on photographic data obtained using the Oschin Schmidt Telescope on Palomar Mountain and the UK Schmidt Telescope. The plates were processed into the present compressed digital form with the permission of these institutions. The National Geographic Society - Palomar Observatory Sky Atlas (POSS-I) was made by the California Institute of Technology with grants from the National Geographic Society. The Second Palomar Observatory Sky Survey (POSS-II) was made by the California Institute of Technology with funds from the National Science Foundation, the National Geographic Society, the Sloan Foundation, the Samuel Oschin Foundation, and the Eastman Kodak Corporation. The Oschin Schmidt Telescope is operated by the California Institute of Technology and Palomar Observatory. The UK Schmidt Telescope was operated by the Royal Observatory Edinburgh, with funding from the UK Science and Engineering Research Council (later the UK Particle Physics and Astronomy Research Council), until 1988 June, and thereafter by the Anglo-Australian Observatory. The blue plates of the southern Sky Atlas and its Equatorial Extension (together known as the SERC-J), as well as the Equatorial Red (ER), and the Second Epoch [red] Survey (SES) were all taken with the UK Schmidt. Supplemental funding for sky-survey work at the ST ScI is provided by the European Southern Observatory."
CDS = "This research made use of hips2fits, a service provided by CDS."


class Nothing(Exception):
    """Everything answered, and there is no good story."""


class Clock:
    def __init__(self, seconds: float):
        self.end = time.monotonic() + seconds

    def left(self) -> float:
        return self.end - time.monotonic()


# ---------------------------------------------------------------- asking

def get(url: str, params: dict | None = None, timeout: float = 45, tries: int = 2) -> bytes:
    """One question at a time, and a pause after each."""
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for turn in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=timeout) as r:
                body = r.read()
            time.sleep(0.5)
            return body
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or turn == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if turn == tries - 1:
                raise
        time.sleep(5)


def alert(camera: str, what: str, oid: str = "", photo: str = "", since: float = 0, page: int = 0):
    """The only door to the alerts, through ALeRCE. A new camera is a new branch here. `what` is one of:

    list   a page of the stars seen since a day: dicts with oid, ra, dec. None after the last page
    curve  what the alerts say of one star: dicts with mjd, band, mag, err, photo
    photo  the photo of one alert: an array with the north up and the east to the left
    """
    if camera == "ztf":
        base = "https://api.alerce.online/ztf/v1/objects"
        if what == "list":
            pages = [("LPV", 1), ("CV/Nova", 1), ("LPV", 2), ("LPV", 3), ("CV/Nova", 2), ("LPV", 4), ("LPV", 5), ("LPV", 6)]  # long periods, and small explosions
            if page >= len(pages):
                return None
            kind, turn = pages[page]
            rows = json.loads(get(base, {"classifier": "lc_classifier", "class": kind, "page": turn, "page_size": 1000, "count": "false", "order_by": "lastmjd", "order_mode": "DESC"}))["items"]
            return [{"oid": r["oid"], "ra": r["meanra"], "dec": r["meandec"]} for r in rows if r["lastmjd"] >= since]
        if what == "curve":
            rows = json.loads(get(f"{base}/{oid}/detections"))
            return sorted(({"mjd": r["mjd"], "band": {1: "g", 2: "r", 3: "i"}[r["fid"]], "mag": r["magpsf_corr"], "err": r["sigmapsf_corr"] or 9, "photo": r["candid"] if r["has_stamp"] else None}
                           for r in rows if r.get("corrected") and r.get("magpsf_corr") and not r.get("dubious")), key=lambda r: r["mjd"])
        return image(get("https://avro.alerce.online/get_stamp", {"oid": oid, "candid": photo, "type": "science", "format": "fits"}))
    raise ValueError(f"no camera called {camera}")


def image(body: bytes) -> np.ndarray:
    from astropy.io import fits

    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    return fits.open(io.BytesIO(body))[0].data.astype(float)


def variables() -> list[dict]:
    """The known variables that get bright enough for a plate and then nearly vanish: VSX, asked on the day and not copied here."""
    ask = {"-source": "B/vsx/vsx", "-out.max": 90000, "-out": "OID,Name,RAJ2000,DEJ2000,Type,max,n_max,f_min,min,n_min,Period", "max": "<13.5", "min": ">14", "V": "==0"}
    for base in (*VIZIER, NASA, SPARE):
        try:
            if base == NASA:
                nasa_edition()
                return chosen(nasa("max_mag < 13.5 AND min_mag > 14 AND variability_flag = 0", timeout=75))
            text = get(base, ask, timeout=75, tries=1).decode("utf-8", "replace")
            return known(edition(text) if base == SPARE else text)
        except (OSError, LookupError, http.client.HTTPException):
            if base == SPARE:
                raise


def edition_of(text: str) -> str:
    found = re.search(r"^#Title: Variable Star indeX, Version (\d{4}-\d\d-\d\d)", text, re.M)
    return found[1] if found else ""


def edition(text: str) -> str:
    """The same answer, if its VSX is not older than the one we checked. An old list would make a known star look new."""
    if edition_of(text) < SPARE_FROM:
        raise LookupError("the third copy of VizieR has an old VSX, or does not say which one it has")
    return text


def nasa_edition() -> str:
    """The day of the table of NASA, which only its page says."""
    found = re.search(r"last\s+updated\s+on\s+(\d{1,2})\s+([A-Z][a-z]+)\s+(\d{4})", re.sub(r"<[^>]*>", " ", get(NASA_PAGE, timeout=60).decode("utf-8", "replace")))
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    day = f"{found[3]}-{months.index(found[2]) + 1:02d}-{int(found[1]):02d}" if found and found[2] in months else ""
    if day < SPARE_FROM:
        raise LookupError("the copy of NASA has an old VSX, or does not say which one it has")
    return day


COLUMNS = {"OID": "source_number", "Name": "name", "RAJ2000": "ra", "DEJ2000": "dec", "Type": "variability_type", "max": "max_mag", "n_max": "max_mag_system",
           "f_min": "min_mag_type", "min": "min_mag", "n_min": "min_mag_system", "Period": "period"}


def nasa(where: str, timeout: float = 150) -> list[dict]:
    """Lines of VSX in the copy of NASA, with the names that VizieR gives to the columns. An answer that is short, cut or empty is an error."""
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "text/plain", "QUERY": f"SELECT {', '.join(COLUMNS.values())} FROM aavsovsx WHERE {where}"}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(NASA, body, {"User-Agent": AGENT}), timeout=timeout) as r:
            text = r.read().decode("utf-8", "replace")
    except http.client.HTTPException as e:
        raise OSError("the answer of the copy of NASA was cut") from e
    time.sleep(1)
    lines = text.splitlines()
    said = re.search(r"^Number of rows:\s*(\d+)\s*$", text, re.M)
    if not said or [c.strip() for c in lines[0].split("|")] != list(COLUMNS.values()):
        raise LookupError("the copy of NASA did not answer about VSX, or not to the end")
    rows = [[c.strip() for c in line.split("|")] for line in text.split("\n\n")[0].splitlines()[1:]]
    if not rows or len(rows) != int(said[1]) or any(len(r) != len(COLUMNS) or not r[0].isdigit() for r in rows):
        raise LookupError("the copy of NASA sent fewer stars than it says")
    rows = [{k: "" if v == "null" else v for k, v in zip(COLUMNS, r)} for r in rows]
    return [r | {"Type": r["Type"].replace("!", "|")} for r in rows]  # VSX writes a doubt between two kinds with a bar, and NASA changes it


def known(text: str) -> list[dict]:
    lines = [line.split("\t") for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if len(lines) < 4:
        raise LookupError("VizieR sent no variable stars")
    return chosen([{k: v.strip() for k, v in zip(lines[0], cells)} for cells in lines[3:]])


def chosen(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        family = next((name for name, form in FAMILIES if re.match(form, r["Type"])), None)
        if family and not r["f_min"] and float(r["min"]) - float(r["max"]) >= AMPLITUDE:
            out.append({"vsx": int(r["OID"]), "name": r["Name"], "ra": float(r["RAJ2000"]), "dec": float(r["DEJ2000"]), "type": r["Type"], "family": family,
                        "max": float(r["max"]), "min": float(r["min"]), "period": float(r["Period"]) if r["Period"] else None})
    return out


# ---------------------------------------------------------------- choosing the star

def apart(ra1, dec1, ra2, dec2) -> float:
    """Arcseconds between two near places."""
    return float(np.hypot(((ra1 - ra2 + 180) % 360 - 180) * np.cos(np.radians(dec1)), dec1 - dec2) * 3600)


def matched(seen: list[dict], stars: list[dict]) -> list[dict]:
    """The known variables among the alerts, each once."""
    rows: dict[int, list[dict]] = {}
    for s in stars:
        rows.setdefault(int(np.floor(s["dec"] * 20)), []).append(s)
    out = {}
    for a in seen:
        k = int(np.floor(a["dec"] * 20))
        for s in (s for j in (k - 1, k, k + 1) for s in rows.get(j, [])):
            if apart(a["ra"], a["dec"], s["ra"], s["dec"]) < SAME and s["vsx"] not in out:
                out[s["vsx"]] = s | {"oid": a["oid"]}
    return list(out.values())


def changed(points: list[dict], now: float, least: float = LEAST) -> dict | None:
    """The last alert of this week before `now`, and one of the same filter from 3 to 10 days before it, if the star really changed."""
    points = [p for p in points if p["mjd"] < now and p["err"] < SURE]
    best = None
    for band in "gri":
        mine = [p for p in points if p["band"] == band]
        last = next((p for p in reversed(mine) if p["photo"]), None)
        if not last or now - last["mjd"] > WEEK:
            continue
        past = [p for p in mine if 3 <= last["mjd"] - p["mjd"] <= 10]
        if not past:
            continue
        old = min(past, key=lambda p: abs(last["mjd"] - p["mjd"] - WEEK))
        step = last["mag"] - old["mag"]
        if abs(step) >= max(least, 5 * np.hypot(last["err"], old["err"])) and (not best or abs(step) > abs(best["step"])):
            best = {"last": last, "old": old, "step": step}
    return best


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def queue(stars: list[dict], told: list[dict], poor: list[str] = ()) -> list[dict]:
    """The order in which the stars are looked at: never one already told or without good plates, first the kinds not told lately, then those that change most."""
    names = {slug(t["star"]["name"]) for t in told} | {f.name for f in ARCHIVE.glob("*")} | {slug(p) for p in poor}
    lately = [t["star"]["family"] for t in told[-2:]]
    return sorted((s for s in stars if slug(s["name"]) not in names), key=lambda s: (lately.count(s["family"]), 2 * s["max"] - s["min"], s["vsx"]))


# ---------------------------------------------------------------- choosing the plates

def number(text: str) -> float:
    return float(text) if text and float(text) < 90 else np.nan


def entry(star: dict) -> dict:
    """The star in the catalogue of the plates: the nearest one, and only if it is the same. A neighbour would give the numbers of another star."""
    near = [e for e in api.catalog(star["ra"], star["dec"]) if int(e["num_matches"] or 0)]
    off = lambda e: apart(star["ra"], star["dec"], float(e["ra_deg"]), float(e["dec_deg"]))
    if not near or off(min(near, key=off)) > SAME:
        raise LookupError(f"{star['name']} is not in the catalogue of the plates")
    return min(near, key=off)


def pairs(rows: list[dict], star: dict) -> list[tuple[dict, dict]]:
    """Two plates of the same camera, one with the star and one, as deep, without it or with it ten times weaker."""
    shine, faint = {}, {}
    for r in rows:
        limit, mag = number(r["limiting_mag_local"]), number(r["magcal_magdep"])
        if not np.isfinite(limit):
            continue
        p = {"plate": f"{r['series']}{int(r['plate_number']):05d}", "solution": int(r["solution_number"]), "jd": float(r["date_jd"]), "limit": limit, "mag": None if np.isnan(mag) else mag,
             "series": r["series"], "size": float(r["fwhm_deg"] or 0) * 3600}
        if p["mag"] is None:
            faint.setdefault(r["series"], []).append(p)
        elif int(r["aflags"] or 0) & (curve.REJECT & ~curve.TOO_BRIGHT) == 0 and number(r["magcal_local_rms"]) < 1 and mag > star["max"] - 1:
            shine.setdefault(r["series"], []).append(p)
            faint.setdefault(r["series"], []).append(p)
    out = []
    for series, lit in shine.items():
        size = float(np.median([p["size"] for p in lit]))  # arcseconds of a star on this camera: small is sharp
        for a in sorted(lit, key=lambda p: p["mag"])[:12]:
            for b in faint[series]:
                dark = b["mag"] if b["mag"] is not None else b["limit"]
                if b["limit"] >= a["mag"] + STEP and dark >= a["mag"] + STEP and a["limit"] >= a["mag"] + 1 and abs(a["jd"] - b["jd"]) > 1:
                    # deep plates, sharp cameras, a big step, and not a lifetime between the two
                    worth = min(dark - a["mag"], 5) + 0.5 * min(a["limit"], b["limit"]) - size / 12 - abs(a["jd"] - b["jd"]) / 3650
                    out.append((worth, a, b))
    out.sort(key=lambda x: -x[0])
    best, used = [], set()
    for _, a, b in out:
        if a["plate"] not in used and b["plate"] not in used:
            best.append((a, b))
            used |= {a["plate"], b["plate"]}
    return best[:PAIRS]


def scan(plate: dict, star: dict) -> dict | None:
    """The plate around the star, tied to the catalogue, and how strong the star stands on it, in units of the noise."""
    from scipy import ndimage

    a = before.cutout(plate, star["ra"], star["dec"])
    move, tied, scatter = before.anchor(a, plate, star["ra"], star["dec"])
    if tied < 8 or scatter > 6:
        return None
    x, y = move + (before.BOX - 1) / 2
    half = VIEW * 60 / before.PIXEL / 2
    if min(x, y) < half or max(x, y) > before.BOX - half:
        return None
    return {"a": a, "x": float(x), "y": float(y)} | look(a, x, y)


def look(a: np.ndarray, x: float, y: float) -> dict:
    """What stands at a place of the plate: its strength in units of the noise around it, its width over its length, and the strongest thing beside it in the circle."""
    from scipy import ndimage

    soft = ndimage.gaussian_filter(a, 2)
    yy, xx = np.mgrid[: a.shape[0], : a.shape[1]]
    far = np.hypot(xx - x, yy - y)
    ring = soft[(far > 22) & (far < 70)]
    sky = np.median(ring)
    noise = max(1.4826 * np.median(np.abs(ring - sky)), 1e-9)
    top = soft[far < 5].max() - sky
    spots, _ = ndimage.label((soft - sky > 0.4 * top) & (far < 40))
    mine = spots == spots[np.where(far < 5, soft, -np.inf).argmax() // a.shape[1], np.where(far < 5, soft, -np.inf).argmax() % a.shape[1]]
    shape = 0.0
    if mine.sum() > 5:
        small, large = np.linalg.eigvalsh(np.cov(np.stack([xx[mine], yy[mine]])))
        shape = float(np.sqrt(max(small, 0) / large))
    return {"strong": float(top / noise), "round": shape, "near": float((soft[(far > 8) & (far < INSIDE / before.PIXEL / 2)].max() - sky) / noise)}


def plates(star: dict, clock: Clock) -> tuple[dict, dict] | None:
    """The bright plate and the faint one that show it best, with their pictures. None if no pair is good."""
    best, score = None, 0.0
    for lit, dim in pairs(api.lightcurve(entry(star)), star):
        if best and clock.left() < 60:
            break
        if clock.left() < 0:
            raise OSError("no time left")  # and not a star without plates
        a = scan(lit, star)
        if not a or a["strong"] < CLEAR or a["round"] < ROUND:
            continue
        b = scan(dim, star)
        if b and a["strong"] > RATIO * max(b["strong"], 1) and b["near"] < CLEAR and a["round"] * min(a["strong"], 40) > score:
            best, score = (lit | {"scan": a}, dim | {"scan": b}), a["round"] * min(a["strong"], 40)
    return best


# ---------------------------------------------------------------- the photos

def lens(field, small, ring):
    """The same photo twice: the field, and in the middle a circle with the star enlarged."""
    from PIL import Image, ImageDraw, ImageFilter

    field, small = field.convert("RGB"), small.convert("RGB").resize((2 * LENS, 2 * LENS), Image.BICUBIC)
    box = (WIDE // 2 - LENS, TALL // 2 - LENS)
    big = 3  # drawn large and made small, for a clean edge
    mask = Image.new("L", (2 * LENS * big,) * 2, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 2 * LENS * big - 1, 2 * LENS * big - 1), fill=255)
    mask = mask.resize((2 * LENS,) * 2, Image.LANCZOS)
    shade = Image.new("L", field.size, 0)
    ImageDraw.Draw(shade).ellipse((box[0] - 6, box[1], box[0] + 2 * LENS + 6, box[1] + 2 * LENS + 12), fill=120)
    field.paste((0, 0, 0), (0, 0), shade.filter(ImageFilter.GaussianBlur(12)))
    field.paste(small, box, mask)
    rim = Image.new("L", (WIDE * big, TALL * big), 0)
    ImageDraw.Draw(rim).ellipse([v * big for v in (box[0] - 2, box[1] - 2, box[0] + 2 * LENS + 2, box[1] + 2 * LENS + 2)], outline=255, width=6 * big)
    field.paste(ring, (0, 0), rim.resize(field.size, Image.LANCZOS))
    return field


def glass(s: dict):
    """A plate as it looks on a light table, with the star in the circle."""
    from PIL import Image
    from scipy import ndimage

    a = s["a"]
    sky = np.median(a)
    noise = 1.4826 * np.median(np.abs(a - sky))
    top = np.percentile(a, 99.9)
    a = ndimage.gaussian_filter(a, 0.7)  # the grain of the scan, and half the size of the file
    im = Image.fromarray(np.uint8(np.clip(236 - 226 * np.clip((a - sky - 0.6 * noise) / max(0.85 * (top - sky), 6 * noise), 0, 1) ** 0.8, 0, 255))[::-1])

    def cut(wide, tall, size):
        w, h, y = wide / before.PIXEL / 2, tall / before.PIXEL / 2, before.BOX - 1 - s["y"]
        return im.transform(size, Image.EXTENT, (s["x"] - w + 0.5, y - h + 0.5, s["x"] + w + 0.5, y + h + 0.5), Image.BICUBIC)

    return lens(cut(VIEW * 60, VIEW * 60 * TALL / WIDE, (WIDE, TALL)), cut(INSIDE, INSIDE, (2 * LENS,) * 2), (30, 24, 34))


def tonight(a: np.ndarray, field):
    """The photo of the alert in the circle, on an older colour photo of the same field."""
    from PIL import Image

    if np.mean(~np.isfinite(a)) > HOLES:
        raise ValueError("the photo of the alert has holes")
    a = np.where(np.isfinite(a), a, np.nanmedian(a))
    sky = np.median(a)
    noise = 1.4826 * np.median(np.abs(a - sky)) or 1
    t = np.arcsinh(np.clip((a - sky + 2.5 * noise) / (4 * noise), 0, None))
    t = np.clip(t / max(t.max(), 3), 0, 1)
    rgb = np.stack([12 + 243 * t**1.1, 14 + 234 * t**1.05, 30 + 210 * t**0.9], -1)
    return lens(field, Image.fromarray(np.uint8(np.clip(rgb, 0, 255))), (255, 244, 224))


def around(ra: float, dec: float):
    """An older colour photo of the field."""
    from PIL import Image

    body = get("https://alasky.cds.unistra.fr/hips-image-services/hips2fits", {"hips": FIELD[0], "ra": ra, "dec": dec, "fov": VIEW / 60, "width": WIDE, "height": TALL, "projection": "TAN", "coordsys": "icrs", "format": "jpg"})
    im = Image.open(io.BytesIO(body)).convert("RGB")
    grey = np.asarray(im.convert("L"))
    if grey.std() < 2 or np.mean(grey > 250) > 0.1:  # no photo there: all black, or white
        raise LookupError("no colour photo of the field")
    return im


def save(im, file: Path) -> None:
    for quality in (84, 74, 64, 52, 40, 28):
        im.save(file, "WEBP", quality=quality, method=6)
        if file.stat().st_size <= 118_000:
            return


# ---------------------------------------------------------------- the words

MONTHS = {"en": "January February March April May June July August September October November December".split(),
          "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()}


def said(day: dt.date, lang: str) -> str:
    month = MONTHS[lang][day.month - 1]
    return f"{day.day} {month} {day.year}" if lang == "en" else f"{day.day} de {month} de {day.year}"


def jd_day(jd: float) -> dt.date:
    return dt.date.fromordinal(int(jd - 1721424.5))


def mjd_day(mjd: float) -> dt.date:
    return dt.date(1858, 11, 17) + dt.timedelta(days=int(mjd))


def later(days: int) -> dict:
    n, en, pt = (days, "day", "dia") if days < 60 else (round(days / 30.44), "month", "mes") if days < 700 else (round(days / 365.25), "year", "ano")
    return {"en": f"{n} {en}{'s' * (n > 1)} later", "pt": f"{n} {pt}{('es' if pt == 'mes' else 's') if n > 1 else ''} depois".replace("1 mes ", "1 mês ")}


def times(step: float) -> str:
    """How many times the light, for a number of magnitudes."""
    much = 10 ** (0.4 * abs(step))
    return f"{much:.1f}" if much < 10 else f"{round(much, -1 if much < 1000 else -2):.0f}"


WHAT = {
    "mira": {"en": "It is an old red star that swells and shrinks, over and over.", "pt": "É uma estrela velha e vermelha, que incha e encolhe, sempre de novo."},
    "dwarf": {"en": "They are two stars very close together. One steals gas from the other, and now and then the gas lights up all at once.", "pt": "São duas estrelas muito juntas. Uma rouba gás da outra, e de vez em quando o gás se acende de uma vez."},
    "nova": {"en": "It is a nova: a small dead star that steals gas from its neighbour until the gas explodes. The star survives.", "pt": "É uma nova: uma pequena estrela morta que rouba gás da vizinha até o gás explodir. A estrela sobrevive."},
    "pair": {"en": "They are two stars, a red giant and a small hot one, and the gas between them lights up now and then.", "pt": "São duas estrelas, uma gigante vermelha e uma pequena e quente, e o gás entre elas se acende de vez em quando."},
    "soot": {"en": "It is a rare star that now and then covers itself with its own soot.", "pt": "É uma estrela rara, que de vez em quando se cobre com a própria fuligem."},
}
# The questions of each kind, with the answer that opens "How do we know?". Each one is asked once, in the archive or here. When a kind has none left, its stars are passed over; when no kind has, the archive gives the story.
ASKS = {
    "mira": [
        ({"en": "How big can a star get?", "pt": "De que tamanho uma estrela pode ficar?"}, {"en": "A star like this one can be so big that, in the place of our Sun, it would reach the Earth.", "pt": "Uma como esta pode ser tão grande que, no lugar do nosso Sol, chegaria até a Terra."}),
        ({"en": "Who painted this star red?", "pt": "Quem pintou esta estrela de vermelho?"}, {"en": "Old age did: it swelled and cooled, and a cooler star shines red.", "pt": "A velhice: ela inchou e esfriou, e estrela mais fria brilha vermelha."}),
        ({"en": "Could we live near this star?", "pt": "Dava para morar perto desta estrela?"}, {"en": "It would be hard: its light changes so much that no season would be like the last.", "pt": "Seria difícil: a luz dela muda tanto que nenhuma estação seria igual à outra."}),
    ],
    "dwarf": [
        ({"en": "Do stars steal?", "pt": "Estrela rouba?"}, {"en": "Some do, and this is one of them.", "pt": "Algumas roubam, e esta é uma delas."}),
        ({"en": "What happens when a star eats too much?", "pt": "O que acontece quando uma estrela come demais?"}, {"en": "It flashes.", "pt": "Ela dá um clarão."}),
    ],
    "nova": [({"en": "Can a dead star wake up?", "pt": "Uma estrela morta pode acordar?"}, {"en": "This one did.", "pt": "Esta acordou."})],
    "pair": [({"en": "Can a tiny star bother a giant one?", "pt": "Uma estrela pequenina pode incomodar uma gigante?"}, {"en": "Yes: the small one here takes gas from the giant.", "pt": "Pode: aqui a pequena tira gás da gigante."})],
    "soot": [({"en": "Can a star get dirty?", "pt": "Uma estrela pode ficar suja?"}, {"en": "Yes, with soot, like a chimney.", "pt": "Pode, de fuligem, como uma chaminé."})],
}


def unasked(family: str, told: list[dict]) -> int | None:
    """The first question of this kind that nobody saw yet."""
    seen = {t["ask"] for t in told if "ask" in t}
    for f in ARCHIVE.glob("*/story.json"):
        seen.add(json.loads(f.read_text("utf-8"))["question"]["en"])
    return next((i for i, (ask, _) in enumerate(ASKS[family]) if ask["en"] not in seen), None)


def words(choice: dict, archive: bool = False) -> dict:
    """story.json, from what was chosen. The same choice always gives the same words."""
    star, lit, dim, change = choice["star"], choice["lit"], choice["dim"], choice["change"]
    first, second = sorted((lit, dim), key=lambda p: p["jd"])
    days = [jd_day(first["jd"]), jd_day(second["jd"]), mjd_day(change["last"]["mjd"])]
    gap, way = later((days[1] - days[0]).days), "up" if change["step"] < 0 else "down"
    if first is lit:
        old = [{"en": "One night, this star shone strong.", "pt": "Numa noite, esta estrela brilhava forte."},
               {"en": f"{gap['en']}, there is almost nothing in the same place.", "pt": f"{gap['pt']}, quase nada no mesmo lugar."}]
    else:
        old = [{"en": "One night, there was almost nothing here.", "pt": "Numa noite, não havia quase nada aqui."},
               {"en": f"{gap['en']}, a star shines in the same place.", "pt": f"{gap['pt']}, uma estrela brilha no mesmo lugar."}]
    if star["period"] and re.search(r"(^|[+|/])E[ABW]?([+|/:]|$)", star["type"]):
        hours = star["period"] * 24
        way_past = {"en": f" One passes in front of the other every {hours:.1f} hours, so part of a change can be an eclipse.", "pt": f" Uma passa na frente da outra a cada {hours:.1f} horas, então parte da mudança pode ser um eclipse.".replace(".", ",", 1)}
    else:
        way_past = {"en": "", "pt": ""}
    month = {"en": f"In {MONTHS['en'][days[2].month - 1]} {days[2].year}", "pt": f"Em {MONTHS['pt'][days[2].month - 1]} de {days[2].year}"} if archive else {"en": "This week", "pt": "Nesta semana"}
    if star["family"] == "mira":  # slow: a few nights apart say where it is going
        is_, esta = ("was", "estava") if archive else ("is", "está")
        now = {"en": f"{month['en']}, it {is_} getting {'brighter' if way == 'up' else 'fainter'}.", "pt": f"{month['pt']}, ela {esta} ficando mais {'forte' if way == 'up' else 'fraca'}."}
    elif star["family"] == "dwarf" and abs(change["step"]) > 1.5:  # four times the light or more: a flare, or the end of one
        now = {"en": f"{month['en']}, it {'lit up' if way == 'up' else 'went out'} in a few days.", "pt": f"{month['pt']}, ela se {'acendeu' if way == 'up' else 'apagou'} em poucos dias."}
    else:  # these can change within a night
        now = {"en": f"{month['en']}, {'brighter' if way == 'up' else 'fainter'} than a few days before.", "pt": f"{month['pt']}, mais {'forte' if way == 'up' else 'fraca'} que poucos dias antes."}

    zoom = f"{2 * LENS / INSIDE * VIEW * 60 / WIDE:.0f}"

    def plate(p: dict, when: str, day: dt.date, phrase: dict) -> dict:
        here = {"en": "a strong black dot", "pt": "um ponto preto forte"} if p is lit else {"en": "almost nothing", "pt": "quase nada"}
        return {"when": when, "file": f"{when}.webp", "date": f"{day}", "phrase": phrase,
                "alt": {"en": f"An old glass plate, with the stars in black on white. A circle in the middle shows the place of the star {zoom} times larger: {here['en']}.",
                        "pt": f"Uma chapa de vidro antiga, com as estrelas em preto sobre branco. Um círculo no meio mostra o lugar da estrela {zoom} vezes maior: {here['pt']}."},
                "source": {"name": f"Harvard, DASCH, plate {p['plate']}", "url": "https://dasch.cfa.harvard.edu/", "credit": HARVARD}}

    def light(p: dict, lang: str) -> str:
        if p["mag"] is not None:
            return {"en": f"magnitude {p['mag']:.1f}", "pt": f"magnitude {dot(p['mag'])}"}[lang]
        return {"en": f"not seen, on a plate that reaches magnitude {p['limit']:.1f}", "pt": f"não aparece, numa chapa que chega à magnitude {dot(p['limit'])}"}[lang]

    dot = lambda x: f"{x:.1f}".replace(".", ",")
    cycle = {"en": f" The cycle takes about {star['period']:.0f} days." if star["period"] and star["family"] == "mira" else "", "pt": f" O ciclo leva cerca de {star['period']:.0f} dias." if star["period"] and star["family"] == "mira" else ""}
    seen, base = change["last"], change["old"]
    much = {"en": f"{times(change['step'])} times the light of before", "pt": f"{times(change['step']).replace('.', ',')} vezes a luz de antes"} if way == "up" else {
        "en": f"only {100 * 10 ** (-0.4 * change['step']):.0f}% of the light was left", "pt": f"sobrou só {100 * 10 ** (-0.4 * change['step']):.0f}% da luz"}
    none = choice["none"]
    colours = {"en": " The plates and the new camera see different colours of light, so their magnitudes should not be compared with each other.",
               "pt": " As chapas e a câmera nova enxergam cores de luz diferentes, então as magnitudes de uma não se comparam com as da outra."}
    if archive:
        chosen = {"en": "We picked this star from the known variable stars in the alerts of that month, and looked at the three photos before keeping them.",
                  "pt": "Escolhemos esta estrela entre as variáveis conhecidas nos alertas daquele mês, e olhamos as três fotos antes de guardar."}
    else:
        chosen = {"en": f"A program chose this star, among {choice['pool']} known variable stars in the latest alerts." + (f" It passed over {none} before this one, for want of two good Harvard plates that show a change." if none else ""),
                  "pt": f"Um programa escolheu esta estrela, entre {choice['pool']} variáveis conhecidas nos alertas mais recentes." + (f" Antes desta, ele passou por {none}, por falta de duas chapas boas de Harvard que mostrem a mudança." if none else "")}
    how = [
        {"en": f"The star is {star['name']}. {WHAT[star['family']]['en']}{cycle['en']}{way_past['en']} It was already known: VSX, the list of variable stars kept by the AAVSO, gives it from magnitude {star['max']:.1f} to {star['min']:.1f}. A smaller number is a brighter star, and 5 magnitudes are 100 times the light.",
         "pt": f"A estrela é {star['name']}. {WHAT[star['family']]['pt']}{cycle['pt']}{way_past['pt']} Ela já era conhecida: a VSX, a lista de estrelas variáveis mantida pela AAVSO, dá a ela da magnitude {dot(star['max'])} à {dot(star['min'])}. Número menor é estrela mais forte, e 5 magnitudes são 100 vezes a luz."},
        {"en": f"In all three photos, the circle shows the same place, the middle of the photo, about {zoom} times larger. The two old photos are glass plates from Harvard, taken with the same camera. On {said(days[0], 'en')}, plate {first['plate']}: {light(first, 'en')}. On {said(days[1], 'en')}, plate {second['plate']}: {light(second, 'en')}. The numbers are from DASCH, the project that scanned the plates.",
         "pt": f"Nas três fotos, o círculo mostra o mesmo lugar, o centro da foto, cerca de {zoom} vezes maior. As duas fotos antigas são chapas de vidro de Harvard, feitas com a mesma câmera. Em {said(days[0], 'pt')}, chapa {first['plate']}: {light(first, 'pt')}. Em {said(days[1], 'pt')}, chapa {second['plate']}: {light(second, 'pt')}. Os números são do DASCH, o projeto que digitalizou as chapas."},
        {"en": f"The circle of the last photo is from the ZTF camera, in California, on {said(days[2], 'en')}, from its public alerts through ALeRCE. Between {said(mjd_day(base['mjd']), 'en')} and that night the star went from magnitude {base['mag']:.1f} to {seen['mag']:.1f} in the same colour: {much['en']}. The stars around the circle are an older photo, the Digitized Sky Survey, made of plates from {FIELD[1]} to {FIELD[2]}.",
         "pt": f"O círculo da última foto é da câmera ZTF, na Califórnia, em {said(days[2], 'pt')}, tirado dos alertas públicos dela pelo ALeRCE. Entre {said(mjd_day(base['mjd']), 'pt')} e essa noite, a estrela foi da magnitude {dot(base['mag'])} à {dot(seen['mag'])} na mesma cor: {much['pt']}. As estrelas em volta do círculo são uma foto mais antiga, o Digitized Sky Survey, feita com chapas de {FIELD[1]} a {FIELD[2]}."},
        {k: chosen[k] + colours[k] for k in chosen},
    ]
    ask, answer = next((x for x in ASKS[star["family"]] if x[0]["en"] == choice["ask"]))
    how[0] = {k: f"{answer[k]} {how[0][k]}" for k in answer}
    photos = [plate(first, "before", days[0], old[0]), plate(second, "after", days[1], old[1]),
              {"when": "now", "file": "now.webp", "date": f"{days[2]}", "phrase": now,
               "alt": {"en": f"A night sky in colour, from {FIELD[1]} to {FIELD[2]}. A circle in the middle shows the star {zoom} times larger, as the white dot in the very middle, in a photo of {said(days[2], 'en')}.",
                       "pt": f"Um céu noturno em cores, de {FIELD[1]} a {FIELD[2]}. Um círculo no meio mostra a estrela {zoom} vezes maior, como o ponto branco bem no centro, numa foto de {said(days[2], 'pt')}."},
               "source": {"name": "ZTF, through ALeRCE. Around it, the Digitized Sky Survey", "url": f"https://alerce.online/object/{star['oid']}", "credit": f"{ZTF} {DSS} {CDS}"}}]
    return {"label": "story", "photos": photos, "question": ask, "how": how}


# ---------------------------------------------------------------- the day

def gather(since: float, clock: Clock) -> list[dict]:
    """The known variables in the latest alerts."""
    stars, seen, page, failed = variables(), [], 0, None
    while clock.left() > TIME * 0.55:  # the other half of the time is for the plates
        try:
            more = alert(CAMERA, "list", since=since, page=page)
        except OSError as e:  # one page of the list failed, and the others may answer
            more, failed = [], e
        if more is None:
            break
        seen += more
        page += 1
    if not seen and failed:
        raise failed
    if not seen:
        raise Nothing("no star in the alerts of this week")
    return matched(seen, stars)


def choose(pool: list[dict], told: list[dict], now: float, clock: Clock, poor: list[str]) -> dict:
    """The first star of the queue with a real change this week and two plates that show it. Writes in `poor` the ones without plates: the plates are old, and that does not change."""
    none, broken = 0, 0
    left = {family: unasked(family, told) for family in ASKS}
    if not any(left[s["family"]] is not None for s in pool):
        raise Nothing("every question about these stars was already asked")
    for star in queue([s for s in pool if left[s["family"]] is not None], told, poor):
        if clock.left() < 60:
            break
        try:
            change = changed(alert(CAMERA, "curve", star["oid"]), now, LEAST if star["family"] == "mira" else FAST)
            if not change:
                continue
            pair = plates(star, clock)
            if not pair:
                none += 1
                poor.append(star["name"])
                continue
            choice = {"star": star, "change": change, "lit": pair[0], "dim": pair[1], "pool": len(pool), "none": none,
                      "ask": ASKS[star["family"]][left[star["family"]]][0]["en"]}
            choice["photos"] = drawn(choice)
            return choice
        except LookupError:  # no entry in the catalogue of the plates, or no photo of the field
            none += 1
            poor.append(star["name"])
        except (OSError, ValueError) as e:  # this star did not answer, or its photo has holes
            broken += 1
            print(f"{star['name']}: {type(e).__name__} {e}")
    if broken > 3 and not none:
        raise OSError(f"{broken} stars did not answer")
    raise Nothing(f"none of {len(pool)} known variables gave three good photos")


def drawn(choice: dict) -> dict:
    star = choice["star"]
    first, second = sorted((choice["lit"], choice["dim"]), key=lambda p: p["jd"])
    now = tonight(alert(CAMERA, "photo", star["oid"], choice["change"]["last"]["photo"]), around(star["ra"], star["dec"]))
    return {"before": glass(first.get("scan") or scan(first, star)), "after": glass(second.get("scan") or scan(second, star)), "now": now}


def write(choice: dict, out: Path, day: str | None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for when, im in choice["photos"].items():
        save(im, out / f"{when}.webp")
    story = ({"day": day} if day else {}) | words(choice, archive=day is None)
    (out / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


def kept(choice: dict, day: str) -> dict:
    """What the state remembers: enough to tell the same story again."""
    plain = {k: v for k, v in choice.items() if k != "photos"}
    return {"day": day} | plain | {k: {a: b for a, b in choice[k].items() if a != "scan"} for k in ("lit", "dim")}


def remember(file: Path, rows: list) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(rows, ensure_ascii=False, indent=0) + "\n", "utf-8", newline="\n")


def run(day: str, state: Path, out: Path) -> str:
    api.AGENT, api.TRIES, api.WAIT, api.PAUSE = AGENT, 2, 40, 0.5
    clock = Clock(TIME)
    told, poor = (json.loads(f.read_text("utf-8")) if f.is_file() else [] for f in (state / "told.json", state / "poor.json"))
    again = next((t for t in told if t["day"] == day), None)
    if again:
        if "ask" not in again:  # told before the questions were kept: another question would not be the same story
            raise Nothing(f"{day} was already told, with a question that was not kept")
        choice = again | {"photos": drawn(again)}
    else:
        now = (dt.date.fromisoformat(day) - dt.date(1858, 11, 17)).days  # the alerts before this day, so the same day gives the same ones
        try:
            choice = choose(gather(now - WEEK, clock), [t for t in told if t["day"] < day], now, clock, poor)
        finally:
            remember(state / "poor.json", poor)
    write(choice, out, day)
    if not again:
        remember(state / "told.json", [*told, kept(choice, day)])
    return f"{choice['star']['name']}, {round(TIME - clock.left())} s"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--day", required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    try:
        print(run(a.day, a.state, a.out))
    except Nothing as e:
        print(f"Nothing new: {e}")
        return 3
    except Exception as e:  # the robot shows the last line
        print(f"It did not work: {type(e).__name__}, {e}".replace("\n", " "))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
