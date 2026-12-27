"""Where the data comes from.

`python -m planets.archive` downloads today's tables and writes them, trimmed, to `snapshot/`.
The snapshot is committed on purpose: NASA may fix a value tomorrow, and the answer key has to keep working.
"""

import csv
import gzip
import html
import io
import math
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "snapshot"
DATE = "2026-12-27"  # day of the committed snapshot

TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
TOI_LIST = "https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv"
NUMBERS = ("pl_orbper", "pl_orbsmax", "pl_orbeccen", "pl_rade", "pl_insol", "pl_eqt", "st_teff", "st_rad", "st_mass")
SOURCES = ("pl_insol_reflink", "pl_eqt_reflink", "pl_rade_reflink")
QUERY = f"select pl_name,{','.join(NUMBERS)},{','.join(SOURCES)} from pscomppars where tran_flag=1 order by pl_name"
QUERY_EXOFOP = "select pl_name,pl_orbper,pl_insol,pl_eqt from ps where pl_refname like '%ExoFOP%' order by pl_name"
TOI_COLUMNS = {
    "TOI": "toi",
    "Source": "pipeline",
    "Period (days)": "period",
    "Duration (hours)": "hours",
    "Depth (ppm)": "ppm",
    "Planet Insolation (Earth Flux)": "energy",
    "Planet Equil Temp (K)": "teq",
    "Stellar Eff Temp (K)": "star_temp",
    "Stellar Radius (R_Sun)": "star_radius",
    "Stellar log(g) (cm/s^2)": "logg",
    "Comments": "comment",
}


def number(text: str | None) -> float | None:
    try:
        value = float(text or "")
    except ValueError:
        return None
    return value if math.isfinite(value) and value > 0 else None


def plain(cell: str | None) -> str:
    """The name inside a reference link, for example 'ExoFOP'."""
    return html.unescape(re.sub(r"<[^>]+>", "", cell or "")).strip()


def fetch(url: str) -> list[dict]:
    with urllib.request.urlopen(url, timeout=120) as reply:
        return list(csv.DictReader(io.StringIO(reply.read().decode("utf-8"))))


def tap(query: str) -> list[dict]:
    return fetch(f"{TAP}?{urllib.parse.urlencode({'query': query, 'format': 'csv'})}")


def write(name: str, rows: list[dict]) -> None:
    text = io.StringIO()
    out = csv.DictWriter(text, rows[0], lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    # mtime=0 gives the same bytes for the same data
    (SNAPSHOT / name).write_bytes(gzip.compress(text.getvalue().encode("utf-8"), 9, mtime=0))
    print(f"{name}: {len(rows)} rows")


def read(name: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(gzip.decompress((SNAPSHOT / name).read_bytes()).decode("utf-8"))))


def planets() -> list[dict]:
    """NASA's composite table, transiting planets only."""
    return [r | {k: number(r[k]) for k in NUMBERS} for r in read("nasa.csv.gz")]


def exofop_rows() -> dict[str, dict]:
    """What NASA stores from ExoFOP for each planet, before it is mixed with other sources."""
    return {r["pl_name"]: r | {k: number(r[k]) for k in ("pl_orbper", "pl_insol", "pl_eqt")} for r in read("nasa_exofop.csv.gz")}


def tois() -> list[dict]:
    """ExoFOP's own list of TESS candidates."""
    text = ("toi", "pipeline", "comment")
    return [{k: v if k in text else number(v) for k, v in r.items()} for r in read("exofop.csv.gz")]


def main() -> None:
    SNAPSHOT.mkdir(exist_ok=True)
    with ThreadPoolExecutor() as pool:
        nasa, stored, listed = pool.submit(tap, QUERY), pool.submit(tap, QUERY_EXOFOP), pool.submit(fetch, TOI_LIST)
    write("nasa.csv.gz", [{k: plain(v) if k in SOURCES else v for k, v in r.items()} for r in nasa.result()])
    write("nasa_exofop.csv.gz", stored.result())
    write("exofop.csv.gz", [{new: r[old] for old, new in TOI_COLUMNS.items()} for r in listed.result()])


if __name__ == "__main__":
    main()
