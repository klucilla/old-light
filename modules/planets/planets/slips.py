"""The possible errors of hunt 01: what a catalog lists beside what the paper says.

    uv run python -m planets.slips
    uv run python -m planets.slips --live   # also looks the rows up in raw/, after python -m planets.catalogs
"""
import argparse
import csv
from pathlib import Path

HUNTS = Path(__file__).parents[1] / "hunts"
# One unit in terms of the first of its kind.
UNITS = {
    "Earth masses": 1, "Jupiter masses": 317.83,
    "Earth radii": 1, "Jupiter radii": 11.209,
    "m/s": 1, "km/s": 1000,
    "K": 1,
    "au": 1,
    "days": 1,
    "arcseconds": 1,
    "parsecs": 1,
    "no unit": 1,
}  # fmt: skip


def rows(name="01-slips"):
    with (HUNTS / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def times(row):
    """Listed value over published value, once both are in the same unit."""
    listed = float(row["listed"]) * UNITS[row["listed_unit"]]
    return listed / (float(row["published"]) * UNITS[row["published_unit"]])


def live(row):
    """The same cell in the copy in raw/. Only Exoplanet.eu, which changes every day."""
    from planets.catalogs import table

    return next((r[row["column"]] for r in table("eu") if r["name"] == row["name_in_catalog"]), "gone")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    claim = None
    for r in rows():
        if r["claim"] != claim:
            claim = r["claim"]
            print(f"\n{claim}")
        now = f"; today {live(r)}" if args.live and r["catalog"] == "Exoplanet.eu" else ""
        print(
            f"  {r['planet']:22} listed {r['listed']} {r['listed_unit']}, published {r['published']} "
            f"{r['published_unit']}: {times(r):.3g} times. {r['paper']} ({r['read']}){now}"
        )

    for r in rows("01-other-quantity"):
        if r["claim"] != claim:
            claim = r["claim"]
            print(f"\n{claim}")
        print(
            f"  {r['planet']:22} {r['column']} listed {r['listed']}, expected about {r['expected']}. "
            f"Seems to be: {r['seems_to_be']}. {r['paper']} has {r['in_paper']} ({r['paper_unit']})"
        )


if __name__ == "__main__":
    main()
