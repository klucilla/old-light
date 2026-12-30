"""The daily story of a supernova: its place on the ZTF night that has just opened, the star at its strongest, and the star now.

    uv run --locked python -X utf8 -m witness.daily --day 2026-12-29 --state <folder> --out <empty folder>

    uv run --locked python -X utf8 -m witness.daily --again 2026-10-30-sn2026abc --day 2026-12-29 --state <folder> --out <empty folder>

The contract with the robot is docs/daily.md. Was the star already there, before the first ZTF alert? That question is a search,
and its rule is hunts/daily-night.md: what passes is an automatic lead, not checked, and never more than that.
What was searched goes to search.json, also in --out, by the contract of docs/daily-search.md.
Ends with 0 (a story in --out), 3 (no story, and the last line says why) or 1 (it did not work, and the last line says why).
With --again, one lead is measured from zero, with every file asked again, and the numbers go to again.json. Then it ends with 0, also when
the lead falls (`passes` says it), or 1 when a site did not answer: that says nothing of the lead. --day and --state may be left out: they are
never read, because the night is in the name of the lead.
"""
import argparse
import csv
import datetime as dt
import gzip
import io
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

from . import hunt

AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
KEEP_OUT = {"SN2024jz"}  # by decision of the owner, until the photometry service of ZTF confirms it
TIME = 480  # seconds. The robot stops everything at 720
BACK = 7  # nights: when the newest one is shut or already searched, the newest of these that is still to be searched
WAIT, WHOLE = 60, 14  # days between a photo and its opening, and the hour, UTC, when the last one of a night has opened
CUT, ALONE, QUIET = 5.0, 10.0, 3.0  # the rule: two photos, one photo alone, and "not there"
LATE, EACH, ALL, YEAR = 30, 6, 60, 12  # days to the first alert, photos of one place, photos of the day, photos of the year before
QUADRANT = 0.86 / 2  # degrees: half of the side of one piece of the camera
OLD, APART = 20, 3  # days: when the last ZTF photo is too old to be "now", and the least between the last two photos
FAINTEST, CLEAR = 18.7, 8.0  # the star at its strongest: magnitude, and times the noise of the picture
ROUGH = 2.0  # a first photo with this many times the noise of the three shows only noise
WIDE, TALL, VIEW, STEP = 900, 560, 63, 1.012  # pixels of the picture, then pixels of a ZTF alert photo and arcseconds in each
PATIENCE = {"timeout": 30, "turns": 2}  # for one small file of IRSA. When a disk of theirs is out, the file hangs, so the wait is short. The queue, witness/search.py, waits longer
BANDS = {1: "g", 2: "r", 3: "i"}

ZTF = "Based on observations obtained with the Samuel Oschin Telescope 48-inch and the 60-inch Telescope at the Palomar Observatory as part of the Zwicky Transient Facility project. ZTF is supported by the National Science Foundation under Grants No. AST-1440341 and AST-2034437 and a collaboration including current partners Caltech, IPAC, the Oskar Klein Center at Stockholm University, the University of Maryland, University of California, Berkeley, the University of Wisconsin at Milwaukee, University of Warwick, Ruhr University, Cornell University, Northwestern University and Drexel University. Operations are conducted by COO, IPAC, and UW."
RUBIN = "NSF-DOE Vera C. Rubin Observatory, public alerts, through the ALeRCE broker."


class Nothing(Exception):
    """Everything answered, and there is no story. The text is one sentence that a visitor could read."""


class Clock:
    def __init__(self, seconds: float):
        self.end = time.monotonic() + seconds

    def left(self) -> float:
        return self.end - time.monotonic()


# ---------------------------------------------------------------- asking: one question at a time in each site, and a pause

def get(url: str, params: dict | list | None = None, timeout: float = 90, turns: int = 3) -> bytes | None:
    """None when there is no such file."""
    if params:
        url += "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    for turn in range(turns):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=timeout) as r:
                body = r.read(40_000_000)
            time.sleep(0.4)
            return body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code not in (429, 500, 502, 503, 504) or turn == turns - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if turn == turns - 1:
                raise
        time.sleep(8 * (turn + 1))


def table(url: str, params: dict, first: str) -> list[dict]:
    text = (get(url, params, timeout=150) or b"").decode().strip()
    if first not in text.split("\n")[0]:
        raise ValueError(f"{urllib.parse.urlparse(url).netloc} answered: {text[:100]}")
    return list(csv.DictReader(io.StringIO(text)))


def unpacked(body: bytes) -> bytes:
    return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body


def alert(camera: str, what: str, **of):
    """The only door to the alerts, through ALeRCE. A new camera is a new branch here. `what` is one of:

    curve   what the alerts say of the star at `ra`, `dec` (and `oid`, when we know it): dicts with mjd, band, mag, photo, zp
    public  the measurements that came with the alerts, for photos that raised none: dicts with mjd and snr
    photo   the photo `photo` of the star `oid`: VIEW by VIEW dots with the north up and the east to the left, and how many of them are real
    """
    if camera == "ztf":
        if what in ("curve", "public"):
            answer = json.loads(get(f"https://api.alerce.online/v2/lightcurve/lightcurve/{of['oid']}", {"survey_id": "ztf"}) or b"{}")
            measured = [r for r in answer.get("forced_photometry", []) if 0 < r["e_mag"] < 50]
            if what == "public":
                return [{"mjd": r["mjd"], "snr": 1.0857 / r["e_mag"] * (1 if str(r["isdiffpos"]) in ("1", "t") else -1)} for r in measured]
            scale = {r["pid"]: r["extra_fields"].get("magzpsci") for r in measured}
            return sorted(({"mjd": r["mjd"], "band": BANDS[r["fid"]], "mag": r["mag"], "photo": r["candid"], "oid": of["oid"], "zp": scale.get(r["pid"])}
                           for r in answer.get("detections", []) if r["has_stamp"] and str(r["isdiffpos"]) in ("1", "t")), key=lambda r: r["mjd"])
        a = opened(get("https://avro.alerce.online/get_stamp", {"oid": of["oid"], "candid": of["photo"], "type": "science", "format": "fits"}))[0]
        whole = np.full((VIEW, VIEW), np.nan)
        whole[: a.shape[0], : a.shape[1]] = a[:VIEW, :VIEW]
        return whole
    if camera == "rubin":
        base = "https://api-lsst.alerce.online/"
        if what == "curve":
            near = json.loads(get(base + "lightcurve_api/conesearch/objects_by_coordinates", {"ra": of["ra"], "dec": of["dec"], "radius": 2, "neighbors": 9}) or b"[]")
            near = [o for o in near if o["survey_id"] == "lsst" and arcsec(o["ra"], o["dec"], of["ra"], of["dec"]) < 1]
            if not near:
                return []
            oid = min(near, key=lambda o: arcsec(o["ra"], o["dec"], of["ra"], of["dec"]))["objectId"]
            rows = json.loads(get(base + "lightcurve_api/detections", {"survey_id": "lsst", "oid": oid}) or b"[]")
            return sorted(({"mjd": r["mjd"], "band": r["band_map"][str(r["band"])], "mag": 31.4 - 2.5 * math.log10(r["psfFlux"]), "photo": str(r["measurement_id"]), "oid": oid, "zp": None}
                           for r in rows if r["has_stamp"] and r["psfFlux"] > 0), key=lambda r: r["mjd"])
        if what == "public":
            return []
        a, head = opened(get(base + "stamps_api/stamp", {"oid": of["oid"], "measurement_id": of["photo"], "stamp_type": "cutoutScience", "file_format": "fits", "survey_id": "lsst"}))
        return north_up(a, head, of["ra"], of["dec"], 0.2, min(a.shape))
    raise ValueError(f"no camera called {camera}")


def opened(body: bytes | None) -> tuple[np.ndarray, fits.Header]:
    if not body:
        raise ValueError("the photo of an alert is missing")
    with fits.open(io.BytesIO(unpacked(body)), ignore_missing_simple=True) as f:
        hdu = next(h for h in f if h.data is not None)
        return hdu.data.astype(float), hdu.header


def north_up(a: np.ndarray, head: fits.Header, ra: float, dec: float, step: float, size: int) -> np.ndarray:
    """The photo turned so that the north is up and the east to the left, centred on the place."""
    from scipy.ndimage import map_coordinates

    k = (np.arange(size) - (size - 1) / 2) * step / 3600
    x, y = WCS(head).celestial.all_world2pix(ra - k[None, :] / math.cos(math.radians(dec)) + 0 * k[:, None], dec - k[:, None] + 0 * k[None, :], 0)
    bad = ~np.isfinite(a) | (a < -9000)
    out = map_coordinates(np.where(bad, np.nanmedian(a[~bad]), a), [y, x], order=3, mode="constant", cval=np.nan)
    out[map_coordinates(bad.astype(float), [y, x], order=1, mode="constant", cval=1) > 0.3] = np.nan
    return out


# ---------------------------------------------------------------- the night, and who exploded after it

def arcsec(ra1: float, dec1: float, ra2: float, dec2: float) -> float:
    return math.hypot((ra1 - ra2) * math.cos(math.radians(dec1)), dec1 - dec2) * 3600


def mjd_of(day: dt.date) -> int:
    return (day - dt.date(1858, 11, 17)).days


def day_of(mjd: float) -> dt.date:
    return dt.date(1858, 11, 17) + dt.timedelta(days=int(mjd))


def newest(day: dt.date, now: dt.datetime) -> dt.date:
    """The last night that is open from the first photo to the last, on that day."""
    return day - dt.timedelta(days=WAIT + (now.date() <= day and now.hour < WHOLE))


def pieces(night: dt.date) -> list[dict]:
    """Every piece of every public photo of the night, from IRSA: one question."""
    first = mjd_of(night) + 2400000.5
    return table("https://irsa.ipac.caltech.edu/TAP/sync", {
        "FORMAT": "csv",
        "QUERY": "select pid, expid, obsjd, exptime, filefracday, field, filtercode, ccdid, imgtypecode, qid, seeing, ra, dec from ztf.ztf_current_meta_sci "
                 f"where ipac_gid = 1 and obsjd >= {first} and obsjd < {first + 0.65}"}, "pid")


def worked(night: dt.date) -> bool:
    """Did ZTF send any alert that night? If it did and IRSA has no photo, the photos are late, and the dome was not shut."""
    start = mjd_of(night)
    answer = json.loads(get("https://api.alerce.online/ztf/v1/objects/", [("firstmjd", start), ("firstmjd", start + 0.65), ("page_size", 1), ("count", "false")]) or b"")
    return bool(answer["items"])


def degrees(text: str) -> float:
    a, b, c = text.split(":")
    return (abs(float(a)) + float(b) / 60 + float(c) / 3600) * (-1 if a.startswith("-") else 1)


def supernovas(night: dt.date) -> list[dict]:
    """The supernovas of the Bright Transient Survey with a peak from that night on."""
    rows = table("https://sites.astro.caltech.edu/ztf/bts/explorer.php", {"f": "s", "subsample": "sn", "classstring": "", "startpeakdate": f"{night:%Y-%m-%d}", "format": "csv"}, "IAUID")
    return [{"name": r["IAUID"], "oid": r["ZTFID"], "ra": degrees(r["RA"]) * 15, "dec": degrees(r["Dec"]), "type": r["type"], "peak": float(r["peakmag"].strip("<>") or 99),
             "z": float(r["redshift"]) if re.fullmatch(r"\d*\.\d+", r["redshift"]) else None} for r in rows if r["ZTFID"].startswith("ZTF")]


def inside(p: dict, ra: float, dec: float) -> bool:
    """Is the place in this piece of the photo? Not in the gaps between them."""
    ra0, dec0 = float(p["ra"]), float(p["dec"])
    if abs(dec - dec0) > 1:
        return False
    a, d, d0 = math.radians(ra - ra0), math.radians(dec), math.radians(dec0)
    z = math.sin(d) * math.sin(d0) + math.cos(d) * math.cos(d0) * math.cos(a)
    if z < 0.5:
        return False
    return max(abs(math.cos(d) * math.sin(a) / z), abs((math.sin(d) * math.cos(d0) - math.cos(d) * math.sin(d0) * math.cos(a)) / z)) < math.radians(QUADRANT)


def later(known: list[dict], shot: list[dict]) -> list[dict]:
    """The supernovas photographed that night whose first ZTF alert came after its last photo, with their photos. The earliest first."""
    end = max(float(p["obsjd"]) for p in shot) - 2400000.5
    found = []
    for s in known:
        mine = [p for p in shot if inside(p, s["ra"], s["dec"])]
        if mine and s["name"] not in KEEP_OUT:
            found.append(s | {"photos": sorted(mine, key=lambda p: float(p["obsjd"]))})
    first = {}
    for i in range(0, len(found), 50):
        answer = json.loads(get("https://api.alerce.online/ztf/v1/objects", [*(("oid", s["oid"]) for s in found[i:i + 50]), ("page_size", 100), ("count", "false")]) or b"{}")
        first |= {o["oid"]: o for o in answer.get("items", [])}
    out = []
    for s in found:
        o = first.get(s["oid"])
        if o and o["firstmjd"] > end:
            out.append(s | {"first": o["firstmjd"], "ra": o["meanra"], "dec": o["meandec"], "days": o["firstmjd"] - end})
    return sorted(out, key=lambda s: (s["first"], s["oid"]))


# ---------------------------------------------------------------- the search: hunts/daily-night.md

def gently(url: str) -> bytes | None:
    """One small file from IRSA."""
    try:
        return get(url, **PATIENCE)
    except OSError as e:
        raise hunt.NoAnswer(f"IRSA did not give a photo ({type(e).__name__})") from None


def awake(places: list[dict]) -> bool:
    """Does IRSA give the photos of this night today? Three tiny pieces, because each night is on a disk of its own, and a disk can be out."""
    for s in places[:3]:
        try:
            get(f"{hunt.address(s['photos'][0])}_sciimg.fits?center={s['ra']:.6f},{s['dec']:.6f}&size=0.3arcmin&gzip=false", timeout=12, turns=1)
            return True
        except OSError:
            continue
    return not places


def spread(rows: list, most: int) -> list:
    return rows if len(rows) <= most else [rows[i] for i in np.linspace(0, len(rows) - 1, most).round().astype(int)]


def measured(s: dict, photos: list[dict], window: str, night: float) -> list[dict]:
    return [hunt.one(s["name"], window, p, s["ra"], s["dec"], night, gently) for p in photos]


def snr(r: dict) -> float:
    return float(r["flux"]) / float(r["noise"])


def passes(signals: list[float]) -> bool:
    """Step 1: two different photos at the cut, or one alone that is much stronger."""
    return sum(x >= CUT for x in signals) >= 2 or any(x >= ALONE for x in signals)


def judge(rows: list[dict], before: list[dict]) -> tuple[bool, list[dict]]:
    """Step 2: does it still pass with the zero level of its own filter, and the restlessness of the same place, a year before?"""
    usable = [r for r in before if r["status"] == "ok"]
    if len(usable) < 3:
        return False, []
    signals = hunt.signals([dict(r) for r in usable] + [dict(r) for r in rows if r["status"] == "ok"])
    held = [r for r in hunt.hits(signals, "hunt", CUT) if r["zero"]]
    return passes([r["snr"] for r in held]), held


def answer(s: dict, night: dt.date, seen: dict | None = None) -> dict:
    """What the photos of the night say of one place: `lead`, `not there`, `unclear` or `no usable photo`. `seen` takes the photos, for `facts`."""
    seen = {} if seen is None else seen
    start = mjd_of(night)
    rows = measured(s, spread(s["photos"], EACH), "hunt", start)
    good = seen["night"] = [r for r in rows if r["status"] == "ok"]
    line = {"night": f"{night}", "name": s["name"], "oid": s["oid"], "days": round(s["days"], 2), "photos": len(rows), "usable": len(good), "signals": [round(snr(r), 1) for r in good], "why": ""}
    if not good:
        return line | {"answer": "no usable photo"}
    if all(snr(r) < QUIET for r in good):
        return line | {"answer": "not there"}
    line["answer"] = "unclear"
    if not passes([snr(r) for r in good if float(r["away"]) <= hunt.NEAR]):
        return line | {"why": "between 3 and the cut"}
    spots = {(r["field"], r["ccd"], r["q"]) for r in good}
    old = [p for p in hunt_list(s, start) if (p["field"], p["ccdid"], p["qid"]) in spots]
    seen["before"] = measured(s, spread(old, YEAR), "A", start)
    held, hits = judge(good, seen["before"])
    if not held:
        return line | {"why": "it falls with the photos of the year before"}
    again = {r["pid"]: r for r in measured(s, [p for p in s["photos"] if p["pid"] in {h["pid"] for h in hits}], "hunt", start)}
    if any(again[h["pid"]].get("sum") != h["sum"] or again[h["pid"]].get("flux") != h["flux"] for h in hits):
        return line | {"why": "the second measurement is not the same"}
    if len(hits) == 1 and hunt.asteroids(s["ra"], s["dec"], float(hits[0]["mjd"])):
        return line | {"why": "a known asteroid passed there"}
    if any(start <= m["mjd"] < start + 0.65 and m["snr"] >= CUT for m in alert("ztf", "public", oid=s["oid"])):
        return line | {"why": "already public in the ZTF alerts"}
    return line | {"answer": "lead", "ra": round(s["ra"], 6), "dec": round(s["dec"], 6), "hits": [as_hit(h) for h in hits]}


def as_hit(h: dict) -> dict:
    return {"exposure": h["exposure"], "pid": h["pid"], "mjd": float(h["mjd"]), "band": h["band"][-1], "snr": round(h["snr"], 1), "mag": round(hunt.ZERO - 2.5 * math.log10(float(h["flux"])), 2)}


def hunt_list(s: dict, start: float) -> list[dict]:
    """The photos of that place from 395 to 365 days before the night."""
    a, b = (start + d + 2400000.5 for d in hunt.WINDOWS["A"])
    rows = table("https://irsa.ipac.caltech.edu/ibe/search/ztf/products/sci", {
        "POS": f"{s['ra']},{s['dec']}", "ct": "csv", "WHERE": f"obsjd>{a:.5f} AND obsjd<{b:.5f}", "COLUMNS": "pid,expid,obsjd,exptime,filefracday,field,filtercode,ccdid,imgtypecode,qid,seeing"}, "pid")
    return sorted(rows, key=lambda r: float(r["obsjd"]))


def search(places: list[dict], night: dt.date, clock: Clock) -> list[dict]:
    """Every place that the rule covers, until the photos or the time of the day are over."""
    out, used, silent = [], 0, 0
    for s in places:
        if s["days"] > LATE:
            continue
        n = min(len(s["photos"]), EACH)
        if used + n > ALL or clock.left() < 150:
            out.append({"night": f"{night}", "name": s["name"], "oid": s["oid"], "days": round(s["days"], 2), "photos": 0, "usable": 0, "signals": [], "why": "no room today", "answer": "not searched"})
            continue
        used += n
        try:
            out.append(answer(s, night))
            silent = 0
        except hunt.NoAnswer as e:  # not the same as a bad photo
            silent += 1
            if silent == 3:
                raise
            out.append({"night": f"{night}", "name": s["name"], "oid": s["oid"], "days": round(s["days"], 2), "photos": n, "usable": 0, "signals": [], "why": f"{e}", "answer": "no answer"})
    return out


# ---------------------------------------------------------------- what was searched: docs/daily-search.md

RULE = "modules/witness/hunts/daily-night.md"
OF = {"en": "places where a star exploded", "pt": "lugares onde uma estrela explodiu"}
MOST_LEADS = 5  # more than this in one day means that something broke
LOOKED = ("lead", "not there", "unclear")
LEFT = {"no usable photo": "the photos of that night can't be used", "no answer": "the archive of the photos did not answer", "not searched": "the limit of photos or of time of one day was reached"}


def lead_id(line: dict) -> str:
    return f"{line['night']}-{re.sub('[^a-z0-9]', '', line['name'].lower())}"


def numbers(line: dict) -> dict:
    """What a lead says in numbers. The second measurement uses the same names."""
    hits = line.get("hits", [])
    best = max(hits, key=lambda h: h["snr"], default=None)
    return {"signal": best["snr"] if best else max(line["signals"], default=None), "magnitude": best["mag"] if best else None, "photos": len(hits), "days_before_first_alert": line["days"]}


def places_to_check(line: dict) -> list[str]:
    return [f"https://alerce.online/object/{line['oid']}", f"https://www.wis-tns.org/object/{line['name'].removeprefix('SN')}"]


def called(line: dict) -> list[str]:
    """How a paper may write the name of the star."""
    short = line["name"].removeprefix("SN")
    return [f"SN {short}", short, line["oid"]]


def as_lead(line: dict) -> dict:
    n = math.ceil(line["days"])
    return {"id": lead_id(line), "numbers": numbers(line), "links": places_to_check(line),
            "what": {"en": f"A program saw light at the place of a star that exploded, {days(n, 'en')} before the first ZTF alert about it.",
                     "pt": f"Um programa viu luz no lugar de uma estrela que explodiu, {days(n, 'pt')} antes do primeiro alerta do ZTF sobre ela."}}


def facts(night: list[dict], before: list[dict]) -> list[dict]:
    """What the program knows of the photos of a lead and would help someone to doubt it: only what was measured, and no verdict. `night` has the usable photos."""
    out: list[dict] = []

    def say(name: str, value: float, unit: str, r: dict | None = None) -> None:
        out.append({"name": name, "value": value, "unit": unit, "source": f"ZTF exposure {r['exposure']}, measured by witness/hunt.py" if r else "counted by witness/daily.py"})

    night, usable = sorted(night, key=lambda r: float(r["mjd"])), sorted((r for r in before if r["status"] == "ok"), key=lambda r: float(r["mjd"]))
    say("usable photos of the night", len(night), "photos")
    for k, r in enumerate(night, 1):
        which = f"photo {k} of the night, filter {r['band'][-1]}"
        say(f"{which}: time after photo 1", round((float(r["mjd"]) - float(night[0]["mjd"])) * 1440, 1), "minutes", r)
        say(f"{which}: light at the place of the star, minus an older photo of it", round(snr(r), 1), "times the noise", r)
        say(f"{which}: from the place of the star to the nearest peak of light, looking up to 3 arcseconds away", float(r["away"]), "arcseconds", r)
        say(f"{which}: faintest star it could show at {CUT:.0f} times the noise", round(hunt.ZERO - 2.5 * math.log10(CUT * float(r["noise"])), 1), "magnitude", r)
        if r.get("seeing"):
            say(f"{which}: width of a star, blurred by the air", round(float(r["seeing"]), 1), "arcseconds", r)
        if r.get("spots"):
            say(f"{which}: strongest light in {hunt.SPOTS} random spots, 8 to 40 arcseconds from the place", max(x for x, _ in json.loads(r["spots"])), "times the noise", r)
    say("usable photos of the same place, from 395 to 365 days before the night", len(usable), "photos")
    for k, r in enumerate(usable, 1):
        which = f"a year before, photo {k}, filter {r['band'][-1]}"
        say(f"{which}: light at the place of the star, minus an older photo of it", round(snr(r), 1), "times the noise", r)
        say(f"{which}: from the place of the star to the nearest peak of light, looking up to 3 arcseconds away", float(r["away"]), "arcseconds", r)
    return out


def report(entry: dict | None, night: dt.date | str, leads: list[dict]) -> dict:
    """search.json, from what the state keeps of one night. A star that was already a lead does not come back."""
    rows = entry.get("rows", []) if entry else []
    known = {x["name"] for x in leads if x["night"] < f"{night}"}
    new = [x for x in leads if x["night"] == f"{night}" and x["name"] not in known]
    if len(new) > MOST_LEADS:
        raise ValueError(f"{len(new)} leads in one night: something broke")
    left = [{"n": n, "why": why} for answer, why in LEFT.items() if (n := sum(x["answer"] == answer for x in rows))]
    if n := entry and entry.get("too_late"):
        left.append({"n": n, "why": f"noticed more than {LATE} days after that night"})
    return {"looked": sum(x["answer"] in LOOKED for x in rows), "of": OF, "rule": RULE, "data": f"{night}", "left_out": left,
            "leads": [as_lead(x) for x in new]}


def leave(out: Path, name: str, what: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / name).write_text(json.dumps(what, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


def once_more(lead: str, out: Path) -> str:
    """One lead, from zero: the list, the night, the place, the photos and the year before are all asked again. Nothing comes from the state."""
    if not re.fullmatch(r"\d{4}-\d\d-\d\d-sn\d{4}[a-z]+", lead):
        raise ValueError(f"{lead} is not the name of a lead")
    night, name = dt.date.fromisoformat(lead[:10]), lead[11:]
    places = later([s for s in supernovas(night) if s["name"].lower() == name], pieces(night))  # only this star is asked for
    if not places:
        raise ValueError(f"{name} is no longer among the supernovas that ZTF noticed after the night of {night}")
    seen: dict = {}
    line = answer(places[0], night, seen)
    leave(out, "again.json", {"id": lead, "passes": line["answer"] == "lead", "answer": line["answer"], "why": line["why"], "numbers": numbers(line), "hits": line.get("hits", []), "about": called(line), "data": facts(seen["night"], seen.get("before", [])), "rule": RULE})
    return f"{lead}: {line['answer']}{', ' if line['why'] else ''}{line['why']}"


# ---------------------------------------------------------------- the three photos

def nights(curve: list[dict], bands: str) -> list[dict[str, dict]]:
    """For each night with an alert photo in all these filters, the last one of each."""
    out: dict[int, dict] = {}
    for r in curve:
        out.setdefault(int(r["mjd"]), {})[r["band"]] = r
    return [n for _, n in sorted(out.items()) if all(b in n for b in bands)]


def moments(curve: list[dict], bands: str, start: float) -> tuple[dict, dict] | None:
    """The night when the star was at its strongest, and the last one. If it still gets brighter, the first one and the last one."""
    found = [n for n in nights(curve, bands) if min(r["mjd"] for r in n.values()) > start]
    if len(found) < 2:
        return None
    light = lambda n: min(n[b]["mag"] for b in bands)  # noqa: E731
    last, top = found[-1], min(found, key=light)
    when = lambda n: max(n[b]["mjd"] for b in bands)  # noqa: E731
    if when(last) - when(top) < APART:
        top = next((n for n in found if light(n) < FAINTEST), found[0])
    return (top, last) if when(last) - when(top) >= APART else None


def filters(photos: list[dict], curve: list[dict], start: float) -> list[str]:
    """In which colours all three moments exist: two together make a picture in colour."""
    have = {p["filtercode"][-1] for p in photos}
    return [b for b in ("gr", "r", "g", "i") if set(b) <= have and moments(curve, b, start)]


def tonight(s: dict, p: dict) -> tuple[np.ndarray, float]:
    """The place on one photo of the night that opened, the size of an alert photo, from IRSA."""
    body = gently(f"{hunt.address(p)}_sciimg.fits?center={s['ra']:.6f},{s['dec']:.6f}&size=1.6arcmin&gzip=false")
    a, head = opened(body)
    return north_up(a, head, s["ra"], s["dec"], STEP, VIEW), float(head.get("MAGZP", 26.2))


def level(a: np.ndarray, zp: float | None) -> np.ndarray:
    """Without the brightness of the sky, and on one scale for all the photos."""
    if np.mean(~np.isfinite(a)) > 0.03:
        raise ValueError("a photo has a hole")
    a = np.where(np.isfinite(a), a, np.nanmedian(a))
    return (a - np.percentile(a, 30)) * 10 ** (0.4 * (25 - (zp or 26.2)))


def grain(a: np.ndarray) -> float:
    """The noise from one dot to the next, which galaxies do not change."""
    return float(1.4826 * np.median(np.abs(np.diff(a, axis=1))) / math.sqrt(2)) or 1.0


def between(a: np.ndarray) -> float:
    """The light between the four marks, which is what the eye compares."""
    j, i = np.mgrid[: a.shape[0], : a.shape[1]]
    return float(np.mean(a[np.hypot(i - (a.shape[1] - 1) / 2, j - (a.shape[0] - 1) / 2) < 46 * VIEW / WIDE]))


def strong(a: np.ndarray) -> float:
    """How much the middle stands out of what is around it, in units of the noise."""
    j, i = np.mgrid[: a.shape[0], : a.shape[1]]
    r = np.hypot(i - (a.shape[1] - 1) / 2, j - (a.shape[0] - 1) / 2)
    return float((np.median(a[r < 1.6]) - np.median(a[(r > 5) & (r < 8)])) / grain(a))


def picture(moment: dict[str, np.ndarray], noise: dict[str, float], top: float):
    """One photo, in colour when there are two filters. The three photos of a story use the same `noise` and `top`, so a brighter dot is more light."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter, map_coordinates

    x = (np.arange(WIDE) - (WIDE - 1) / 2) * VIEW / WIDE + (VIEW - 1) / 2
    y = (np.arange(TALL) - (TALL - 1) / 2) * VIEW / WIDE + (VIEW - 1) / 2
    big = {b: map_coordinates(gaussian_filter(a, 0.75), np.meshgrid(y, x, indexing="ij"), order=3, mode="nearest") / noise[b] for b, a in moment.items()}
    if len(big) == 2:
        g, r = big["g"], big["r"]
        rgb = np.stack([r, (r + g) / 2, g * 1.15], -1)
    else:
        only = next(iter(big.values()))
        rgb = np.stack([only * 1.05, only, only * 0.88], -1)  # one filter: nearly grey, a little warm
    mean = np.maximum(rgb.mean(-1), 1e-6)
    t = np.clip(np.arcsinh(np.maximum(mean - 0.6, 0) / 3) / math.asinh(top / 3), 0, 1.15)
    out = rgb / mean[..., None] * t[..., None]
    out = np.clip(out, 0, 1) * 255 * np.array([1, 0.99, 0.97]) + np.array([9, 11, 22]) * (1 - np.clip(t, 0, 1))[..., None]
    im = Image.fromarray(np.uint8(np.clip(out, 0, 255)))
    mark, cx, cy = ImageDraw.Draw(im, "RGBA"), WIDE // 2, TALL // 2
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # four short marks around the place, the same in the three
        mark.line((cx + 46 * dx, cy + 46 * dy, cx + 74 * dx, cy + 74 * dy), fill=(255, 236, 190, 190), width=3)
    return im


def circle(im, a: np.ndarray):
    """A Rubin photo is only a few arcseconds wide: it goes enlarged in a circle, over the last ZTF photo of the place."""
    from PIL import Image, ImageDraw

    a = np.where(np.isfinite(a), a, np.nanmedian(a))
    t = np.arcsinh(np.clip((a - np.percentile(a, 20)) / (3 * grain(a)), 0, None))
    size = 300
    small = Image.fromarray(np.uint8(255 * np.clip(t / max(t.max(), 2), 0, 1))).convert("RGB").resize((size, size), Image.BICUBIC)
    mask = Image.new("L", (size * 3,) * 2, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 3 - 1, size * 3 - 1), fill=255)
    im.paste(small, ((WIDE - size) // 2, (TALL - size) // 2), mask.resize((size, size), Image.LANCZOS))
    ImageDraw.Draw(im).ellipse(((WIDE - size) // 2, (TALL - size) // 2, (WIDE + size) // 2, (TALL + size) // 2), outline=(255, 244, 224), width=4)
    return im


def drawn(choice: dict) -> tuple[dict, float]:
    """The three pictures of a choice, and how good they are to look at. The same choice always gives the same ones."""
    from scipy.ndimage import gaussian_filter

    s, bands = choice["star"], choice["bands"]
    raw = {"before": {b: tonight(s, choice["before"][b]) for b in bands}}
    for when in ("after", "now"):
        raw[when] = {b: (alert("ztf", "photo", oid=s["oid"], photo=choice[when][b]["photo"]), choice[when][b]["zp"]) for b in bands}
    flat = {when: {b: level(a, zp) for b, (a, zp) in m.items()} for when, m in raw.items()}
    noise = {b: float(np.median([grain(m[b]) for m in flat.values()])) for b in bands}
    more = max(strong(flat["after"][b]) - (0 if choice["line"]["answer"] == "lead" else strong(flat["before"][b])) for b in bands)
    if more < CLEAR:
        raise ValueError("the star does not stand out in the photo")
    galaxy = max(float(np.mean(gaussian_filter(flat["before"][b], 1) > 2 * noise[b])) for b in bands)
    if any(grain(flat["before"][b]) > ROUGH * noise[b] for b in bands) and choice["line"]["answer"] != "lead":
        raise ValueError("the photo of the night is mostly noise")
    new = max(1 - max(between(flat["before"][b]), 0) / max(between(flat["after"][b]), 1e-6) for b in bands)
    good = min(more / 20, 1) + min(galaxy / 0.15, 1) + new + 0.5 * (len(bands) == 2)  # a star that is easy to see where there was little light, a galaxy to see it in, and colour
    top = max(30.0, float(np.percentile(np.mean([flat["after"][b] / noise[b] for b in bands], 0), 99.6)))
    out = {when: picture(m, noise, top) for when, m in flat.items()}
    j, i = np.mgrid[:VIEW, :VIEW] - (VIEW - 1) / 2
    there = np.mean([gaussian_filter(flat["before"][b], 0.75) / noise[b] for b in bands], 0)[np.hypot(i, j) < 46 * VIEW / WIDE].max()
    choice["lit"] = bool(math.asinh(max(there, 0) / 3) > 0.5 * math.asinh(top / 3))  # half of the full brightness: anyone sees a light there
    if r := choice.get("rubin"):
        out["now"] = circle(out["now"], alert("rubin", "photo", oid=r["oid"], photo=r["photo"], ra=s["ra"], dec=s["dec"]))
    return out, good


def chosen(s: dict, line: dict, day: dt.date) -> dict | None:
    """What the story needs from one supernova, or None if one of the three photos is missing."""
    start = max(float(p["obsjd"]) for p in s["photos"]) - 2400000.5
    curve = [r for r in alert("ztf", "curve", oid=s["oid"]) if r["mjd"] < mjd_of(day) + 1]
    rubin = None
    if not curve or mjd_of(day) - curve[-1]["mjd"] > OLD:  # ZTF stopped looking: ask the other camera
        more = [r for r in alert("rubin", "curve", ra=s["ra"], dec=s["dec"]) if r["mjd"] < mjd_of(day) + 1]
        if not more or mjd_of(day) - more[-1]["mjd"] > OLD:
            return None
        rubin = more[-1]
    hits = {h["pid"] for h in line.get("hits", [])}
    for bands in filters(s["photos"], curve, start):
        top, last = moments(curve, bands, start)
        mine = {b: [p for p in s["photos"] if p["filtercode"][-1] == b] for b in bands}
        if hits and not any(p["pid"] in hits for b in bands for p in mine[b]):
            continue  # a lead has to show a photo where the star is
        best = {b: min(ps, key=lambda p: (p["pid"] not in hits, float(p["seeing"]))) for b, ps in mine.items()}
        return {"star": {k: v for k, v in s.items() if k != "photos"}, "line": line, "bands": bands, "before": best, "after": top, "now": last, "rubin": rubin}
    return None


# ---------------------------------------------------------------- the words

MONTHS = {"en": "January February March April May June July August September October November December".split(),
          "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()}


def said(day: dt.date, lang: str) -> str:
    month = MONTHS[lang][day.month - 1]
    return f"{day.day} {month} {day.year}" if lang == "en" else f"{day.day} de {month} de {day.year}"


def number(x: float, lang: str, places: int = 1) -> str:
    return f"{x:.{places}f}" if lang == "en" else f"{x:.{places}f}".replace(".", ",")


def days(n: int, lang: str) -> str:
    return f"{n} day{'s' * (n != 1)}" if lang == "en" else f"{n} dia{'s' * (n != 1)}"


def light_years(z: float) -> float:
    """Millions of them. Good to about a tenth, since each galaxy also moves by itself."""
    return z * 299792 / 70 * 3.2616 / (1 + z / 2)


def far(z: float | None) -> dict | None:
    """Millions of light-years, in round numbers, for the near ones, where the expansion still gives a simple distance."""
    if not z or not 0.002 < z < 0.12:
        return None
    much = light_years(z)
    n = round(much, -1 if much < 995 else -2)
    return {"en": f"{n:.0f} million", "pt": f"{n:.0f} milhões"} if n < 1000 else {"en": f"{n / 1000:.1f} billion", "pt": f"{number(n / 1000, 'pt')} bilh{'ão' if n < 2000 else 'ões'}"}


# The questions, with the answer that opens "How do we know?". The first word says for which explosions the answer is true:
# Ia, the collapse of a big star, any, those with a known distance, or those whose light left in the time of the dinosaurs.
ASKS = [
    ("dino", {"en": "Were there dinosaurs when this star exploded?", "pt": "Havia dinossauros quando esta estrela explodiu?"},
     {"en": "Yes. Its light left about {far} years ago, and the big dinosaurs died out 66 million years ago.", "pt": "Havia. A luz dela saiu há cerca de {far} de anos, e os grandes dinossauros sumiram há 66 milhões de anos."}),
    ("far", {"en": "When did this star really explode?", "pt": "Quando esta estrela explodiu de verdade?"},
     {"en": "Long ago. Its light took about {far} years to get here.", "pt": "Faz muito tempo. A luz dela levou cerca de {far} de anos para chegar aqui."}),
    ("any", {"en": "What was here before this light?", "pt": "O que havia aqui antes desta luz?"},
     {"en": "A star, but so faint from here that the photo of before does not show it.", "pt": "Uma estrela, mas tão fraca vista daqui que a foto de antes não mostra."}),
    ("Ia", {"en": "Can a dead star explode?", "pt": "Uma estrela morta pode explodir?"},
     {"en": "Yes. This was a white dwarf, the small dead core of a star, and it blew up whole.", "pt": "Pode. Esta era uma anã branca, o miolo pequeno e morto de uma estrela, e explodiu inteira."}),
    ("big", {"en": "Why does a giant star explode?", "pt": "Por que uma estrela gigante explode?"},
     {"en": "Its fuel ran out, the middle fell in on itself in about a second, and the rest was thrown out.", "pt": "O combustível acabou, o meio desabou em cerca de um segundo, e o resto foi jogado para fora."}),
    ("any", {"en": "Who noticed this new light first?", "pt": "Quem notou primeiro esta luz nova?"},
     {"en": "Programs do. Every night they compare each new photo with an old one of the same place.", "pt": "São os programas. Toda noite, eles comparam cada foto nova com uma antiga do mesmo lugar."}),
    ("far", {"en": "Is this explosion dangerous to us?", "pt": "Esta explosão é perigosa para nós?"},
     {"en": "No. It is about {far} light-years away.", "pt": "Não. Ela está a cerca de {far} de anos-luz."}),
    ("Ia", {"en": "Where does the iron in your blood come from?", "pt": "De onde vem o ferro do seu sangue?"},
     {"en": "Most of the iron around us was made in explosions like this one, long before the Earth.", "pt": "A maior parte do ferro à nossa volta foi feita em explosões como esta, muito antes da Terra."}),
    ("big", {"en": "What is left after an explosion like this?", "pt": "O que sobra depois de uma explosão destas?"},
     {"en": "A cloud of gas, and in the middle a very small and heavy star, or a black hole.", "pt": "Uma nuvem de gás e, no meio, uma estrela muito pequena e pesada, ou um buraco negro."}),
    ("any", {"en": "Why does the light take weeks to go out?", "pt": "Por que a luz leva semanas para se apagar?"},
     {"en": "The explosion makes new metals that keep breaking up for weeks, and that heats the cloud.", "pt": "A explosão fabrica metais novos, que vão se desfazendo por semanas, e isso esquenta a nuvem."}),
    ("any", {"en": "Can anyone tell which star will explode next?", "pt": "Dá para saber qual estrela vai explodir?"},
     {"en": "Not the day. Look at the first photo: nothing there warned of it.", "pt": "O dia, não. Veja a primeira foto: nada ali avisava."}),
    ("any", {"en": "Could you see this star without a telescope?", "pt": "Dá para ver esta estrela sem telescópio?"},
     {"en": "No. Even at its strongest it was about {eye} times fainter than the faintest star that the eye can see.", "pt": "Não. Mesmo no auge ela era cerca de {eye} vezes mais fraca que a estrela mais fraca que o olho vê."}),
    ("any", {"en": "How often does a star explode?", "pt": "De quanto em quanto tempo uma estrela explode?"},
     {"en": "In a galaxy like ours, about twice in a hundred years. There are so many galaxies that telescopes see it every night.", "pt": "Em uma galáxia como a nossa, umas duas vezes em cem anos. São tantas galáxias que os telescópios veem isso toda noite."}),
]
WAS_IT = {"en": "Was the star already in this photo?", "pt": "A estrela já estava nesta foto?"}


def kind(name: str) -> str:
    name = name.replace("SN ", "")
    return "Ia" if name.startswith("Ia") else "big" if re.match(r"II|Ib|Ic", name) else "any"


def asks(s: dict, told: list[dict]) -> int:
    """The question that was asked longest ago, among those that are true for this explosion."""
    last = {t["ask"]: i for i, t in enumerate(told) if isinstance(t.get("ask"), int)}
    fits_it = [i for i, (need, _, _) in enumerate(ASKS) if need in ("any", kind(s["type"])) or need == "far" and far(s["z"]) or need == "dino" and s["z"] and 80 < light_years(s["z"]) < 220]
    return min(fits_it, key=lambda i: (last.get(i, -1), i))


def words(choice: dict, day: str) -> dict:
    """story.json, from what was chosen. The same choice always gives the same words."""
    s, line, bands, lead = choice["star"], choice["line"], choice["bands"], choice["line"]["answer"] == "lead"
    when = lambda m: max(m[b]["mjd"] for b in bands)  # noqa: E731
    first = max(float(choice["before"][b]["obsjd"]) for b in bands) - 2400000.5
    rubin = choice.get("rubin")
    dates = [day_of(first), day_of(when(choice["after"])), day_of(rubin["mjd"] if rubin else when(choice["now"]))]
    gap = (dates[1] - dates[0]).days
    step = np.mean([choice["now"][b]["mag"] - choice["after"][b]["mag"] for b in bands])
    if (dt.date.fromisoformat(day) - dates[0]).days <= WAIT + 1:
        before = {"en": "This photo has just opened to everyone.", "pt": "Esta foto acabou de se abrir para todos."}
    else:
        before = {"en": "This photo opened to everyone a few days ago.", "pt": "Esta foto se abriu para todos há poucos dias."}
    look = {"en": " Look at the middle.", "pt": " Olhe bem no meio."} if lead else {"en": " The light by the marks is not the new star.", "pt": " A luz junto às marcas não é a estrela nova."} if choice.get("lit") else {"en": " No new star in the middle yet.", "pt": " No meio, nenhuma estrela nova ainda."}
    before = {k: before[k] + look[k] for k in look}
    after = {"en": f"{days(gap, 'en')} later, a star that exploded shines there.", "pt": f"{days(gap, 'pt')} depois, uma estrela que explodiu brilha ali."}
    if rubin:
        now = {"en": "The newest look, by a much larger telescope.", "pt": "O olhar mais novo, de um telescópio muito maior."}
    elif step > 0.3:
        now = {"en": "Now it is going out.", "pt": "Agora ela está se apagando."}
    elif step < -0.15:
        now = {"en": "And it kept getting brighter.", "pt": "E ela continuou ficando mais forte."}
    else:
        now = {"en": "And it is still shining.", "pt": "E ela continua brilhando."}

    source = {"name": "ZTF, public photos at IRSA", "url": "https://irsa.ipac.caltech.edu/Missions/ztf.html", "credit": ZTF}
    alerts = {"name": "ZTF public alerts, through ALeRCE", "url": f"https://alerce.online/object/{s['oid']}", "credit": ZTF}
    last = {"name": "Rubin and ZTF public alerts, through ALeRCE", "url": f"https://alerce.online/object/{s['oid']}", "credit": f"{RUBIN} {ZTF}"} if rubin else alerts
    colour = {"en": "in colour" if len(bands) == 2 else "in one colour", "pt": "em cores" if len(bands) == 2 else "em uma cor só"}
    alt = [{"en": f"A piece of the night sky, {colour['en']}, with four short marks around the middle" + (". There may be a faint dot between them." if lead else ", where there is no new star."),
            "pt": f"Um pedaço do céu à noite, {colour['pt']}, com quatro marcas curtas em volta do meio" + (". Pode haver um ponto fraco entre elas." if lead else ", onde não há estrela nova.")},
           {"en": "The same piece of sky, with a bright dot between the four marks.", "pt": "O mesmo pedaço do céu, com um ponto brilhante entre as quatro marcas."},
           {"en": "The same piece of sky in the newest photo" + (", with a circle in the middle that shows the star enlarged." if rubin else ", with the dot between the marks."),
            "pt": "O mesmo pedaço do céu na foto mais nova" + (", com um círculo no meio que mostra a estrela ampliada." if rubin else ", com o ponto entre as marcas.")}]
    photos = [{"when": w, "file": f"{w}.webp", "date": f"{d}", "phrase": p, "alt": a, "source": c}
              for w, d, p, a, c in zip(("before", "after", "now"), dates, (before, after, now), alt, (source, alerts, last))]

    name = s["name"].replace("SN", "SN ", 1)
    wait = math.ceil(s["days"])
    where = far(s["z"])
    away = {k: ({"en": f" Its galaxy is about {where[k]} light-years away.", "pt": f" A galáxia dela está a cerca de {where[k]} de anos-luz."}[k] if where else "") for k in ("en", "pt")}
    shine = {b: (choice["after"][b]["mag"], choice["now"][b]["mag"]) for b in bands}
    seen = [dates[1], day_of(when(choice["now"]))]  # with Rubin, these numbers are still of the last ZTF photo

    def tell(lang: str) -> str:
        """How bright it was on each of the two days, in every filter."""
        each = [(" and " if lang == "en" else " e ").join(f"{number(m[k], lang)} {'in the filter' if lang == 'en' else 'no filtro'} {b}" for b, m in shine.items()) for k in (0, 1)]
        return f"{each[0]} on {said(seen[0], lang)}, then {each[1]} on {said(seen[1], lang)}" if lang == "en" else f"{each[0]} em {said(seen[0], lang)}, e depois {each[1]} em {said(seen[1], lang)}"

    how = [{"en": f"The star is the supernova {name}, type {s['type'].replace('SN ', '')}, already known.{away['en']} In magnitude, where a smaller number is brighter, it had {tell('en')}.",
            "pt": f"A estrela é a supernova {name}, tipo {s['type'].replace('SN ', '')}, já conhecida.{away['pt']} Em magnitude, em que número menor é mais forte, ela tinha {tell('pt')}."}]
    usable = line["usable"]
    if lead:
        hits = line["hits"]
        ask = WAS_IT
        listed = {k: ", ".join(f"{number(h['snr'], k)} {'times' if k == 'en' else 'vezes'} ({h['band']}, {h['exposure']})" for h in hits[:4]) for k in ("en", "pt")}
        how.insert(0, {
            "en": f"Maybe. This is an automatic lead, not checked yet. A program measured the place in the photos that opened and saw light there {days(wait, 'en')} before the first ZTF alert about this star. Against the noise of the photo: {listed['en']}. The same rule gave no false alarm in 2,937 nights of places without a star.",
            "pt": f"Talvez. Esta é uma pista automática, ainda não conferida. Um programa mediu o lugar nas fotos que se abriram e viu luz ali {days(wait, 'pt')} antes do primeiro alerta do ZTF sobre esta estrela. Em relação ao ruído da foto: {listed['pt']}. A mesma regra não deu nenhum alarme falso em 2.937 noites de lugares sem estrela."})
        how.append({"en": "Nobody has looked at it yet. We did not check if other telescopes, the official list of new stars or a paper already had it.",
                    "pt": "Ninguém olhou ainda. Não conferimos se outro telescópio, a lista oficial de estrelas novas ou um artigo já tinha isto."})
    else:
        _, ask, reply = ASKS[choice["ask"]]
        fainter = round(10 ** (0.4 * (min(a for a, _ in shine.values()) - 6)), -3)
        reply = {k: v.replace("{far}", where[k] if where else "").replace("{eye}", f"{fainter:,.0f}".replace(",", "," if k == "en" else ".")) for k, v in reply.items()}
        how[0] = {k: f"{reply[k]} {how[0][k]}" for k in reply}
        how.append({
            "en": f"The first photo opened to the public 60 days after it was taken. A program measured the middle of {usable} photo{'s' * (usable != 1)} of that night, and the star does not show: the strongest signal is {number(max(line['signals']), 'en')} times the noise, and it takes 5 to count. The first ZTF alert about it came {days(wait, 'en')} later. We did not check other telescopes.",
            "pt": f"A primeira foto se abriu ao público 60 dias depois de tirada. Um programa mediu o meio de {usable} foto{'s' * (usable != 1)} daquela noite, e a estrela não aparece: o sinal mais forte é {number(max(line['signals']), 'pt')} vezes o ruído, e só conta a partir de 5. O primeiro alerta do ZTF sobre ela veio {days(wait, 'pt')} depois. Não conferimos outros telescópios."})
    shown = {"en": "The three photos show the same piece of sky, about 1 arcminute wide, with the same scale of brightness. What already shines in the first one was there before: a galaxy or other stars. The marks are ours.",
             "pt": "As três fotos mostram o mesmo pedaço do céu, com cerca de 1 minuto de arco de largura, na mesma escala de brilho. O que já brilha na primeira estava lá antes: uma galáxia ou outras estrelas. As marcas são nossas."}
    if len(bands) == 2:
        shown = {"en": shown["en"] + " The colours come from two photos of the same night, one through a green filter and one through a red one, a little smoothed.", "pt": shown["pt"] + " As cores vêm de duas fotos da mesma noite, uma com filtro verde e uma com filtro vermelho, um pouco suavizadas."}
    if rubin:
        shown = {"en": f"The circle is from the Rubin telescope, in Chile, enlarged and with its own brightness. Around it is the last ZTF photo, of {said(day_of(when(choice['now'])), 'en')}. " + shown["en"],
                 "pt": f"O círculo é do telescópio Rubin, no Chile, ampliado e com brilho próprio. Em volta dele está a última foto do ZTF, de {said(day_of(when(choice['now'])), 'pt')}. " + shown["pt"]}
    how.append(shown)
    return {"label": "lead" if lead else "story", "photos": photos, "question": ask, "how": how[:4]}


# ---------------------------------------------------------------- the day

def save(im, file: Path) -> None:
    for quality in (84, 74, 64, 52, 40, 28):
        im.save(file, "WEBP", quality=quality, method=6)
        if file.stat().st_size <= 118_000:
            return


def read(file: Path) -> list:
    return json.loads(file.read_text("utf-8")) if file.is_file() else []


def remember(file: Path, rows: list) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]\n", "utf-8", newline="\n")


def write(choice: dict, photos: dict, out: Path, day: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for when, im in photos.items():
        save(im, out / f"{when}.webp")
    (out / "story.json").write_text(json.dumps({"day": day} | words(choice, day), ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


def choose(places: list[dict], lines: list[dict], told: list[dict], day: dt.date, clock: Clock) -> tuple[dict, dict]:
    """A lead, if there is one. If not, a supernova that the photos of the night do not show and that was not told yet: of the three brightest, the best to look at."""
    by, seen, broken, best = {s["name"]: s for s in places}, {t["star"]["name"] for t in told}, 0, []
    order = [x for x in lines if x["answer"] == "lead"] + sorted((x for x in lines if x["answer"] == "not there" and by[x["name"]]["peak"] < FAINTEST), key=lambda x: (by[x["name"]]["peak"], x["name"]))
    for line in order:
        if line["name"] in seen or clock.left() < 40 or len(best) == 3:
            continue
        try:
            choice = chosen(by[line["name"]], line, day)
            if not choice:
                print(f"  {line['name']}: not three moments")
                continue
            photos, good = drawn(choice)
        except (OSError, ValueError, hunt.NoAnswer) as e:
            broken += 1
            print(f"  {line['name']}: {type(e).__name__} {e}")
            continue
        if line["answer"] == "lead":
            return choice, photos
        print(f"  {line['name']}: good to look at, {good:.2f}")
        best.append((good, -len(best), choice | {"ask": asks(choice["star"], told)}, photos))
    if best:
        return max(best, key=lambda b: b[:2])[2:]
    if broken > 3:
        raise OSError(f"{broken} supernovas did not give their photos")
    raise Nothing(f"none of the {len(lines)} supernovas of this night gave three good photos")


def run(day: str, state: Path, out: Path, now: dt.datetime) -> str:
    clock, date = Clock(TIME), dt.date.fromisoformat(day)
    told, searched, leads = (read(state / f) for f in ("told.json", "nights.json", "leads.json"))
    last, known = newest(date, now), {n["night"] for n in searched}
    before, again = next((n for n in reversed(searched) if n.get("day") == day), None), next((t for t in told if t["day"] == day), None)
    if before and (again or before["last"] == f"{last}"):  # the same day again, and no other night opened: the same answer
        leave(out, "search.json", report(before, before["night"], leads))
        if again:
            write(again, drawn(again)[0], out, day)
            return f"{again['star']['name']}, told again"
        raise Nothing(before["nothing"])
    late, shut, shot, places = [], [], [], []
    for night in (last - dt.timedelta(days=k) for k in range(BACK)):
        if f"{night}" in known or late and clock.left() < 300:
            continue
        shot = pieces(night)
        places = later(supernovas(night), shot) if shot else []
        if shot and awake(places):
            break
        if shot or worked(night):  # it stays to be searched when the photos come
            shot = []
            print(f"night of {night}: IRSA does not give its photos today")
            late.append(f"{night}")
        else:
            shut.insert(0, {"day": day, "last": f"{last}", "night": f"{night}", "nothing": f"no photo of the night of {night} is public: the dome stayed shut, or it was cloudy"})
            print(f"night of {night}: no photo, and ZTF sent no alert")
    searched += shut
    if not shot:
        if late:
            raise OSError(f"IRSA does not give the photos of {', '.join(late)} today")
        done = f"the night of {last} was already searched, and the next one opens after 14:00 UTC"
        if not shut:
            leave(out, "search.json", report(None, last, []))
            raise Nothing(done)
        if f"{last}" in known:
            shut[-1]["nothing"] = done
        remember(state / "nights.json", searched)
        leave(out, "search.json", report(shut[-1], shut[-1]["night"], []))
        raise Nothing(shut[-1]["nothing"])
    entry = {"day": day, "last": f"{last}", "night": f"{night}"}

    def close(found: list[dict], nothing: str = "") -> None:
        """The night is over: what the state keeps, and search.json from it."""
        entry["nothing"] = nothing
        result = report(entry, night, [*leads, *found])
        remember(state / "nights.json", [*searched, entry])
        remember(state / "leads.json", [*leads, *found])
        leave(out, "search.json", result)

    lines = search(places, night, clock)
    found = [x for x in lines if x["answer"] == "lead"]
    count = {a: sum(x["answer"] == a for x in lines) for a in ("lead", "not there", "unclear", "no usable photo", "no answer", "not searched")}
    entry |= {"photos": len({p["expid"] for p in shot}), "places": len(places), "too_late": len(places) - len(lines), **count,
              "rows": [{k: v for k, v in x.items() if k not in ("night", "hits", "ra", "dec")} for x in lines]}
    for x in lines:
        if x["answer"] != "not searched":
            print(f"  {x['name']}: {x['answer']}, {x['signals']} {x['why']}")
    print(f"night of {night}: {entry['photos']} photos, {len(places)} supernovas noticed only later, {count}")
    if not lines:
        close([], f"no supernova was noticed in the {LATE} days after the night of {night}, in the places it photographed")
        raise Nothing(entry["nothing"])
    try:
        choice, photos = choose(places, lines, told, date, clock)
    except Nothing as e:
        if count["no answer"]:  # not a day without news: the night stays to be searched again
            raise OSError(f"IRSA did not answer about {count['no answer']} of {len(lines)} supernovas") from None
        close(found, f"{e}")
        raise
    close(found)
    write(choice, photos, out, day)
    remember(state / "told.json", [*told, {"day": day} | choice])
    return f"{choice['star']['name']}, {choice['line']['answer']}, {round(TIME - clock.left())} s"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--day")
    parser.add_argument("--state", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--again", metavar="LEAD")
    a = parser.parse_args()
    if not a.again and not (a.day and a.state):
        parser.error("--day and --state are needed, or --again")
    hunt.AGENT, hunt.ASKING.tries = {"User-Agent": AGENT}, 4
    try:
        if a.again:
            print(once_more(a.again, a.out))
            return 0
        print(run(a.day, a.state, a.out, dt.datetime.now(dt.UTC)))
    except Nothing as e:
        print(f"Nothing new: {e}")
        return 3
    except Exception as e:  # the robot shows the last line
        print(f"It did not work: {type(e).__name__}, {e}".replace("\n", " "))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
