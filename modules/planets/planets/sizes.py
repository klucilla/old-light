"""How the listed size of a planet changed, year by year.

    git clone --single-branch https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue cache/oec
    uv run python -m planets.sizes

2012 to 2023 come from the Open Exoplanet Catalogue, which keeps its history in git. 2026 comes from NASA's table.
A new number is a better measurement or a different paper, not a planet that grew.
"""

import io
import subprocess
import tarfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

from planets import archive
from planets.rules import factor

OEC = archive.ROOT / "cache" / "oec"
YEARS = range(2012, 2024)
JUPITER = 11.209  # Earth radii
# Picked by hand among the planets that changed most. The full list is full of placeholders (three planets with
# exactly 0.9 Jupiters) and of swapped names, so ranking it by machine would show clerical slips, not measurements.
PICKED = ("HD 97658 b", "Kepler-24 b", "Kepler-29 b", "GJ 3470 b", "Kepler-56 b", "Kepler-51 c", "Kepler-9 b", "Kepler-9 c")
FIRST_NAME = {"GJ 3470 b": "Gliese 3470 b"}  # the name in the older files


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(OEC), *args], capture_output=True, check=True).stdout


def radii(year: int) -> dict[str, float]:
    """Radius in Earths at the end of that year, under every name of every planet."""
    commit = git("rev-list", "-1", f"--before={year}-12-31T23:59:59Z", "HEAD").decode().strip()
    out = {}
    with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", commit, "systems"))) as tar:
        for member in tar.getmembers():
            if not member.name.endswith(".xml"):
                continue
            for planet in ET.fromstring(tar.extractfile(member).read()).iter("planet"):
                node = planet.find("radius")
                value = archive.number(node.text) if node is not None else None
                if value:
                    for name in planet.findall("name"):
                        out[(name.text or "").strip()] = value * JUPITER
    return out


def histories() -> dict[str, dict[int, float]]:
    """The listed radius of each picked planet, year by year."""
    with ThreadPoolExecutor(4) as pool:
        years = dict(zip(YEARS, pool.map(radii, YEARS)))
    now = {r["pl_name"]: r["pl_rade"] for r in archive.planets()}
    size = lambda y, name: years[y].get(name) or years[y][FIRST_NAME[name]]
    return {name: {y: round(size(y, name), 2) for y in YEARS} | {2026: round(now[name], 2)} for name in PICKED}


def main() -> None:
    for name, h in histories().items():
        values = list(h.values())
        steps = {y: v for i, (y, v) in enumerate(h.items()) if i == 0 or v != values[i - 1]}
        print(f"{name}: {factor(max(values) / min(values)):.2f}x between smallest and largest {steps}")


if __name__ == "__main__":
    main()
