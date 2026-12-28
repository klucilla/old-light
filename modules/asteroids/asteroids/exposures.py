"""The list of every photo the telescope took, one row an exposure, kept on disk. Only the list: no photo is opened.

    python -m asteroids.exposures

An exposure is 64 squares. We ask for one of them (number 31, in the middle), because the others share its time and weather.
"""

import csv
import io
import json
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .fetch import CACHE

TAP = "https://irsa.ipac.caltech.edu/TAP/sync"
FOLDER = CACHE / "exposures"
FIRST, LAST, STEP = 2458197, 2461400, 15  # Julian days: 20 March 2018 to December 2026
COLUMNS = "field,filtercode,obsjd,exptime,seeing,maglimit,infobits,filefracday,crval1,crval2"
FILTERS = {"zg": 0, "zr": 1, "zi": 2}


def tap(query: str) -> str:
    for attempt in range(6):
        try:
            ask = urllib.parse.urlencode({"FORMAT": "CSV", "QUERY": query}).encode()
            with urllib.request.urlopen(TAP, data=ask, timeout=400) as answer:
                text = answer.read().decode("utf8", "replace")
            if not text.lstrip().startswith("<"):
                return text
        except OSError as e:
            text = str(e)
    raise RuntimeError(text[:500])


def part(day: int) -> None:
    file = FOLDER / f"{day}.csv"
    if not file.exists():
        text = tap(f"SELECT {COLUMNS} FROM ztf.ztf_current_meta_sci WHERE rcid=31 AND obsjd>={day} AND obsjd<{day + STEP}")
        new = file.with_suffix(".part")
        new.write_text(text, "utf8")
        new.replace(file)
        print(day, text.count("\n") - 1, flush=True)


def table() -> dict[str, np.ndarray]:
    file = FOLDER / "all.npz"
    if not file.exists():
        rows = [r for f in sorted(FOLDER.glob("*.csv")) for r in csv.DictReader(io.StringIO(f.read_text("utf8")))]
        rows = [r for r in rows if r["maglimit"] and r["seeing"]]
        kind = {"field": int, "infobits": int, "filefracday": np.int64}
        out = {k: np.array([kind.get(k, float)(r[k]) for r in rows]) for k in COLUMNS.split(",") if k != "filtercode"}
        out["filter"] = np.array([FILTERS[r["filtercode"]] for r in rows])
        order = np.argsort(out["obsjd"])
        out = {k: v[order] for k, v in out.items()}
        if len(list(FOLDER.glob("*.csv"))) < len(range(FIRST, LAST, STEP)):
            return out  # still downloading
        np.savez(file, **out)
    return dict(np.load(file))


CAMERA = json.loads((Path(__file__).parent / "camera.json").read_text("utf8"))  # where the 64 squares sit, in degrees east and north
MIDDLE = np.array([[np.mean(c["x"]), np.mean(c["y"])] for c in CAMERA])


def plane(ra, dec, ra0, dec0):
    """Degrees east and north of a point, as a flat photo centred there shows them."""
    a, d, d0 = np.radians(np.asarray(ra) - ra0), np.radians(dec), np.radians(dec0)
    c = np.sin(d0) * np.sin(d) + np.cos(d0) * np.cos(d) * np.cos(a)
    x, y = np.cos(d) * np.sin(a) / c, (np.cos(d0) * np.sin(d) - np.sin(d0) * np.cos(d) * np.cos(a)) / c
    return np.where(c > 0.9, np.degrees(x), 99.0), np.where(c > 0.9, np.degrees(y), 99.0)


def centres(t: dict[str, np.ndarray]) -> np.ndarray:
    """Where the camera pointed, from the place of its square 31."""
    ra, dec = t["crval1"].copy(), t["crval2"].copy()
    for _ in range(8):
        x, y = plane(t["crval1"], t["crval2"], ra, dec)
        ra, dec = ra + (x - MIDDLE[31, 0]) / np.cos(np.radians(dec)), dec + y - MIDDLE[31, 1]
    return np.c_[ra % 360, dec]


def square(x, y, margin: float) -> np.ndarray:
    """Number of the square of the camera where each point falls, or -1. `margin` in degrees."""
    out = np.full(np.shape(x), -1)
    for c in CAMERA:
        X, Y = np.array(c["x"]), np.array(c["y"])
        inside = (x > np.sort(X)[1] + margin) & (x < np.sort(X)[2] - margin) & (y > np.sort(Y)[1] + margin) & (y < np.sort(Y)[2] - margin)
        out[inside] = c["rcid"]
    return out


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(part, range(FIRST, LAST, STEP)))
    print(len(table()["field"]), "exposures")


if __name__ == "__main__":
    main()
