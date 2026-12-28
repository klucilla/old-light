"""Reads the Transient Name Server (TNS) as a guest: one page at a time, slowly, and never the same page twice.

    uv run python -m witness.tns          # makes hunts/nearby-supernovas-list.csv, by the rule in hunts/nearby-supernovas.md

Its search sits behind a reCAPTCHA and its CSV of everything asks guests for a full name. This goes around neither:
the names come from the ZTF Bright Transient Survey, and only the open page of each supernova is read.
"""
import csv
import re
import time
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path

HOME = Path(__file__).parents[1]
CACHE = HOME / "cache" / "tns"
LIST = HOME / "hunts" / "nearby-supernovas-list.csv"
AGENT = {"User-Agent": "Mozilla/5.0 (research script)"}
SITE = "https://www.wis-tns.org"
PAUSE = 12  # seconds between two pages
BTS = "https://sites.astro.caltech.edu/ztf/bts/explorer.php?f=s&subsample=sn&classstring=&endz=0.02&endpeakmag=19.0&format=csv"
HOW_MANY, FIRST_DAY, LAST_DAY, SOUTH = 50, "2019-06-01", "2025-06-30", -28.0


def page(name: str, url: str) -> str:
    path = CACHE / f"{name}.html"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        for wait in (70, 130, None):
            time.sleep(PAUSE)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r:
                    part = path.with_suffix(".part")  # a page cut in the middle never passes for a whole one
                    part.write_bytes(r.read())
                    part.replace(path)
                    break
            except urllib.error.HTTPError as error:
                if error.code != 429 or wait is None:
                    raise
                time.sleep(wait)
    return path.read_text(encoding="utf8", errors="replace")


def cells(html: str) -> list[dict[str, str]]:
    """Every table row that has named cells, whatever the table."""
    rows = []
    for row in re.split(r"<tr\b", html)[1:]:
        found = re.findall(r'<td class="cell-([\w-]+)[^"]*"[^>]*>(.*?)</td>', row, re.S)
        if found:
            rows.append({k: re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", v))).strip() for k, v in found})
    return rows


def degrees(ra: str, dec: str) -> tuple[float, float]:
    h, m, s = map(float, ra.split(":"))
    d, dm, ds = map(float, dec.lstrip("+-").split(":"))
    return round(15 * (h + m / 60 + s / 3600), 6), round((-1 if dec.startswith("-") else 1) * (d + dm / 60 + ds / 3600), 6)


def bright_transients() -> list[dict[str, str]]:
    """The public list of the ZTF Bright Transient Survey, nearest first. It uses the names and classes of the TNS."""
    path = HOME / "cache" / "bts.csv"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(BTS, headers=AGENT), timeout=60) as r:
            path.write_bytes(r.read())
    rows = [r for r in csv.DictReader(path.read_text(encoding="utf8").strip().splitlines()) if r["IAUID"].startswith("SN") and r["type"].startswith("SN") and r["redshift"] not in ("", "-") and float(r["redshift"]) > 0]
    return sorted(rows, key=lambda r: (float(r["redshift"]), r["IAUID"]))


def detections(html: str) -> list[tuple[str, str]]:
    """(time, who) of every report and every photometry row with a magnitude, oldest first."""
    found = set()
    for r in cells(html):
        if "discovery_date" in r and "time_received" in r:
            found.add((r["discovery_date"][:19], f"report by {r.get('source_group_name') or r.get('reporter_name', '?')}"))
        elif "limflux" in r and "obsdate" in r and re.match(r"[\d.]+$", r.get("flux", "")) and "non detection" not in r.get("remarks", ""):
            found.add((r["obsdate"][:19], f"photometry, {r.get('tel_inst', '?')}, {r.get('filter_name', '?')}, {r['flux']}"))
    return sorted(found)


def discovered(html: str) -> str:
    """The "Discovery date" of the first report, the one that named it."""
    reports = [r for r in cells(html) if "discovery_date" in r and "time_received" in r]
    return min(reports, key=lambda r: r["time_received"])["discovery_date"][:19]


def main() -> None:
    done = 0
    with LIST.open("w", encoding="utf8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["name", "ztf_name", "type", "redshift", "ra", "dec", "discovered", "t0", "t0_from"])
        for s in bright_transients():
            name = s["IAUID"].removeprefix("SN")
            ra, dec = degrees(s["RA"], s["Dec"])
            if name == "2023ixf" or dec < SOUTH or "impostor" in s["type"].lower() or not FIRST_DAY[:4] <= name[:4] <= LAST_DAY[:4]:
                continue
            html = page(name, f"{SITE}/object/{name}")
            day, first = discovered(html), detections(html)[0]
            if not FIRST_DAY <= day[:10] <= LAST_DAY:
                continue
            out.writerow([name, s["ZTFID"], s["type"], float(s["redshift"]), ra, dec, day, *first])
            f.flush()
            done += 1
            print(done, name, s["type"], s["redshift"], day, *first, flush=True)
            if done == HOW_MANY:
                return


if __name__ == "__main__":
    main()
