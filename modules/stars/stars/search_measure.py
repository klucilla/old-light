"""The false alarm and the answer key of the daily search, by the rule of hunts/daily-changed.md. It stops and goes on.

uv run --locked python -X utf8 -m stars.search_measure lists 2026-12-21 2026-12-28   # who is measured, before any plate
uv run --locked python -X utf8 -m stars.search_measure more 2026-12-22 2026-12-23 2026-12-24 2026-12-25 2026-12-26 2026-12-27
uv run --locked python -X utf8 -m stars.search_measure run key 0 17
uv run --locked python -X utf8 -m stars.search_measure run ordinary 0 820
"""
import csv
import datetime as dt
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import api, daily, search

OUT = Path(__file__).resolve().parent.parent / "hunts" / "daily-changed"
KEYS = ("ref_text", "ref_number", "gsc_bin_index", "ra_deg", "dec_deg", "stdmag", "num_matches")


def known(stars: dict, vsx: dict, key: list) -> list:
    """The answer key: up to 30 stars of VSX that change a lot and that pass the same cuts, in the order of the name."""
    have, key = {k["oid"] for k in key}, list(key)
    for oid in sorted(set(vsx) - have):
        r = vsx[oid]
        if len(key) < 30 and re.match(r"(M|UG\w*|RCB|ZAND|N\w*)([:/+|]|$)", r["type"]) and r["min"] and r["max"] and float(r["max"]) <= 13 and float(r["min"]) - float(r["max"]) >= 3:
            s = stars[oid]
            entry, _ = search.place(s, api.catalog(s["ra"], s["dec"], 120))
            if entry and search.sure(s, search.history(oid)):
                key.append({"oid": oid, "name": r["name"], "type": r["type"], "entry": {k: entry[k] for k in KEYS}})
    return key


def more(days: list[str]) -> None:
    """Other nights of the week, one after the other, until the key has 30."""
    file = OUT / "lists.json"
    for day in days:
        a = json.loads(file.read_text(encoding="utf8"))
        if len(a["key"]) >= 30:
            break
        if day in a["days"]:
            continue
        stars = {s["oid"]: s for s in search.moved(search.night(dt.date.fromisoformat(day)))}
        a["key"] = known(stars, search.listed(list(stars.values())), a["key"])
        a["days"].append(day)
        file.write_text(json.dumps(a, separators=(",", ":")), encoding="utf8")
        print(day, len(stars), "stars, key", len(a["key"]), flush=True)


def lists(days: list[str]) -> None:
    OUT.mkdir(exist_ok=True)
    stars, vsx = {}, {}
    for day in days:
        new = [s for s in search.moved(search.night(dt.date.fromisoformat(day))) if s["oid"] not in stars]
        stars |= {s["oid"]: s for s in new}
        vsx |= search.listed(new)
        print(day, len(new), "stars,", len(vsx), "in VSX", flush=True)
    key = known(stars, vsx, [])
    print("key", len(key), flush=True)
    # ordinary stars: up to eight around each star of the night, unlisted ones first, then the listed in the order of the name
    centres = sorted(stars, key=lambda o: (o in vsx, o))
    plain, seen = [], set()
    for oid in centres:
        if len(plain) >= 1300:
            break
        s = stars[oid]
        near = api.catalog(s["ra"], s["dec"], 120)
        mine = min((e for e in near if e["stdmag"] and float(e["stdmag"]) < 90), key=lambda e: daily.apart(s["ra"], s["dec"], float(e["ra_deg"]), float(e["dec_deg"])), default=None)
        if mine is None:
            continue
        for e in search.ordinary(mine)[:8]:
            if e["ref_number"] not in seen:
                seen.add(e["ref_number"])
                plain.append({"oid": f"{e['gsc_bin_index']}-{e['ref_number']}", "ra": float(e["ra_deg"]), "dec": float(e["dec_deg"]), "entry": {k: e[k] for k in KEYS}})
    have = {}
    for i in range(0, len(plain), 90):  # small questions: here it is normal that VSX has almost none
        have |= search.listed(plain[i:i + 90])
    plain = [p for p in plain if p["oid"] not in have]
    print("ordinary", len(plain), "without", len(have), "that VSX has", flush=True)
    (OUT / "lists.json").write_text(json.dumps({"days": days, "key": key, "ordinary": plain}, separators=(",", ":")), encoding="utf8")


def run(which: str, first: int, last: int, cut: search.Cut) -> None:
    todo = json.loads((OUT / "lists.json").read_text(encoding="utf8"))[which][first:last]
    file = OUT / f"{which}{'' if cut == search.Cut() else f'-{cut.cameras}-{cut.grew:g}-{cut.plates}'}.csv"
    names = ["star", "name", "good", "events", "opened", "lead", "year", "size", "grew", "plates"]
    done = {r["star"] for r in csv.DictReader(open(file, encoding="utf8"))} if file.exists() else set()

    def one(s: dict):
        try:
            return s, search.judge(s["entry"], cut)
        except Exception as e:
            print(s["oid"], type(e).__name__, e, flush=True)
            return s, None

    with open(file, "a", newline="", encoding="utf8") as f, ThreadPoolExecutor(2) as pool:
        w = csv.DictWriter(f, names, lineterminator="\n")
        if not done:
            w.writeheader()
        for n, (s, j) in enumerate(pool.map(one, [s for s in todo if s["oid"] not in done])):
            if j:
                x = j["lead"] or {}
                w.writerow({"star": s["oid"], "name": s.get("name", ""), "good": j["good"], "events": j["events"], "opened": j["opened"], "lead": x.get("kind", ""), "year": search.year(x["start"]) if x else "",
                            "size": x.get("size", ""), "grew": x.get("grew", ""), "plates": " ".join(x.get("plates", []))})
                f.flush()
            if n % 50 == 49:
                print(n + 1, flush=True)
    rows = [r for r in csv.DictReader(open(file, encoding="utf8")) if int(r["good"]) >= search.GOOD]
    print(which, len(rows), "with plates,", sum(int(r["events"]) > 0 for r in rows), "with an event on the curve,", Counter(r["lead"] for r in rows if r["lead"]), "leads")


if __name__ == "__main__":
    api.AGENT, api.TRIES, api.WAIT, api.PAUSE = daily.AGENT, 5, 90, 0.2
    if sys.argv[1] == "lists":
        lists(sys.argv[2:])
    elif sys.argv[1] == "more":
        more(sys.argv[2:])
    else:
        a = [int(v) for v in sys.argv[3:5]]
        c = search.Cut(int(sys.argv[5]), float(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 5 else search.Cut()
        run(sys.argv[2], a[0], a[1], c)
