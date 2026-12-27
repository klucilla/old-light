"""Gaia DR4, from the archive of ESA. Every answer is saved, so nothing is asked twice."""
import csv
import hashlib
import io
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ARCHIVE = "https://gea.esac.esa.int/"
CACHE = Path(__file__).resolve().parent.parent / "cache" / "gaia"


def _get(url: str, data: dict | None = None, tries: int = 7) -> tuple[bytes, str]:
    """The answer and the address it came from. The archive is busy at times: wait, then go on."""
    body = urllib.parse.urlencode(data).encode() if data else None
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, {"User-Agent": "old-light/0.1"}), timeout=120) as r:
                return r.read(), r.url
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
        time.sleep(3 * 2**attempt)
    raise AssertionError


def _keep(name: str, make) -> str:
    file = CACHE / name
    if not file.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        part = file.with_suffix(".part")
        part.write_text(make(), "utf8")
        part.replace(file)
    return file.read_text("utf8")


def query(adql: str, wait: float = 1500) -> list[dict[str, str]]:
    """Runs a query in the queue of the archive. The short way refuses jobs when many people use it."""
    adql = " ".join(adql.split())

    def run() -> str:
        job = _get(ARCHIVE + "tap-server/tap/async",
                   {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "PHASE": "RUN", "QUERY": adql})[1]
        end = time.time() + wait
        pause = 2.0
        while (phase := _get(job + "/phase")[0].decode().strip()) in ("PENDING", "QUEUED", "EXECUTING"):
            if time.time() > end:
                raise TimeoutError(f"{job} is still {phase}")
            time.sleep(pause)
            pause = min(pause * 1.4, 20)
        if phase != "COMPLETED":
            raise RuntimeError(f"{phase}: {_get(job + '/error')[0].decode()[:800]}")
        return _get(job + "/results/result")[0].decode()

    def again() -> str:
        for left in range(5, -1, -1):  # the archive drops slow queries when it is full
            try:
                return run()
            except RuntimeError as error:
                if not left or not str(error).startswith("ABORTED"):
                    raise
                time.sleep(20)
        raise AssertionError

    return list(csv.DictReader(io.StringIO(_keep(f"query-{hashlib.sha256(adql.encode()).hexdigest()[:16]}.csv", again))))


def visits(source_id: str) -> list[dict[str, str]]:
    """Every visit of Gaia to one star, 2014 to 2020. An empty list when the archive has no curve for it."""
    url = (ARCHIVE + f"data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID={source_id}"
           "&FORMAT=csv&DATA_STRUCTURE=DATAMODEL_GAIA&RELEASE=Gaia%20DR4")
    return list(csv.DictReader(io.StringIO(_keep(f"visits-{source_id}.csv", lambda: _get(url)[0].decode()))))
