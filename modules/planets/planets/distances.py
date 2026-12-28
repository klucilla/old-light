"""Hunt 4: does NASA still show a distance that the TESS Input Catalog corrected later?

    uv run python -m planets.distances get a      downloads the two tables into raw/, as copy a
    uv run python -m planets.distances get b      the same, later, as copy b
    uv run python -m planets.distances            compares, counts and writes hunts/04-distances.csv.gz

The rule is in hunts/04-old-distances.md.
"""

import csv
import gzip
import json
import math
import random
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from planets.archive import ROOT, TAP, fetch, plain

RAW = ROOT / "raw"
OUT = ROOT / "hunts" / "04-distances.csv.gz"
MAST = "https://mast.stsci.edu/api/v0/invoke"
QUERY = (
    "select hostname,pl_name,tic_id,gaia_dr3_id,sy_dist,sy_disterr1,sy_disterr2,sy_dist_reflink,sy_plx,sy_tmag,ra,dec "
    "from pscomppars order by hostname,pl_name"
)
KEEP = "ID d e_d eneg_dist epos_dist distflag plx e_plx Tmag ra dec pmRA pmDEC disposition duplicate_id GAIA".split()
SAME, LARGE, SIGMAS = 0.001, 0.10, 3
PLACE, BRIGHTNESS = 30, 0.5  # arcseconds, magnitudes
BATCH = 400
COLUMNS = "star tic planets nasa nasa_error tic_today tic_error difference group place_arcsec tmag_difference disposition".split()


def number(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def stars(table: list[dict]) -> tuple[dict[str, dict], Counter]:
    """One line for each star whose distance is of the TIC, and how many were left out."""
    found, seen, out = {}, set(), Counter()
    for r in table:
        name = r["hostname"]
        if name in seen:
            if name in found:
                found[name]["planets"] += 1
            continue
        seen.add(name)
        if plain(r["sy_dist_reflink"]) != "TICv8":
            out["no distance" if number(r["sy_dist"]) is None else "another source"] += 1
        elif not r["tic_id"].startswith("TIC "):
            out["no TIC number"] += 1
        else:
            found[name] = r | {"tic": r["tic_id"][4:].strip(), "planets": 1}
    return found, out


def ask_mast(ids: list[str]) -> list[dict]:
    question = {
        "service": "Mast.Catalogs.Filtered.Tic.Rows",
        "format": "json",
        "params": {"columns": ",".join(KEEP), "filters": [{"paramName": "ID", "values": ids}]},
    }
    body = urllib.parse.urlencode({"request": json.dumps(question)}).encode()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(MAST, body, timeout=300) as reply:
                answer = json.load(reply)
            if answer.get("status") == "COMPLETE":
                return answer["data"]
        except OSError as problem:
            print("  again:", problem)
        time.sleep(20 * (attempt + 1))
    raise RuntimeError("MAST did not answer")


def get(copy: str) -> None:
    table = fetch(f"{TAP}?{urllib.parse.urlencode({'query': QUERY, 'format': 'csv'})}")
    with (RAW / f"04-nasa-{copy}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, table[0])
        w.writeheader()
        w.writerows(table)
    ids = sorted({r["tic"] for r in stars(table)[0].values()}, key=int)
    print(len(table), "planets,", len(ids), "TIC numbers")
    file = RAW / f"04-tic-{copy}.jsonl"  # one line for each batch, so that it goes on from where it stopped
    done = len(file.read_text(encoding="utf-8").splitlines()) if file.exists() else 0
    with file.open("a", encoding="utf-8") as f:
        for i in range(done * BATCH, len(ids), BATCH):
            f.write(json.dumps([{k: r.get(k) for k in KEEP} for r in ask_mast(ids[i : i + BATCH])]) + "\n")
            f.flush()
            time.sleep(3)
    print("done", copy)


def load(copy: str) -> tuple[list[dict], dict[str, dict]]:
    with (RAW / f"04-nasa-{copy}.csv").open(encoding="utf-8", newline="") as f:
        table = list(csv.DictReader(f))
    lines = (RAW / f"04-tic-{copy}.jsonl").read_text(encoding="utf-8").splitlines()
    return table, {str(r["ID"]): r for line in lines for r in json.loads(line)}


def group(nasa: float, tic: float, error: float | None) -> str:
    """The larger of the two errors, or None when no error is shown."""
    away = abs(nasa / tic - 1)
    if away <= SAME:
        return "same"
    if away <= LARGE:
        return "small"
    return "large" if not error or abs(nasa - tic) > SIGMAS * error else "large, inside the errors"


def apart(star: dict, tic: dict) -> float | None:
    """Arcseconds between the two places, with the motion of the star between 2000 and 2016."""
    ra, dec, ra0, dec0 = (number(x) for x in (star["ra"], star["dec"], tic["ra"], tic["dec"]))
    if None in (ra, dec, ra0, dec0):
        return None
    x = ((ra - ra0 + 180) % 360 - 180) * math.cos(math.radians(dec0)) * 3600
    y = (dec - dec0) * 3600
    px, py = ((number(tic[k]) or 0) / 1000 for k in ("pmRA", "pmDEC"))
    return min(math.hypot(x - px * t, y - py * t) for t in range(-16, 17))


def largest(*xs) -> float | None:
    return max((abs(v) for v in map(number, xs) if v), default=None)


def compare(table: list[dict], tic: dict[str, dict]) -> tuple[list[dict], Counter]:
    found, out = stars(table)
    rows = []
    for name, s in found.items():
        t = tic.get(s["tic"])
        nasa, today = number(s["sy_dist"]), number(t["d"]) if t else None
        if not today or not nasa:
            out["no distance in one of the two" if t else "not in the TIC of today"] += 1
            continue
        mine, theirs = largest(s["sy_disterr1"], s["sy_disterr2"]), largest(t["e_d"], t["eneg_dist"], t["epos_dist"])
        where, m1, m2 = apart(s, t), number(s["sy_tmag"]), number(t["Tmag"])
        rows.append(
            {
                "star": name,
                "tic": s["tic"],
                "planets": s["planets"],
                "nasa": nasa,
                "nasa_error": mine or "",
                "tic_today": today,
                "tic_error": theirs or "",
                "difference": round(nasa / today - 1, 5),
                "group": group(nasa, today, largest(mine, theirs)),
                "place_arcsec": "" if where is None else round(where, 1),
                "tmag_difference": "" if None in (m1, m2) else round(m1 - m2, 3),
                "disposition": t["disposition"] or "",
            }
        )
    return rows, out


def false_alarm(rows: list[dict]) -> dict:
    rng = random.Random(4)
    nasa, today = [r["nasa"] for r in rows], [r["tic_today"] for r in rows]
    chance = 0
    for _ in range(1000):
        rng.shuffle(today)
        chance += sum(abs(a / b - 1) <= SAME for a, b in zip(nasa, today))
    drawn = rng.sample([r for r in rows if r["group"] == "same"], 50)
    planted = Counter(
        group(r["nasa"] * rng.choice((1.15, 1 / 1.15)), r["tic_today"], largest(r["nasa_error"], r["tic_error"]))
        for r in drawn
    )
    return {"same by chance": chance / 1000, "planted": dict(planted)}


def main() -> None:
    if sys.argv[1:2] == ["get"]:
        return get(sys.argv[2])
    answers = {}
    for copy in "ab":
        if not Path(RAW / f"04-tic-{copy}.jsonl").exists():
            continue
        rows, out = compare(*load(copy))
        answers[copy] = rows
        print(f"\ncopy {copy}: {len(rows)} stars compared, {dict(out)}")
        print(dict(Counter(r["group"] for r in rows)), false_alarm(rows))
    if len(answers) == 2:
        print("\nthe two copies give the same table:", answers["a"] == answers["b"])
    rows = answers["a"]
    for r in sorted((r for r in rows if r["group"].startswith("large")), key=lambda r: -abs(math.log(1 + r["difference"]))):
        print(r)
    with gzip.open(OUT, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLUMNS)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
