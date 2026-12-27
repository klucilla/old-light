"""After report.py: is the star in VSX, did Gaia and Harvard see the same star, and what did the look at the plates say?

uv run python -X utf8 -m stars.check

Run it again after flash.py. Adds columns to table.csv and lines to numbers.json. The verdicts in looked.csv were written by hand, from the pictures of look.py.
"""
import csv
import json
import math
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from . import gaia
from .api import CACHE
from .sweep import HERE

VSX = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"  # the copy at VizieR, version of 18 October 2026. The site of VSX was offline
STRONG = 0.75  # a star this many magnitudes brighter, within 9 arcseconds, gives most of the light that the plates measured
# Kinds of variable that explode or fade by a magnitude or more, as VSX names them
WILD = ("UG", "N", "Z AND", "ZAND", "RCB", "SDOR", "INS", "UXOR", "CTTS", "RVB", "DQ")


def known(row: dict[str, str]) -> tuple[str, str]:
    """Name and type in VSX of a variable within 5 arcseconds."""
    ask = {"-source": "B/vsx/vsx", "-c": f"{float(row['ra']):.6f} {float(row['dec']):+.6f}", "-c.rs": 5, "-out": "Name,Type"}
    for attempt in range(5):
        try:
            text = urllib.request.urlopen(VSX + urllib.parse.urlencode(ask), timeout=60).read().decode("utf8", "replace")
            if "VizieR" not in text:
                raise OSError("not an answer of VizieR")
            break
        except OSError:
            if attempt == 4:
                raise
            time.sleep(4 * 2**attempt)
    lines = [line.split("\t") for line in text.split("\n") if line and line[0] != "#"][3:]
    return (lines[0][0].strip(), lines[0][1].strip()) if lines else ("", "")


def pairs(rows: list[dict[str, str]]) -> dict[str, str]:
    """For stars where Gaia sees a brighter star right next to the one we chose: that star measured on the plates is the other one."""
    out = {}
    for at in range(0, len(rows), 50):
        part = rows[at:at + 50]
        where = " OR ".join(f"1=CONTAINS(POINT(ra,dec),CIRCLE({float(r['ra']):.6f},{float(r['dec']):.6f},0.0025))" for r in part)
        near = gaia.query(f"SELECT source_id,ra,dec,phot_g_mean_mag FROM gaiadr4.gaia_source WHERE phot_g_mean_mag<16 AND ({where})")
        for r in part:
            ra, dec = float(r["ra"]), float(r["dec"])
            close = {g["source_id"]: float(g["phot_g_mean_mag"]) for g in near
                     if math.hypot((float(g["ra"]) - ra) * math.cos(math.radians(dec)), float(g["dec"]) - dec) * 3600 < 9}
            mine = close.pop(r["gaia_dr4"], 16.0)
            if close and min(close.values()) < mine - STRONG:
                out[r["gaia_dr4"]] = f"wrong: a star {mine - min(close.values()):.1f} mag brighter is next to it"
    return out


def main() -> None:
    read = lambda name: list(csv.DictReader(open(HERE / f"{name}.csv", encoding="utf8")))
    table, looked = read("table"), {r["gaia_dr4"]: r["verdict"] for r in read("looked")}
    events: dict[str, set[str]] = {}
    for e in read("events"):
        if e["plates_at_fault"] == "False":
            events.setdefault(e["gaia_dr4"], set()).add(e["kind"])
    tested: dict[str, set[str]] = {}
    if (HERE / "flashes.csv").exists():  # written by flash.py
        for f in read("flashes"):
            tested.setdefault(f["star"], set()).add(f["answer"])
    kept = CACHE.parent / "vsx.json"
    names = json.loads(kept.read_text("utf8")) if kept.exists() else {}
    todo = [r for r in table if r["gaia_dr4"] not in names]
    with ThreadPoolExecutor(3) as pool:
        names |= dict(zip([r["gaia_dr4"] for r in todo], pool.map(known, todo)))
    kept.write_text(json.dumps(names), "utf8")
    wrong = pairs(table)
    for r in table:
        me = r["gaia_dr4"]
        name, kind = names[me]
        r |= {"vsx_name": name, "vsx_type": kind, "pair": wrong.get(me, ""), "events": " ".join(sorted(events.get(me, ()))), "searched": int(bool(r["good"]) and me not in wrong and not r["seen_before"])}
        wild = any(part.startswith(WILD) for part in kind.replace("|", "/").replace("+", "/").split("/"))
        if me in looked:
            r["verdict"] = looked[me]
        elif me in tested and r["events"] == "weak" and not wild and "PASS" not in tested[me]:
            cannot = tested[me] & {"the field does not fit", "too few images"}  # the two plates could not be compared, so this decides nothing
            r["verdict"] = ("undecided, one plate only: " if cannot else "one plate only, and it fails the test: ") + ", ".join(sorted(tested[me]))
        elif r["events"]:
            r["verdict"] = "listed: a kind that does this" if wild else "listed: events not looked at" if name else "OPEN"
        elif r["against_gaia"] and abs(float(r["against_gaia"])) > 1:
            r["verdict"] = ("pair: the plates measured the brighter star" if me in wrong else "listed: a kind that does this" if wild else
                            "scale: every star this bright looks too faint on the plates" if float(r["bp"]) < 8 else "OPEN")
        else:
            r["verdict"] = ""
    with open(HERE / "table.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, list(table[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    numbers = json.loads((HERE / "numbers.json").read_text("utf8"))
    exploded = [r for r in table if r["searched"] and "explosion" in r["events"]]
    numbers |= {
        "searched": sum(r["searched"] for r in table), "in_vsx": sum(bool(r["vsx_name"]) for r in table), "wrong_pairs": len(wrong),
        "looked_at": len(looked), "known_explosions_found_again": sorted(r["vsx_name"] for r in exploded if r["verdict"].startswith("listed")),
        "open": [r["gaia_dr4"] for r in table if r["verdict"] == "OPEN"], "undecided": [r["gaia_dr4"] for r in table if r["verdict"].startswith("undecided")], "candidates": 0,
    }
    (HERE / "numbers.json").write_text(json.dumps(numbers, indent=2, ensure_ascii=False) + "\n", "utf8")
    print({k: numbers[k] for k in ("searched", "in_vsx", "wrong_pairs", "looked_at", "known_explosions_found_again", "open", "undecided")})
    for r in table:
        if r["verdict"].startswith(("listed: events", "OPEN", "scale")):
            print(r["gaia_dr4"], r["bp"], r["against_gaia"], r["events"], r["vsx_name"], r["vsx_type"], "|", r["verdict"])


if __name__ == "__main__":
    main()
