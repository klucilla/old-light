"""Hunt 2: was a supernova already on a Harvard plate before anybody noticed it?

This file only makes the list and counts the plates. It opens no picture.

uv run python -X utf8 -m stars.early

The list is the one of the Central Bureau for Astronomical Telegrams, https://www.cbat.eps.harvard.edu/lists/Supernovae.html
It may be linked but not copied, so it stays in raw/ and only our own results go to the repository.
"""
import html
import re
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

from . import api

LIST = "https://www.cbat.eps.harvard.edu/lists/Supernovae.html"
RAW = Path(__file__).resolve().parent.parent / "raw" / "sn" / "cbat.html"
LAST, FAINTEST = 1989, 15.0


@dataclass
class Supernova:
    name: str
    host: str
    found: float | None  # Julian date at 0h of the day of the discovery. None if the list gives only a month
    ra: float
    dec: float
    exact: bool  # the list gives the place of the supernova itself. If not, galaxy plus offset, good to about an arcminute
    mag: float
    reference: str


def julian(y: int, m: int, d: int) -> float:
    return date(y, m, d).toordinal() + 1721424.5


def degrees(text: str) -> float:
    sign = -1 if text.strip().startswith("-") else 1
    a = [float(x) for x in text.strip().lstrip("+-").split()]
    return sign * sum(x / 60**i for i, x in enumerate(a))


def offset(text: str) -> tuple[float, float]:
    """Arcseconds to the east and to the north."""
    east = north = 0.0
    for size, side in re.findall(r"(\d+)([EWNS])", text):
        if side in "EW":
            east = float(size) * (1 if side == "E" else -1)
        else:
            north = float(size) * (1 if side == "N" else -1)
    return east, north


def listed() -> list[Supernova]:
    if not RAW.exists():
        RAW.parent.mkdir(parents=True, exist_ok=True)
        RAW.write_bytes(urllib.request.urlopen(urllib.request.Request(LIST, headers={"User-Agent": "old-light/0.1"}), timeout=120).read())
    text = html.unescape(re.sub(r"<[^>]*>", "", RAW.read_text(encoding="utf8", errors="replace")))
    out = []
    for row in text.splitlines():
        if not re.match(r"1[89]\d\d[A-Z a-z]", row) or int(row[:4]) > LAST:
            continue
        try:
            mag = float(row[64:69])
        except ValueError:
            continue
        if mag > FAINTEST:
            continue
        day = row[25:35].split()
        found = julian(*map(int, day)) if len(day) == 3 else None
        ra, dec = degrees(row[37:44]) * 15, degrees(row[45:51])
        spot = re.match(r"(\d\d \d\d [\d.]+)\s+([+-]\d\d \d\d [\d.]+)", row[87:112].strip())
        if spot:
            ra, dec = degrees(spot[1]) * 15, degrees(spot[2])
        else:
            east, north = offset(row[52:63])
            ra, dec = ra + east / 3600 / np.cos(np.radians(dec)), dec + north / 3600
        out.append(Supernova(row[:7].strip(), row[8:24].strip(), found, round(ra, 5), round(dec, 5), bool(spot), mag, row[70:86].strip()))
    return out


def moment(row: dict[str, str]) -> float:
    d, t = row["expdate"].rstrip("Z").split("T")
    h, m, s = (*(float(x) for x in t.split(":")), 0.0, 0.0)[:3]
    return julian(*map(int, d.split("-"))) + (h + m / 60 + s / 3600) / 24


def plates(sn: Supernova, days: int | None = None) -> list[dict]:
    """Every scanned and measured exposure of the place, with its date and how faint it goes. Or only the last days before the discovery."""
    window = {}
    if days:
        day = lambda jd: date.fromordinal(int(jd - 1721424.5)).isoformat() + "T00:00:00Z"
        window = {"midpoint_min": day(sn.found - days), "midpoint_max": day(sn.found)}
    out = {}
    for r in api.table(api.ask("queryexps", ra_deg=float(sn.ra), dec_deg=float(sn.dec), **window)):
        if r["wcssource"] != "imwcs" or not r["expdate"] or not r["mosdate"]:
            continue
        limits = [float(r[c]) for c in ("limMagApass", "limMagAtlas") if r[c] and float(r[c]) < 90]
        if limits:
            name = f"{r['series']}{int(r['platenum']):05d}"
            out[name, r["solnum"]] = {"plate": name, "solution": int(r["solnum"]), "jd": moment(r), "limit": limits[0], "edge": float(r["edgedist"] or 0),
                                      "minutes": float(r["exptime"] or 0), "exposure": r["expnum"], "series": r["series"]}
    return sorted(out.values(), key=lambda p: p["jd"])


def main() -> None:
    all_ = listed()
    dated = [s for s in all_ if s.found]
    print(len(all_), "supernovae,", len(dated), "with a day,", sum(s.mag < FAINTEST for s in dated), "of them brighter than", FAINTEST)
    seen = api.many([lambda s=s: plates(s, 30) for s in dated], 4)
    for deep in (0.0, 0.5, 1.0):
        print(deep, {n: sum(any(s.found - n <= p["jd"] < s.found and p["limit"] >= s.mag + deep for p in ps) for s, ps in zip(dated, seen)) for n in (3, 10, 30)})
    for s, ps in zip(dated, seen):
        near = [p for p in ps if s.found - 30 <= p["jd"] < s.found and p["limit"] >= s.mag]
        if near:
            print(s.name, s.host, s.mag, s.exact, s.reference, "|", " ".join(f"{p['plate']}:{p['jd'] - s.found:.1f}d,{p['limit']:.1f}" for p in near[-6:]))


if __name__ == "__main__":
    main()
