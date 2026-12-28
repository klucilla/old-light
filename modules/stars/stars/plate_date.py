"""Was a plate exposed on the day that the archive says? Asteroids move, so each one is a clock.

    uv run --group build python -m stars.plate_date dsb00681 1981-02-08 168.6 15.0

The rule is in hunts/2026-12-sn-1981a.md, test 2. Reads each plate again from the disk and prints the checksums.
"""

import csv
import hashlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from astropy.time import Time

from . import api, before
from .early_check import MIDDLE, moment

NEAR, BRIGHTEST, ABOVE = 8.0, 12, 0.5
NOT_ASTEROIDS = "Comet", "Planet", "Satellite", "Dwarf Planet"  # SkyBoT lists them too, and the rule is about asteroids
DAYS = {"day before": -1, "date": 0, "day after": 1}


def bodies(ra: float, dec: float, jd: float, wide: float) -> dict[str, tuple[float, float, float]]:
    """Known asteroids near a place at a moment, by SkyBoT. "HTTP 204" is an empty list, and "Flag: 1" is a full one."""
    kept = api.CACHE / f"skybot-{ra:.3f}-{dec:.3f}-{jd:.4f}-{wide}.txt"
    if not kept.exists():
        ask = urllib.parse.urlencode({"-ep": f"{jd:.5f}", "-ra": ra, "-dec": dec, "-rd": wide, "-mime": "text", "-output": "basic", "-loc": "500", "-from": "old-light"})
        for left in range(4, -1, -1):
            try:
                with urllib.request.urlopen(f"https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?{ask}", timeout=170) as answer:
                    text = answer.read()
                    if answer.status == 204 or b"# Flag: 1" in text:
                        kept.write_bytes(text or b"# HTTP 204: no asteroid\n")
                        break
            except OSError:
                pass
            if not left:
                raise RuntimeError("SkyBoT failed 5 times")
            time.sleep(5)
    out = {}
    for line in kept.read_text(encoding="utf8").splitlines():
        c = [x.strip() for x in line.split("|")]
        if line.startswith("#") or len(c) < 6 or c[4] in NOT_ASTEROIDS:
            continue
        h, d = [float(x) for x in c[2].split()], c[3].split()
        south = -1 if d[0].startswith("-") else 1
        out[c[1]] = (15 * (h[0] + h[1] / 60 + h[2] / 3600), south * (abs(float(d[0])) + float(d[1]) / 60 + float(d[2]) / 3600), float(c[5] or 99))  # some have no magnitude
    return out


def check(number: str, day: str, ra: float, dec: float) -> list[dict]:
    since, until = f"{day}T00:00:00Z", f"{day}T23:59:59Z"
    row = next(r for r in api.table(api.ask("queryexps", ra_deg=ra, dec_deg=dec, midpoint_min=since, midpoint_max=until)) if r["series"] + r["platenum"].zfill(5) == number)
    jd, plate = moment(row), {"plate": number, "solution": int(row["solnum"]), "limit": float(row["limMagApass"])}
    middle = round(float(row["ra"]), 3), round(float(row["dec"]), 3)
    print(number, row["expdate"], "middle", middle, "depth", plate["limit"], "JD", round(jd, 4))
    out = []
    for when, days in DAYS.items():
        # The brightest asteroids of that day that fall on the glass. The two other days get the same chance as the written one.
        tried = 0
        for name, (a, d, m) in sorted(bodies(*middle, jd + days, 10).items(), key=lambda p: p[1][2]):
            if tried == BRIGHTEST or m > plate["limit"] - ABOVE:
                break
            a, d = round(a, 5), round(d, 5)
            try:
                picture = before.cutout(plate, a, d)
            except Exception:
                continue  # off the glass
            place, tied, scatter = before.anchor(picture, plate, a, d)
            # The rule says nothing about a poor tie. So those count too, at the place that the archive gives, and the table says which.
            good = tied >= 6 and scatter <= 6
            if not good:
                place = np.zeros(2)
            tried += 1
            file = api._file("cutout", dict(plate_id=number, solution_number=plate["solution"], center_ra_deg=a, center_dec_deg=d))
            seen, x = before.images(picture, 5), MIDDLE + place
            near = float(np.hypot(seen[:, 0] - x[0], seen[:, 1] - x[1]).min() * before.PIXEL) if len(seen) else float("inf")
            crowd = len(seen) * np.pi * (NEAR / before.PIXEL) ** 2 / before.BOX**2
            out.append(dict(plate=number, day=when, asteroid=name, mag=m, nearest_arcsec=repr(round(near, 6)), seen=near <= NEAR, chance=round(crowd, 3), tied=tied, good_tie=good, sha256=hashlib.sha256(file.read_bytes()).hexdigest()[:16]))
    return out


def verdict(rows: list[dict]) -> str:
    n = {d: sum(r["seen"] for r in rows if r["day"] == d) for d in DAYS}
    others = max(n["day before"], n["day after"])
    if n["date"] >= 3 and others < n["date"] / 2:
        return "confirmed"
    return "refuted" if n["date"] < 3 and others >= 3 else "cannot tell"


if __name__ == "__main__":
    if sys.argv[1] == "dot":  # test 2, the dot itself: asteroids within 5 arcminutes, 8 February 1981 at 10:21 UT
        jd = Time("1981-02-08T10:21:00").jd
        found = bodies(63.03829, -32.87022, jd, 5 / 60)
        print("JD", jd, "asteroids within 5 arcminutes:", found or "none")
        sys.exit()
    number, day, ra, dec = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    rows = check(number, day, ra, dec)
    for r in rows:
        print("  ", *r.values())
    for d in DAYS:
        print(d, sum(r["seen"] for r in rows if r["day"] == d), "seen of", sum(r["day"] == d for r in rows))
    print("==>", number, verdict(rows), "| with good ties only:", verdict([r for r in rows if r["good_tie"]]))
    if rows:
        out = Path("hunts/2026-12-sn-1981a") / f"date-{number}.csv"
        out.parent.mkdir(exist_ok=True)
        with out.open("w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
