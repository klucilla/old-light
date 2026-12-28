"""Hunt 4: the supernovae that could not be tested, at their better places. The rule is in hunts/2026-12-better-places.md

uv run --group build python -X utf8 -m stars.again key        # the answer key, SN 1895B, against the table of hunt 2
uv run --group build python -X utf8 -m stars.again run 1      # the first measurement
uv run --group build python -X utf8 -m stars.again run 2      # the second, in another process, from the disk again
uv run --group build python -X utf8 -m stars.again same       # are the two equal? Then the tables
uv run --group build python -X utf8 -m stars.again fetch      # downloads every plate that passes once more, and compares
uv run --group build python -X utf8 -m stars.again show       # the picture of SN 1917A

Each plate is saved as it finishes, so a run that stops goes on from there.
"""
import base64
import csv
import gzip
import hashlib
import io
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace

import numpy as np

from . import api, before, disk
from .early import listed
from .early_run import HERE, KEY, OUT as HUNT2, jobs, limit, picture, places, verdict

OUT = HERE / "hunts" / "2026-12-better-places"
WORK = HERE / "cache" / "again"
MIDDLE = (before.BOX - 1) / 2
STAY = 6  # arcseconds between the peaks of two plates that count together
NOISY = 4  # empty places, of 400, that may pass before the plate counts as too noisy
FIELDS = ["sn", "kind", "plate", "days", "depth", "same_camera", "tied", "moved", "used", "score", "off", "peak", "neighbours", "higher", "part", "part_peak", "grew", "past", "east", "north", "empty", "empty_passing", "answer"]


def spots() -> np.ndarray:
    """400 places of the sky around the supernova, at least an arcminute away: the same for every plate."""
    a = np.random.default_rng(1895).uniform(-MIDDLE + before.EDGE, MIDDLE - before.EDGE, (1200, 2))
    return a[np.hypot(*a.T) > 60 / before.PIXEL][:400]


def summit(a: np.ndarray, x: float, y: float, reach: float) -> tuple[float, float]:
    """Arcseconds to the east and to the north of the highest point of the circle."""
    r = int(np.ceil(reach))
    x0, y0 = int(round(x)), int(round(y))
    yy, xx = np.mgrid[y0 - r: y0 + r + 1, x0 - r: x0 + r + 1]
    k = np.nanargmax(np.where(np.hypot(xx - x, yy - y) <= reach, a[y0 - r: y0 + r + 1, x0 - r: x0 + r + 1], np.nan))
    return round(float(x - xx.flat[k]) * before.PIXEL, 1), round(float(yy.flat[k] - y) * before.PIXEL, 1)


def look(job) -> dict:
    sn, kind, plate, others, same, circle, _ = job
    row = {"sn": sn.name, "kind": kind, "plate": plate["plate"], "solution": plate["solution"], "days": round(plate["jd"] - sn.found, 1), "depth": round(plate["limit"], 1), "same_camera": same}
    try:
        r = before.compare(plate, others, sn.ra, sn.dec, circle, sn.mag)
    except Exception as error:
        return row | {"answer": f"no picture ({type(error).__name__}: {str(error)[:60]})", "sums": dict(disk.SUMS)}
    row |= {k: r[k] for k in ("tied", "moved", "score", "off", "peak", "part", "part_peak", "neighbours", "higher", "used") if k in r}
    if not r["fits"]:
        return row | {"answer": "not tested: " + r["why"], "sums": dict(disk.SUMS)}
    reach, middle = circle / before.PIXEL, MIDDLE + r["place"]
    row["at"] = {"new": summit(r["map"], *middle, reach), "grew": summit(r["gain"], *middle, reach)}
    row["empties"] = []
    for x, y in spots() + middle:
        high, _, top = before.score(r["map"], x, y, reach)
        gain, _, gain_top = before.score(r["gain"], x, y, reach)
        row["empties"].append([high, top, gain, gain_top])
    if circle and kind != "key":
        picture(kind, plate, r["picture"], r["map"], r["place"], replace(sn, name=sn.name.replace(" ", "")), f"score {r['score']} off {r['off']} higher {r['higher']}/{r['neighbours']} part {r['part']}")
    return row | {"answer": "tested", "sums": dict(disk.SUMS)}


def plain(x):
    return x.item() if isinstance(x, np.generic) else str(x)


def judge(rows: list[dict]) -> None:
    """The rule of hunt 2 at the place of the supernova, and then the same whole rule at each empty place."""
    for r in rows:
        if "empties" not in r:
            continue
        past = [o for o in rows if o["sn"] == r["sn"] and o["kind"] == "older" and o["plate"] != r["plate"] and "empties" in o]
        verdict(r, past)
        way = "grew" if r["answer"] == "PASS grew" else "new"
        r["east"], r["north"] = r["at"][way]
        high = np.array([e[0] for e in r["empties"]], float)
        r["empty"] = int(np.isfinite(high).sum())
        r["empty_passing"] = 0
        for i, (score, top, gain, gain_top) in enumerate(r["empties"]):
            if not np.isfinite(score):
                continue
            fake = {"score": round(score, 1), "peak": top, "part": round(gain, 3), "part_peak": gain_top, "neighbours": r["empty"] - 1, "higher": int((high >= score).sum()) - 1}
            was = [{"score": round(o["empties"][i][0], 1), "part": round(o["empties"][i][2], 3)} for o in past if np.isfinite(o["empties"][i][0])]
            verdict(fake, was)
            r["empty_passing"] += fake["answer"].startswith("PASS")
        if r["answer"].startswith("PASS") and r["empty_passing"] > NOISY:
            r["answer"] = "too noisy: " + r["answer"]


def chosen() -> list:
    names, out = {s.name: s for s in listed()}, []
    for r in csv.DictReader(open(OUT / "places.csv", encoding="utf8")):
        if r["enters"] == "yes":
            sn = names[r["sn"].split()[0]]
            out.append((replace(sn, name=r["sn"], ra=float(r["ra"]), dec=float(r["dec"])), float(r["circle"])))
    return out


def name(j) -> str:
    return f"{j[0].name}|{j[1]}|{j[2]['plate']}|{j[2]['solution']}"


def measure(todo: list, run: str) -> list[dict]:
    WORK.mkdir(parents=True, exist_ok=True)
    file = WORK / f"run-{run}.jsonl"
    done = {}
    if file.exists():
        for line in file.read_text(encoding="utf8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue  # cut in the middle when the run stopped
            done[r["name"]] = r
    left = [j for j in todo if name(j) not in done]
    print(len(todo), "plates,", len(left), "to measure", flush=True)
    with ProcessPoolExecutor(4) as pool, open(file, "a", encoding="utf8") as f:
        wait = {pool.submit(look, j): name(j) for j in left}
        for n, future in enumerate(as_completed(wait), 1):
            r = json.loads(json.dumps(future.result() | {"name": wait[future]}, default=plain))
            f.write(json.dumps(r) + "\n")
            f.flush()
            done[r["name"]] = r
            if n % 20 == 0:
                print(n, flush=True)
    return [done[name(j)] for j in todo]


def download(todo: list) -> None:
    asks = {(p["plate"], p["solution"], j[0].ra, j[0].dec): (p, j[0]) for j in todo for p in [j[2], *j[3]]}
    print(len(asks), "cutouts", flush=True)

    def fetch(pair):
        try:
            before.cutout(pair[0], pair[1].ra, pair[1].dec)
        except Exception as error:
            print("no cutout", pair[0]["plate"], str(error)[:80], flush=True)

    api.many([lambda q=q: fetch(q) for q in asks.values()], 4)
    for sn in {j[0].name: j[0] for j in todo}.values():
        before.sky(sn.ra, sn.dec)


def table(file, rows: list[dict], fields: list[str]) -> None:
    with open(file, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def key() -> None:
    sn = next(s for s in listed() if s.name == "1895B")
    ra, dec, exact = places()["1895B"]
    sn = replace(sn, ra=round(float(ra), 5), dec=round(float(dec), 5))
    todo = jobs(sn, 30, exact, KEY)
    download(todo)
    rows = measure(todo, "key")
    judge(rows)
    was = {r["plate"]: r for r in csv.DictReader(open(HUNT2 / "key.csv", encoding="utf8"))}
    wrong = 0
    for r in rows:
        old = was.pop(r["plate"])
        equal = r["answer"] == old["answer"] and all(str(r.get(k, "")) == old[k] for k in ("score", "off", "part", "grew", "higher"))
        wrong += not equal
        print("same" if equal else "DIFFERENT", *[r.get(k, "-") for k in FIELDS], "" if equal else old, flush=True)
    print("plates", len(rows), "different", wrong, "missing", len(was))
    table(OUT / "key.csv", rows, FIELDS)


def run(which: str) -> None:
    todo = [j for sn, circle in chosen() for j in jobs(sn, 30, False, circle=circle)]
    download(todo)
    rows = measure(todo, which)
    judge(rows)
    blind = [(j, [o for o in rows if o["sn"] == j[0].name and o["kind"] == "older" and "empties" in o]) for j, r in zip(todo, rows) if "empties" in r and j[1] != "older"]
    with ProcessPoolExecutor(4) as pool:
        limits = list(pool.map(limit, *zip(*blind)))
    for one, (j, _) in zip(limits, blind):
        one["kind"] = j[1]
    sums = {}
    for r in rows:
        for file, seen in r.pop("sums").items():
            if sums.setdefault(file, seen) != seen:
                raise SystemExit(f"{file} was read twice and the two are not the same")
        r.pop("empties", None)
    (WORK / f"done-{which}.json").write_text(json.dumps({"rows": rows, "limits": limits, "sums": sums}, default=plain), encoding="utf8")
    print("done", which, len(rows), "plates", len(sums), "files")


def both() -> dict:
    a, b = (json.loads((WORK / f"done-{n}.json").read_text(encoding="utf8")) for n in "12")
    for part in ("rows", "limits", "sums"):
        if json.dumps(a[part], sort_keys=True) != json.dumps(b[part], sort_keys=True):
            raise SystemExit(f"The two runs do not agree: {part}. Stop here")
    print("The two runs are equal:", len(a["rows"]), "plates,", len(a["limits"]), "limits,", len(a["sums"]), "files with the same sum")
    return a


def same() -> None:
    a = both()
    table(OUT / "plates.csv", a["rows"], FIELDS)
    table(OUT / "limits.csv", a["limits"], ["sn", "kind", "plate", "days", "planted", "limit", "stars"])
    for r in a["rows"]:
        if r["kind"] != "older" or not r["answer"].startswith(("nothing", "not", "no ")):
            print(*[r.get(k, "-") for k in FIELDS])
    for group in (("window",), ("after",), ("older",)):
        tested = [r for r in a["rows"] if r["kind"] in group and "empty" in r]
        print(group[0], "plates", len(tested), "passing", sum(r["answer"].startswith("PASS") for r in tested), "| empty places", sum(r["empty"] for r in tested), "passing", sum(r["empty_passing"] for r in tested))


def fetch() -> None:
    """Asks Harvard again for the plates that pass, and for the ones each was compared with, without touching the saved copy."""
    passing = {(r["sn"], r["plate"], r["solution"]) for r in both()["rows"] if "PASS" in r["answer"] and r["kind"] != "older"}
    from astropy.io import fits

    def pixels(answer) -> str:
        page = fits.open(io.BytesIO(gzip.decompress(base64.b64decode(answer))))[0]
        return hashlib.sha256(page.data.tobytes()).hexdigest()

    for sn, circle in chosen():
        for j in jobs(sn, 30, False, circle=circle):
            if (sn.name, j[2]["plate"], j[2]["solution"]) not in passing or j[1] == "older":
                continue
            for p in [j[2], *j[3]]:
                body = {"plate_id": p["plate"], "solution_number": p["solution"], "center_ra_deg": sn.ra, "center_dec_deg": sn.dec}
                new = pixels(api.get("cutout", body))
                print(sn.name, j[2]["plate"], p["plate"], "same" if new == pixels(api.ask("cutout", **body)) else "DIFFERENT", flush=True)


def show() -> None:
    """The place of SN 1917A on four plates, with the circle of the rule."""
    from PIL import Image, ImageDraw
    from scipy import ndimage

    sn, circle = next(x for x in chosen() if x[0].name == "1917A")
    known = {p["plate"]: p for j in jobs(sn, 30, False, circle=circle) for p in [j[2], *j[3]]}
    sheet, half = Image.new("L", (1095, 290), 255), 45
    for k, (plate, words) in enumerate({"mc12979": "26 June 1917", "mc13074": "31 July 1917", "mc13102": "5 August 1917", "mc19058": "1922"}.items()):
        a = before.cutout(known[plate], sn.ra, sn.dec)
        place, _, _ = before.anchor(a, known[plate], sn.ra, sn.dec)
        x, y = np.round(place + MIDDLE).astype(int)
        part = ndimage.gaussian_filter(a, 1.5)[y - half: y + half, x - half: x + half][::-1]
        low, high = np.percentile(part, [30, 99.5])
        tile = Image.fromarray(np.uint8(255 - np.clip((part - low) / (high - low), 0, 1) * 240)).resize((270, 270))
        r = circle / before.PIXEL * 3
        ImageDraw.Draw(tile).ellipse((135 - r, 135 - r, 135 + r, 135 + r), outline=120)
        sheet.paste(tile, (275 * k, 20))
        ImageDraw.Draw(sheet).text((275 * k + 4, 4), f"{words}, {plate}", 0)
    sheet.save(OUT / "1917A.png", optimize=True)


if __name__ == "__main__":
    {"key": key, "run": lambda: run(sys.argv[2]), "same": same, "fetch": fetch, "show": show}[sys.argv[1]]()
