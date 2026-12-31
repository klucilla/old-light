"""Does NASA's copy of VSX say what the others said? The six parts and the cut are in hunts/2026-12-vsx-nasa.md, committed before this was run.

    uv run python -X utf8 -m stars.nasa_proof <file.json> --told <file>    # writes the numbers of one run
"""
import argparse
import csv
import datetime as dt
import json
import time
from pathlib import Path

from . import daily, search

HUNTS = Path(__file__).resolve().parents[1] / "hunts"
# Number, name, kind, maximum, amplitude or not, minimum. These came from South Africa that day
AFRICA = [(23243, "FQ Ori", "M", 10.2, "", 15.7), (278007, "1RXS J075330.1+044606", "NL/VY", 14.9, "", 20.1), (35426, "V0409 Tau", "INS", 14.4, "", 16.9),
          (83167, "ASAS J072217-0925.6", "MISC", 12.77, "Y", 1.36), (577184, "ASASSN-V J075232.15-143756.0", "SR", 14.465, "Y", 0.64), (576381, "ASASSN-V J064810.65+065633.7", "YSO", 13.82, "", 14.53)]


def around(places: list[tuple[float, float]], wide: float = 6.0) -> list[tuple[float, dict] | None]:
    """The nearest star of NASA for each place, with its distance."""
    out = []
    for i in range(0, len(places), search.LIST_SIZE):
        part = places[i:i + search.LIST_SIZE]
        rows = daily.nasa(" OR ".join(f"CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {a:.5f}, {d:.5f}, {wide / 3600:.6f})) = 1" for a, d in [*part, search.KNOWN_STAR[1:]]))
        assert any(int(r["OID"]) == search.KNOWN_STAR[0] for r in rows)
        for a, d in part:
            near = sorted(((daily.apart(a, d, float(r["RAJ2000"]), float(r["DEJ2000"])), r) for r in rows), key=lambda x: x[0])
            out.append(near[0] if near and near[0][0] <= wide else None)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--told", type=Path, required=True, help="state/stars/told.json of the branch daily")
    a = parser.parse_args()
    out: dict = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "edition": daily.nasa_edition()}
    same = lambda x, y: " ".join(x.split()).casefold() == " ".join(y.split()).casefold()

    told = [d["star"] for d in json.loads(a.told.read_text(encoding="utf8"))]
    numbers = [t["vsx"] for t in told] + [r[0] for r in AFRICA]
    by = {int(r["OID"]): r for r in daily.nasa(f"source_number IN ({', '.join(map(str, numbers))})")}
    wrong = [t["name"] for t in told if not (r := by.get(t["vsx"])) or not same(r["Name"], t["name"]) or r["Type"] != t["type"] or daily.apart(t["ra"], t["dec"], float(r["RAJ2000"]), float(r["DEJ2000"])) > 5]
    wrong += [n for i, n, kind, top, mark, low in AFRICA if not (r := by.get(i)) or not same(r["Name"], n) or (r["Type"], float(r["max"]), bool(r["f_min"]), float(r["min"])) != (kind, top, bool(mark), low)]
    out["1 numbers"] = {"asked": len(numbers), "wrong": wrong}

    with (HUNTS / "2026-12-500-stars" / "table.csv").open(encoding="utf8") as f:
        had = [r for r in csv.DictReader(f) if r["vsx_name"]]
    found = around([(float(r["ra"]), float(r["dec"])) for r in had])
    out["2 known stars"] = {"asked": len(had), "there": sum(bool(x) and x[0] <= 5 for x in found),
                            "other name": [[r["vsx_name"], x[1]["Name"], round(x[0], 2)] for r, x in zip(had, found) if x and not same(r["vsx_name"], x[1]["Name"])],
                            "missing": [r["vsx_name"] for r, x in zip(had, found) if not x or x[0] > 5]}

    lists = json.loads((HUNTS / "daily-changed" / "lists.json").read_text(encoding="utf8"))
    found = around([(float(s["entry"]["ra_deg"]), float(s["entry"]["dec_deg"])) for s in lists["key"]])
    out["3 answer key"] = {"asked": len(found), "wrong": [s["name"] for s, x in zip(lists["key"], found) if not x or x[0] > 5 or not same(x[1]["Name"], s["name"]) or x[1]["Type"] != s["type"]]}

    found = around([(s["ra"], s["dec"]) for s in lists["ordinary"]])
    out["4 not in VSX"] = {"asked": len(found), "there": [[s["oid"], x[1]["Name"], round(x[0], 2)] for s, x in zip(lists["ordinary"], found) if x and x[0] <= 5.1]}

    changed = search.moved(search.night(dt.date(2026, 12, 28)))
    found = around([(s["ra"], s["dec"]) for s in changed])
    n = sum(bool(x) and x[0] <= 5 for x in found)
    out["5 a night"] = {"asked": len(changed), "there": n, "share": round(100 * n / len(changed), 2)}

    start = time.monotonic()
    out["6 whole list"] = {"stars": len(daily.chosen(daily.nasa("max_mag < 13.5 AND min_mag > 14 AND variability_flag = 0"))), "seconds": round(time.monotonic() - start, 1)}
    a.out.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
