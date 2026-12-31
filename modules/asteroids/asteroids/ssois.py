"""Does another telescope show the same asteroid where its orbit says it was? A test on the ten asteroids of hunts/adopt-10.md.

    python -m asteroids.ssois list       from lists and headers only, no photo: hunts/2026-12-ssois-photos.csv and -cameras.csv

The rule is in hunts/2026-12-ssois.md.

SSOIS, of the Canadian Astronomy Data Centre, names the photos (Gwyn, Hill and Kavelaars 2012, PASP 124, 579). It moves the asteroid in a straight line
from one day to the next, so it only points: the place, the brightness and the error come from JPL Horizons, seen from each telescope.
"""

import csv
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np

from .adopt import HORIZONS, body
from .fetch import CACHE

WORK = CACHE / "ssois"
HUNTS = CACHE.parent / "hunts"
AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
SSOIS = "https://www.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/cadcbin/ssos/ssosclf.pl"
CADC = "https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/argus/sync"
NOIRLAB = "https://astroarchive.noirlab.edu/api"
LCO = "https://archive-api.lco.global/frames"
REPORTS = "https://data.minorplanetcenter.net/api/get-obs"

# --- the rule, fixed before any photo ---
TODAY = "2026-12-30"  # a photo has to be public on this day
FAINTEST = 24.5  # V. Below it we only count the photos: no open camera of the list goes this deep in one photo
REACH = 3.0  # arcseconds: the long half axis of JPL's 3 sigma ellipse
EDGE = 15.0  # arcseconds from the edge of the chip
TRAIL = 4.0  # arcseconds the asteroid moves while the shutter is open
AIMED = 120.0  # arcseconds from the middle of a photo of LCO
ENTERS = 5.0  # signal predicted in this one photo, after what the movement takes
SEEING = 1.2  # arcseconds, where the header does not say. Only to work out what the movement takes
# Magnitude in the filter minus V, of a common asteroid. g to z as in adopt.py; u is the colour of the Sun (SDSS). The wide ones are near V
COLOUR = {"u": 1.7, "B": 0.7, "g": 0.3, "V": 0.0, "VR": -0.1, "w": 0.0, "GRI": 0.0, "r": -0.2, "i": -0.35, "z": -0.35, "Y": -0.35}
# Point source with a signal of 5: magnitude, in so many seconds. Where each number comes from is in the rule. sqrt(time) does the rest
LIMIT = {
    "DECam": {"g": (24.32, 90), "r": (24.09, 90), "i": (23.53, 90), "z": (22.85, 90), "Y": (21.44, 45)},
    "MegaCam": {"u": (23.8, 80), "GRI": (24.5, 287), "r": (24.5, 287)},
    "90prime": {"g": (23.5, 103), "r": (23.0, 102)},
    "LCO 1 m": {"B": (21.1, 60), "V": (21.0, 60), "g": (21.5, 60), "r": (21.2, 60), "w": (21.2, 60), "i": (20.8, 60)},
    "LCO 0.4 m": {"B": (18.3, 60), "V": (18.7, 60), "g": (19.3, 60), "r": (19.4, 60), "w": (19.4, 60), "i": (18.7, 60), "z": (17.4, 60)},
    "LCO 2 m": {"g": (22.0, 60), "r": (21.8, 60), "i": (21.2, 60), "z": (20.9, 60)},
}
# camera of SSOIS: name, code of the observatory at the Minor Planet Center, and why it stays out (empty when it may enter)
RAW = "the archive gives only the raw photo"
SILENT = "SSOIS gives no address for the photo"
IRSA = "kept at IRSA: list only"
UNKNOWN = "no written limit looked up for this camera"
CAMERAS = {
    "CTIO-4m/DECam": ("DECam", "W84", ""),
    "CFHT/MegaCam": ("MegaCam", "568", ""),
    "KPNO-2.3m/90prime": ("90prime", "V00", ""),
    "ZTF": ("ZTF", "I41", IRSA),
    "WISE": ("WISE", "C51", IRSA),
    "Pan-STARRS1": ("Pan-STARRS1", "F51", SILENT),
    "Skymapper": ("SkyMapper", "Q55", SILENT),
    "Subaru/HSC": ("HSC", "T09", "the photo asks for an account"),
    "ESO-VISTA/VIRCAM": ("VIRCAM", "W91", RAW),
    "ESO-VST/OMEGACAM": ("OMEGACAM", "X11", RAW),
    "CTIO-0.9m/Imager": ("CTIO 0.9 m", "807", RAW),
    "CTIO-1.3m/ANDICAM": ("CTIO 1.3 m", "807", RAW),
    "ESA-Schiaparelli": ("Schiaparelli", "204", SILENT),
    "ESA-TBT-LaSilla": ("TBT La Silla", "W57", SILENT),
    "ESA-TBT-Cebreros": ("TBT Cebreros", "Z58", SILENT),
    "ESA-Klet": ("Klet", "246", SILENT),
    "ESA-CAHA": ("Calar Alto", "Z84", SILENT),
    "ESA-Tautenburg": ("Tautenburg", "033", SILENT),
    "ALMA": ("ALMA", "", "not a photo in visible light"),
    "NEOSSat": ("NEOSSat", "", "in space, and its raw photo only"),
}
# one code for each dome, in the order of LCO's own names
DOMES = {
    "lsc_1m0a": "W85", "lsc_1m0b": "W86", "lsc_1m0c": "W87", "cpt_1m0a": "K91", "cpt_1m0b": "K92", "cpt_1m0c": "K93", "coj_1m0a": "Q63", "coj_1m0b": "Q64",
    "elp_1m0a": "V37", "elp_1m0b": "V39", "tfn_1m0a": "Z31", "ogg_2m0a": "F65", "coj_2m0a": "E10", "tfn_0m4a": "Z21", "tfn_0m4b": "Z17", "lsc_0m4a": "W89",
    "lsc_0m4b": "W79", "cpt_0m4a": "L09", "coj_0m4a": "Q58", "coj_0m4b": "Q59", "ogg_0m4b": "T04", "ogg_0m4c": "T03", "elp_0m4a": "V38",
}  # fmt: skip
# LCO's own names do not always say which dome it was, so a report from any dome of the same mountain counts as a report of that night
MOUNTAINS = [{"W85", "W86", "W87", "W89", "W79"}, {"K91", "K92", "K93", "L09"}, {"Q63", "Q64", "Q58", "Q59", "E10"}, {"F65", "T03", "T04"}, {"V37", "V38", "V39"}, {"Z31", "Z24", "Z21", "Z17"}]
COLUMNS = (
    "asteroid", "telescope", "camera", "site", "filter", "date", "exposure_s", "V", "in_filter", "limit", "from", "signal", "error_as", "speed_as_h", "trail_as", "edge_as", "when",
    "on_purpose", "reported", "program", "file", "chip", "megabytes", "enters", "why_not",
)  # fmt: skip


def ask(url: str, params: dict | None = None, send=None, wait=time.sleep) -> str:
    """One request at a time, with a name and an address. A refusal (403 or 429) stops the program: we do not insist."""
    full = url + ("?" + urllib.parse.urlencode(params) if params else "")
    kind = {"Content-Type": "application/json"} if send is not None else {}
    for attempt in range(5):
        try:
            request = urllib.request.Request(full, None if send is None else json.dumps(send).encode(), {"User-Agent": AGENT, **kind})
            with urllib.request.urlopen(request, timeout=300) as answer:
                return answer.read().decode("utf8")
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 429) or attempt == 4:
                raise RuntimeError(f"{url}: {e.code} {e.read()[:300]}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 4:
                raise
        wait(10 * (attempt + 1))
    raise AssertionError


def kept(name: str, make) -> str:
    """What an archive answered, kept on the disk: the list is made again without asking twice."""
    file = WORK / name
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        text = make()
        file.write_text(text, encoding="utf8", newline="\n")
        time.sleep(1)
    return file.read_text(encoding="utf8")


def ten() -> list[dict]:
    with open(HUNTS / "adopt-10.csv", encoding="utf8") as f:
        return list(csv.DictReader(f))


def slug(name: str) -> str:
    return name.replace(" ", "_")


def ssois(name: str) -> list[dict]:
    """Every photo SSOIS names, in a box of 10 arcminutes around the asteroid. CADC's own copy of the orbits, as its page asks."""
    text = kept(f"lists/{slug(name)}.tsv", lambda: ask(SSOIS, {
        "lang": "en", "object": name, "search": "bynameCADC", "epoch1": "1990 01 01", "epoch2": "2026 12 30", "eellipse": "10", "eunits": "arcminutes",
        "extres": "no", "xyres": "no", "format": "tsv",
    }))  # fmt: skip
    return list(csv.DictReader(text.splitlines(), delimiter="\t"))


def camera(row: dict) -> tuple[str, str, str]:
    name = row["Telescope/Instrument"]
    if name.startswith("LCO/"):
        site, dome, _ = name[4:].split("_")
        return {"0": "LCO 0.4 m", "1": "LCO 1 m", "2": "LCO 2 m"}[dome[0]], DOMES.get(f"{site}_{dome}", ""), ""
    return CAMERAS.get(name, (name, "", UNKNOWN))


def filter_of(text: str) -> str:
    """The filter's short name, or the archive's own when we have no colour for it."""
    short = text.split(".")[0].split()[0] if text.split() else ""
    short = {"gp": "g", "rp": "r", "ip": "i", "zs": "z", "zp": "z", "U": "u", "G": "g", "R": "r", "I": "i", "Z": "z", "bokr": "r", "zg": "g", "zr": "r", "zi": "i"}.get(short, short)
    return short


def product(rows: list[dict]) -> dict:
    """An exposure comes many times (raw, calibrated, resampled, masks). We take the calibrated photo of the observatory's own pipeline, in its last version."""
    best = [r for r in rows if re.search(r"_ooi_\w+_v\d+\.fits|_ooi_\w+_vx\.fits", r["Image"])]
    best = best or [r for r in rows if "_ooi_" in r["Image"]] or rows
    return max(best, key=lambda r: r["Image"])


def exposures(name: str) -> list[dict]:
    groups: dict = {}
    for r in ssois(name):
        groups.setdefault((r["Telescope/Instrument"], r["MJD"]), []).append(r)
    return [product(g) for g in groups.values()]


def path(name: str, code: str, jd: list[float]) -> list[dict]:
    """JPL's prediction for each moment, read by the name of the column."""
    found = []
    for k in range(0, len(jd), 40):
        times = " ".join(f"'{t:.7f}'" for t in jd[k : k + 40])
        text = kept(f"jpl/{slug(name)}-{code}-{jd[k]:.7f}-{len(jd[k : k + 40])}.txt", lambda times=times: ask(HORIZONS, {
            "format": "text", "COMMAND": body(name), "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'", "CENTER": f"'{code}@399'",
            "TLIST": times, "QUANTITIES": "'1,3,4,9,36,37'", "ANG_FORMAT": "'DEG'", "CSV_FORMAT": "'YES'", "CAL_FORMAT": "'JD'", "EXTRA_PREC": "'YES'",
        }))  # fmt: skip
        found += read_path(text)
    if len(found) != len(jd):
        raise RuntimeError(f"{name} from {code}: {len(found)} places for {len(jd)} moments")
    return found


def read_path(text: str) -> list[dict]:
    if "$$SOE" not in text:
        raise RuntimeError(text[-600:])
    before, rest = text.split("$$SOE", 1)
    names = [c.strip() for c in next(x for x in reversed(before.splitlines()) if "R.A." in x).split(",")]
    at = {key: next(i for i, c in enumerate(names) if c.startswith(start)) for key, start in {
        "ra": "R.A.", "dec": "DEC_", "east": "dRA*cosD", "north": "d(DEC)/dt", "up": "Elev", "V": "APmag", "error": "SMAA_3sig", "error_short": "SMIA_3sig", "angle": "Theta"}.items()}  # fmt: skip
    rows = []
    for line in rest.split("$$EOE")[0].strip().splitlines():
        c = [x.strip() for x in line.split(",")]
        row = {}
        for key, i in at.items():
            try:
                row[key] = float(c[i])
            except ValueError:
                row[key] = math.nan
        rows.append(row)
    return rows


def kept_part(trail: float, fwhm: float) -> float:
    """What is left of the signal of a dot when it moves: a filter with the shape of the trail loses the least, and this is what it keeps."""
    s = fwhm / 2.355
    if trail <= 0.01 * s:
        return 1.0
    u = np.linspace(0, trail, 2001)
    f = (trail - u) * np.exp(-(u**2) / (4 * s * s))
    return math.sqrt(2 / trail**2 * float(np.trapezoid(f, u)))


# --- what each archive says of a photo, from its header or its own list ---


def decam(row: dict, at: dict) -> dict:
    if "_ooi_" not in row["Image"]:
        return {"why_not": RAW}
    md5 = row["Image"].split()[1]
    tool = "decam" if "DECam" in row["Telescope/Instrument"] else "90prime"
    ask_for = ["md5sum", "archive_filename", "dateobs_min", "release_date", "filesize", "proposal", "MAGZERO", "exposure", "OBJECT",
               *(f"hdu:{k}" for k in ("hdu_idx", "ra_min", "ra_max", "dec_min", "dec_max", "EXTNAME", "AVSIG")), *(["hdu:FWHM"] if tool == "decam" else [])]  # fmt: skip
    text = kept(f"noirlab/{md5}.json", lambda: ask(f"{NOIRLAB}/adv_search/find/?rectype=hdu&limit=100", send={
        "outfields": ask_for, "search": [["md5sum", md5, "exact"], ["instrument", tool], ["proc_type", "instcal"]]}))  # fmt: skip
    chips = json.loads(text)[1:]
    near = [(edge_of(c, at), c) for c in chips if c.get("hdu:ra_min") is not None]
    if not near:
        return {"why_not": "the archive does not say where its chips are"}
    edge, c = max(near, key=lambda x: x[0])
    out = {"public": c["release_date"][:10], "purpose": c.get("OBJECT") or "", "program": c["proposal"], "file": Path(c["archive_filename"]).name, "edge": edge,
           "chip": c["hdu:EXTNAME"], "bytes": c["filesize"] / (len(chips) + 1), "start": c["dateobs_min"], "exposure": float(c["exposure"])}  # fmt: skip
    try:
        zero, noise, fwhm = float(c["MAGZERO"]), float(c["hdu:AVSIG"]), float(c["hdu:FWHM"])
        out["depth"] = zero - 2.5 * math.log10(5 * noise * math.sqrt(4 * math.pi) * fwhm / 2.355)
        out["fwhm"] = fwhm * 0.263
    except (KeyError, TypeError, ValueError):
        pass
    return out


def edge_of(c: dict, at: dict) -> float:
    """Arcseconds from the place to the nearest side of the chip, negative outside. The chips lie along north and east."""
    lo, hi = float(c["hdu:ra_min"]), float(c["hdu:ra_max"])
    ra = at["ra"]
    if hi - lo > 180:  # the chip lies across 0 hours
        lo, hi, ra = hi - 360, lo, (ra + 180) % 360 - 180
    k = math.cos(math.radians(at["dec"]))
    return 3600 * min((ra - lo) * k, (hi - ra) * k, at["dec"] - float(c["hdu:dec_min"]), float(c["hdu:dec_max"]) - at["dec"])


def megacam(row: dict, at: dict) -> dict:
    n = re.match(r"\d+", row["Image"])[0]
    p = "c.position_axis_function_"
    want = {"public": "p.dataRelease", "program": "o.proposal_id", "low": "p.time_bounds_lower", "exposure": "p.time_exposure", "uri": "a.uri", "bytes": "a.contentLength",
            "chip": "pt.name", "x0": p + "refCoord_coord1_pix", "ra0": p + "refCoord_coord1_val", "y0": p + "refCoord_coord2_pix", "dec0": p + "refCoord_coord2_val",
            "cd11": p + "cd11", "cd12": p + "cd12", "cd21": p + "cd21", "cd22": p + "cd22", "nx": p + "dimension_naxis1", "ny": p + "dimension_naxis2"}  # fmt: skip
    query = (f"select {', '.join(want.values())} from caom2.Observation o join caom2.Plane p on o.obsID=p.obsID join caom2.Artifact a on a.planeID=p.planeID "
             f"join caom2.Part pt on pt.artifactID=a.artifactID join caom2.Chunk c on c.partID=pt.partID "
             f"where o.collection='CFHT' and o.observationID='{n}' and p.productID='{n}p'")  # fmt: skip
    text = kept(f"cadc/{n}.tsv", lambda: ask(CADC, {"LANG": "ADQL", "FORMAT": "tsv", "QUERY": query}))
    chips = [dict(zip(want, line.split("\t"))) for line in text.splitlines()[1:] if line.strip()]
    chips = [c for c in chips if c["x0"] and c["nx"]]
    if not chips:
        return {"why_not": "the archive has no calibrated photo, or no list of its chips"}
    edge, c = max(((flat(c, at), c) for c in chips), key=lambda x: x[0])
    return {"public": c["public"][:10], "purpose": row["Image_target"], "program": c["program"], "file": c["uri"].rsplit("/", 1)[-1], "edge": edge, "chip": c["chip"],
            "bytes": float(c["bytes"]) / (len(chips) + 1), "low": float(c["low"]), "exposure": float(c["exposure"])}  # fmt: skip


def flat(c: dict, at: dict) -> float:
    """Arcseconds from the place to the side of a chip, by the straight part of its map of the sky."""
    ra, dec, r0, d0 = (math.radians(float(v)) for v in (at["ra"], at["dec"], c["ra0"], c["dec0"]))
    down = math.sin(dec) * math.sin(d0) + math.cos(dec) * math.cos(d0) * math.cos(ra - r0)
    if down <= 0:
        return -math.inf
    x = math.degrees(math.cos(dec) * math.sin(ra - r0) / down)
    y = math.degrees((math.sin(dec) * math.cos(d0) - math.cos(dec) * math.sin(d0) * math.cos(ra - r0)) / down)
    m = np.array([[float(c["cd11"]), float(c["cd12"])], [float(c["cd21"]), float(c["cd22"])]])
    px, py = np.linalg.solve(m, [x, y]) + [float(c["x0"]), float(c["y0"])]
    return 3600 * math.sqrt(abs(np.linalg.det(m))) * min(px - 1, float(c["nx"]) - px, py - 1, float(c["ny"]) - py)


def lco(row: dict, at: dict) -> dict:
    n = re.search(r"frames/(\d+)", row["Datalink"])[1]
    keep = ("basename", "observation_date", "public_date", "proposal_id", "target_name", "exposure_time", "reduction_level", "area", "filename")
    text = kept(f"lco/{n}.json", lambda: json.dumps({k: v for k, v in json.loads(ask(f"{LCO}/{n}/")).items() if k in keep}))
    d = json.loads(text)
    if d["reduction_level"] != 91:
        return {"why_not": RAW}
    corners = np.array(d["area"]["coordinates"][0]) if d.get("area") else np.zeros((0, 2))
    if len(corners) < 4:
        return {"why_not": "the archive does not say where its corners are"}
    k = math.cos(math.radians(at["dec"]))
    p = np.stack([((corners[:, 0] - at["ra"] + 180) % 360 - 180) * k, corners[:, 1] - at["dec"]], 1) * 3600
    middle = np.hypot(*(p[:4].mean(0)))  # these photos point at one thing: with the asteroid in the middle, that thing is it, under whatever name
    return {"public": d["public_date"][:10], "purpose": d["target_name"], "aimed": middle < AIMED, "program": d["proposal_id"], "file": d["filename"], "edge": inside(p), "chip": "",
            "bytes": math.nan, "start": d["observation_date"].rstrip("Z"), "exposure": float(d["exposure_time"])}  # fmt: skip


def inside(p: np.ndarray) -> float:
    """Distance from the origin to the nearest side of a polygon, negative when the origin is outside."""
    a, b = p[:-1], p[1:]
    if not np.allclose(p[0], p[-1]):
        a, b = p, np.roll(p, -1, 0)
    side = b - a
    t = np.clip(-(a * side).sum(1) / np.maximum((side**2).sum(1), 1e-9), 0, 1)
    far = np.hypot(*(a + t[:, None] * side).T).min()
    cross = (a[:, 1] > 0) != (b[:, 1] > 0)
    x = a[:, 0] - a[:, 1] * side[:, 0] / np.where(side[:, 1] == 0, 1e-9, side[:, 1])
    return float(far if (cross & (x > 0)).sum() % 2 else -far)


HEADERS = {"DECam": decam, "90prime": decam, "MegaCam": megacam, "LCO 1 m": lco, "LCO 0.4 m": lco, "LCO 2 m": lco}


# --- the reports that already went into the orbit ---


def reports(name: str) -> list[tuple[float, str]]:
    """Time (MJD) and observatory of every report of this asteroid at the Minor Planet Center."""
    def make():
        send = json.dumps({"desigs": [name], "output_format": ["OBS80"]}).encode()
        request = urllib.request.Request(REPORTS, send, {"User-Agent": AGENT, "Content-Type": "application/json"}, method="GET")
        with urllib.request.urlopen(request, timeout=120) as answer:
            return json.loads(answer.read())[0]["OBS80"]

    found = []
    for line in kept(f"reports/{slug(name)}.txt", make).splitlines():
        if len(line) == 80 and line[14] not in "sv":  # the second line of a report from space
            year, month, day = line[15:32].split()
            found.append((mjd(f"{year}-{month}-01") + float(day) - 1, line[77:80]))
    return sorted(found)


def mjd(text: str) -> float:
    return float((np.datetime64(text.rstrip("Z"), "ms") - np.datetime64("1858-11-17T00:00:00", "ms")) / np.timedelta64(1, "ms")) / 86400000


def day(t: float) -> str:
    return str(np.datetime64("1858-11-17T00:00:00", "s") + np.timedelta64(round(t * 86400), "s"))


# --- the list ---


def strength(cam: str, colour: str, seconds: float, at: dict, head: dict) -> dict:
    """The signal to expect in one photo, from the written limit of the camera or from the photo's own header, whichever promises less."""
    trail = math.hypot(at["east"], at["north"]) * seconds / 3600
    written = LIMIT.get(cam, {}).get(colour)
    limit, source = (written[0] + 1.25 * math.log10(max(seconds, 0.1) / written[1]), "written") if written else (math.nan, "")
    if "depth" in head and not head["depth"] >= limit:
        limit, source = head["depth"], "header"
    faint = at["V"] + COLOUR.get(colour, math.nan)
    return {"trail": trail, "limit": limit, "source": source, "faint": faint, "signal": 5 * 10 ** (0.4 * (limit - faint)) * kept_part(trail, head.get("fwhm", SEEING))}


def judge(row: dict, name: str, at: dict, told: list) -> dict:
    """One line of the list: what is known of this photo, and the first reason that keeps it out."""
    cam, code, why = camera(row)
    colour, t, seconds, head = filter_of(row["Filter"]), float(row["MJD"]), float(row["Exptime"] or 0), {}

    def reason() -> str:
        return (f"JPL's place is off by more than {REACH:.0f} arcseconds" if not at["error"] <= REACH else
                f"moves more than {TRAIL:.0f} arcseconds in the photo" if s["trail"] > TRAIL else
                "too faint" if s["signal"] < ENTERS else "")  # fmt: skip

    s = strength(cam, colour, seconds, at, head)
    why = (reason() if why == UNKNOWN else "") or why or reason()
    if not why:  # only now do we ask the archive about this photo
        head = HEADERS[cam](row, at)
        if "start" in head or "low" in head:
            seconds = head["exposure"]
            t = (mjd(head["start"]) if "start" in head else head["low"]) + seconds / 2 / 86400
            if abs(t - float(row["MJD"])) * 86400 > 0.5:  # the middle of the exposure, by the archive's own clock
                at = path(name, code, [t + 2400000.5])[0]
                head = HEADERS[cam](row, at)
        s = strength(cam, colour, seconds, at, head)
        why = head.get("why_not") or (
            f"public only on {head['public']}" if head["public"] > TODAY else
            "outside of every chip" if head["edge"] < 0 else
            f"less than {EDGE:.0f} arcseconds from the edge" if head["edge"] < EDGE else
            reason() or ("no colour or no limit for this filter" if s["signal"] != s["signal"] else ""))  # fmt: skip
    purpose = head.get("purpose", row["Image_target"])
    number = lambda v, d=1: "" if v is None or v != v or abs(v) == math.inf else f"{v:.{d}f}"  # noqa: E731
    return dict(zip(COLUMNS, (
        name, row["Telescope/Instrument"], cam, code, colour or "?", day(t), number(seconds, 0), number(at["V"]), number(s["faint"]), number(s["limit"]), s["source"], number(s["signal"]), number(at["error"], 2),
        number(math.hypot(at["east"], at["north"]), 0), number(s["trail"]), number(head.get("edge"), 0), "before" if t < told[0][0] else "after" if t > told[-1][0] else "between",
        "yes" if same_name(purpose, name) or head.get("aimed") else "", "yes" if any(same_site(code, c) and abs(t - m) < 0.5 for m, c in told) else "", head.get("program", ""), head.get("file", ""), head.get("chip", ""),
        number(head.get("bytes", math.nan) / 1e6), "" if why else "yes", why)))  # fmt: skip


def same_site(a: str, b: str) -> bool:
    return a == b or any(a in m and b in m for m in MOUNTAINS)


def same_name(purpose: str, name: str) -> bool:
    return name.replace(" ", "").lower() in re.sub(r"[ _-]", "", purpose).lower()


def rough(name: str) -> tuple[list[float], list[dict]]:
    """Seen from the middle of the Earth, once a day: day (JD), RA, Dec, speeds, V, error. Enough to leave out what is far too faint."""
    text = kept(f"paths/{slug(name)}.txt", lambda: ask(HORIZONS, {
        "format": "text", "COMMAND": body(name), "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'", "CENTER": "'500@399'", "START_TIME": "'1990-01-01'",
        "STOP_TIME": "'2026-12-31'", "STEP_SIZE": "'1d'", "QUANTITIES": "'1,3,4,9,36,37'", "ANG_FORMAT": "'DEG'", "CSV_FORMAT": "'YES'", "CAL_FORMAT": "'JD'",
    }))  # fmt: skip
    days = [float(line.split(",")[0]) for line in text.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()]
    return days, read_path(text)


def make_list() -> None:
    lines, count = [], Counter()
    for a in ten():
        name = a["asteroid"]
        told = reports(name)
        days, there = rough(name)
        rows, groups = [], {}
        for row in sorted(exposures(name), key=lambda r: (float(r["MJD"]), r["Image"])):
            cam, code, _ = camera(row)
            near = there[min(max(round(float(row["MJD"]) + 2400000.5 - days[0]), 0), len(there) - 1)]
            count[name, cam, "photos"] += 1
            if not near["V"] <= FAINTEST:
                count[name, cam, "faint"] += 1
                continue
            rows.append((row, cam, near))
            if code and cam != "WISE":
                groups.setdefault(code, []).append(row)
        seen = {id(r): at for code, some in groups.items() for r, at in zip(some, path(name, code, [float(r["MJD"]) + 2400000.5 for r in some]))}
        for row, cam, near in rows:
            line = judge(row, name, seen.get(id(row), near), told)
            lines.append(line)
            count[name, cam, "enter"] += line["enters"] == "yes"
        print(name, sum(x["asteroid"] == name for x in lines), "lines,", sum(x["asteroid"] == name and x["enters"] == "yes" for x in lines), "enter", flush=True)
    write(HUNTS / "2026-12-ssois-photos.csv", COLUMNS, lines)
    pairs = sorted({k[:2] for k in count})
    write(HUNTS / "2026-12-ssois-cameras.csv", ("asteroid", "camera", "photos", f"fainter_than_V{FAINTEST}", "in_the_list", "enter"), [
        dict(zip(("asteroid", "camera", "photos", f"fainter_than_V{FAINTEST}", "in_the_list", "enter"),
                 (*k, count[*k, "photos"], count[*k, "faint"], count[*k, "photos"] - count[*k, "faint"], count[*k, "enter"]))) for k in pairs])  # fmt: skip


def write(file: Path, columns, rows: list[dict]) -> None:
    with open(file, "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, columns, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(file.name, len(rows), "rows", f"{file.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    {"list": make_list}[sys.argv[1]]()
