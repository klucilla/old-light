"""Picks pairs of photos from the archive's tables, without opening any photo.

    uv run python -m worlds.choose still 24       places where little time passed, to count false alarms
    uv run python -m worlds.choose hunt 10        the strips of the hunt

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
SEEDS = {"still": 1, "hunt": 2}
LEAST = {"still": 25.0, "hunt": 60.0}  # km2 that both photos show
FINEST, COARSEST = 0.4, 1.7  # metres per pixel, along and across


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
