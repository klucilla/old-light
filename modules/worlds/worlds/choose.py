"""Picks pairs of photos from the archive's tables, without opening any photo.

    uv run python -m worlds.choose still 24       places where little time passed, to count false alarms
    uv run python -m worlds.choose hunt 10        the strips of the first hunt
    uv run python -m worlds.choose still2 12      the same two lists for the second hunt, only with sharp photos
    uv run python -m worlds.choose hunt2 50       and with one more photo from before the pair and one from after it

Places come from a shuffle with a fixed seed, evenly over the Moon between 50 S and 50 N. At each place the
rule takes the best pair that `same_light` accepts, or moves on to the next place.
"""

from __future__ import annotations

import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import numpy as np

from .known import same_light
from .pairs import HERE, ODE, Pair, Photo, ask

BOX = 0.5  # degrees north to south
SEEDS = {"still": 1, "hunt": 2, "still2": 3, "hunt2": 4}
LEAST = {"still": 25.0, "hunt": 60.0, "still2": 25.0, "hunt2": 30.0}  # km2 that both photos show
FINEST, COARSEST = 0.4, 1.7  # metres per pixel, along and across
SHARP = 1.0  # metres per pixel: the limit of the second hunt. Every pair of the first one had a photo above it
YEARS = 3 * 365  # days: the shortest gap of a pair in the second hunt
CLOSE = 30.0  # degrees: how far the light of the extra photos may be from the later photo of the pair
SHARE = 0.7  # of the ground of the pair that each extra photo must show too
APART = 1.5  # degrees between places of the second hunt, and from the strips of the first one


def light(a: Photo, b: Photo) -> float:
    """How different the light is, in degrees."""
    east = [np.radians(p.sun_from) for p in (a, b)]
    ways = [np.array([np.sin(e) * np.sin(np.radians(p.incidence)), np.cos(e) * np.sin(np.radians(p.incidence)), np.cos(np.radians(p.incidence))]) for e, p in zip(east, (a, b), strict=True)]
    return float(np.degrees(np.arccos(np.clip(ways[0] @ ways[1], -1, 1))))


def places(seed: int, count: int) -> list[tuple[float, float]]:
    rng = np.random.default_rng(seed)
    top = np.sin(np.radians(50))
    return [(float(rng.uniform(0, 360)), float(np.degrees(np.arcsin(rng.uniform(-top, top))))) for _ in range(count)]


def photos_at(lon: float, lat: float) -> list[Photo]:
    """Every photo that touches a small box, from 2009 on."""
    wide = BOX / np.cos(np.radians(lat))
    keep = HERE / "cache" / "places" / f"{lon:.3f}_{lat:.3f}.json"
    if not keep.exists():
        keep.parent.mkdir(parents=True, exist_ok=True)
        address = f"{ODE}&results=m&limit=2000&minlat={lat - BOX / 2:.3f}&maxlat={lat + BOX / 2:.3f}&westernlon={(lon - wide / 2) % 360:.3f}&easternlon={(lon + wide / 2) % 360:.3f}"
        keep.write_bytes(ask(address))
    found = json.loads(keep.read_text(encoding="utf8"))["ODEResults"]["Products"]
    if isinstance(found, str):
        return []
    items = found["Product"] if isinstance(found["Product"], list) else [found["Product"]]
    out = []
    for item in items:
        try:
            p = Photo.read(item)
        except (ValueError, StopIteration, KeyError):
            continue
        sizes = (p.across, p.down)
        if p.emission <= 5 and p.incidence <= 55 and min(sizes) >= FINEST and max(sizes) <= COARSEST:
            out.append(p)
    return out


def days(pair: Pair) -> int:
    return (date.fromisoformat(pair.after.date) - date.fromisoformat(pair.before.date)).days


def best(kind: str, lon: float, lat: float) -> tuple[float, Pair] | None:
    photos = sorted(photos_at(lon, lat), key=lambda p: p.date)
    top: tuple[float, Pair] | None = None
    for i, a in enumerate(photos):
        for b in photos[i + 1 :]:
            pair = Pair(a, b)
            gap = days(pair)
            if kind == "still" and gap > 200 or kind == "hunt" and not (a.date < "2015" and b.date >= "2020"):
                continue
            if not same_light(pair):
                continue
            km2 = pair.km2
            if km2 < LEAST[kind]:
                continue
            worth = km2 if kind == "still" else km2 * gap / 365.25
            if top is None or worth > top[0]:
                top = worth, pair
    return top


def sharp(photos: list[Photo]) -> list[Photo]:
    return sorted((p for p in photos if max(p.across, p.down) <= SHARP), key=lambda p: p.date)


def extra(pair: Pair, photos: list[Photo], early: bool) -> Photo | None:
    """One more sharp photo, taken before the pair or after it, with light close to the later photo's."""
    fits = [p for p in photos if (p.date < pair.before.date if early else p.date > pair.after.date) and light(p, pair.after) <= CLOSE]
    least = SHARE * pair.km2
    shown = [(light(p, pair.after), p.name, p) for p in fits if Pair(p, pair.after).km2 >= least]
    return min(shown)[2] if shown else None


def best2(kind: str, lon: float, lat: float) -> tuple[float, Pair, list[Photo]] | None:
    photos = sharp(photos_at(lon, lat))
    pairs = []
    for i, a in enumerate(photos):
        for b in photos[i + 1 :]:
            pair = Pair(a, b)
            gap = days(pair)
            if (gap > 200 if kind == "still2" else gap < YEARS) or not same_light(pair) or pair.km2 < LEAST[kind]:
                continue
            pairs.append((pair.km2 if kind == "still2" else pair.km2 * gap / 365.25, pair.name, pair))
    for worth, _, pair in sorted(pairs, reverse=True):
        if kind == "still2":
            return worth, pair, []
        more = [extra(pair, photos, early) for early in (True, False)]
        if all(more):
            return worth, pair, more  # type: ignore[return-value]
    return None


def far(a: tuple[float, float], b: tuple[float, float]) -> bool:
    turn = abs((a[0] - b[0] + 180) % 360 - 180) * np.cos(np.radians(a[1]))
    return float(np.hypot(turn, a[1] - b[1])) >= APART


def choose2(kind: str, want: int) -> None:
    """The lists of the second hunt. Nothing here opens a photo."""
    with (HERE / "hunts" / "hunt.csv").open(encoding="utf8") as f:
        used = [(float(r["lon"]), float(r["lat"])) for r in csv.DictReader(f)]
    spots, rows = places(SEEDS[kind], 4000), []
    for start in range(0, len(spots), 16):
        some = spots[start : start + 16]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda q: photos_at(*q), some))
        for spot in some:
            top = best2(kind, *spot) if len(rows) < want and all(far(spot, q) for q in used) else None
            if top is None:
                continue
            _, pair, more = top
            used.append(spot)
            names = [p.name for p in more] or ["", ""]
            when = [p.date for p in more] or ["", ""]
            worst = max(max(p.across, p.down) for p in (pair.before, pair.after, *more))
            rows.append([kind, pair.before.name, pair.after.name, pair.before.date, pair.after.date, round(pair.km2), f"{spot[0]:.2f}", f"{spot[1]:.2f}", *names, *when, f"{worst:.2f}"])
            print(len(rows), spots.index(spot) + 1, pair.name, round(pair.km2), "km2", days(pair), "days", flush=True)
        if len(rows) == want:
            break
    else:
        raise LookupError("Too few places")
    with (HERE / "hunts" / f"{kind}.csv").open("w", encoding="utf8", newline="") as f:
        head = ["part", "before_img", "after_img", "before", "after", "km2", "lon", "lat", "earlier_img", "later_img", "earlier", "later", "m_per_pixel"]
        csv.writer(f, lineterminator="\n").writerows([head, *rows])


def choose(kind: str, want: int) -> list[tuple[tuple[float, float], Pair]]:
    spots, out = places(SEEDS[kind], 600), []
    for start in range(0, len(spots), 8):
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda q: photos_at(*q), spots[start : start + 8]))
        for spot in spots[start : start + 8]:
            top = best(kind, *spot)
            if top is not None:
                out.append((spot, top[1]))
                if len(out) == want:
                    print("places tried:", spots.index(spot) + 1)
                    return out
    raise LookupError("Too few places")


def main() -> None:
    kind, want = sys.argv[1], int(sys.argv[2])
    if kind.endswith("2"):
        return choose2(kind, want)
    chosen = choose(kind, want)
    with (HERE / "hunts" / f"{kind}.csv").open("w", encoding="utf8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["part", "before_img", "after_img", "before", "after", "km2", "lon", "lat"])
        for i, ((lon, lat), pair) in enumerate(chosen):
            part = ("still-develop" if i < want // 3 else "still-blind") if kind == "still" else "hunt"
            out.writerow([part, pair.before.name, pair.after.name, pair.before.date, pair.after.date, round(pair.km2), f"{lon:.2f}", f"{lat:.2f}"])
            print(part, pair.name, pair.before.date, pair.after.date, round(pair.km2), "km2", days(pair), "days")


if __name__ == "__main__":
    main()
