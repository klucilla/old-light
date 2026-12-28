"""Hunt 1: what the numbers alone can say about a flag, when nobody opened the paper.

The verdicts that came from reading a paper are kept as they are in hunts/01-sources-rest.csv.
This program fills only the others, and says so in the column `read`.
"""

import csv
import html
import re
import sys

from planets import catalogs
from planets.archive import ROOT
from planets.catalogs import key

FILE = ROOT / "hunts" / "01-sources-rest.csv"
NAMES = {"NASA Exoplanet Archive": "NASA", "Exoplanet.eu": "EU", "Open Exoplanet Catalogue": "OEC"}
COLUMNS = {
    "temperature": "pl_eqt",
    "orbit": "pl_orbsmax",
    "mass": "pl_bmassj",
    "size": "pl_rade",
    "orbit-in-stars": "pl_ratdor",
}


def number(x: str | None) -> float | None:
    return float(x) if x not in (None, "") else None


def close(a: float | None, b: float | None, within: float) -> bool:
    return bool(a and b and abs(a / b - 1) <= within)


def old_angle(angle: float, orbit: float, distance: float, orbits: list[float]) -> str:
    """Does the angle fit an older orbit, or an older distance, of the same planet?"""
    for a in orbits:
        if close(a / distance, angle, 0.02):
            return f"the angle fits an orbit of {a:g} au that NASA has in another row"
    implied = orbit / angle
    # Before Gaia the distance of a near star was good to a few percent, and of a far one it was not.
    limit = 1.15 if distance < 100 else 1.6
    if 1 / limit <= implied / distance <= limit:
        return f"the angle fits {implied:.4g} parsecs, and the row now says {distance:.4g}"
    return ""


def by_numbers(check: str, label: str, same: list[str], angle: str) -> tuple[str, str]:
    """Verdict and note from the numbers. `same`: the papers where NASA has this very number."""
    if check == "distance":
        # Each star was asked at MAST on 28 December 2026. The ones with another source are `sample` in the file.
        return "already known", "the distance of the TESS Input Catalog"
    if check == "angle":
        return ("mixed", angle) if angle else ("not read", "")
    if label == "mixed":
        return "mixed", "the row joins numbers of different papers"
    if any("KOI Table" in s for s in same):
        if check == "orbit-in-stars":
            return "explained", "the Kepler table fits the orbit apart from the star"
        return "mixed", "the number is in the Kepler table, and the star is of a newer source"
    if any("Stassun" in s for s in same):
        return "explained", "Stassun et al. 2017 has its own mass of the star and an orbit with few digits"
    return "not read", f"NASA has the same number in {same[0]}" if same else ""


def flags() -> dict[tuple[str, str, str], dict]:
    import gzip

    out = {}
    for half in "ab":
        with gzip.open(ROOT / "hunts" / f"01-half-{half}.csv.gz", "rt", encoding="utf-8") as f:
            out |= {(r["catalog"], r["check"], r["planet"]): r for r in csv.DictReader(f) if r["flag"] == "1"}
    return out


def main() -> None:
    papers: dict[str, list[dict]] = {}
    for r in catalogs.table("ps"):
        papers.setdefault(key(r["pl_name"]), []).append(r)
    europe = {r["name"]: r for r in catalogs.table("eu")}
    marks = flags()
    with FILE.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r["read"] not in ("numbers", "no"):
            continue
        flag = marks[(NAMES[r["catalog"]], r["check"], r["planet"])]
        names = {key(r["planet"]), key(re.sub(r" A([a-z])$", r" \1", r["planet"]))}
        if r["catalog"] == "Exoplanet.eu":
            names |= {key(n.strip()) for n in (europe[r["planet"]]["alternate_names"] or "").split(",") if n.strip()}
        known = [p for n in names for p in papers.get(n, [])]
        angle, same = "", []
        if r["check"] == "angle":
            e = europe[r["planet"]]
            orbit, distance = number(e["semi_major_axis"]), number(e["star_distance"])
            older = [a for p in known if (a := number(p["pl_orbsmax"]))]
            angle = old_angle(float(e["angular_distance"]), orbit, distance, older)
        elif r["check"] in COLUMNS:
            same = [
                re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", p["pl_refname"]))).strip()
                for p in known
                if close(number(p[COLUMNS[r["check"]]]), float(flag["listed"]), 0.012)
            ]
        verdict, note = by_numbers(r["check"], flag["label"], same, angle)
        # A note written by hand stays.
        r["verdict"], r["note"] = verdict, note or r["note"]
        r["read"] = "no" if r["verdict"] == "not read" else "numbers"
    with FILE.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    sys.exit(main())
