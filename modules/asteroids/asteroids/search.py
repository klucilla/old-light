"""The search of the day: asteroids of "Adopt" with five answers. No person sees the photos of the queue, and neither does this program say what it saw where.

    uv run --locked python -X utf8 -m asteroids.search --day 2026-12-30 --state <folder> --out <empty folder>
    ... --again <lead>     downloads the photos of that lead again and measures from the start
    ... --tell             with --again, on the computer of who checks: also says on the screen which piece it is and where. Refused on GitHub

The rule is in hunts/daily-adopted.md. Ends with 0 (searched), 3 (no new piece with five answers) or 1 (the last line says why). The logs of GitHub are public: no name of
a piece, no place and no address of a photo is printed.
"""

import argparse
import csv
import datetime as dt
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from .stack import HALF, THRESHOLD, Photos, grid, stack

HERE = Path(__file__).parents[1]
SITE = HERE.parents[1] / "site" / "public" / "data" / "adopt"
PHOTOS = HERE / "hunts" / "adopt-queue-photos.csv"
RULE = "modules/asteroids/hunts/daily-adopted.md"
DONE = "https://old-light-adopt.old-light.workers.dev/done"
AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"

# --- the rule. The cut itself is THRESHOLD and HALF, of stack.py ---
A_DAY = 5  # pieces
NEAR = 3.5  # arcseconds from the middle, from the first photo to the last
CIRCLE = 10  # arcseconds: the noise is measured outside of it
STEP = 0.7  # of the drift, in arcseconds from the middle of the time to its end
TRIES, PAUSE = 4, 30  # for each photo of --again, and seconds, longer each time


class Trouble(Exception):
    """What went wrong, in words that may be public."""


# --- the measure ---


def photos(planes: np.ndarray, weights, days: list[str], scale: float) -> Photos:
    """The squares of a piece as stack.py wants them. The file is in order of time and keeps the day of each photo.
    The time goes from -1 to 1, so a drift is what the place moves from the middle to the end."""
    v, w = (planes - np.float32(128)) / np.float32(scale), np.asarray(weights, "f4")[:, None, None]
    t = np.array([dt.datetime.fromisoformat(d).timestamp() for d in days])
    order, there = np.argsort(t, kind="stable"), planes > 0
    t = (2 * t - t.min() - t.max()) / max(np.ptp(t), 1e-9)
    zero = np.zeros(len(t))
    return Photos(np.where(there, v * w, 0)[order], np.where(there, w**2, 0).astype("f4")[order], t[order], zero, zero)


def halves(n: int) -> tuple[slice, slice]:
    return slice(0, n // 2), slice(n // 2, n)


def noise(p: Photos) -> float:
    """Of the sum, outside the circle. It should be 1. It is more when the archive leaves something of the stars."""
    r = p.signal.shape[-1] // 2
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    v = stack(p, 0, 0)[(np.hypot(x, y) > CIRCLE) & (p.weight.sum(0) > 0)]
    return 1.4826 * float(np.median(np.abs(v - np.median(v))))


def measure(p: Photos, at=((0, 0),)) -> list[dict]:
    """For each place, in pixels west and south of the middle, the strongest track near it. One that passes comes before a stronger one that does not."""
    side = p.signal.shape[-1]
    a, b = (p.part(h) for h in halves(len(p)))
    loud = max(1.0, noise(p))
    r = int(NEAR)
    dy, dx = np.mgrid[-r : r + 1, -r : r + 1]
    at = np.asarray(at)
    X, Y = at[:, 0, None, None] + side // 2 + dx, at[:, 1, None, None] + side // 2 + dy
    best = [(False, -np.inf, None)] * len(at)
    for vx in grid((-5 * STEP, 5 * STEP), STEP):
        for vy in grid((-5 * STEP, 5 * STEP), STEP):
            near = (np.hypot(dx - vx, dy - vy) <= NEAR) & (np.hypot(dx + vx, dy + vy) <= NEAR)
            if not near.any():
                continue
            whole, one, two = (stack(q, vx, vy)[Y, X] / loud for q in (p, a, b))
            ok = (whole > THRESHOLD) & (one > HALF) & (two > HALF) & near
            for k in range(len(at)):
                for good in (True, False):
                    s = np.where(ok[k] if good else near, whole[k], -np.inf)
                    y, x = np.unravel_index(np.argmax(s), s.shape)
                    if s[y, x] > -np.inf and (good, s[y, x]) > best[k][:2]:
                        best[k] = (good, float(s[y, x]), (float(one[k, y, x]), float(two[k, y, x]), float(dx[y, x]), float(dy[y, x]), float(vx), float(vy)))
    return [{"passes": good, "signal": s, "first": e[0], "second": e[1], "x": e[2], "y": e[3], "vx": e[4], "vy": e[5]} for good, s, e in best]


# --- the pieces ---


def queue() -> dict:
    return json.loads((SITE / "queue.json").read_text("utf8"))


def lines(q: dict) -> dict[str, dict]:
    return {line["id"]: line for line in q["pieces"] + q["later"]}


def piece(line: dict, q: dict, folder: Path | None = None) -> Photos:
    planes = np.frombuffer(((folder or SITE) / f"{line['id']}.bin").read_bytes(), np.uint8).reshape(len(line["days"]), q["side"], q["side"])
    return photos(planes, line["weights"], line["days"], q["scale"])


def ask(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as answer:
        return answer.read()


def five(ask=ask, wait=time.sleep) -> set[str]:
    for turn in range(3):
        try:
            done = json.loads(ask(DONE))["done"]
            return {d for d in done if isinstance(d, str)}
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
            wait(20 * (turn + 1))
    raise Trouble("the list of the pieces with five answers did not come")


# --- the day ---


def remembered(state: Path) -> dict[str, dict]:
    """Day: the pieces measured on it, and how many had to wait."""
    file = state / "measured.json"
    return json.loads(file.read_text("utf8")) if file.exists() else {}


def leads_of(day: str, ids: list[str], q: dict) -> list[tuple[str, str, dict]]:
    """The leads of a day, the strongest first: the name of the lead, the piece and the measure."""
    known = lines(q)
    got = [(i, measure(piece(known[i], q))[0]) for i in ids]
    got = sorted((g for g in got if g[1]["passes"]), key=lambda g: -g[1]["signal"])
    return [(f"{day}-adopt-{n}", i, m) for n, (i, m) in enumerate(got, 1)]


def numbers(m: dict) -> dict:
    return {"signal": round(m["signal"])}


def run(day: dt.date, state: Path, out: Path, ask=ask, wait=time.sleep) -> int:
    q, memory, today = queue(), remembered(state), day.isoformat()
    if today not in memory:
        done, before = five(ask, wait), {i for old in memory.values() for i in old["pieces"]}
        new = [i for i in lines(q) if i in done and i not in before]
        if not new:
            print("no new piece with five answers")
            return 3
        memory[today] = {"pieces": new[:A_DAY], "wait": len(new[A_DAY:])}
    ids, waiting = memory[today]["pieces"], memory[today]["wait"]
    leads = leads_of(today, ids, q)
    found = {
        "looked": len(ids),
        "of": {"en": "asteroids of Adopt", "pt": "asteroides do Adote"},
        "rule": RULE,
        "data": today,
        "left_out": [{"n": waiting, "why": "they also have five answers, and wait for another day"}] if waiting else [],
        "leads": [{
            "id": name,
            "what": {"en": "An asteroid that already has a name seems to be in photos older than its first report.",
                     "pt": "Um asteroide que já tem nome parece estar em fotos de antes do primeiro aviso sobre ele."},
            "numbers": numbers(m),
            "links": [f"https://github.com/klucilla/old-light/blob/main/{RULE}", "https://oldlight.refute.science/adopt/"],
        } for name, _, m in leads],
    }  # fmt: skip
    out.mkdir(parents=True, exist_ok=True)
    (out / "search.json").write_text(json.dumps(found, ensure_ascii=False, indent=2) + "\n", "utf8")
    state.mkdir(parents=True, exist_ok=True)
    (state / "measured.json").write_text(json.dumps(memory, indent=1) + "\n", "utf8")
    print(f"{len(ids)} measured, {len(leads)} leads, {waiting} wait")
    return 0


# --- again, from the start ---


def wanted(i: str) -> list[dict]:
    with PHOTOS.open(encoding="utf8", newline="") as f:
        return [{**r, **{k: float(r[k]) for k in ("seeing", "jd", "V", "ra", "dec")}} for r in csv.DictReader(f) if r["piece"] == i]


def download(url: str, wait=time.sleep) -> bytes:
    """One photo, or nothing when the archive says that it has none. No answer is not the same as no photo."""
    from .adopt import awake, opened

    for turn in range(TRIES):
        try:
            return opened(url)
        except urllib.error.HTTPError as e:
            if e.code == 404 and awake():
                return b""
        except (OSError, http.client.HTTPException):
            pass
        wait(PAUSE * (turn + 1))
    raise Trouble("the archive of the photos did not answer")


def from_the_start(i: str, folder: Path, get=download) -> Photos:
    """Every photo of the piece from the archive, one at a time, with the same steps as when the queue was packed."""
    from . import adoption

    listed, q = wanted(i), queue()
    if not listed:
        raise Trouble("the list of the photos does not have this piece")
    r = {"pdes": lines(q)[i]["name"], "H": 0, "first_obs": lines(q)[i]["found"], "photos": listed}
    line = adoption.pack(r, "again", folder, lambda x: adoption.fresh(x, get))["line"]
    if len(line["days"]) < adoption.FEWEST:
        raise Trouble("the archive has fewer photos now than the rule asks")
    return piece({**line, "id": i}, q, folder)


def again(name: str, state: Path, out: Path, tell=False, get=download) -> int:
    q, memory = queue(), remembered(state)
    day = name[:10]
    found = {lead: (i, m) for lead, i, m in leads_of(day, memory.get(day, {"pieces": []})["pieces"], q)}
    if name not in found:
        raise Trouble("this lead is not in the memory")
    i, before = found[name]
    out.mkdir(parents=True, exist_ok=True)
    folder = out / "photos"
    try:
        now = measure(from_the_start(i, folder, get))[0]
    finally:  # the squares never stay in the folder that GitHub publishes
        for file in folder.glob("*.bin"):
            file.unlink()
        if folder.exists():
            folder.rmdir()
    (out / "again.json").write_text(json.dumps({"id": name, "passes": now["passes"], "numbers": numbers(now)}, indent=2) + "\n", "utf8")
    print(f"{name}: {'passes again' if now['passes'] else 'does not pass again'}")
    if tell:
        line = lines(q)[i]
        for when, m in (("the files of the site", before), ("the archive, now", now)):
            print(f"{line['name']}, {when}: signal {m['signal']:.2f}, halves {m['first']:.2f} and {m['second']:.2f}, {m['x']:+.0f} arcseconds west and {m['y']:+.0f} south of the predicted "
                  f"place, drift {m['vx']:+.1f} and {m['vy']:+.1f}")  # fmt: skip
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--day", type=dt.date.fromisoformat)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--again")
    p.add_argument("--tell", action="store_true")
    a = p.parse_args()
    if not a.again and not a.day:
        p.error("--day or --again")
    try:
        if a.tell and os.environ.get("GITHUB_ACTIONS"):
            raise Trouble("--tell is only for the computer of who checks")
        return again(a.again, a.state, a.out, a.tell) if a.again else run(a.day, a.state, a.out)
    except Trouble as e:
        print(e)
    except Exception as e:  # noqa: BLE001  an error message can have the name of a file, and that is the name of a piece
        print(f"the search stopped with a {type(e).__name__}. The rest is not said here, because this log is public")
    return 1


if __name__ == "__main__":
    sys.exit(main())
