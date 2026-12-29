"""The map of the page "Adopt an asteroid": where each asteroid was, and the constellations around it. It opens no photo.

    uv run --group build python -m asteroids.skymap     # puts the place in every line of queue.json, and writes sky.json

The places come from the orbit tables of NASA/JPL that the search already used. The lines of the constellations come from
d3-celestial. Its star list is not used: it comes from the Hipparcos catalogue, which is not for commercial use. The page draws the stars at the corners of the lines.
"""

import json
import urllib.request

import numpy as np
from astropy.coordinates import SkyCoord, get_constellation

from .fetch import CACHE

PATHS = CACHE / "adopt" / "paths"
FAR = 20  # degrees. For an asteroid that went farther than this the map has the place of the first photo, and the page says that we start there
SITE = CACHE.parents[2] / "site" / "public" / "data" / "adopt"
FROM = "https://raw.githubusercontent.com/ofrohn/d3-celestial/7e720a3de062059d4c5400a379146a601d9010e0"


def track(line: dict) -> np.ndarray:
    """Where the asteroid was on the day of each photo, as points on a ball. JPL's table has one place every 4 days."""
    p = np.load(PATHS / f"{line['name'].replace(' ', '_')}.npy")
    ra, dec = np.radians(p[:, 1]), np.radians(p[:, 2])
    noon = np.array(line["days"], "datetime64[D]").astype(int) + 2440588.0
    at = np.stack([np.interp(noon, p[:, 0], v) for v in (np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec))], -1)
    return at / np.linalg.norm(at, axis=1)[:, None]


def placed(line: dict) -> dict:
    """The line of the queue with its place, to a tenth of a degree, and the constellation: on the middle one of its photos, or on the first one for those that crossed a good part of the sky, which get `far`."""
    at, far = track(line), walked(line) > FAR
    x, y, z = at[0 if far else len(at) // 2]
    ra, dec = round(float(np.degrees(np.arctan2(y, x)) % 360), 1), round(float(np.degrees(np.arcsin(z))), 1)
    return {**line, "ra": ra, "dec": dec, "con": str(get_constellation(SkyCoord(ra, dec, unit="deg"), short_name=True)), **({"far": True} if far else {})}


def walked(line: dict) -> float:
    """How far from its place on the middle one of the photos the asteroid ever was, in degrees."""
    at = track(line)
    return float(np.degrees(np.arccos(np.clip(at @ at[len(at) // 2], -1, 1))).max())


def got(name: str) -> str:
    file = CACHE / "sky" / name.split("/")[-1]
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f"{FROM}/{name}", timeout=60) as answer:
            file.write_bytes(answer.read())
    return file.read_text("utf8")


def tenths(at: list) -> list[int]:
    return [round(at[0] % 360 * 10) % 3600, round(at[1] * 10)]


def sky() -> dict:
    """Whole numbers, in tenths of a degree. Each line is a chain of places, and each place is a star."""
    lines = {f["id"]: [[n for at in chain for n in tenths(at)] for chain in f["geometry"]["coordinates"]] for f in json.loads(got("data/constellations.lines.json"))["features"]}
    return {"from": "d3-celestial, https://github.com/ofrohn/d3-celestial. Its licence follows", "licence": got("LICENSE"), "lines": lines}


def write(name: str, what: dict) -> None:
    (SITE / name).write_text(json.dumps(what, separators=(",", ":"), allow_nan=False), "utf8")


def main() -> None:
    q = json.loads((SITE / "queue.json").read_text("utf8"))
    every = [q["example"], *q["pieces"], *q["later"]]
    far = sorted(walked(line) for line in every)
    write("queue.json", {**q, "example": placed(q["example"]), "pieces": [placed(line) for line in q["pieces"]], "later": [placed(line) for line in q["later"]]})
    write("sky.json", sky())
    print(f"{len(every)} places. From the middle one of the photos, half of them never went farther than {far[len(far) // 2]:.0f} degrees, and {sum(d > FAR for d in far)} went farther than {FAR}")
    print({f.name: f"{f.stat().st_size / 1024:.0f} KB" for f in (SITE / "queue.json", SITE / "sky.json")})


if __name__ == "__main__":
    main()
