"""Runs the hunt over the committed list, one pair at a time, and erases the originals of each pair once checked.

    uv run python -m worlds.hunt            the ten strips of the first hunt. Goes on from where it stopped
    uv run python -m worlds.hunt hunt2      the fifty of the second one, with a sharp picture of each event

Writes hunts/<list>-pieces.csv (all ground that was searched), hunts/<list>-events.csv (every event, to be looked at)
and a picture of each event in cache/events/. A pair that fails is tried again at the end, up to three times.
"""

from __future__ import annotations

import csv
import json
import sys
import time

import cv2
import numpy as np

from .change import difference
from .choose import light
from .pairs import CACHE, GRID, HERE, Pair, brief, line_up, lookup, search, summary
from .known import passed
from .third import picture

EVENTS = HERE / "cache" / "events"
HALF = 100  # pixels on each side of an event in its picture


def close(row: dict, spot: dict, path) -> None:  # noqa: ANN001
    """The event in the four photos of its line in the list, as sharp as they are."""
    after = lookup(row["after_img"])
    names = [row["earlier_img"], row["before_img"], row["after_img"], row["later_img"]]
    here = {k: str(v) for k, v in spot.items()} | {"before_img": row["before_img"], "after_img": row["after_img"]}
    picture(here, [(light(p, after), p) for p in map(lookup, names)], path)


def chip(pair: Pair, spot: dict, name: str) -> None:
    """Before, after and the difference around one event."""
    inside = [p for p in pair.pieces() if p[0] <= spot["line"] <= p[1]]
    piece = max(inside, key=lambda p: min(spot["line"] - p[0], p[1] - spot["line"]))
    base, seen, _ = line_up(pair, piece, *pair.strips())
    flat, _ = difference(seen, base)
    x, y = round((spot["column"] - piece[2]) * pair.after.across / GRID), round((spot["line"] - piece[0]) * pair.after.down / GRID)
    pad = lambda im: np.pad(im, HALF, constant_values=np.nan)[y : y + 2 * HALF + 1, x : x + 2 * HALF + 1]  # noqa: E731
    out = []
    for im, span in ((seen, None), (base, None), (flat, (-0.2, 0.2))):
        cut = pad(im.astype(np.float32))
        a, b = span or np.nanpercentile(cut, [1, 99.5])
        grey = (np.nan_to_num(np.clip((cut - a) / (b - a), 0, 1)) * 255).astype(np.uint8)
        out.append(cv2.copyMakeBorder(cv2.resize(grey, (600, 600), interpolation=cv2.INTER_CUBIC), 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=255))
    (EVENTS / name).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(EVENTS / f"{name}.png"), np.hstack(out))


def tables(rows: list[dict], part: str = "hunt") -> None:
    pieces, events = [], []
    for number, row in enumerate(rows, 1):
        keep = CACHE / f"{row['before_img']}-{row['after_img']}.json"
        if not keep.exists():
            continue
        result = json.loads(keep.read_text())
        for p in result["pieces"]:
            pieces.append([number, row["before_img"], row["after_img"], p["piece"], p.get("km2", ""), p.get("match", ""), p.get("error_m", ""), p.get("refused", ""), brief(p.get("changes", []), 3)])
        for n, e in enumerate(summary(result)["events"], 1):
            events.append([f"{number}-{n}", row["before_img"], row["after_img"], round(e["lat"], 3), round(e["lon"], 3), e["column"], e["line"], round(e["score"], 1), round(e["halo"], 1), e["light"]])
    for name, head, body in (
        (f"{part}-pieces", ["strip", "before_img", "after_img", "piece", "km2", "match", "error_m", "refused", "strongest: score/halo/light, > is an event"], pieces),
        (f"{part}-events", ["event", "before_img", "after_img", "lat", "lon", "column", "line", "score", "halo", "light"], events),
    ):
        with (HERE / "hunts" / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([head, *body])


def check(number: int, row: dict, part: str) -> None:
    pair = Pair(lookup(row["before_img"]), lookup(row["after_img"]))
    told = summary(search(row["before_img"], row["after_img"]))
    first = part == "hunt"
    for n, spot in enumerate(told["events"], 1):
        name = f"{number}-{n}" if first else f"{part}/{number}-{n}"
        jobs = [lambda: chip(pair, spot, name)] if first else [lambda: chip(pair, spot, name), lambda: close(row, spot, EVENTS / f"{name}-close.png")]
        for job in jobs:
            try:
                job()
            except (ValueError, IndexError, KeyError, RuntimeError, OSError, cv2.error) as error:
                print(f"  {name} has no picture: {str(error)[:120]}")
    for strip in pair.strips():  # the originals are public and large
        for file in (HERE / "raw").glob(f"{strip.name}_rows{strip.first}-*.bin"):
            print(f"  erased {file.name}, {file.stat().st_size >> 20} MB")
            file.unlink()
    (CACHE / f"{pair.name}.done").touch()
    print(f"{number:2} {pair.name} {told['km2']} km2, {told['refused']} of {told['pieces']} pieces refused, {len(told['events'])} events", flush=True)


def main() -> None:
    part = sys.argv[1] if len(sys.argv) > 1 else "hunt"
    if part == "hunt2" and not passed():
        sys.exit("The second blind test did not pass, so nothing is searched")
    with (HERE / "hunts" / f"{part}.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    for turn in range(3):
        left = [(n, r) for n, r in enumerate(rows, 1) if not (CACHE / f"{r['before_img']}-{r['after_img']}.done").exists()]
        if turn and left:
            time.sleep(300)
        for number, row in left:
            try:
                check(number, row, part)
            except Exception as error:  # noqa: BLE001 the network can fail in many ways, and the other pairs can go on
                print(f"{number:2} failed, to be tried again: {type(error).__name__} {str(error)[:120]}", flush=True)
                continue
            tables(rows, part)
    left = [n for n, r in enumerate(rows, 1) if not (CACHE / f"{r['before_img']}-{r['after_img']}.done").exists()]
    print("strips not searched:", left or "none")
    sys.exit(bool(left))


if __name__ == "__main__":
    main()
