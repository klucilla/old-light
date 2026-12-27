"""Writes the file that the scene reads: `site/public/data/planets/planets.json`.

    uv run python -m planets.build            everything, needs the clone described in sizes.py
    uv run python -m planets.build --energy   only the energies, keeps the sizes that are there
"""

import argparse
import json

from planets import archive
from planets.check import check_all
from planets.rules import energy, energy_from_temperature, orbit
from planets.sizes import histories

OUT = archive.ROOT.parents[1] / "site" / "public" / "data" / "planets" / "planets.json"

# Scott et al. 2025, doi.org/10.1093/mnras/staf684
PAPER = {"star_radius": 0.234, "star_temp": 3230, "star_mass": 0.230, "period": 34.005019, "orbit": 0.1136, "teq": 204.4}
TIC_LUMINOSITY = 0.005722077  # Suns. TIC 332657786, read on ExoFOP on 27 December 2026


def ways() -> dict[str, float]:
    """Four ways to work out the energy that TOI-6478 b gets."""
    p = PAPER
    return {
        "temperature": energy_from_temperature(p["teq"]),
        "kepler": energy(p["star_radius"], p["star_temp"], orbit(p["star_mass"], p["period"])),
        "orbit": energy(p["star_radius"], p["star_temp"], p["orbit"]),
        "luminosity": TIC_LUMINOSITY / p["orbit"] ** 2,
    }


def energies() -> dict:
    row = next(r for r in check_all(archive.planets()) if r.name == "TOI-6478 b")
    return {"planet": row.name, "listed": row.listed, "expected": round(row.expected, 2), "ways": {k: round(v, 2) for k, v in ways().items()}}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--energy", action="store_true")
    if p.parse_args().energy:
        sizes = json.loads(OUT.read_text(encoding="utf-8"))["sizes"]
    else:
        found = histories()
        sizes = {"years": list(next(iter(found.values()))), "planets": [{"name": n, "radii": list(h.values())} for n, h in found.items()]}
    data = {"date": archive.DATE, "energy": energies(), "sizes": sizes}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
