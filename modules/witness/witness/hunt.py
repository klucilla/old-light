"""The hunt of hunts/nearby-supernovas.md: is the supernova in a ZTF photo from before its first detection in the TNS?

    uv run python -m witness.hunt control     # windows A to D. This comes first
    uv run python -m witness.hunt cut         # the cut that the false alarms allow, commit it before the next step
    uv run python -m witness.hunt search      # the window before T0
    uv run python -m witness.hunt key         # the answer key: SN 2023ixf, before the image that announced it
    uv run python -m witness.hunt judge       # one line per supernova, by the rule

Nothing is written in raw/: each cutout is measured in memory and only the numbers stay, one line per photo.
It picks up where it stopped.
"""
import csv
import http.client
import io
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings
import zlib
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates, shift
from scipy.signal import fftconvolve

from witness import key
from witness.disk import disk

HOME = Path(__file__).parents[1]
LIST, PHOTOS = HOME / "hunts" / "nearby-supernovas-list.csv", HOME / "hunts" / "nearby-supernovas-photos.csv"
CUT, RESULTS = HOME / "hunts" / "nearby-supernovas-cut.json", HOME / "hunts" / "nearby-supernovas-results.csv"
CACHE = HOME / "cache" / "hunt"
AGENT = {"User-Agent": "Mozilla/5.0 (research script)"}
SCI = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci"
WINDOWS = {"A": (-395, -365), "B": (-425, -395), "C": (-365, -335), "D": (-335, -305), "hunt": (-30, -1 / 24)}  # days from T0
MOST, SIZE, ZERO = 60, "3arcmin", 25.0
RING, NEAR, SPOTS = (8.0, 40.0), 1.5, 20  # arcseconds, arcseconds, empty spots per photo
FAKES = (17.0, 18.0, 19.0, 20.0, 21.0)
FIELDS = ["name", "window", "pid", "exposure", "days", "mjd", "exptime", "band", "field", "ccd", "q", "seeing", "status", "zp", "flux", "noise", "away", "spots", "fakes"]


class NoAnswer(Exception):
    """The archive did not answer. It is not the same as answering that it has nothing."""


class Asking:
    """How this program treats the archive. It stops asking after 3 photos in a row without an answer, or when the file `stop` exists."""

    def __init__(self) -> None:
        self.tries, self.hands, self.failed = 9, 6, 0
        self.stop = CACHE / "stop"

    def answered(self, yes: bool) -> None:
        self.failed = 0 if yes else self.failed + 1

    def paused(self) -> bool:
        return self.failed >= 3 or self.stop.exists()


ASKING = Asking()


def ask(url: str) -> bytes | None:
    """None when the archive says there is no such file. It answers 503 when it is busy, so wait and ask again."""
    for n in range(ASKING.tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException):
            pass
        time.sleep(min(3 * 1.6**n, 45))
    raise NoAnswer(url)


def kept(name: str, url: str) -> bytes:
    path = CACHE / name
    if not path.exists():
        data = ask(url)
        CACHE.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".part")  # a file cut in the middle never passes for a whole one
        part.write_bytes(data or b"")
        part.replace(path)
    return disk(path)


def position(name: str, ra: float, dec: float) -> tuple[float, float]:
    """Where the public ZTF alerts put it, or the position of the list. The dates of the alerts are not shown here."""
    query = urllib.parse.urlencode({"ra": ra, "dec": dec, "radius": 3})
    items = json.loads(kept(f"alerts-{name}.json", f"https://api.alerce.online/ztf/v1/objects?{query}") or b"{}").get("items", [])
    if not items:
        return ra, dec
    return float(np.median([i["meanra"] for i in items])), float(np.median([i["meandec"] for i in items]))


def photos(name: str, ra: float, dec: float, t0: float, window: str) -> list[dict]:
    """Every photo of the window that covers the point, at most MOST of them."""
    start, end = (t0 + d + 2400000.5 for d in WINDOWS[window])
    query = urllib.parse.urlencode({
        "POS": f"{ra},{dec}", "ct": "csv", "WHERE": f"obsjd>{start:.5f} AND obsjd<{end:.5f}",
        "COLUMNS": "pid,expid,obsjd,exptime,filefracday,field,filtercode,ccdid,imgtypecode,qid,seeing",
    })
    text = kept(f"photos-{name}-{window}.csv", f"https://irsa.ipac.caltech.edu/ibe/search/ztf/products/sci?{query}").decode()
    rows = [r for r in csv.DictReader(io.StringIO(text)) if float(r["obsjd"]) + float(r["exptime"]) / 86400 < end]
    rows.sort(key=lambda r: float(r["obsjd"]))
    if len(rows) > MOST:
        rows = rows[-MOST:] if window == "hunt" else [rows[i] for i in np.linspace(0, len(rows) - 1, MOST).round().astype(int)]
    return rows


def fit(image: np.ndarray, psf: np.ndarray) -> np.ndarray:
    """For every pixel, the brightness of a star centred there: a least squares fit of the point shape."""
    return fftconvolve(image, psf[::-1, ::-1], mode="same") / float((psf**2).sum())


def look(fitted: np.ndarray, x: float, y: float, step: float) -> tuple[float, float]:
    """The fit at the point, and how many arcseconds away the nearest peak is."""
    n = 3.0 / step
    gy, gx = np.mgrid[-n : n + 0.01 : 0.2, -n : n + 0.01 : 0.2]
    near = map_coordinates(fitted, [y + gy, x + gx], order=3, mode="nearest")
    near[np.hypot(gx, gy) > n] = -np.inf
    top = np.unravel_index(np.argmax(near), near.shape)
    return float(map_coordinates(fitted, [[y], [x]], order=3, mode="nearest")[0]), float(np.hypot(gx[top], gy[top]) * step)


def measure(image: np.ndarray, head: fits.Header, psf: np.ndarray, ra: float, dec: float, seed: int) -> dict:
    """The numbers of one photo, all on the scale where magnitude is ZERO - 2.5 log10(flux)."""
    x, y = (float(v) for v in WCS(head).all_world2pix(ra, dec, 0))
    bad = ~np.isfinite(image) | (image < -9000)
    step = 1.012
    j, i = np.mgrid[0 : image.shape[0], 0 : image.shape[1]]
    r = np.hypot(i - x, j - y) * step
    if not (8 < x < image.shape[1] - 9 and 8 < y < image.shape[0] - 9) or bad[r < 4].any():
        return {"status": "unusable at the spot"}
    clean = np.where(bad, 0, image).astype("f8")
    scale = 10 ** (0.4 * (ZERO - head["MAGZP"]))
    fitted = fit(clean, psf)
    ring = (r > RING[0]) & (r < RING[1]) & ~bad
    middle = float(np.median(fitted[ring]))
    noise = float(1.4826 * np.median(np.abs(fitted[ring] - middle)))
    if ring.sum() < 500 or noise <= 0:
        return {"status": "unusable around it"}
    flux, away = look(fitted, x, y, step)
    dice = np.random.default_rng(seed)
    spots, fakes = [], {}
    for k in range(SPOTS + len(FAKES)):
        while True:
            d, a = RING[0] + (RING[1] - RING[0]) * dice.random() ** 0.5, 2 * np.pi * dice.random()
            sx, sy = x + d / step * np.cos(a), y + d / step * np.sin(a)
            if 14 < sx < image.shape[1] - 15 and 14 < sy < image.shape[0] - 15:
                break
        if k < SPOTS:
            f, e = look(fitted, sx, sy, step)
        else:
            m = FAKES[k - SPOTS]
            star = np.zeros_like(clean)
            cx, cy, h = round(sx), round(sy), psf.shape[0] // 2
            x0, y0 = max(cx - h, 0), max(cy - h, 0)
            part = shift(psf, (sy - cy, sx - cx), order=3)[y0 - cy + h : image.shape[0] - cy + h, x0 - cx + h : image.shape[1] - cx + h]
            star[y0 : y0 + part.shape[0], x0 : x0 + part.shape[1]] = part * 10 ** (0.4 * (head["MAGZP"] - m))
            f, e = look(fit(clean + star, psf), sx, sy, step)
        pair = [round((f - middle) / noise, 2), round(e, 2)]
        spots.append(pair) if k < SPOTS else fakes.__setitem__(FAKES[k - SPOTS], pair)
    return {"status": "ok", "zp": round(head["MAGZP"], 3), "flux": round((flux - middle) * scale, 3), "noise": round(noise * scale, 3), "away": round(away, 2),
            "spots": json.dumps(spots, separators=(",", ":")), "fakes": json.dumps(fakes, separators=(",", ":"))}


def address(p: dict) -> str:
    day = p["filefracday"]
    return f"{SCI}/{day[:4]}/{day[4:8]}/{day[8:]}/ztf_{day}_{int(p['field']):06d}_{p['filtercode']}_c{int(p['ccdid']):02d}_{p['imgtypecode']}_q{p['qid']}"


def difference(p: dict, ra: float, dec: float, size: str = SIZE, get: Callable = ask) -> tuple[np.ndarray, fits.Header] | None:
    data = get(f"{address(p)}_scimrefdiffimg.fits.fz?center={ra:.6f},{dec:.6f}&size={size}&gzip=false")
    if not data:
        return None
    with fits.open(io.BytesIO(data)) as f:
        hdu = next(h for h in f if h.data is not None)
        return hdu.data.astype("f4"), hdu.header


def one(name: str, window: str, p: dict, ra: float, dec: float, t0: float, get: Callable = ask) -> dict:
    mjd = float(p["obsjd"]) - 2400000.5
    row = {"name": name, "window": window, "pid": p["pid"], "exposure": p["filefracday"], "days": round(mjd - t0, 4), "mjd": round(mjd, 5), "exptime": p["exptime"],
           "band": p["filtercode"], "field": p["field"], "ccd": p["ccdid"], "q": p["qid"], "seeing": p["seeing"]}
    found = difference(p, ra, dec, get=get)
    shape = get(f"{address(p)}_diffimgpsf.fits") if found else None
    if not found or not shape:
        return row | {"status": "no difference image"}
    with fits.open(io.BytesIO(shape)) as f:
        psf = f[0].data.astype("f8")
    row["sum"] = f"{zlib.crc32(psf.tobytes(), zlib.crc32(found[0].tobytes())):08x}"  # of the pixels, so that hunt 3 can compare two downloads
    return row | measure(*found, psf / psf.sum(), ra, dec, seed=int(p["pid"]) % 2**32)


def supernovas(path: Path = LIST) -> list[dict]:
    return [s | {"ra": float(s["ra"]), "dec": float(s["dec"]), "mjd0": float(Time(s["t0"]).mjd)} for s in read(path)]


def read(path: Path = PHOTOS) -> list[dict]:
    if not path.exists():
        return []
    return list(csv.DictReader(io.StringIO(disk(path).decode("utf8"))))


def mend(path: Path) -> None:
    """Throws away the end of a table that was being written when the computer stopped: a line cut in the middle, or zeros."""
    if path.exists():
        data = disk(path)
        whole = data.split(b"\0")[0]
        whole = whole[: whole.rfind(b"\n") + 1]
        if whole != data:
            part = path.with_suffix(".part")
            part.write_bytes(whole)
            part.replace(path)


def run(windows: list[str], targets: list[dict], path: Path = PHOTOS, fields: list[str] = FIELDS, run_id: str = "") -> int:
    """Gives back how many photos, or lists of photos, are left without an answer."""
    mend(path)
    done = {(r["name"], r["window"], r["pid"]) for r in read(path)}
    lock, trouble = threading.Lock(), []
    new = not path.exists() or not path.stat().st_size
    with path.open("a", encoding="utf8", newline="") as f, ThreadPoolExecutor(ASKING.hands) as pool:
        out = csv.DictWriter(f, fields, lineterminator="\n", extrasaction="ignore")
        if new:
            out.writeheader()

        def work(job: tuple) -> None:
            if ASKING.paused():
                trouble.append((job[0], job[1], "not asked"))
                return
            try:
                row = one(*job)
                ASKING.answered(True)
            except (NoAnswer, OSError) as error:
                ASKING.answered(False)
                trouble.append((job[0], job[1], str(error)[:120]))
                return
            with lock:
                out.writerow(row | {"run": run_id})
                f.flush()
                os.fsync(f.fileno())

        jobs = []
        for s in targets:
            if ASKING.paused():
                trouble.append((s["name"], "list of photos", "not asked"))
                continue
            try:
                ra, dec = position(s["name"], s["ra"], s["dec"])
                for w in windows:
                    rows = photos(s["name"], ra, dec, s["mjd0"], w)
                    jobs += [(s["name"], w, p, ra, dec, s["mjd0"]) for p in rows if (s["name"], w, p["pid"]) not in done]
            except NoAnswer as error:
                ASKING.answered(False)
                trouble.append((s["name"], "list of photos", str(error)[:120]))
        print(len(jobs), "photos to measure", flush=True)
        for n, _ in enumerate(pool.map(work, jobs), 1):
            if n % 100 == 0:
                print(n, "of", len(jobs), len(trouble), "without answer", flush=True)
    print("without answer:", len(trouble), trouble[:5])
    return len(trouble)


def signals(rows: list[dict]) -> list[dict]:
    """Adds to each usable photo `snr`: brightness minus the zero level of window A, over the noise, over how restless the spot is.

    The zero level can only take light away: below zero it counts as zero, or a few bad photos in A would invent a star.

    `restless` is the spread of the signals of window A, never less than 1. It is 1 at a quiet spot and large where the
    subtraction of a bright galaxy core fails. `zero` says if there was a zero level, `history` if A had 3 photos or more.
    """
    rows = [r for r in rows if r["status"] == "ok"]
    level, quiet = defaultdict(list), defaultdict(list)
    for r in rows:
        if r["window"] == "A":
            level[r["name"], r["field"], r["ccd"], r["q"], r["band"]].append((r["pid"], float(r["flux"])))
    for r in rows:
        others = [f for pid, f in level[r["name"], r["field"], r["ccd"], r["q"], r["band"]] if pid != r["pid"]]
        r["zero"] = len(others) >= 3
        r["snr"] = (float(r["flux"]) - (max(0.0, float(np.median(others))) if r["zero"] else 0)) / float(r["noise"])
        if r["window"] == "A":
            quiet[r["name"]].append(r["snr"])
    for r in rows:
        a = quiet[r["name"]]
        r["history"] = len(a) >= 3
        r["restless"] = max(1.0, 1.4826 * float(np.median(np.abs(np.array(a) - np.median(a))))) if r["history"] else 1.0
        r["snr"] /= r["restless"]
    return rows


def hits(rows: list[dict], window: str, cut: float) -> list[dict]:
    """Photos of the window that pass the cut of the rule. `rows` comes from `signals`."""
    loudest = defaultdict(lambda: -np.inf)
    for r in rows:
        if r["window"] == "A":
            loudest[r["name"]] = max(loudest[r["name"]], r["snr"])
    return [r for r in rows if r["window"] == window and r["snr"] >= cut and float(r["away"]) <= NEAR and r["snr"] > loudest[r["name"]]]


def choose_cut() -> None:
    """Raises the cut until window D, scaled to the size of the hunt, promises less than one false hit."""
    everything = read()
    if any(r["window"] == "hunt" for r in everything):
        raise SystemExit("The hunt window is already open. The cut had to come first")
    size = 0
    got = {(r["name"], r["window"], r["pid"]) for r in everything}
    for s in supernovas():
        place = position(s["name"], s["ra"], s["dec"])
        size += len(photos(s["name"], *place, s["mjd0"], "hunt"))
        if any((s["name"], w, p["pid"]) not in got for w in "ABCD" for p in photos(s["name"], *place, s["mjd0"], w)):
            raise SystemExit(f"The control of {s['name']} is not complete")
    names = {s["name"] for s in supernovas()}
    rows = signals([r for r in everything if r["name"] in names])
    d = [r for r in rows if r["window"] == "D"]
    cut = 5.0
    while (false := len(hits(rows, "D", cut))) * size / len(d) >= 1:
        cut += 0.5
    spots = [p for r in rows for p in json.loads(r["spots"])]
    answer = {"cut": cut, "photos_in_d": len(d), "hits_in_d": false, "photos_to_search": size, "expected_false_hits": round(false * size / len(d), 2),
              "hits_in_d_at_5": len(hits(rows, "D", 5.0)), "photos_in_b_and_c": sum(r["window"] in "BC" for r in rows), "hits_in_b_and_c": sum(len(hits(rows, w, cut)) for w in "BC"),
              "empty_spots": len(spots), "hits_in_empty_spots": sum(s >= cut and e <= NEAR for s, e in spots)}
    CUT.write_text(json.dumps(answer, indent=1) + "\n", encoding="utf8", newline="\n")
    print(answer)
    print("restless spots:", {r["name"]: round(r["restless"], 1) for r in rows if r["restless"] > 2})
    print("no history:", sorted(names - {r["name"] for r in rows if r["history"]}))


def asteroids(ra: float, dec: float, mjd: float, radius: float = 10) -> list[str]:
    """Known asteroids within `radius` arcseconds at that moment, seen from Palomar, from SkyBoT."""
    query = urllib.parse.urlencode({"-ep": f"{mjd + 2400000.5:.6f}", "-ra": ra, "-dec": dec, "-rs": radius, "-mime": "text", "-output": "basic", "-observer": "I41"})
    for wait in (5, 20, 60, 0):
        data = ask(f"https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?{query}")
        if data == b"":  # it answers 204, with nothing inside, when there is no asteroid there
            return []
        text = (data or b"").decode("utf8", "replace")
        if "# Flag: 1" in text:
            break
        time.sleep(wait)
    else:
        raise NoAnswer(f"SkyBoT: {text[:80]}")
    return [line.split("|")[1].strip() for line in text.splitlines() if "|" in line and not line.startswith("#")]


def answer_key(cut: float = 5.0, path: Path | None = None) -> None:
    """The search has to find the ZTF photo that saw SN 2023ixf first, and nothing a year before."""
    path = path or CACHE / "key.csv"
    if run(["A", "B", "hunt"], [{"name": "2023ixf", "ra": key.RA, "dec": key.DEC, "mjd0": key.ANNOUNCED}], path):
        raise NoAnswer("the answer key is not complete")
    rows = signals(read(path))
    found, early = hits(rows, "hunt", cut), hits(rows, "B", cut)
    print("before the announcement:", [(r["exposure"], r["band"], round(r["snr"], 1)) for r in found], "a year before:", len(early), "restless:", round(rows[0]["restless"], 1))
    if {r["exposure"] for r in found} != {"20230519322986"} or early:
        raise SystemExit("The answer key does not pass")


def verdict(missing: int, usable: int, found: list[dict], rock: bool = False, history: bool = True) -> str:
    """The words of the rule. Two hits must be two exposures: one exposure can be in the archive twice, where two fields overlap."""
    if missing:
        return "not checked"
    if not usable:
        return "no photo"
    if found and not history:  # with no quiet photos from before, old light at the spot could pass for the star
        return "lead"
    if len({r["exposure"] for r in found}) >= 2 or (found and max(r["snr"] for r in found) >= 10 and not rock):
        return "seen"
    return "lead" if found and not rock else "nothing"


def judged(targets: list[dict], everything: list[dict], cut: float, windows: list[str]) -> list[dict]:
    """One line per supernova, by the rule. `everything` is what `read` gives."""
    table = []
    rows = signals([dict(r) for r in everything])
    before = hits(rows, "hunt", cut)
    for s in targets:
        name = s["name"]
        ra, dec = position(name, s["ra"], s["dec"])
        got = {(r["window"], r["pid"]) for r in everything if r["name"] == name}
        asked = [(w, p["pid"]) for w in windows for p in photos(name, ra, dec, s["mjd0"], w)]
        usable = [r for r in rows if r["name"] == name and r["window"] == "hunt"]
        found = sorted((r for r in before if r["name"] == name), key=lambda r: float(r["mjd"]))
        missing = sum(a not in got for a in asked)
        single = len({r["exposure"] for r in found}) == 1
        rocks = asteroids(ra, dec, float(found[0]["mjd"])) if single else []
        best = max(usable, key=lambda r: r["snr"], default=None)
        table.append({
            "name": name, "t0": s["t0"], "verdict": verdict(missing, len(usable), found, bool(rocks), all(r["history"] for r in usable)), "control_photos": sum(w != "hunt" for w, _ in asked), "photos_before_t0": sum(w == "hunt" for w, _ in asked),
            "usable_before_t0": len(usable), "without_answer": missing, "restless": round(usable[0]["restless"], 1) if usable else "", "history": all(r["history"] for r in usable) if usable else "", "hits": len(found), "best_signal": round(best["snr"], 1) if best else "", "best_days": best["days"] if best else "",
            "typical_limit": round(np.median([ZERO - 2.5 * np.log10(cut * float(r["noise"]) * r["restless"]) for r in usable]), 1) if usable else "", "first_hit_mjd": found[0]["mjd"] if found else "",
            "first_hit_exposure": found[0]["exposure"] if found else "", "asteroid": " ".join(rocks),
        })
    return table


def judge() -> None:
    table = judged(supernovas(), read(), json.loads(CUT.read_text(encoding="utf8"))["cut"], list(WINDOWS))
    with RESULTS.open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f, table[0], lineterminator="\n")
        out.writeheader()
        out.writerows(table)
    count = defaultdict(int)
    for r in table:
        count[r["verdict"]] += 1
    print(dict(count))
    for r in table:
        if r["hits"]:
            print(r)


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    match sys.argv[1]:
        case "control":
            run(["A", "B", "C", "D"], supernovas())
        case "cut":
            choose_cut()
        case "search":
            if not CUT.exists():
                raise SystemExit("First the control and the cut")
            run(["hunt"], supernovas())
        case "judge":
            judge()
        case "key":
            answer_key()
