"""Hunt 2, from the plates to the tables. The rule is in hunts/2026-12-before-discovery.md

uv run --group build python -X utf8 -m stars.early_run key       # the answer key, SN 1895B
uv run --group build python -X utf8 -m stars.early_run 3         # the supernovae with a plate in the last 3 days
uv run --group build python -X utf8 -m stars.early_run 10        # and those whose nearest plate is 3 to 10 days before
"""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import api, before
from .early import RAW, Supernova, degrees, listed, plates

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "hunts" / "2026-12-before-discovery"
LOOK = HERE / "cache" / "look"
YEAR = 365.25
# Cameras whose plates have a similar scale (arcseconds for each millimetre), used only when the same camera has no other plate
ALIKE = [{"dsb", "dnb", "dsy", "dny", "dsr", "dnr"}, {"ac", "am", "ai", "ax", "ay", "ak", "me", "ca", "aco", "aca"}, {"bm", "rb", "rh", "rl", "bi", "bo"}, {"b", "i", "ir", "mf", "mc", "a"}]
DONE = {"3": -1, "10": 3, "30": 10}  # each group leaves out the one before it
KEY = {"yes": ["b13965", "b14018", "b14072"], "no": ["b13482", "b13524", "b13298", "b13234", "i12756", "i12577"]}


def places() -> dict[str, tuple[float, float, bool]]:
    """Asiago: the position of the supernova if it has one, else the galaxy plus the offset."""
    out, names = {}, None
    for row in (RAW.parent / "asiago.tsv").read_text(encoding="utf8", errors="replace").splitlines():
        cells = [c.strip() for c in row.split("\t")]
        if cells[0] == "recno":
            names = cells
        if not names or not cells[0].isdigit():
            continue
        r = dict(zip(names, cells))
        if r.get("RAJ2000"):
            digits = min(len(r["RAJ2000"].split(".")[-1]) if "." in r["RAJ2000"] else 0, 2)
            out[r["SN"]] = (degrees(r["RAJ2000"]) * 15, degrees(r["DEJ2000"]), digits > 0)
        elif r["RAG"] and r["DEG"]:
            ra, dec = degrees(r["RAG"]) * 15, degrees(r["DEG"])
            east = float(r["x"] or 0) * (-1 if r["n_x"].startswith("W") else 1)
            north = float(r["y"] or 0) * (-1 if r["n_y"].startswith("S") else 1)
            out[r["SN"]] = (ra + east / 3600 / np.cos(np.radians(dec)), dec + north / 3600, False)
    return out


def olds(plate: dict, every: list[dict], sn: Supernova, most: int = 5) -> tuple[list[dict], bool]:
    """The plates to compare with, and if they are from the same camera."""
    free = [p for p in every if (p["jd"] < sn.found - YEAR or p["jd"] > sn.found + 3 * YEAR) and p["limit"] >= plate["limit"] - 0.3
            and p["plate"] != plate["plate"] and p["edge"] > 1]
    same = [p for p in free if p["series"] == plate["series"]]
    if len(same) < 2:
        kin = next((g for g in ALIKE if plate["series"] in g), {plate["series"]})
        same = [p for p in free if p["series"] in kin]
    same.sort(key=lambda p: abs(p["limit"] - plate["limit"]))
    chosen, seen = [], set()
    for p in same:
        if p["plate"] not in seen:
            seen.add(p["plate"])
            chosen.append(p)
    return chosen[:most], bool(chosen) and chosen[0]["series"] == plate["series"]


def picture(kind: str, plate: dict, p: np.ndarray, z: np.ndarray, place: np.ndarray, sn: Supernova, words: str) -> None:
    from PIL import Image, ImageDraw

    half = 110
    x, y = ((before.BOX - 1) / 2 + place).round().astype(int)
    tiles = []
    for a, low, high in ((p, *np.nanpercentile(p, [20, 99.7])), (z, -3, 10)):
        a = np.pad(np.nan_to_num(a, nan=low), half, constant_values=low)[y: y + 2 * half, x: x + 2 * half][::-1]
        tile = Image.fromarray(np.uint8(255 - np.clip((a - low) / max(high - low, 1e-6), 0, 1) * 235)).resize((440, 440))
        d = ImageDraw.Draw(tile)
        d.line([(160, 220), (195, 220)], 0, 2)
        d.line([(245, 220), (280, 220)], 0, 2)
        tiles.append(tile)
    sheet = Image.new("L", (880, 456), 255)
    sheet.paste(tiles[0], (0, 16))
    sheet.paste(tiles[1], (440, 16))
    ImageDraw.Draw(sheet).text((3, 2), f"{sn.name} {kind} {plate['plate']} {plate['jd'] - sn.found:+.1f}d depth {plate['limit']:.1f} {words}", 0)
    LOOK.mkdir(parents=True, exist_ok=True)
    sheet.save(LOOK / f"{sn.name}-{kind}-{plate['plate']}.png")


def test(job) -> dict:
    sn, kind, plate, others, same, reach, planted = job
    row = {"sn": sn.name, "kind": kind, "plate": plate["plate"], "days": round(plate["jd"] - sn.found, 1), "depth": round(plate["limit"], 1), "same_camera": same}
    try:
        r = before.compare(plate, others, sn.ra, sn.dec, reach, sn.mag, planted)
    except Exception as error:
        return row | {"answer": f"no picture ({type(error).__name__}: {str(error)[:60]})"}
    row |= {k: r[k] for k in ("tied", "moved", "score", "off", "peak", "part", "part_peak", "neighbours", "higher", "false5", "used") if k in r}
    if not r["fits"]:
        return row | {"answer": "not tested: " + r["why"]}
    if planted is None:
        picture(kind, plate, r["picture"], r["map"], r["place"], sn, f"score {r['score']} off {r['off']} higher {r['higher']}/{r['neighbours']} part {r['part']}")
    return row | {"answer": "tested"}


def judge(rows: list[dict]) -> None:
    """Two ways to pass. New: it stands out on the plate. Grew: it stands out against the older plates of the same place."""
    for r in rows:
        if r["answer"] != "tested":
            continue
        verdict(r, [o for o in rows if o["sn"] == r["sn"] and o["kind"] == "older" and o["plate"] != r["plate"] and "score" in o])


def verdict(r: dict, past: list[dict]) -> None:
    parts = np.array([o["part"] for o in past if np.isfinite(o["part"])])
    new = r["peak"] and r["score"] >= 5 and r["higher"] <= 0.01 * r["neighbours"] and r["score"] > max((o["score"] for o in past), default=0)
    grew = False
    if len(parts) >= 5 and np.isfinite(r["part"]):
        usual = 1.4826 * np.median(np.abs(parts - np.median(parts)))
        r["grew"] = round(float((r["part"] - np.median(parts)) / max(usual, 0.02)), 1)
        grew = r["part_peak"] and r["grew"] >= 5 and r["part"] > parts.max()
    r["past"] = len(parts)
    r["answer"] = "PASS both" if new and grew else "PASS new" if new else "PASS grew" if grew else "nothing"


def jobs(sn: Supernova, days: int, exact: bool, chosen: dict | None = None, circle: float | None = None) -> list:
    every = [p for p in plates(sn) if p["edge"] > 0.5]
    deep = [p for p in every if p["limit"] >= sn.mag]
    window = [p for p in deep if sn.found - 30 <= p["jd"] < sn.found]
    if chosen:
        window = [p for p in every if p["plate"] in chosen["yes"] + chosen["no"]]
    after = [p for p in deep if sn.found <= p["jd"] <= sn.found + 120]
    after = after[:: max(1, len(after) // 5)][:5] if not chosen else []
    cameras = {p["series"] for p in window}
    older = [p for p in every if sn.found - 15 * YEAR < p["jd"] < sn.found - YEAR and p["series"] in cameras and p["limit"] >= min(w["limit"] for w in window) - 0.3]
    dice = np.random.default_rng(int(sn.name[:4]))
    older = [older[i] for i in sorted(dice.permutation(len(older))[:10])]
    reach = circle or (8 if exact else 15)
    return [(sn, kind, p, *olds(p, every, sn), reach, None) for kind, group in (("window", window), ("after", after), ("older", older)) for p in group]


def limit(job, past: list[dict], most: int = 8) -> dict:
    """Plants real stars of the plate at the place of the supernova. The faintest that passes, as long as all the brighter ones pass too."""
    sn, kind, plate, others, same, reach, _ = job
    stars = before.sky(sn.ra, sn.dec, plate["limit"] + 0.5)
    place, _, _ = before.anchor(before.cutout(plate, sn.ra, sn.dec), plate, sn.ra, sn.dec)
    spots = stars[:, :2] + place
    clear = [i for i, (x, y, _, m) in enumerate(stars) if sn.mag - 2.5 <= m <= plate["limit"] and min(spots[i]) > 40 and max(spots[i]) < before.BOX - 40
             and np.sum((np.hypot(*(spots - spots[i]).T) < 30) & (stars[:, 3] < m + 2)) == 1]
    clear.sort(key=lambda i: stars[i, 3])
    picked = [clear[k] for k in sorted(set(np.linspace(0, len(clear) - 1, min(most, len(clear))).astype(int)))] if clear else []
    out = {"sn": sn.name, "plate": plate["plate"], "days": round(plate["jd"] - sn.found, 1), "planted": len(picked), "limit": ""}
    seen = []
    for i in picked:
        r = test((sn, kind, plate, others, same, reach, i))
        if r["answer"] == "tested":
            verdict(r, past)
        seen.append(f"{stars[i, 3]:.1f}{'+' if r['answer'].startswith('PASS') else '-'}")
    for word in seen:
        if word.endswith("-"):
            break
        out["limit"] = word[:-1]
    return out | {"stars": " ".join(seen)}


def main() -> None:
    what = sys.argv[1]
    spot = places()
    chosen = []
    for s in listed():
        if s.found is None or (what == "key") != (s.name == "1895B"):
            continue
        if what != "key":
            near = [p for p in plates(s, 30) if p["jd"] < s.found and p["limit"] >= s.mag]
            if not near or not DONE[what] < s.found - near[-1]["jd"] <= int(what):
                continue
        exact = s.exact
        if s.name in spot:
            s.ra, s.dec, exact = spot[s.name]
        s.ra, s.dec = round(float(s.ra), 5), round(float(s.dec), 5)
        chosen.append((s, exact))
    print(len(chosen), "supernovae", flush=True)
    todo = [j for (s, exact) in chosen for j in jobs(s, 30, exact, KEY if what == "key" else None)]
    print(len(todo), "plates", flush=True)
    asks = {(p["plate"], p["solution"], s.ra, s.dec): (p, s) for s, _, p, others, *_ in todo for p in [p, *others]}
    print(len(asks), "cutouts", flush=True)

    def fetch(pair):
        try:
            before.cutout(pair[0], pair[1].ra, pair[1].dec)
        except Exception as error:
            print("no cutout", pair[0]["plate"], str(error)[:80], flush=True)

    api.many([lambda q=q: fetch(q) for q in asks.values()], 4)
    for s, _ in chosen:
        before.sky(s.ra, s.dec)
    print("downloaded", flush=True)
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(test, todo))
        judge(rows)
        blind = [(j, [o for o in rows if o["sn"] == j[0].name and o["kind"] == "older" and "score" in o]) for j, r in zip(todo, rows) if j[1] == "window" and r["answer"] == "nothing"]
        limits = list(pool.map(limit, *zip(*blind))) if blind and what != "key" else []
    OUT.mkdir(parents=True, exist_ok=True)
    if limits:
        with open(OUT / f"limits-{what}.csv", "w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, ["sn", "plate", "days", "planted", "limit", "stars"], lineterminator="\n")
            w.writeheader()
            w.writerows(limits)
    names = ["sn", "kind", "plate", "days", "depth", "same_camera", "tied", "moved", "used", "score", "off", "peak", "neighbours", "higher", "false5", "part", "part_peak", "grew", "past", "answer"]
    with open(OUT / ("key.csv" if what == "key" else f"plates-{what}.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, names, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r["kind"] != "older" or what == "key":
            print(*[r.get(n, "-") for n in names])
    old = [r for r in rows if r["kind"] == "older" and "score" in r]
    print("older plates tested", len(old), "passing", sum(r["answer"].startswith("PASS") for r in old))


if __name__ == "__main__":
    main()
