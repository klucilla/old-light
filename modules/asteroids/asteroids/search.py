"""The search of the day: asteroids of "Adopt" with five answers. No person sees the photos of the queue, and neither does this program say what it saw where.

    uv run --locked python -X utf8 -m asteroids.search --day 2026-12-30 --state <folder> --out <empty folder>
    ... --again <name>     measures one of them again, from the archive
    ... --tell             with --again, on the computer of who checks: also says on the screen which piece it is and where. Refused on GitHub

Each piece is measured twice: with the squares of the site, and with every photo downloaded again. The rule is in hunts/daily-adopted.md. Ends with 0 (searched), 3 (no new piece
with five answers) or 1 (the last line says why). The logs of GitHub are public: no name of a piece, no place and no address of a photo is printed.
"""

import argparse
import csv
import datetime as dt
import hashlib
import http.client
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

import numpy as np

from .stack import HALF, THRESHOLD, Photos, grid, stack

HERE = Path(__file__).parents[1]
SITE = HERE.parents[1] / "site" / "public" / "data" / "adopt"
PHOTOS = HERE / "hunts" / "adopt-queue-photos.csv"
RULE = "modules/asteroids/hunts/daily-adopted.md"
FIRST = "https://ssd-api.jpl.nasa.gov/sbdb.api?"
REPORTS = "https://data.minorplanetcenter.net/api/get-obs"
DONE = "https://old-light-adopt.old-light.workers.dev/done"
AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"

# --- the rule. The cut itself is THRESHOLD and HALF, of stack.py ---
A_DAY = 5  # pieces
NEAR = 3.5  # arcseconds from the middle, from the first photo to the last
CIRCLE = 10  # arcseconds: the noise is measured outside of it
STEP = 0.7  # of the drift, in arcseconds from the middle of the time to its end
SAME, CLOSE = 0.5, 1.0  # the two measures agree: difference of the signal, and arcseconds between the two dots
TRIES, PAUSE, GAP = 4, 30, 1  # for each photo that is refused or cut, seconds of the pause, longer each time, and seconds between two photos
LONGEST = 10 * 60  # seconds for one photo, with its pauses. One request may wait for all of it: on a slow day a photo came after 390
BUDGET, PACE = 110 * 60, 4  # seconds: after the first no other photo is asked for. A photo takes about the second on a good day, with its pause


class Trouble(Exception):
    """What went wrong, in words that may be public."""


class Silent(Trouble):
    """The archive does not answer, so the day ends here."""


class Late(Trouble):
    """The time of the day is over."""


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


def ask(url: str, body: bytes | None = None) -> bytes:
    kind = {"Content-Type": "application/json"} if body else {}
    with urllib.request.urlopen(urllib.request.Request(url, body, {"User-Agent": AGENT, **kind}, method="GET"), timeout=60) as answer:
        return answer.read()


def five(ask=ask, wait=time.sleep) -> set[str]:
    for turn in range(3):
        try:
            done = json.loads(ask(DONE))["done"]
            return {d for d in done if isinstance(d, str)}
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
            wait(20 * (turn + 1))
    raise Trouble("the list of the pieces with five answers did not come")


def jpl(name: str, ask) -> str:
    """The first report that the orbit of NASA/JPL uses."""
    return json.loads(ask(FIRST + urllib.parse.urlencode({"des": name})))["orbit"]["first_obs"]


def mpc(name: str, ask) -> str:
    """The oldest report in the list of the Minor Planet Center. It wants the question in the body. In its lines of 80 letters the date begins at the 16th."""
    lines = json.loads(ask(REPORTS, json.dumps({"desigs": [name], "output_format": ["OBS80"]}).encode()))[0]["OBS80"].splitlines()
    return min(line[15:25] for line in lines if len(line) == 80).replace(" ", "-")


def first_report(name: str, ask=ask, wait=time.sleep) -> str | None:
    """The older of the two dates, as they are today, or nothing when one of them does not come."""
    days = []
    for one in (jpl, mpc):
        for turn in range(3):
            try:
                day = one(name, ask)
                if re.fullmatch(r"\d{4}-\d\d-\d\d", day):
                    days.append(day)
                    break
            except (OSError, http.client.HTTPException, ValueError, LookupError, TypeError, AttributeError):
                pass
            wait(5 * (turn + 1))
        else:
            return None
    return min(days)


# --- the second measure, from the archive ---


def wanted(i: str, file: Path = PHOTOS) -> list[dict]:
    with file.open(encoding="utf8", newline="") as f:
        return [{**r, **{k: float(r[k]) for k in ("seeing", "jd", "V", "ra", "dec")}} for r in csv.DictReader(f) if r["piece"] == i]


def download(url: str, wait=time.sleep, over: Callable[[], bool] = lambda: False, clock=time.monotonic) -> bytes:
    """One photo, or nothing when the archive says that it has none. No answer is not the same as no photo.
    One request, which may wait for all the time of the photo. Only one that was refused or cut is made again, after a pause and inside the same time."""
    from .adopt import awake, opened

    if over():
        raise Late("the time of the day is over")
    end = clock() + LONGEST
    for turn in range(TRIES):
        try:
            data = opened(url, end - clock())
            wait(GAP)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404 and awake():
                return b""
        except (OSError, http.client.HTTPException):
            pass
        pause = PAUSE * (turn + 1)
        if turn == TRIES - 1 or clock() + pause + PAUSE > end:
            break
        wait(pause)
    raise Silent("the archive of the photos did not answer")


def from_the_start(i: str, get=download) -> tuple[list[str], Photos | None]:
    """The days and the squares of the piece, with every photo from the archive, one at a time, by the same steps as when the queue was packed."""
    q = queue()
    return packed(lines(q)[i], wanted(i), q, get)


def packed(one: dict, listed: list[dict], q: dict, get) -> tuple[list[str], Photos | None]:
    from . import adoption

    if not listed:
        raise Trouble("the list of the photos does not have this piece")
    r = {"pdes": one["name"], "H": 0, "first_obs": one["found"], "photos": listed}
    with tempfile.TemporaryDirectory() as folder:  # never the folder that GitHub publishes, not even if the program is stopped in the middle
        line = adoption.pack(r, "again", Path(folder), lambda x: adoption.fresh(x, get))["line"]
        return line["days"], piece({**line, "id": one["id"]}, q, Path(folder)) if len(line["days"]) >= adoption.FEWEST else None


def compared(line: dict, one: dict, days: list[str], two: dict | None) -> str:
    """Nothing when the two measures agree. If not, what is different."""
    if two is None or days != line["days"]:
        return "not the same photos"
    if one["passes"] != two["passes"]:
        return "only one of the two passes"
    if one["passes"] and abs(one["signal"] - two["signal"]) > SAME:
        return "the signal is not the same"
    if one["passes"] and np.hypot(one["x"] - two["x"], one["y"] - two["y"]) > CLOSE:
        return "the place is not the same"
    return ""


# --- the day ---


def mark(i: str) -> str:
    """What the memory has in place of the name of a piece, because the branch `daily` is public. The list of the pieces is public too, so with some work
    somebody can find which one it is. The rule says so."""
    return hashlib.sha256(f"old-light adopt {i}".encode()).hexdigest()[:16]


def remembered(state: Path) -> dict:
    """`days`: what was done on each day, with the marks of the pieces and what it said. `late`: the pieces that did not fit in a day, and how many times."""
    file = state / "measured.json"
    return json.loads(file.read_text("utf8")) if file.exists() else {"days": {}, "late": {}}


def ranked(day: str, ids: list[str], q: dict) -> dict[str, tuple[str, dict]]:
    """The name in public of each piece measured on a day, by the strength of the first measure: the piece and that measure."""
    got = sorted(((i, measure(piece(lines(q)[i], q))[0]) for i in ids), key=lambda g: -g[1]["signal"])
    return {f"{day}-adopt-{n}": g for n, g in enumerate(got, 1)}


def numbers(one: dict, two: dict | None) -> dict:
    return {"signal": round(one["signal"]), **({"signal again": round(two["signal"])} if two else {})}


def one_day(day: str, new: list[str], q: dict, late: dict[str, int], ask, get, wait, clock) -> dict:
    """Both measures of as many pieces as fit. What it gives back goes to the memory, so the same day again says the same."""
    begin, known, asked = clock(), lines(q), 0
    end = begin + BUDGET
    second, older, why, begun = {}, [], [], False
    for i in new[:A_DAY]:
        pace = max(PACE, (clock() - begin) / asked) if asked else PACE  # on a slow day a photo takes minutes, and a piece that would not end is not begun
        if begun and clock() + pace * len(wanted(i)) > end:
            continue
        report = first_report(known[i]["name"], ask, wait)
        if report is None:
            late[mark(i)] = late.get(mark(i), 0) + 1
            why.append("the lists did not say when the first report was")
        elif not all(d < report for d in known[i]["days"]):
            older.append(i)
        else:
            begun, asked = True, asked + len(wanted(i))
            try:
                days, p = from_the_start(i, lambda url: get(url, wait, lambda: clock() > end))
            except (Silent, Late) as e:
                late[mark(i)] = late.get(mark(i), 0) + 1
                why.append(str(e))
                break
            second[i] = days, measure(p)[0] if p else None
    said, apart = [], []
    for name, (i, one) in ranked(day, list(second), q).items():
        days, two = second[i]
        if different := compared(known[i], one, days, two):
            apart.append({"id": name, "why": different, "numbers": numbers(one, two)})
        elif one["passes"]:
            said.append({"id": name, "numbers": numbers(one, two)})
    for i in [*second, *older]:
        late.pop(mark(i), None)
    out_of_it = [(len(apart), "the two measures did not match"), (len(older), "somebody reported it before one of our photos"), *((1, w) for w in why),
                 (len(new) - len(second) - len(older) - len(why), "they also have five answers, and wait for another day")]  # fmt: skip
    return {"pieces": sorted(map(mark, second)), "older": sorted(map(mark, older)), "known": said, "apart": apart, "left_out": [{"n": n, "why": w} for n, w in out_of_it if n]}


def nothing(searched: int) -> str:
    """Why there is no search today. The robot keeps this line in public, so it says how many, and never which ones."""
    why = "Nothing to search today: a piece of sky enters the search after five answers from visitors of Adopt an asteroid, and "
    return why + (f"no new one got there. Already searched: {searched}." if searched else "none got there yet.")


def run(day: dt.date, state: Path, out: Path, ask=ask, get=download, wait=time.sleep, clock=time.monotonic) -> int:
    q, memory, today = queue(), remembered(state), day.isoformat()
    if today not in memory["days"]:
        done, before = five(ask, wait), {i for old in memory["days"].values() for i in old["pieces"] + old["older"]}
        new = sorted((i for i in lines(q) if i in done and mark(i) not in before), key=lambda i: memory["late"].get(mark(i), 0))
        if not new:
            print(nothing(sum(mark(i) in before for i in lines(q) if i in done)))
            return 3
        memory["days"][today] = one_day(today, new, q, memory["late"], ask, get, wait, clock)
    d = memory["days"][today]
    found = {
        "looked": len(d["pieces"]) - len(d["apart"]),
        "of": {"en": "asteroids of Adopt", "pt": "asteroides do Adote"},
        "rule": RULE,
        "data": today,
        "left_out": d["left_out"],
        "leads": [],
        "known": [{
            "id": k["id"],
            "what": {"en": "A known asteroid, seen in photos older than its first report.", "pt": "Um asteroide conhecido, visto em fotos mais antigas que o primeiro registro dele."},
            "numbers": k["numbers"],
            "links": [f"https://github.com/klucilla/old-light/blob/main/{RULE}", "https://oldlight.refute.science/adopt/"],
        } for k in d["known"]],
    }  # fmt: skip
    out.mkdir(parents=True, exist_ok=True)
    (out / "search.json").write_text(json.dumps(found, ensure_ascii=False, indent=2) + "\n", "utf8")
    state.mkdir(parents=True, exist_ok=True)
    (state / "measured.json").write_text(json.dumps(memory, indent=1) + "\n", "utf8")
    print(f"{found['looked']} measured twice, {len(d['known'])} known asteroids in older photos, {sum(x['n'] for x in d['left_out'])} left out")
    return 0


# --- one of them again ---


def data(before: dict, now: dict | None) -> list[dict]:
    """Every number of the answer, in plain words. How many photos there are would say which piece it is, so it is not here."""
    said = [("strength of the dot in the files of the site", numbers(before, None)["signal"], "times the noise", "the page Adopt an asteroid")]
    if now:
        said.append(("strength of the dot in the photos downloaded again", numbers(before, now)["signal again"], "times the noise", "ZTF, from the archive IRSA"))
    said.append(("the least strength that counts", THRESHOLD, "times the noise", RULE))
    said.append(("the most that the two may differ, before they are rounded", SAME, "times the noise", RULE))
    return [dict(zip(("name", "value", "unit", "source"), x, strict=True)) for x in said]


def again(name: str, state: Path, out: Path, tell=False, get=download) -> int:
    q, day = queue(), remembered(state)["days"].get(name[:10], {"pieces": []})
    names = ranked(name[:10], [i for i in lines(q) if mark(i) in day["pieces"]], q)
    if name not in names:
        raise Trouble("this name is not in the memory")
    i, before = names[name]
    line = lines(q)[i]
    out.mkdir(parents=True, exist_ok=True)
    days, p = from_the_start(i, get)
    now = measure(p)[0] if p else None
    different = compared(line, before, days, now)
    passes = bool(now and now["passes"])
    # `about` stays empty: the name would say in public which piece it is
    (out / "again.json").write_text(json.dumps({"id": name, "passes": passes, "different": different, "numbers": numbers(before, now), "data": data(before, now), "about": []}, indent=2) + "\n", "utf8")
    print(f"{name}: {'passes again' if passes else 'does not pass again'}{f', and {different}' if different else ''}")
    if tell:
        for when, m in (("the files of the site", before), ("the archive, now", now)):
            if m:
                print(f"{line['name']}, {when}: signal {m['signal']:.2f}, halves {m['first']:.2f} and {m['second']:.2f}, {m['x']:+.0f} arcseconds west and {m['y']:+.0f} south of the "
                      f"predicted place, drift {m['vx']:+.1f} and {m['vy']:+.1f}")  # fmt: skip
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
