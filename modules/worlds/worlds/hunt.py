"""Runs the hunt over the committed list, one pair at a time, and erases the originals of each pair once checked.

    uv run python -m worlds.hunt            goes on from where it stopped

Writes hunts/hunt-pieces.csv (all ground that was searched), hunts/hunt-events.csv (every event, to be looked at)
and a picture of each event in cache/events/.
"""

from __future__ import annotations

import csv
import json

import cv2
import numpy as np

from .change import difference
from .pairs import CACHE, GRID, HERE, Pair, brief, line_up, lookup, search, summary

EVENTS = HERE / "cache" / "events"
HALF = 100  # pixels on each side of an event in its picture


def chip(pair: Pair, spot: dict, name: str) -> None:
    """Before, after and the difference around one event."""
    tall = round(2750 / pair.after.down)
    top = int(np.clip(spot["line"] - tall / 2, 0, pair.after.lines - tall))
    piece = min(pair.pieces(), key=lambda p: abs((p[0] + p[1]) / 2 - spot["line"]))
    piece = (top, top + tall, piece[2], piece[3])
    base, seen, _ = line_up(pair, piece, *pair.strips())
    flat, _ = difference(seen, base)
    x, y = round((spot["column"] - piece[2]) * pair.after.across / GRID), round((spot["line"] - top) * pair.after.down / GRID)
    pad = lambda im: np.pad(im, HALF, constant_values=np.nan)[y : y + 2 * HALF + 1, x : x + 2 * HALF + 1]  # noqa: E731
    out = []
    for im, span in ((seen, None), (base, None), (flat, (-0.2, 0.2))):
        cut = pad(im.astype(np.float32))
        a, b = span or np.nanpercentile(cut, [1, 99.5])
        grey = (np.nan_to_num(np.clip((cut - a) / (b - a), 0, 1)) * 255).astype(np.uint8)
        out.append(cv2.copyMakeBorder(cv2.resize(grey, (600, 600), interpolation=cv2.INTER_CUBIC), 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=255))
    EVENTS.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(EVENTS / f"{name}.png"), np.hstack(out))


def tables(rows: list[dict]) -> None:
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
        ("hunt-pieces", ["strip", "before_img", "after_img", "piece", "km2", "match", "error_m", "refused", "strongest: score/halo/light, > is an event"], pieces),
        ("hunt-events", ["event", "before_img", "after_img", "lat", "lon", "column", "line", "score", "halo", "light"], events),
    ):
        with (HERE / "hunts" / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([head, *body])


def main() -> None:
    with (HERE / "hunts" / "hunt.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    for number, row in enumerate(rows, 1):
        pair = Pair(lookup(row["before_img"]), lookup(row["after_img"]))
        done = HERE / "cache" / "pairs" / f"{pair.name}.done"
        if done.exists():
            continue
        told = summary(search(row["before_img"], row["after_img"]))
        for n, spot in enumerate(told["events"], 1):
            try:
                chip(pair, spot, f"{number}-{n}")
            except ValueError as error:
                print(f"  {number}-{n} has no picture: {error}")
        for strip in pair.strips():  # the originals are public and large
            for file in (HERE / "raw").glob(f"{strip.name}_rows{strip.first}-*.bin"):
                print(f"  erased {file.name}, {file.stat().st_size >> 20} MB")
                file.unlink()
        done.touch()
        print(f"{number:2} {pair.name} {told['km2']} km2, {told['refused']} of {told['pieces']} pieces refused, {len(told['events'])} events", flush=True)
        tables(rows)


if __name__ == "__main__":
    main()
