"""Packs the photos of an asteroid for the page "Adopt an asteroid": small squares around the place where NASA/JPL puts it.

    uv run --group build python -m asteroids.adoption try       # the ten of hunts/adopt-10.md, already looked at. Writes only in cache/
    uv run --group build python -m asteroids.adoption queue     # the real queue. Resumes where it stopped
    uv run --group build python -m asteroids.adoption check     # reads the finished files again, and writes hunts/adopt-packed.csv
    uv run --group build python -m asteroids.adoption photos    # writes hunts/adopt-queue-photos.csv, from lists. No photo is opened

The rule is in hunts/adopt-queue.md. The first to look has to be the visitor, so nothing here says how bright the circle is: `OUTSIDE` leaves it out of every number.
"""

import csv
import datetime
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .adopt import (
    HUNTS,
    WORK,
    Cut,
    address,
    centres,
    cut,
    photos_of,
    picture,
    risky,
    shifted,
    table,
)
from .fetch import CACHE
from .queue import FILES, finished, fits
from .skymap import placed

ROOT = CACHE.parents[2]
SITE = ROOT / "site" / "public" / "data" / "adopt"
SERVER = CACHE.parent / "adopt-server" / "src" / "pieces.json"
PACKED = WORK / "packed"
HALF = 48  # arcseconds from the middle to the edge of the square: 97 pixels a side
SIDE = 2 * HALF + 1
SCALE = 12.0  # levels a unit of noise. 128 is empty sky and 0 is a hole
EXAMPLE = "2018 RM2"  # the short example that shows what a dot looks like
# The front of the queue: the forecast is a signal of 5 or more in an average photo, and JPL's orbit code is 3 or 4. Lists only, no photo
FRONT = ("2021 RJ2", "2019 OA5", "2018 VN3", "2020 DM4", "2021 CN4", "2018 XC2", "2024 MR", "2025 MA90", "2024 PJ2", "2018 XT2", "2020 NA", "2019 JL3", "2026 BX4")
DAY0 = datetime.date(1858, 11, 17)
FEWEST, QUIET, LOUD, HEAVIEST = 5, 0.6, 1.5, 1.5 * 1024 * 1024
Y, X = np.mgrid[HALF : -HALF - 1 : -1, HALF : -HALF - 1 : -1]  # north up, east to the left
OUTSIDE = np.hypot(X, Y) > 10


def spread(v: np.ndarray) -> float:
    return 1.4826 * float(np.median(np.abs(v - np.median(v)))) if v.size else float("nan")


def name_of(pdes: str) -> str:
    return pdes.replace(" ", "-").lower()


def fresh(x: dict, get) -> tuple | None:
    """The same square as `cut`, but straight from the archive and with nothing kept."""
    return picture(get(address(x, x["ra"], x["dec"])))


def pack(r: dict, kind: str, folder: Path, one_by_one=None) -> dict:
    """Writes the photos of one asteroid, one after the other. Gives back its line of the queue and what was left out."""
    if one_by_one:
        got = [one_by_one(x) for x in r["photos"]]
    else:
        with ThreadPoolExecutor(3) as pool:
            got = list(pool.map(lambda x: cut(x, x["ra"], x["dec"]), r["photos"]))
    planes, weights, days, out = [], [], [], {"no photo": 0, "hole in the middle": 0, "odd noise": 0}
    for photo, one in zip(r["photos"], got):
        if one is None:
            out["no photo"] += 1
            continue
        c = Cut(photo, *one)
        light, hole = c.at(*shifted(photo["ra"], photo["dec"], X, Y))
        if hole.mean() > 0.5 or not np.isfinite(c.noise) or not c.noise > 0:
            out["no photo"] += 1
        elif hole[HALF, HALF]:
            out["hole in the middle"] += 1
        elif not QUIET <= spread(light[~hole & OUTSIDE]) / c.noise <= LOUD:
            out["odd noise"] += 1
        else:
            planes.append(np.where(hole, 0, np.clip(np.round(light / c.noise * SCALE) + 128, 1, 255)).astype(np.uint8))
            weights.append(round(float(c.model / c.noise), 2))
            days.append(day_of(photo))
    name = name_of(r["pdes"])
    folder.mkdir(parents=True, exist_ok=True)
    if len(planes) >= FEWEST:
        (folder / f"{name}.bin").write_bytes(np.array(planes).tobytes())
    line = {"id": name, "name": r["pdes"], "H": float(r["H"]), "found": r["first_obs"], "weights": weights, "days": days}
    return {"kind": kind, "asked": len(r["photos"]), **out, "line": line}


def in_order() -> dict[str, int]:
    """The place of each asteroid: the front, then the rest as the lots came out, then the main belt."""
    names = [r["pdes"] for kind in FILES for r in finished(kind).values()]
    return {name: i for i, name in enumerate(dict.fromkeys([*FRONT, *names]))}


def ten() -> list[dict]:
    return json.loads((WORK / "chosen.json").read_text("utf8"))["kept"]


def trial() -> None:
    for r in ten():
        done = pack(r, "try", WORK / "try")
        print(r["pdes"], {k: v for k, v in done.items() if k not in ("line", "kind")}, "packed", len(done["line"]["days"]), problems(done["line"], WORK / "try"), flush=True)


def queue() -> None:
    """One file an asteroid in cache/adopt/packed/, so that a stop loses nothing. The squares go straight to the site's folder."""
    looked, danger, begin = {r["pdes"] for r in ten()}, risky(), time.time()
    example = next(r for r in ten() if r["pdes"] == EXAMPLE)
    PACKED.mkdir(parents=True, exist_ok=True)
    (PACKED / "example.json").write_text(json.dumps(pack(example, "example", SITE)), "utf8")
    t = table()
    middle = centres(t)
    wanted = [(kind, r) for kind in FILES for r in finished(kind).values() if fits(r) and r["pdes"] not in looked]
    order = in_order()
    wanted.sort(key=lambda x: order[x[1]["pdes"]])
    print({kind: sum(k == kind for k, _ in wanted) for kind in FILES}, "to pack", flush=True)
    for n, (kind, r) in enumerate(wanted, 1):
        file = PACKED / f"{name_of(r['pdes'])}.json"
        if file.exists():
            continue
        if r["pdes"].replace(" ", "") in danger:
            done = {"kind": kind, "asked": r["photos"], "risk": True, "line": {"id": name_of(r["pdes"]), "name": r["pdes"], "days": []}}
        else:
            photos = photos_of(r, t, middle)
            done = {**pack({**r, "photos": photos}, kind, SITE), "listed": r["photos"]}
        file.write_text(json.dumps(done), "utf8")
        print(f"{n} of {len(wanted)}: {r['pdes']}, {len(done['line']['days'])} of {done['asked']} photos, {time.time() - begin:.0f} s", flush=True)
    check()


def photos(out: Path = HUNTS / "adopt-queue-photos.csv") -> None:
    """The photos asked for each piece, for the day the search has to measure it again. The rule chooses them again, from lists, and it has to give the same number and the same days."""
    q, t = json.loads((SITE / "queue.json").read_text("utf8")), table()
    middle, asked = centres(t), {name: r for kind in FILES for name, r in finished(kind).items()}
    fields = "piece,filefracday,field,filtercode,ccdid,qid,imgtypecode,seeing,maglimit,jd,V,ra,dec".split(",")
    rows, wrong = [], []
    for line in q["pieces"] + q["later"]:
        listed = photos_of(asked[line["name"]], t, middle)
        before = json.loads((PACKED / f"{line['id']}.json").read_text("utf8"))["asked"]
        extra = Counter(line["days"]) - Counter(day_of(x) for x in listed)
        if len(listed) != before or extra:
            wrong.append(line["id"])
        print(line["id"], len(listed), "of", before, "photos", "NOT THE SAME" if line["id"] in wrong else "", flush=True)
        rows += [{"piece": line["id"], **x, "seeing": round(x["seeing"], 4), "maglimit": round(x["maglimit"], 3), "jd": f"{x['jd']:.7f}", "V": round(x["V"], 3), "ra": f"{x['ra']:.6f}", "dec": f"{x['dec']:.6f}"} for x in listed]
    with out.open("w", newline="", encoding="utf8") as file:
        w = csv.DictWriter(file, fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "photos.", "Not the same as when they were packed:", wrong)


def day_of(photo: dict) -> str:
    return (DAY0 + datetime.timedelta(days=photo["jd"] - 2400000.5)).isoformat()


def problems(line: dict, folder: Path) -> list[str]:
    """What is wrong with a finished file. The circle is left out of every number."""
    file, n = folder / f"{line['id']}.bin", len(line["days"])
    if n < FEWEST:
        return [f"only {n} photos left"]
    raw = file.read_bytes()
    if len(raw) != n * SIDE * SIDE:
        return ["the file has the wrong size"]
    bad = ["the file is too heavy"] if len(raw) > HEAVIEST else []
    if len(line["weights"]) != n or not all(np.isfinite(w) and w > 0 for w in line["weights"]) or line["days"] != sorted(line["days"]):
        bad.append("a weight or a day is not valid")
    if any(day >= line["found"] for day in line["days"]):
        bad.append("a photo is not older than the first report")
    b = np.frombuffer(raw, np.uint8).reshape(n, SIDE, SIDE)
    v, w = (b - 128.0) / SCALE, np.array(line["weights"])[:, None, None] * (b > 0)
    if not (b[:, HALF, HALF] > 0).all() or ((b > 0).mean((1, 2)) < 0.5).any():
        bad.append("a photo has too many holes")
    if not all(QUIET * 0.95 <= spread(p[(q > 0) & OUTSIDE]) <= LOUD * 1.05 for p, q in zip(v, b)):  # 5% of room for the rounding
        bad.append("the noise of a photo is odd")
    weight = (w**2).sum(0)
    total = (v * w).sum(0) / np.sqrt(np.maximum(weight, 1e-9))
    if not QUIET <= spread(total[OUTSIDE & (weight > 0)]) <= LOUD:
        bad.append("the noise of the sum is odd")
    return bad


def check() -> None:
    """Writes queue.json, the list of the server and the table. A file that is not in the queue leaves the site."""
    everything = [json.loads(f.read_text("utf8")) for f in sorted(PACKED.glob("*.json")) if f.stem != "example"]
    order = in_order()
    everything.sort(key=lambda d: order[d["line"]["name"]])
    example = json.loads((PACKED / "example.json").read_text("utf8"))["line"]
    rows, good = [], {kind: [] for kind in FILES}
    for d in everything:
        line = d["line"]
        wrong = ["in a risk list"] if d.get("risk") else problems(line, SITE)
        if not wrong:
            good[d["kind"]].append(line)
        file = SITE / f"{line['id']}.bin"
        rows.append({"kind": d["kind"], "asteroid": line["name"], "photos_in_the_list": d.get("listed", ""), "photos_asked": d["asked"], "no_photo": d.get("no photo", ""),
                     "hole_in_the_middle": d.get("hole in the middle", ""), "odd_noise": d.get("odd noise", ""), "photos_packed": len(line["days"]),
                     "kilobytes": round(file.stat().st_size / 1024) if file.exists() else 0, "in_the_queue": "no" if wrong else "yes", "why_not": "; ".join(wrong)})  # fmt: skip
    near, belt = (good[kind] for kind in FILES)
    assert not problems(example, SITE)
    keep = {f"{line['id']}.bin" for line in [example, *near, *belt]} | {"queue.json", "sky.json"}
    for file in SITE.iterdir():
        if file.name not in keep:
            file.unlink()
    (SITE / "queue.json").write_text(json.dumps({"side": SIDE, "scale": SCALE, "looked": False, "first": sum(line["name"] in FRONT for line in near), "example": placed(example), "pieces": [placed(x) for x in near], "later": [placed(x) for x in belt]},
                                                separators=(",", ":"), allow_nan=False), "utf8")  # fmt: skip
    SERVER.write_text(json.dumps([line["id"] for line in near + belt]) + "\n", "utf8")
    with (HUNTS / "adopt-packed.csv").open("w", newline="", encoding="utf8") as out:
        w = csv.DictWriter(out, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"in front: {[line['name'] for line in near if line['name'] in FRONT]}")
    print(f"in the queue: {len(near)} near Earth and {len(belt)} of the main belt. {sum(f.stat().st_size for f in SITE.iterdir()) / 1e6:.0f} MB in all")
    for r in rows:
        if r["in_the_queue"] == "no" or r["photos_asked"] != r["photos_in_the_list"]:
            print(r)


if __name__ == "__main__":
    {"try": trial, "queue": queue, "check": check, "photos": photos}[sys.argv[1]]()
