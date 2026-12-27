"""Downloads one night of public ZTF photos, cut to a small patch of sky, and the known asteroids in it.

    uv run --group build python -m asteroids.fetch

Resumes where it stopped: files already in `cache/` are not asked for again.
"""

import csv
import io
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CACHE = Path(__file__).resolve().parent.parent / "cache"
IBE = "https://irsa.ipac.caltech.edu/ibe"
SKYBOT = "https://ssp.imcce.fr/webservices/skybot/api/conesearch.php"

# ZTF field 563, CCD 15, quadrant 1: 144 photos of 30 s in 2.95 hours, close to the ecliptic
FIELD, CCD, QUADRANT, NIGHT = 563, 15, 1, "20200114"
RA, DEC, SIZE = 95.13, 22.29, 900  # degrees, degrees, arcseconds
RADIUS = 0.25  # degrees, of the circle of known asteroids we ask for
STAR_PHOTOS = 15  # how many untouched photos we keep, to draw the stars


def get(url: str, params: dict | None = None, tries: int = 15) -> bytes:
    """The archive answers 503 above a few connections per address, so wait a little and ask again."""
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=40) as answer:
                return answer.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
            time.sleep(random.uniform(3, 8))
    raise AssertionError


def photos() -> list[dict]:
    """Every photo of the night, in time order."""
    path = CACHE / "photos.csv"
    if not path.exists():
        columns = "field,ccdid,qid,filtercode,imgtypecode,obsjd,exptime,seeing,maglimit,infobits,filefracday"
        where = f"field={FIELD} AND ccdid={CCD} AND qid={QUADRANT} AND filefracday>{NIGHT}000000 AND filefracday<{NIGHT}999999"
        answer = get(f"{IBE}/search/ztf/products/sci", {"POS": f"{RA},{DEC}", "WHERE": where, "COLUMNS": columns, "ct": "csv"})
        if answer.lstrip().startswith(b"<"):  # an error comes back as XML, with status 200
            raise RuntimeError(answer.decode("utf8", "replace"))
        path.write_bytes(answer)
    rows = list(csv.DictReader(io.StringIO(path.read_text("utf8"))))
    return sorted(rows, key=lambda r: float(r["obsjd"]))


def address(row: dict, product: str) -> str:
    day = row["filefracday"]
    name = f"ztf_{day}_{int(row['field']):06d}_{row['filtercode']}_c{int(row['ccdid']):02d}_{row['imgtypecode']}_q{row['qid']}_{product}"
    return f"{IBE}/data/ztf/products/sci/{day[:4]}/{day[4:8]}/{day[8:]}/{name}?center={RA},{DEC}&size={SIZE}arcsec&gzip=false"


def cut(row: dict, kind: str) -> Path:
    product = {"diff": "scimrefdiffimg.fits.fz", "sci": "sciimg.fits"}[kind]
    path = CACHE / f"{kind}-{row['filefracday']}.fits"
    if not path.exists():
        part = path.with_suffix(".part")
        part.write_bytes(get(address(row, product)))
        part.replace(path)
    return path


def known(jd: float) -> list[dict]:
    """Known asteroids around the patch at one moment, seen from Palomar (I41)."""
    path = CACHE / f"known-{jd:.6f}.json"
    if not path.exists():
        ask = {
            "-ep": f"{jd:.6f}", "-ra": RA, "-dec": DEC, "-rd": RADIUS, "-mime": "text", "-output": "object",
            "-observer": "I41", "-objFilter": 100, "-filter": 0, "-from": "python",
        }
        for attempt in range(5):  # it can fail with status 200, and only the flag tells
            text = get(SKYBOT, ask).decode("utf8")
            if text.startswith("# Flag: 1"):
                break
            time.sleep(2 * 2**attempt)
        else:
            raise RuntimeError(text)
        found = []
        for line in text.splitlines():
            cells = [c.strip() for c in line.split("|")]
            if line.startswith("#") or len(cells) < 8:
                continue
            h, d = (cells[2].split(), cells[3].split())
            sign = -1 if d[0].startswith("-") else 1
            found.append({
                "number": cells[0], "name": cells[1], "type": cells[4], "V": float(cells[5]), "error": float(cells[6]),
                "ra": 15 * (int(h[0]) + int(h[1]) / 60 + float(h[2]) / 3600),
                "dec": sign * (abs(int(d[0])) + int(d[1]) / 60 + float(d[2]) / 3600),
            })
        path.write_text(json.dumps(found, indent=1), "utf8")
    return json.loads(path.read_text("utf8"))


def moments(rows: list[dict]) -> list[float]:
    """Start, middle and end of the night, at the middle of an exposure. Three points give a smooth path."""
    jd = [float(r["obsjd"]) + 15 / 86400 for r in rows]
    return [jd[0], (jd[0] + jd[-1]) / 2, jd[-1]]


def main() -> None:
    CACHE.mkdir(exist_ok=True)
    rows = photos()
    print(f"{len(rows)} photos", flush=True)
    for jd in moments(rows):
        print(f"{len(known(jd))} known asteroids near the patch at {jd:.4f}", flush=True)
    step = len(rows) / STAR_PHOTOS
    # Every 8th photo first, so the whole night is there early
    jobs = [(r, "diff") for first in range(8) for r in rows[first::8]]
    jobs[36:36] = [(rows[int((i + 0.5) * step)], "sci") for i in range(STAR_PHOTOS)]
    begin = time.time()
    with ThreadPoolExecutor(2) as pool:  # the limit is per address, and other sessions use it too
        for n, _ in enumerate(pool.map(lambda job: cut(*job), jobs), 1):
            if n % 20 == 0:
                print(f"{n}/{len(jobs)} in {time.time() - begin:.0f} s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
