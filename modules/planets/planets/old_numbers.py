"""Hunt 3, part 3: is the number that an erratum took back still in the catalogs?

uv run python -m planets.old_numbers            compares hunts/03-changes.csv with the three catalogs of raw/
uv run python -m planets.old_numbers --write    and writes hunts/03-compared.csv
"""

import argparse
import csv
import gzip
import random
import re
import xml.etree.ElementTree as ET
from collections import Counter

from planets.archive import ROOT
from planets.catalogs import key, rounding, value

EARTH_RADIUS, EARTH_MASS = 11.2089, 317.83  # Earths in one Jupiter
# our name -> the columns at NASA, Exoplanet.eu and the Open Exoplanet Catalogue. A tag with "star/" is of the star.
COLUMNS = {
    "period": ("pl_orbper", "orbital_period", "period"),
    "semimajor axis": ("pl_orbsmax", "semi_major_axis", "semimajoraxis"),
    "eccentricity": ("pl_orbeccen", "eccentricity", "eccentricity"),
    "inclination": ("pl_orbincl", "inclination", "inclination"),
    "radius": ("pl_radj", "radius", "radius"),
    "mass": ("pl_bmassj", "mass", "mass"),
    "temperature": ("pl_eqt", "temp_calculated", "temperature"),
    "semi-amplitude": ("pl_rvamp", "k", ""),
    "radius ratio": ("pl_ratror", "", ""),
    "orbit in star radii": ("pl_ratdor", "", ""),
    "star mass": ("st_mass", "star_mass", "star/mass"),
    "distance": ("sy_dist", "star_distance", "system/distance"),
}
OTHER_NAMES = {"KOI-94": "Kepler-89"}
ANSWER_KEY = {"TOI-2076 b", "TOI-2076 c", "TOI-2076 d", "TOI-1807 b"}
# NASA wrote the new size in its list of errors in papers: exoplanetarchive.ipac.caltech.edu/docs/lit_discrepancies.html
ALREADY_KNOWN = {"TOI-2048 b"}
Cell = tuple[str, str, str]  # the number as it is written, and its two errors
Row = tuple[str, str | None, dict[str, Cell]]  # name, bibcode or None if the catalog gives no paper, cells
OLD = "old"
NOT_DEFAULT = "old, in a row that NASA replaced by a newer paper"


def equal(listed: str, number: str, unit: str) -> bool:
    """Equal in the digits of whichever has fewer. If the unit was converted, 1% of difference is allowed.

    The number may also be there without the conversion, as the 4.438 of TOI-2076 c in a column of Jupiters.
    """
    x, y = float(listed), float(number)
    if unit in ("Earth radii", "kpc"):
        y = y / EARTH_RADIUS if unit == "Earth radii" else y * 1000
        if abs(x - y) <= 0.01 * y:
            return True
        y = float(number)
    return abs(x - y) <= max(rounding(listed), rounding(number)) - min(
        rounding(listed), rounding(number)
    ) + 1e-12 * abs(y)


def far(listed: str, plus: str, minus: str, old: str, new: str) -> bool:
    """The new number is outside the error of the catalog, or more than 5% from the old one."""
    o, n = float(old), float(new)
    if abs(n - o) > 0.05 * abs(o):
        return True
    scale = float(listed) / o
    errors = [abs(float(e)) for e in (plus, minus) if e]
    return bool(errors) and abs(n * scale - float(listed)) > max(errors)


def nasa() -> list[Row]:
    """(name, bibcode, cells) of every row of the ps table."""
    with gzip.open(ROOT / "raw" / "ps.csv.gz", "rt", encoding="utf-8") as f:
        return [
            (
                r["pl_name"],
                (re.findall(r"abs/([^/ ]+)", r["pl_refname"]) or [""])[0],
                {
                    q: (r[c], r.get(c + "err1", ""), r.get(c + "err2", ""))
                    for q, (c, _, _) in COLUMNS.items()
                    if r.get(c)
                },
            )
            for r in csv.DictReader(f)
        ]


def europe() -> list[Row]:
    with gzip.open(ROOT / "raw" / "eu.csv.gz", "rt", encoding="utf-8") as f:
        return [
            (
                r["name"],
                None,
                {
                    q: (r[c], r.get(c + "_error_max", ""), r.get(c + "_error_min", ""))
                    for q, (_, c, _) in COLUMNS.items()
                    if c and value(q, r[c], "", "")
                },
            )
            for r in csv.DictReader(f)
        ]


def open_catalog() -> list[Row]:
    root = ET.fromstring(gzip.decompress((ROOT / "raw" / "oec.xml.gz").read_bytes()))
    out = []
    for system in root.iter("system"):
        for host in system.iter():
            if host.tag not in ("star", "binary"):
                continue
            for p in host.findall("planet"):
                cells = {}
                for q, (_, _, tag) in COLUMNS.items():
                    where = {"star": host, "system": system}.get(tag.partition("/")[0], p)
                    x = where.find(tag.rpartition("/")[2]) if tag else None
                    if x is not None and x.text:
                        cells[q] = (x.text, x.get("errorplus", ""), x.get("errorminus", ""))
                for name in p.findall("name"):
                    out.append((name.text or "", None, cells))
    return out


def defaults() -> set[tuple[str, str]]:
    """(name, bibcode) of the rows that NASA shows first. The others stay there, but nobody needs their erratum."""
    with gzip.open(ROOT / "raw" / "ps.csv.gz", "rt", encoding="utf-8") as f:
        return {
            (key(r["pl_name"]), (re.findall(r"abs/([^/ ]+)", r["pl_refname"]) or [""])[0])
            for r in csv.DictReader(f)
            if r["default_flag"] == "1"
        }


def elsewhere(rows: list[Row], change: dict) -> list[str]:
    """The other papers at NASA that give the same old number for that planet. Then it may have come from them."""
    quantity = change["quantity"].partition(",")[0]
    return sorted(
        {
            bibcode or "no paper"
            for name, bibcode, cells in rows
            if key(name) in names(change["planet"])
            and bibcode != change["paper"]
            and quantity in cells
            and equal(cells[quantity][0], change["old"], change["unit"])
        }
    )


def names(planet: str) -> set[str]:
    star, letter = planet.rsplit(" ", 1)
    return {key(planet)} | ({key(f"{OTHER_NAMES[star]} {letter}")} if star in OTHER_NAMES else set())


def compare() -> tuple[list[dict], dict]:
    with (ROOT / "hunts" / "03-changes.csv").open(encoding="utf-8") as f:
        changes = list(csv.DictReader(f))
    lists = {
        "NASA Exoplanet Archive": nasa(),
        "Exoplanet.eu": europe(),
        "Open Exoplanet Catalogue": open_catalog(),
    }
    first, out = defaults(), []
    for c in changes:
        quantity = c["quantity"].partition(",")[0]
        if quantity not in COLUMNS:
            continue
        for catalog, rows in lists.items():
            seen = set()
            for name, bibcode, cells in rows:
                if key(name) not in names(c["planet"]) or quantity not in cells:
                    continue
                if bibcode is not None and bibcode != c["paper"]:
                    continue
                listed, plus, minus = cells[quantity]
                if listed in seen:
                    continue
                seen.add(listed)
                verdict = "neither"
                if equal(listed, c["new"], c["unit"]):
                    both = c["old"] and equal(listed, c["old"], c["unit"])
                    verdict = "too few digits to tell" if both else "new"
                elif not c["old"]:
                    verdict = "not the new one, and the old one was not read"
                elif equal(listed, c["old"], c["unit"]):
                    verdict = (
                        "answer key"
                        if c["planet"] in ANSWER_KEY
                        else "already known"
                        if c["planet"] in ALREADY_KNOWN
                        else "old"
                        if far(listed, plus, minus, c["old"], c["new"])
                        else "old, small change"
                    )
                if verdict == OLD and bibcode is not None and (key(name), bibcode) not in first:
                    verdict = NOT_DEFAULT
                if verdict == OLD and bibcode is None and (others := elsewhere(lists["NASA Exoplanet Archive"], c)):
                    verdict = "old, but also in " + " ".join(others)
                out.append(
                    {
                        "catalog": catalog, "planet": c["planet"], "quantity": c["quantity"], "old": c["old"],
                        "new": c["new"], "unit": c["unit"], "listed": listed.strip(), "verdict": verdict,
                        "paper": c["paper"], "notice": c["notice"],
                    }
                )  # fmt: skip
    return out, {"changes": changes, "lists": lists}


def shuffled(data: dict, only_list: bool, times: int = 1000) -> dict[str, float]:
    """Each pair of old and new goes to another planet. How many "old" appear by chance?

    The rule asks for the planets of our list. The whole catalog is a second look, because our list is short.
    """
    draw, out = random.Random(3), {}
    ours = set().union(*(names(c["planet"]) for c in data["changes"]))
    for catalog, rows in data["lists"].items():
        hits = tries = 0
        for c in data["changes"]:
            quantity = c["quantity"].partition(",")[0]
            if quantity not in COLUMNS or not c["old"]:
                continue
            cells = [
                r[2][quantity][0]
                for r in rows
                if quantity in r[2] and key(r[0]) not in names(c["planet"]) and (key(r[0]) in ours or not only_list)
            ]
            if not cells:
                continue
            for listed in draw.choices(cells, k=times):
                tries += 1
                hits += equal(listed, c["old"], c["unit"]) and not equal(listed, c["new"], c["unit"])
        out[catalog] = hits / times
        print(f"  {catalog}: {hits} of {tries} draws, {hits / times:.3f} for each time the whole list is shuffled")
    return out


def main(write: bool) -> None:
    rows, data = compare()
    for r in rows:
        if r["verdict"] not in ("new", "neither"):
            print(
                f"{r['catalog']:26} {r['planet']:20} {r['quantity']:20} listed {r['listed']:12} old {r['old']:9} new {r['new']:9} {r['verdict']}"
            )
    for catalog in data["lists"]:
        print(catalog, dict(Counter(r["verdict"] for r in rows if r["catalog"] == catalog)))
    for only_list in (True, False):
        print("Shuffled, planets of the list:" if only_list else "Shuffled, whole catalog:")
        shuffled(data, only_list)
    if write:
        with (ROOT / "hunts" / "03-compared.csv").open("w", encoding="utf-8", newline="") as f:
            table = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            table.writeheader()
            table.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    main(parser.parse_args().write)
