"""The lists of the daily search, and the three tests it had to pass before it was turned on. The rule is in hunts/daily-pairs.md.

    uv run python -m worlds.trial draw            writes hunts/daily-quiet.csv, daily-practice.csv and daily-pairs.csv. Opens no photo
    uv run python -m worlds.trial quiet           strips taken a few months apart: every lead is a false alarm
    uv run python -m worlds.trial practice        strips like the ones of every day: each lead is looked at
    uv run python -m worlds.trial craters         the 22 published craters that nobody had opened

Each test goes on from where it stopped, and erases the photos of a strip once it is searched.
"""

from __future__ import annotations

import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from . import known, search
from .choose import SEEDS, days, far, photos_at, places, sharp
from .pairs import HERE, Pair, lookup

HUNTS = HERE / "hunts"
QUIET_DRAW, PAIRS_DRAW = (SEEDS["still"], 420), (SEEDS["hunt2"], 800)  # seed and places: draws of the hunts, whose tables we already had
QUIET, PRACTICE = 30, 20  # strips. What is left of the second draw is for the days
HEAD = ["before_img", "after_img", "before", "after", "km2", "lon", "lat", "m_per_pixel"]


def rows(name: str) -> list[dict]:
    with (HUNTS / f"{name}.csv").open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def write(name: str, head: list[str], body: list[list]) -> None:
    with (HUNTS / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([head, *body])


def quiet_pair(lon: float, lat: float) -> Pair | None:
    """The largest pair of sharp photos taken at most 200 days apart."""
    photos = sharp(photos_at(lon, lat))
    pairs = [Pair(a, b) for i, a in enumerate(photos) for b in photos[i + 1 :]]
    fit = [(p.km2, p.name, p) for p in pairs if days(p) <= 200 and known.same_light(p) and search.LEAST <= p.km2 <= search.MOST]
    return max(fit)[2] if fit else None


def long_pair(lon: float, lat: float) -> Pair | None:
    return search.best(sharp(photos_at(lon, lat)))


def draw(kind, seed: int, count: int, want: int, used: list[tuple[float, float]]) -> list[list]:  # noqa: ANN001
    spots, out = places(seed, count), []
    for start in range(0, len(spots), 16):
        some = [s for s in spots[start : start + 16] if all(far(s, q) for q in used)]
        with ThreadPoolExecutor(2) as two:
            list(two.map(lambda q: photos_at(*q), some))
        for spot in some:
            pair = kind(*spot) if all(far(spot, q) for q in used) else None
            if pair:
                used.append(spot)
                worst = max(max(p.across, p.down) for p in (pair.before, pair.after))
                out.append([pair.before.name, pair.after.name, pair.before.date, pair.after.date, round(pair.km2), f"{spot[0]:.2f}", f"{spot[1]:.2f}", f"{worst:.2f}"])
                if len(out) == want:
                    return out
    return out


def draw_all() -> None:
    used = [(float(r["lon"]), float(r["lat"])) for name in ("hunt", "hunt2", "still", "still2") for r in rows(name)]
    write("daily-quiet", HEAD, draw(quiet_pair, *QUIET_DRAW, QUIET, used))
    both = draw(long_pair, *PAIRS_DRAW, 9999, used)
    write("daily-practice", HEAD, both[:PRACTICE])
    write("daily-pairs", HEAD, both[PRACTICE:])
    print(QUIET, "quiet,", PRACTICE, "for practice,", len(both) - PRACTICE, "for the days")


def strips(name: str) -> None:
    """Every strip of a list with the program of every day. One line for each strip, and one for each lead."""
    keep = HERE / "cache" / f"{name}.json"
    done = json.loads(keep.read_text()) if keep.exists() else {}
    for n, r in enumerate(rows(name), 1):
        if str(n) in done:
            continue
        told = search.compare(r["before_img"], r["after_img"])
        done[str(n)] = told
        keep.write_text(json.dumps(done))
        print(n, told["pair"], told["km2"], "km2,", len(told["events"]), "events,", len(told["leads"]), "leads", flush=True)
    body = [[n, t["pair"], *t["dates"], t["km2"], t["refused"], len(t["events"]), len(t["leads"])] for n, t in done.items()]
    write(f"checked-{name}", ["strip", "pair", "before", "after", "km2", "pieces_refused", "events", "leads"], body)
    leads = [[f"{n}-{k}", t["pair"], e["lat"], e["lon"], e["column"], e["line"], round(e["score"], 1), round(e["halo"], 1), e["light"]] for n, t in done.items() for k, e in enumerate(t["leads"], 1)]
    write(f"{name}-leads", ["event", "pair", "lat", "lon", "column", "line", "score", "halo", "light"], leads)
    print(f"{len(leads)} leads, {sum(len(t['events']) for t in done.values())} events in {sum(t['km2'] for t in done.values()):.0f} km2")


def craters() -> None:
    """The published craters that no test had opened, each in one piece of ground."""
    opened = {(float(r["lat"]), float(r["lon"])) for r in rows("known2")}
    body, found = [], 0
    for r in known.plan()["closed"]:
        if (r["lat"], r["lon"]) in opened:
            continue
        files = Pair(lookup(r["before_img"]), lookup(r["after_img"])).strips([tuple(r["piece"])])
        for strip in files:
            strip.download()
        out = known.check(r)
        for strip in files:
            strip.path.unlink()
        hits = [c for c in out.get("changes", []) if search.is_lead(c)]
        near = [c for c in hits if c["away_m"] <= known.NEAR]
        found += bool(near)
        body.append([r["before_img"], r["after_img"], r["diam_m"], bool(near), out["found"] if "found" in out else False, len(hits) - len(near), out.get("km2", ""), out.get("refused", ""), search.brief(out.get("changes", []), 3)])
        print(*body[-1], flush=True)
    write("checked-daily-craters", ["before_img", "after_img", "diam_m", "lead", "event", "leads_elsewhere", "km2", "refused", "strongest: score/halo/light, > is an event"], body)
    print(f"{found} of {len(body)} craters")


if __name__ == "__main__":
    {"draw": draw_all, "quiet": lambda: strips("daily-quiet"), "practice": lambda: strips("daily-practice"), "craters": craters}[sys.argv[1]]()
