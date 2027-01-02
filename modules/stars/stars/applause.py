"""APPLAUSE, the plates of other observatories. The rule is in hunts/2026-12-applause.md.

    python -X utf8 -m stars.applause account --out <folder> --stars 1    # only on GitHub: one star first, to see how heavy it is
    python -X utf8 -m stars.applause account --out <folder>              # then the short account, before the rule is closed
    python -X utf8 -m stars.applause key --out <folder>                  # the two proofs, in stars/applause_search.py: the answer key
    python -X utf8 -m stars.applause ordinary --out <folder>             # and the false alarm
    python -X utf8 -m stars.applause key --out <folder> --stored         # the same again, from the answers in the folder. It asks for nothing and needs no key

The account counts plates. It asks for no brightness of any star. The proofs ask for it, but never for one of the 477. One question at a time, small ones. What already came stays in the folder,
so a second run with the same folder goes on from there. On GitHub that only holds if the workflow brings the folder back.
"""
import argparse
import csv
import json
import math
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from . import daily

SITE = "https://www.plate-archive.org/tap/sync"
STARS = Path(__file__).resolve().parents[1] / "hunts" / "2026-12-500-stars" / "table.csv"
LISTS = Path(__file__).resolve().parents[1] / "hunts" / "2026-12-applause"
SIDE, NEAR, WIDE, OURS = 1024, 3.0, 10.0, 20.0  # the pixels of the sky that APPLAUSE uses, and arcseconds: on the star, around it, and too near one of the 477
BATCH, PLATES, PAUSE, WAIT, REST = 2, 300, 3.0, 180, 60.0  # the service stops a question after about 10 seconds, and ten stars together take that long
LONGEST = 100 * 60  # seconds for one run


class Stop(Exception):
    """In words of ours. The answer of the server is never shown."""


class Slow(Stop):
    """The service itself stopped the question."""


class Still(urllib.request.HTTPRedirectHandler):
    """The key goes to the address we wrote and nowhere else."""

    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(Still)


def pixel(ra: float, dec: float, side: int = SIDE) -> int:
    """The HEALPix pixel of a place, in the nested order (Gorski and others, 2005)."""
    z, t = math.sin(math.radians(dec)), (ra % 360) / 90
    if abs(z) <= 2 / 3:
        a, b = side * (0.5 + t), side * z * 0.75
        up, down = math.floor(a - b), math.floor(a + b)
        i, j = up // side, down // side
        face = (i & 3) + 4 if i == j else i & 3 if i < j else (j & 3) + 8
        x, y = down % side, side - up % side - 1
    else:
        q = min(3, int(t))
        far = side * math.sqrt(3) * math.cos(math.radians(dec)) / math.sqrt(1 + abs(z))  # keeps its digits near the poles
        a, b = min(side - 1, int((t - q) * far)), min(side - 1, int((1 - t + q) * far))
        face, x, y = (q, side - b - 1, side - a - 1) if z > 0 else (q + 8, a, b)
    out = 0
    for k in range(side.bit_length() - 1):
        out |= (x >> k & 1) << 2 * k | (y >> k & 1) << 2 * k + 1
    return face * side * side + out


def ask(sql: str, key: str) -> list[dict]:
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "PostgreSQL", "QUERY": sql}).encode()
    head = {"User-Agent": daily.AGENT, "Authorization": f"Token {key}"}
    first = re.search(r"SELECT (?:DISTINCT )?(?:\w\.)?(\w+)", sql)[1]
    try:
        with OPENER.open(urllib.request.Request(SITE, body, head), timeout=WAIT) as r:
            text = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            raise Stop("APPLAUSE sent us to another address, and the key does not go there") from None
        said = e.read(20000)
        if b"statement timeout" in said:
            raise Slow("the question was too slow for the service, twice. What came is kept") from None
        if e.code == 504:  # the door of the service got tired of waiting for the database
            raise Slow("the service did not answer in time, twice. What came is kept") from None
        raise Stop("the database has no free connection" if b"connection slots" in said else f"APPLAUSE refused the question, HTTP {e.code}") from None
    except (OSError, ValueError):
        raise Stop("APPLAUSE did not answer") from None
    finally:
        time.sleep(PAUSE)
    if "connection slots" in text[:20000]:
        raise Stop("the database has no free connection")
    return table(text, first)


def table(text: str, first: str) -> list[dict]:
    """The lines of a VOTable, as words, with an empty word where there is no value. The service answers in this form whatever `FORMAT` asks for."""
    try:
        root = ET.fromstring(text.replace("\0", ""))
    except ET.ParseError:
        raise Stop("the answer is not a whole VOTable") from None
    part = lambda name: root.iterfind(f".//{{*}}{name}")
    said = {i.get("value") for i in part("INFO") if i.get("name") == "QUERY_STATUS"}
    if "OVERFLOW" in said:  # its limit is 5 million lines
        raise Stop("the answer was cut at the limit of the service")
    if said != {"OK"}:
        raise Stop("the service says that the question failed")
    names = [f.get("name") for f in part("FIELD")]
    rows = [[d.text or "" for d in line] for line in part("TR")]
    if names[:1] != [first] or any(len(r) != len(names) for r in rows):
        raise Stop("the answer is not the table that we asked for")
    return [dict(zip(names, r)) for r in rows]


def places(stars: list[dict]) -> str:
    """In the words of the service itself, whose search around a place uses the index of `pos`. Any other way would read four billion lines."""
    return " OR ".join(f"pos <@ scircle(spoint(RADIANS({s['ra']:.6f}), RADIANS({s['dec']:.6f})), RADIANS({s.get('reach', WIDE) / 3600:.6f}))" for s in stars)


class Desk:
    """One question at a time, and every answer is kept in a folder, so nothing is asked twice."""

    def __init__(self, out: Path, key: str | None):
        out.mkdir(parents=True, exist_ok=True)
        self.out, self.key, self.end, self.slow, self.asked = out, key, time.monotonic() + LONGEST, 0.0, 0

    def kept(self, name: str, sql: str, clean=lambda rows: rows) -> list[dict]:
        """`clean` takes away, before anything is saved, the lines that nobody may see yet."""
        file = self.out / f"{name}.json"
        if not file.exists():
            if self.key is None:
                raise Stop(f"the answer {name} is not in the folder")
            if time.monotonic() > self.end:
                raise Stop("no time left: run it again and it goes on")
            start = time.monotonic()
            self.asked += 1
            file.write_text(json.dumps(clean(ask(sql, self.key))), encoding="utf8")
            self.slow = max(self.slow, time.monotonic() - start - PAUSE)
        return json.loads(file.read_text(encoding="utf8"))

    def few(self, name: str, k: int, part, sql, clean=lambda rows: rows, least: int = 0) -> list[dict]:
        """A question about some stars, or about a range of numbers. When it is too slow: a rest, once more, and then each half by itself, with no other rest.
        The second time is often quick, because the service has the pages in its memory. What was cut, or given up below `least`, is written down, so the next run does the same."""
        whole = f"{name}-{k:03d}-{len(part)}"
        cut, slow = self.out / f"{whole}.cut", self.out / f"{whole}.slow"
        if slow.exists():
            raise Slow("this question was given up")
        for last in (False, True) if not cut.exists() else ():
            try:
                return self.kept(whole, sql(part), clean)
            except Slow:
                if last and len(part) <= max(least, 1):
                    if least:
                        slow.touch()
                    raise
                if not last:
                    time.sleep(REST)
        cut.touch()
        half = len(part) // 2
        return self.few(name, k, part[:half], sql, clean, least) + self.few(name, k + half, part[half:], sql, clean, least)


def listed() -> list[dict]:
    """The 477 stars that hunt 1 looked at. Only the number and the place: what it found is not read here."""
    with STARS.open(encoding="utf8") as f:
        return [{"id": r["gaia_dr4"], "ra": float(r["ra"]), "dec": float(r["dec"])} for r in csv.DictReader(f) if r["searched"] == "1"]


def ours(s: dict, targets: list[dict], reach: float = OURS) -> bool:
    """Is it one of the 477? Their curves stay closed until the two proofs pass."""
    return any(abs(s["dec"] - t["dec"]) * 3600 < reach and daily.apart(s["ra"], s["dec"], t["ra"], t["dec"]) < reach for t in targets)


def account(out: Path, key: str, stars: list[dict] | None = None) -> str:
    stars, desk = stars or listed(), Desk(out, key)
    kept, few = desk.kept, desk.few
    seen, wide, over = ({s["id"]: set() for s in stars} for _ in range(3))
    for k in range(0, len(stars), BATCH):
        part = stars[k:k + BATCH]
        for r in few("seen", k, part, lambda p: f"SELECT plate_id, ra_icrs, dec_icrs FROM applause_dr4.source_calib WHERE model_prediction >= 0.8 AND annular_bin < 9 AND sextractor_flags < 2 AND ({places(p)})"):
            for s in part:
                off = daily.apart(s["ra"], s["dec"], float(r["ra_icrs"]), float(r["dec_icrs"]))
                if off <= WIDE:
                    wide[s["id"]].add(int(r["plate_id"]))
                if off <= NEAR:
                    seen[s["id"]].add(int(r["plate_id"]))
        mine = {s["id"]: pixel(s["ra"], s["dec"]) for s in part}
        for r in few("over", k, part, lambda p: f"SELECT DISTINCT plate_id, healpix1024 FROM applause_dr4.solution_healpix WHERE healpix1024 IN ({', '.join(map(str, sorted({mine[s['id']] for s in p})))})"):
            for i, p in mine.items():
                if p == int(r["healpix1024"]):
                    over[i].add(int(r["plate_id"]))
    all_, plates = sorted(set().union(*wide.values(), *over.values())), {}
    for k in range(0, len(all_), PLATES):
        some = f"plate_id IN ({', '.join(map(str, all_[k:k + PLATES]))})"
        for r in kept(f"plate-{k:05d}-{len(all_)}", f"SELECT plate_id, archive_id, numexp, method_code, prism, grating, observatory, telescope FROM applause_dr4.plate WHERE {some}"):
            plates[int(r["plate_id"])] = r | {"year": "", "color_term": "", "faint_limit": ""}
        for r in kept(f"year-{k:05d}-{len(all_)}", f"SELECT plate_id, year_mid FROM applause_dr4.exposure WHERE {some}"):
            if r["year_mid"] and int(r["plate_id"]) in plates:
                plates[int(r["plate_id"])]["year"] = f"{float(r['year_mid']):.2f}"
        terms: dict[int, list] = {}
        for r in kept(f"process-{k:05d}-{len(all_)}", f"SELECT plate_id, color_term, faint_limit FROM applause_dr4.process WHERE calibrated = 1 AND {some}"):
            if r["color_term"] and r["faint_limit"]:
                terms.setdefault(int(r["plate_id"]), []).append((float(r["color_term"]), float(r["faint_limit"])))
        for p, v in terms.items():
            if p in plates:
                plates[p] |= {n: round(statistics.median(x[i] for x in v), 2) for i, n in enumerate(("color_term", "faint_limit"))}
    good = {p for p, r in plates.items() if r["numexp"] == "1" and not r["prism"].strip() and not r["grating"].strip() and r["color_term"] != "" and r["year"]}  # one exposure, no prism, a date and a solved brightness
    year = lambda some: [float(plates[p]["year"]) for p in some]
    lines = [{"gaia_dr4": s["id"], "over": len(over[s["id"]]), "within_10": len(wide[s["id"]]), "seen": len(seen[s["id"]]), "usable": len(u := seen[s["id"]] & good), "first": min(year(u), default=""), "last": max(year(u), default=""),
              "observatories": len({plates[p]["observatory"] for p in u})} for s in stars]
    for name, rows in (("stars", lines), ("plates", [plates[p] for p in sorted(plates)])):
        with (out / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
            if rows:
                w = csv.DictWriter(f, rows[0], lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
    enough = [r for r in lines if r["usable"] >= 20]
    used = Counter(plates[p]["observatory"] for p in good)
    terms = Counter(round(plates[p]["color_term"] * 20) / 20 for p in good)
    said = [f"{sum(r['seen'] > 0 for r in lines)} of {len(lines)} stars were measured at least once, {len(enough)} have 20 usable plates or more",
            f"{len(plates)} plates cover them, {len(good)} are usable", "observatories: " + ", ".join(f"{k or 'no name'} {n}" for k, n in used.most_common()),
            "years: " + ", ".join(f"{k}s {n}" for k, n in sorted(Counter(int(float(plates[p]["year"])) // 10 * 10 for p in good).items())),
            "colour terms: " + ", ".join(f"{k:.2f} {n}" for k, n in sorted(terms.items())), f"range by the rule: {span(terms)}", f"slowest question now: {desk.slow:.0f} s"]
    return "\n".join(said)


def span(terms: Counter) -> tuple[float, float] | None:
    """Around the most common colour term, the steps of 0.05 that still have a tenth of its plates."""
    if not terms:
        return None
    steps = {round(k * 20): n for k, n in terms.items()}
    top = max(steps, key=lambda k: (steps[k], -k))
    lo = hi = top
    while steps.get(lo - 1, 0) >= steps[top] / 10:
        lo -= 1
    while steps.get(hi + 1, 0) >= steps[top] / 10:
        hi += 1
    return round(lo / 20 - 0.025, 3), round(hi / 20 + 0.025, 3)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("does", choices=["account", "key", "ordinary"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stars", type=int, default=0, help="only the first ones. In the proofs, a trial that stops at so many stars with enough good points")
    parser.add_argument("--cut", type=int, default=0, choices=[0, 1, 2, 3], help="how many times the cut was made tighter")
    parser.add_argument("--stored", action="store_true", help="only the answers that are already in the folder")
    a = parser.parse_args()
    key = os.environ.get("APPLAUSE", "")
    if a.stored and a.does != "account":
        key = None
    elif not re.fullmatch(r"[0-9A-Za-z]{20,80}", key):
        print("APPLAUSE: the key is not here, or it does not look like one")
        return 1
    try:
        if a.does == "account":
            print(account(a.out, key, listed()[:a.stars] if a.stars else None))
        else:
            from . import applause_search  # numpy comes with it
            print(applause_search.proof(a.out, key, a.does, a.cut, a.stars))
    except Stop as e:
        print(f"APPLAUSE stopped: {e}")
        return 1
    return 0


if __name__ == "__main__":
    from .applause import main as one  # the module that applause_search also knows, and not a second copy of it, with a Stop of its own
    sys.exit(one())
