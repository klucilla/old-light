"""Harvard's DASCH DR7 web API. Every answer is saved, so nothing is asked twice."""
import csv
import gzip
import hashlib
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .disk import disk

BASE = "https://api.starglass.cfa.harvard.edu/public/dasch/dr7/"
AGENT, TRIES, WAIT, PAUSE = "old-light/0.1", 6, 90, 0.0  # the daily story uses its own, because it has ten minutes
CACHE = Path(__file__).resolve().parent.parent / "cache" / "dasch"


def _file(call: str, body: dict) -> Path:
    key = json.dumps(body, sort_keys=True)
    return CACHE / f"{call}-{hashlib.sha256(key.encode()).hexdigest()[:16]}.json.gz"


def save(call: str, body: dict, answer) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    file = _file(call, body)
    part = file.with_suffix(".part")
    part.write_bytes(gzip.compress(json.dumps(answer).encode(), 6))
    part.replace(file)  # an interrupted download never looks finished


def ask(call: str, **body):
    file = _file(call, body)
    if file.exists():
        return json.loads(gzip.decompress(disk(file)))  # past the memory of Windows, which has changed a bit before
    answer = get(call, body)
    save(call, body, answer)
    return answer


def get(call: str, body: dict):
    """Asks Harvard, whatever is saved here."""
    request = urllib.request.Request(
        BASE + call, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": AGENT}
    )
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(request, timeout=WAIT) as r:
                answer = json.load(r)
            time.sleep(PAUSE)
            return answer
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == TRIES - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == TRIES - 1:
                raise
        time.sleep(4 * 2**attempt)  # the limit is per IP address: wait, then go on


def many(jobs, workers: int = 4):
    """Runs a few downloads side by side, in order."""
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(lambda job: job(), jobs))


def table(answer: list[str]) -> list[dict[str, str]]:
    return list(csv.DictReader(answer))


def catalog(ra: float, dec: float, radius: float = 20) -> list[dict[str, str]]:
    return table(ask("querycat", refcat="apass", ra_deg=ra, dec_deg=dec, radius_arcsec=radius))


def lightcurve(entry: dict[str, str]) -> list[dict[str, str]]:
    return table(ask("lightcurve", refcat="apass", ref_number=int(entry["ref_number"]), gsc_bin_index=int(entry["gsc_bin_index"])))


def star(ra: float, dec: float) -> dict[str, str]:
    """The catalogue entry of a star: the one with most plate matches among those close to the position."""
    near = [e for e in catalog(ra, dec) if e["stdmag"] and float(e["stdmag"]) < 90]
    if not near:
        raise LookupError(f"No star at {ra}, {dec}")
    return max(near, key=lambda e: int(e["num_matches"] or 0))
