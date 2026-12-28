"""What is already measured: the first published points of a supernova, from the Open Supernova Catalog, with their sources.

uv run python -X utf8 -m stars.published 1939A 1954A
"""
import json
import sys
import urllib.request
from pathlib import Path

from .early import listed

RAW = Path(__file__).resolve().parent.parent / "raw" / "osc"
BASE = "https://raw.githubusercontent.com/astrocatalogs/sne-pre-1990/master/SN"


def first(name: str, before: int = 40, after: int = 3) -> list[str]:
    file = RAW / f"SN{name}.json"
    if not file.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        file.write_bytes(urllib.request.urlopen(BASE + name + ".json", timeout=60).read())
    d = next(iter(json.loads(file.read_text(encoding="utf8")).values()))
    found = next(s.found for s in listed() if s.name == name) - 2400000.5
    source = {s["alias"]: s.get("bibcode") or s.get("name") for s in d["sources"]}
    points = []
    for p in d.get("photometry", []):
        t = p["time"][0] if isinstance(p["time"], list) else p["time"]
        day = float(t) - found
        if -before <= day <= after and "magnitude" in p:
            points.append((day, f"{day:+.1f}d {p.get('band', '')}{'>' if p.get('upperlimit') else ' '}{float(p['magnitude']):.1f} {'; '.join(source[a] or '?' for a in p['source'].split(','))}"))
    return [w for _, w in sorted(set(points))]


if __name__ == "__main__":
    for name in sys.argv[1:]:
        try:
            print(name, *first(name)[:9], sep="\n   ")
        except Exception as error:
            print(name, type(error).__name__, error)
