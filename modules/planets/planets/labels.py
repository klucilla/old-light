"""Masses that the Open Exoplanet Catalogue took from NASA's composite table without the label that says what they are.

    uv run python -m planets.labels            # the count
    uv run python -m planets.labels --write    # and hunts/02-oec-labels.csv

NASA marks a mass that it only estimates from the size ("M-R relationship") and a mass that is only an upper limit.
"""

import csv
import gzip
import sys
import xml.etree.ElementTree as ET
from collections import Counter

from planets import catalogs, hunt
from planets.hunt import EARTHS_IN_JUPITER_MASS

TABLE = hunt.OUT / "02-oec-labels.csv"
SAME = 0.003  # NASA prints three digits


def estimate(radius: float) -> float:
    """The mass that NASA gives to a size, both in Earths. The middle line of Chen and Kipping 2017, up to 14 Earth radii."""
    return (radius / 1.008) ** (1 / 0.279) if radius < 1.23 else (radius / 0.808) ** (1 / 0.589)


def find() -> list[dict]:
    nasa = {catalogs.key(r["pl_name"]): r for r in catalogs.table("pscomppars")}
    out = []
    for p in ET.fromstring(gzip.decompress((catalogs.RAW / "oec.xml.gz").read_bytes())).iter("planet"):
        m, about = p.find("mass"), p.findtext("description") or ""
        if m is None or not m.text or m.attrib or "imported into the Open Exoplanet Catalogue from the NASA Exoplanet Archive" not in about:
            continue
        names = [x.text for x in p.findall("name") if x.text]
        r = next((nasa[k] for k in map(catalogs.key, names) if k in nasa), None)
        if not r or not r["pl_bmassj"] or abs(float(m.text) / float(r["pl_bmassj"]) - 1) > SAME:
            continue
        label = "estimate" if r["pl_bmassprov"] == "M-R relationship" else "upper limit" if r["pl_bmassjlim"] == "1" else ""
        if label:
            out.append({"planet": names[0], "mass": m.text, "nasa_mass": r["pl_bmassj"], "nasa_label": label, "row_updated": p.findtext("lastupdate"), "warns": int("estimat" in about or "limit" in about)})
    return sorted(out, key=lambda r: (r["nasa_label"], r["planet"]))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    rows = find()
    print(f"{len(rows)} planets: {dict(Counter(r['nasa_label'] for r in rows))}. With a warning in the text of the planet: {sum(r['warns'] for r in rows)}")
    print(f"Kepler-1984 b: a planet of 6.81 Earth radii would have {estimate(6.81) / EARTHS_IN_JUPITER_MASS:.3f} Jupiter masses")
    if "--write" in sys.argv:
        with TABLE.open("w", encoding="utf-8", newline="") as f:
            out = csv.DictWriter(f, rows[0], lineterminator="\n")
            out.writeheader()
            out.writerows(rows)


if __name__ == "__main__":
    main()
