"""ZTF images and tables from IRSA, the public archive at Caltech. No account needed."""
import csv
import io
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAW = Path(__file__).parents[1] / "raw"
AGENT = {"User-Agent": "Mozilla/5.0 (research script)"}
TAP = "https://irsa.ipac.caltech.edu/TAP/sync"
IBE = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products"
COLUMNS = "pid,expid,obsjd,exptime,fid,field,ccdid,qid,maglimit,seeing,ra1,dec1,ra2,dec2,ra3,dec3,ra4,dec4"


def get(url: str, tries: int = 4, timeout: int = 60) -> bytes:
    """IRSA answers 503 when it is busy, so wait and ask again."""
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=timeout) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError):
            if n == tries - 1:
                raise
            time.sleep(3 * (n + 1))
    raise AssertionError


def table(adql: str) -> list[dict[str, str]]:
    text = get(f"{TAP}?{urllib.parse.urlencode({'FORMAT': 'csv', 'QUERY': adql})}", timeout=110).decode()
    return list(csv.DictReader(io.StringIO(text)))


def exposures(start: float, end: float) -> list[dict[str, str]]:
    """Every quadrant of every ZTF exposure in the public table between two MJDs, for the whole sky."""
    return table(
        f"SELECT {COLUMNS} FROM ztf.ztf_current_meta_sci "
        f"WHERE obsjd BETWEEN {start + 2400000.5 - 0.001} AND {end + 2400000.5}"
    )


def download(name: str, url: str) -> Path:
    """Keeps the file in raw/, so a second run does not download it again."""
    path = RAW / name
    if not path.exists():
        RAW.mkdir(exist_ok=True)
        data = get(url, timeout=110)
        if not data.startswith(b"SIMPLE"):
            raise ValueError(f"Not a FITS file: {url}")
        part = path.with_suffix(".part")
        part.write_bytes(data)
        part.replace(path)
    return path


def science(filefracday: str, field: int, ccd: int, q: int, band: str = "zg") -> Path:
    day, frac = f"{filefracday[:4]}/{filefracday[4:8]}", filefracday[8:]
    name = f"ztf_{filefracday}_{field:06d}_{band}_c{ccd:02d}_o_q{q}_sciimg.fits"
    return download(name, f"{IBE}/sci/{day}/{frac}/{name}")


def reference(field: int, ccd: int, q: int, band: str) -> Path:
    name = f"ztf_{field:06d}_{band}_c{ccd:02d}_q{q}_refimg.fits"
    return download(name, f"{IBE}/ref/{field // 1000:03d}/field{field:06d}/{band}/ccd{ccd:02d}/q{q}/{name}")
