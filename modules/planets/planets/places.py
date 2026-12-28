"""Where the star of each of our possible errors is, and since when the catalog has had the number.

    uv run python -m planets.places     # after python -m planets.catalogs. Writes daily/places.csv

The daily collector reads that table, so that it does not have to ask three catalogs for a place that never changes.
"""

import csv
import gzip
import io
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from planets.archive import ROOT

OUT = ROOT / "daily" / "places.csv"
TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?"


def table(name: str) -> list[dict]:
    with (ROOT / "hunts" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def raw(name: str) -> list[dict]:
    with gzip.open(ROOT / "raw" / name, "rt", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def degrees(text: str, turn: float) -> float:
    """17 15 18.9 in hours or in degrees. The sign can be on a zero."""
    parts = [float(x) for x in text.replace("+", "").replace("-", "").split()]
    return round((-1 if text.strip().startswith("-") else 1) * turn * sum(p / 60**k for k, p in enumerate(parts)), 6)


def open_catalogue() -> dict[str, dict]:
    out = {}
    with gzip.open(ROOT / "raw" / "oec.xml.gz") as f:
        for system in ET.parse(f).getroot().iter("system"):
            ra, dec = system.findtext("rightascension"), system.findtext("declination")
            for host in system.iter():
                for p in host.findall("planet"):
                    day = p.findtext("lastupdate") or ""
                    row = {"ra": degrees(ra, 15) if ra else "", "dec": degrees(dec, 1) if dec else "", "since": day and "20" + day.replace("/", "-")}
                    for n in p.findall("name") + host.findall("name"):
                        out.setdefault(n.text, row)
    return out


def nasa_dates(planets: list[str]) -> dict[str, str]:
    """The day NASA published the row that its table of all planets takes by default."""
    names = ",".join("'" + p.replace("'", "''") + "'" for p in planets)
    ask = {"query": f"select pl_name, releasedate from ps where default_flag=1 and pl_name in ({names})", "format": "csv"}
    with urllib.request.urlopen(TAP + urllib.parse.urlencode(ask), timeout=120) as reply:
        return {r["pl_name"]: r["releasedate"][:10] for r in csv.DictReader(io.StringIO(reply.read().decode()))}


def main() -> None:
    rows = table("01-slips.csv") + table("01-other-quantity.csv")
    eu, nasa, oec = {r["name"]: r for r in raw("eu.csv.gz")}, {r["pl_name"]: r for r in raw("pscomppars.csv.gz")}, open_catalogue()
    dates = nasa_dates(sorted({r["name_in_catalog"] for r in rows if r["catalog"] == "NASA Exoplanet Archive"}))
    out = {}
    for r in rows:
        name, catalog = r["name_in_catalog"], r["catalog"]
        place = next(s[n] for s in (eu, nasa, oec) for n in (name, r["planet"]) if n in s and s[n]["ra"] not in ("", None))
        since = r["row_updated"] or (dates.get(name) if catalog.startswith("NASA") else oec[name]["since"]) or ""
        out[catalog, name, r["column"]] = [catalog, name, r["column"], round(float(place["ra"]), 5), round(float(place["dec"]), 5), since]
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["catalog", "name_in_catalog", "column", "ra", "dec", "since"])
        w.writerows(sorted(out.values()))
    print(len(out), "cells;", sum(not v[-1] for v in out.values()), "without a date")


if __name__ == "__main__":
    main()
