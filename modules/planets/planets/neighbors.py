"""The Sun's nearest neighbours with known planets, for the Lalande 21185 example.

    uv run python -m planets.catalogs    # first, downloads raw/
    uv run python -m planets.neighbors
"""
import json
from pathlib import Path

from planets import catalogs

LIMIT = 8  # parsecs
OUT = Path(__file__).parents[3] / "site/public/data/planets/lalande-21185/neighbors.json"
# Names in Exoplanet.eu, and the same star in NASA's table.
MOVED = {"Lalande 21185": "GJ 411", "Luyten's Star": "GJ 273"}


def main():
    listed = {r["hostname"]: float(r["sy_dist"]) for r in catalogs.table("pscomppars") if r["hostname"] in MOVED.values()}
    stars = {}
    for r in catalogs.table("eu"):
        if r["planet_status"] != "Confirmed" or not (r["star_name"] and r["star_distance"] and r["ra"]):
            continue
        if float(r["star_distance"]) < LIMIT:
            star = {k: round(float(r[c]), 3) for k, c in (("ra", "ra"), ("dec", "dec"), ("pc", "star_distance"))}
            star["kelvin"] = round(float(r["star_teff"])) if r["star_teff"] else None
            if r["star_name"] in MOVED:
                star["listed"] = round(listed[MOVED[r["star_name"]]], 3)
            stars.setdefault(r["star_name"], {"name": r["star_name"], **star})
    rows = sorted(stars.values(), key=lambda s: s["pc"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(rows), "stars", OUT.stat().st_size, "bytes")
    print([r for r in rows if "listed" in r])


if __name__ == "__main__":
    main()
