"""Asks JPL Horizons for the answer key of RULE.md and writes `modules/sky/tests/city.json`. One question at a time, and each answer stays in the cache."""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CACHE = HERE / "cache/city/horizons"
CITIES = ["São Paulo", "Manaus", "Macapá", "Porto Alegre", "Punta Arenas", "Lisbon", "New York", "Tokyo", "Sydney", "Cape Town", "Reykjavík", "Tromsø"]
WHEN = ["2026-12-31 23:00", "2027-03-21 02:00", "2027-06-21 10:00", "2027-09-23 19:00", "2028-01-15 06:00", "2028-08-07 22:00", "2029-05-02 14:00", "2030-11-11 01:00"]
DAYS = ["2027-03-21", "2027-06-21", "2027-09-23", "2027-12-21"]
BODIES = {"sun": 10, "moon": 301, "mercury": 199, "venus": 299, "mars": 499, "jupiter": 599, "saturn": 699}


def ask(name: str, **more: str) -> list[list[str]]:
    file = CACHE / f"{name}.txt"
    if not file.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        q = {"format": "text", "OBJ_DATA": "NO", "MAKE_EPHEM": "YES", "EPHEM_TYPE": "OBSERVER", "CENTER": "'coord@399'", "COORD_TYPE": "GEODETIC", "CSV_FORMAT": "YES",
             "ANG_FORMAT": "DEG", "APPARENT": "AIRLESS", "QUANTITIES": "'4,9'", **more}
        url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(q)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "OldLight/1.0 (+https://oldlight.refute.science)"}), timeout=60) as r:
            text = r.read().decode()
        if "$$SOE" not in text and "No ephemeris" not in text and "no rise" not in text.lower():
            raise SystemExit(f"{name}: {text[-600:]}")
        file.write_text(text, encoding="utf8")
        time.sleep(0.3)
    m = re.search(r"\$\$SOE\n(.*?)\$\$EOE", file.read_text(encoding="utf8"), re.S)
    return [[c.strip() for c in row.split(",")] for row in m[1].strip().split("\n") if row.strip() and "," in row] if m else []


def main() -> None:
    place = {c[3]: c for c in json.loads((HERE.parents[1] / "site/src/today/cities.json").read_text(encoding="utf8"))}
    out = {"from": "JPL Horizons, https://ssd.jpl.nasa.gov/horizons/, airless, from the ground", "when": WHEN, "days": DAYS, "cities": {}}
    for i, city in enumerate(CITIES):
        _, lat, lon, *_ = place[city]
        at = {"SITE_COORD": f"'{lon},{lat},0'"}
        row = {"lat": lat, "lon": lon, "at": {}, "sun": {}}
        for body, code in BODIES.items():
            got = ask(f"{i}-{body}", COMMAND=f"'{code}'", TLIST=" ".join(f"'{w}'" for w in WHEN), TLIST_TYPE="CAL", **at)
            assert len(got) == len(WHEN), (city, body, got)
            row["at"][body] = [[float(r[4]), float(r[3]), None if r[5] == "n.a." else float(r[5])] for r in got]
        for d in DAYS:
            got = ask(f"{i}-rise-{d}", COMMAND="'10'", START_TIME=f"'{d} 00:00'", STOP_TIME=f"'{d} 23:59'", STEP_SIZE="'1m'", R_T_S_ONLY="'TVH'", **at)
            row["sun"][d] = [[r[2][-1], r[0]] for r in got if r[2] and r[2][-1] in "rs"]
        out["cities"][city] = row
        print(city, "done", flush=True)
    (HERE / "tests/city.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace('"at":', '\n"at":').replace('"sun":{"2', '\n"sun":{"2') + "\n", encoding="utf8", newline="\n")


main()
