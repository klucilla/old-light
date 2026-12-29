"""The search of every day: two photos of the same ground of the Moon, taken years apart. Where did it change?

    python -m worlds.pair_search --day 2026-12-30 --state <what we kept> --out <empty folder>
    python -m worlds.pair_search --day 2026-12-30 --state <...> --out <...> --again <id of a lead>

Ends with 0 when it searched, 3 when there is nothing to search today, and 1 when something failed. The rule is in
hunts/daily-pairs.md and the contract in docs/daily-search.md.

**It is not turned on.** The robot only runs a file with the name search.py, and this cut failed one of its tests.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.error import HTTPError

import numpy as np

from . import sources
from .change import is_event
from .choose import COARSEST, FINEST, SHARP, YEARS, days, photos_at, sharp
from .known import same_light
from .pairs import HERE, ODE, Pair, Photo, ask, brief, look, lookup, summary

__all__ = ["again", "best", "brief", "compare", "is_lead", "run"]

LIST = HERE / "hunts" / "daily-pairs.csv"
RULE = "modules/worlds/hunts/daily-pairs.md"
LEAST, MOST = 30.0, 100.0  # km2 that both photos show
SPLASH, STRONG = 9.0, 10.0  # a lead with a wide splash: halo and score
BRIGHT, CLEAR = 0.05, 11.0  # a lead with bright new soil: light and score
NEWEST = "2026-09-15"  # the last day with photos in the archive when the rule was written
FRONT = 30  # days that a new release goes first
PAGE, PATIENCE = 100, 300.0  # new photos in each page, and seconds to look for a pair among them. After that, the list
BROKEN = 3  # pairs of one day that may turn out to be missing or impossible to line up
MANY = 5  # leads in one day: more than this means that something broke
NOTHING_NEW = 3


class Nothing(Exception):
    """There is nothing to search today, in one sentence."""


def is_lead(c: dict) -> bool:
    """An event of the hunts that also looks like the published craters: a wide splash, or bright new soil."""
    return is_event(c) and (c["halo"] >= SPLASH and c["score"] >= STRONG or c["light"] >= BRIGHT and c["score"] >= CLEAR)


def best(photos: list[Photo], since: str = "") -> Pair | None:
    """The pair with most ground times years, at least three years apart. With `since`, the later photo is newer than that."""
    pairs = [Pair(a, b) for i, a in enumerate(photos) for b in photos[i + 1 :] if b.date > since]
    fit = [(p.km2 * days(p), p.name, p) for p in pairs if days(p) >= YEARS and same_light(p) and LEAST <= p.km2 <= MOST]
    return max(fit)[2] if fit else None


def compare(before: str, after: str) -> dict:
    """Downloads the two photos, compares every piece and erases them. Nothing is reused from an earlier run."""
    sources.PARTS = 2  # never more than two connections
    pair = Pair(lookup(before), lookup(after))
    files, count = pair.strips(), len(pair.pieces())
    try:
        for strip in files:
            strip.path.unlink(missing_ok=True)
            strip.download()
        with ProcessPoolExecutor(4) as pool:
            pieces = list(pool.map(look, [before] * count, [after] * count, range(count)))
    finally:
        for strip in files:
            strip.path.unlink(missing_ok=True)
    for p in pieces:
        for c in p.get("changes", []):
            c["piece"] = p["piece"]
    told = summary({"before": before, "after": after, "dates": [pair.before.date, pair.after.date], "pieces": pieces})
    return told | {"leads": [e for e in told["events"] if is_lead(e)]}


# ---------------------------------------------------------------- which pair today

def count_from(date: str) -> int:
    """How many photos the archive has from a day on."""
    return int(json.loads(ask(f"{ODE}&results=c&minobtime={date}"))["ODEResults"]["Count"])


def after(date: str, by: int = 1) -> str:
    return f"{dt.date.fromisoformat(date) + dt.timedelta(days=by)}"


def release(state: dict, day: str) -> dict:
    """Asks if the archive has newer photos than the last ones we know. A release can arrive in parts, over some days."""
    if not count_from(after(state["newest"])):
        return state
    low, high = after(state["newest"]), day  # the last day with photos is in here
    while low < high:
        middle = after(low, (dt.date.fromisoformat(high) - dt.date.fromisoformat(low)).days // 2 + 1)
        low, high = (middle, high) if count_from(middle) else (low, after(middle, -1))
    going = state.get("release")
    if not going or after(going["day"], FRONT) <= day:
        going = {"since": state["newest"], "day": day}
    return state | {"newest": low, "release": going}


def new_photos(since: str, offset: int) -> list[Photo]:
    """One page of the photos taken after a day, only the ones that the rule accepts."""
    found = json.loads(ask(f"{ODE}&results=m&limit={PAGE}&offset={offset}&minobtime={after(since)}"))["ODEResults"]["Products"]
    if isinstance(found, str):
        return []
    items = found["Product"] if isinstance(found["Product"], list) else [found["Product"]]
    out = []
    for item in items:
        try:
            p = Photo.read(item)
        except (ValueError, StopIteration, KeyError):
            continue
        if p.emission <= 5 and p.incidence <= 55 and min(p.across, p.down) >= FINEST and max(p.across, p.down) <= min(SHARP, COARSEST) and abs(p.middle[1]) <= 50:
            out.append(p)
    return out


def newest_pair(state: dict, day: str, used: set[str]) -> Pair | None:
    """A pair whose later photo is in the new release. The order is a shuffle that depends only on the release and the day."""
    since = state["release"]["since"]
    total = count_from(after(since))
    rng = np.random.default_rng([int(since.replace("-", "")), int(day.replace("-", ""))])
    end = time.monotonic() + PATIENCE
    for page in rng.permutation(max(1, -(-total // PAGE))):
        for p in new_photos(since, int(page) * PAGE):
            if time.monotonic() > end:
                return None
            pair = best(sharp(photos_at(*p.middle)), since)
            if pair and pair.name not in used:
                return pair
    return None


def listed(used: set[str]) -> tuple[str, str] | None:
    """The next pair of the list that nobody searched yet."""
    with LIST.open(encoding="utf8") as f:
        return next(((r["before_img"], r["after_img"]) for r in csv.DictReader(f) if f"{r['before_img']}-{r['after_img']}" not in used), None)


# ---------------------------------------------------------------- what we say

def both(en: str, pt: str) -> dict:
    return {"en": en, "pt": pt}


def name_of(pair: str, e: dict) -> str:
    return f"{pair}-{e['piece']}-{e['column']}-{e['line']}".lower()


def numbers(e: dict) -> dict:
    return {
        "strength": round(e["score"], 1), "splash": round(e["halo"], 1), "brighter percent": round(100 * e["light"], 1),
        "latitude": e["lat"], "longitude": e["lon"],
    }  # fmt: skip


def lead(told: dict, e: dict) -> dict:
    a, b = told["dates"]
    names = told["pair"].split("-")
    return {
        "id": name_of(told["pair"], e),
        "what": both(
            f"The ground of the Moon looks different here in {b[:4]} than in {a[:4]}. A program noticed it, and nobody has checked it yet.",
            f"O chão da Lua parece diferente aqui em {b[:4]} do que em {a[:4]}. Um programa notou, e ninguém conferiu ainda.",
        ),
        "numbers": numbers(e),
        "links": [f"https://data.lroc.im-ldi.com/lroc/view_lroc/LRO-L-LROC-3-CDR-V1.0/{n}C" for n in names],
    }


def save(file: Path, value: dict) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def run(day: str, folder: Path, out: Path) -> str:
    keep = folder / "searched.json"
    state = json.loads(keep.read_text(encoding="utf-8")) if keep.is_file() else {"newest": NEWEST, "pairs": {}}
    done = {d: p for d, p in state["pairs"].items() if d < day}  # pairs by day, the last one is the one that was searched
    used = {name for some in done.values() for name in some}
    state = release(state, day)
    fresh = newest_pair(state, day, used) if "release" in state and day < after(state["release"]["day"], FRONT) else None
    today: list[str] = []
    for _ in range(BROKEN):
        new = fresh is not None and not today
        names = (fresh.before.name, fresh.after.name) if new else listed(used | set(today))
        if not names:
            raise Nothing("the list of pairs is over, and there are no new photos")
        today.append("-".join(names))
        try:
            told = compare(*names)
        except (HTTPError, LookupError) as e:
            if isinstance(e, HTTPError) and e.code != 404:
                raise  # the archive is out: no ground was searched, and the pair waits for tomorrow
            print(f"{today[-1]} is not in the archive")
            continue
        if told["km2"]:
            break
        print(f"the two photos of {today[-1]} do not line up anywhere")
    else:
        raise RuntimeError(f"none of {BROKEN} pairs could be compared")
    if len(told["leads"]) > MANY:
        raise RuntimeError(f"{len(told['leads'])} leads in one strip: something broke")
    left = [{"n": told["refused"], "why": "pieces of ground where the two photos do not line up"}] if told["refused"] else []
    left += [{"n": len(today) - 1, "why": "pairs of photos that could not be compared"}] if len(today) > 1 else []
    save(out / "search.json", {
        "looked": round(told["km2"]), "of": both("square km of the Moon", "km² da Lua"), "rule": RULE,
        "data": f"{told['dates'][0]} - {told['dates'][1]}", "left_out": left, "leads": [lead(told, e) for e in told["leads"]],
    })  # fmt: skip
    save(keep, state | {"pairs": done | {day: today}})
    return f"{told['pair']}, {'new photos' if new else 'from the list'}: {told['km2']} km2, {len(told['events'])} events, {len(told['leads'])} leads"


def again(name: str, out: Path) -> str:
    """Downloads the two photos once more and measures the same place. Zeros mean that nothing is there."""
    m = re.fullmatch(r"(m\d+[lr])-(m\d+[lr])-(\d+)-(\d+)-(\d+)", name)
    if not m:
        raise ValueError(f"{name!r} is not a lead of this search")
    told = compare(m[1].upper(), m[2].upper())
    scale = lookup(m[2].upper())
    away = lambda e: float(np.hypot((e["column"] - int(m[4])) * scale.across, (e["line"] - int(m[5])) * scale.down))  # noqa: E731
    near = [e for e in told["events"] if away(e) <= 50]
    empty = {"score": 0.0, "halo": 0.0, "light": 0.0, "lat": 0.0, "lon": 0.0}
    save(out / "again.json", {"id": name, "numbers": numbers(min(near, key=away) if near else empty)})
    return f"{name}: {'measured again' if near else 'nothing there this time'}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--day", required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--again")
    a = parser.parse_args()
    try:
        print(again(a.again, a.out) if a.again else run(a.day, a.state, a.out))
        return 0
    except Nothing as e:
        print(e)
        return NOTHING_NEW
    except Exception as e:  # noqa: BLE001 the robot reads the last line
        print(f"{type(e).__name__}: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
