"""How wide is a small new crater with bright soil around it, under a high Sun? The rule is in hunts/change-8-1.md.

    uv run python -m worlds.rim key          on published craters, against the size the camera's team gives
    uv run python -m worlds.rim place       on the place of hunts/change-8-1.md, in every photo with a high Sun
    uv run python -m worlds.rim blind DIR    pictures without names for somebody else to measure, all shuffled. The answers stay in cache/third
    uv run python -m worlds.rim compare      what somebody else measured on those pictures, against the published sizes and against ours

A fresh crater seen under a high Sun is a dark middle inside a bright ring. We measure from the brightest point of the ring
on one side to the brightest point on the other, in 18 directions. The size is the median.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np

from . import sources, spot
from .pairs import HERE, Photo, lookup

STEP, SIDE = 0.1, 501  # metres in each pixel, pixels: 50 m of ground
NEAR = 8.0  # metres from the place given to the dark middle
RING = (1.0, 8.0)  # metres from the middle where the ring may be
DIP = 0.02  # the ring has to be this much brighter than the middle
SPLASH = 1.05  # and this much brighter than the ground 15 to 22 m away
SURE = 14  # directions of 18 that have to show a ring on both sides
BEFORE = "M185404625R"
HIGH = ("M1223190979L", BEFORE, "M1207882665R", "M1240825400R", "M1386527935L", "M1531825002L")  # Sun 32 degrees from overhead or less
STEPS = np.arange(0, 10.01, STEP)


def rays(im: np.ndarray, x: float, y: float) -> np.ndarray:
    """Brightness along 36 lines that leave a point, in pixels of the tile."""
    way = np.radians(np.arange(36) * 10)[:, None]
    return cv2.remap(im, (x + np.cos(way) * STEPS / STEP).astype(np.float32), (y + np.sin(way) * STEPS / STEP).astype(np.float32), cv2.INTER_LINEAR)


def ring(line: np.ndarray) -> float:
    """Metres to the first top of the brightness that stands above the middle, or nan."""
    for i in range(round(RING[0] / STEP), round(RING[1] / STEP)):
        if line[i] >= line[i - 1] and line[i] > line[i + 1] and line[i] == line[max(0, i - 7) : i + 8].max() and line[i] > line[0] + DIP:
            return i * STEP
    return float("nan")


def size(im: np.ndarray, pixel: float) -> dict | None:
    """The size of the crater closest to the middle of the tile, or None when no dark middle has a ring."""
    soft = cv2.GaussianBlur(im, (0, 0), max(0.3, 0.4 * pixel) / STEP)
    c = SIDE // 2
    y, x = (np.mgrid[:SIDE, :SIDE] - c) * STEP
    away = np.hypot(x, y)
    soft = soft / float(np.nanmedian(soft[(away > 15) & (away < 22)]))
    dark = (soft == cv2.erode(soft, np.ones((15, 15), np.uint8))) & (away < NEAR)
    best = None
    for row, column in np.argwhere(dark):
        r = np.array([ring(line) for line in rays(soft, float(column), float(row))])
        both = r[:18] + r[18:]
        top = np.nanmean([line[round(q / STEP)] for line, q in zip(rays(soft, float(column), float(row)), r) if np.isfinite(q)] or [0])
        if np.isfinite(both).sum() < SURE or top < SPLASH:
            continue
        if best is None or top > best["ring"]:
            low, high = np.nanpercentile(both, [16, 84])
            best = {"size": round(float(np.nanmedian(both)), 1), "low": round(float(low), 1), "high": round(float(high), 1), "ring": round(float(top), 2),
                    "middle": round(float(soft[row, column]), 2), "directions": int(np.isfinite(both).sum()), "x": round(float(x[row, column]), 1), "y": round(float(y[row, column]), 1)}  # fmt: skip
    return best


def tile(photo: Photo, column: float, line: float) -> np.ndarray:
    """50 m of ground around a point of a photo. Downloaded now, read from the disk itself, and erased."""
    tall = round(40 / photo.down)
    first = max(0, int(line) - tall)
    to = np.array([[1 / photo.across, 0, column], [0, 1 / photo.down, line], [0, 0, 1.0]])
    return spot.lay(spot.rows(photo, first, 2 * tall), first, to, SIDE, STEP)


def known(parts: list[str]):
    for part in parts:
        for r in json.loads((HERE / "cache" / f"known-{part}.json").read_text()):
            if r.get("found"):
                at = max(r["changes"], key=lambda c: c["score"])
                photo = lookup(r["after_img"])
                yield part, photo, r["diam_m"], tile(photo, at["column"], at["line"])


def crater() -> dict[str, np.ndarray]:
    """The same 50 m of ground in every photo with a high Sun, laid over each other by the old craters around."""
    frame, seen, half = lookup(spot.FRAME), {}, round(25 / spot.STEP)
    for name in HIGH:
        still = spot.PHOTOS[name]
        seen[name], _ = spot.place(lookup(name), frame, seen[still] if still else None)
    c = spot.SIDE // 2
    return {n: cv2.resize(im[c - half : c + half + 1, c - half : c + half + 1], (SIDE, SIDE), interpolation=cv2.INTER_CUBIC) for n, im in seen.items()}


def key(parts: list[str]) -> None:
    ratio = []
    for part, photo, wide, im in known(parts):
        got = size(im, photo.across)
        print(part, photo.name, f"{photo.across:.2f} m per pixel, Sun {photo.incidence:.0f}, published {wide} m, measured", got, flush=True)
        if got:
            ratio.append(got["size"] / wide)
    print(f"{len(ratio)} measured, measured over published: median {np.median(ratio):.2f}, from {min(ratio):.2f} to {max(ratio):.2f}, spread {np.std(ratio):.2f}")


def blind(folder: Path) -> None:
    """40 m of ground in each picture, more or less: turned, mirrored, moved and zoomed at random, so that nobody knows which is which."""
    rng, folder = np.random.default_rng(81), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    all_ = [(photo.name, photo.across, wide, im) for _, photo, wide, im in known(["blind", "blind2"])]
    all_ += [(name, lookup(name).across, "", im) for name, im in crater().items() if name != BEFORE]
    answers = []
    for number, i in enumerate(rng.permutation(len(all_)), 1):
        name, pixel, wide, im = all_[i]
        zoom, turn, flip, dx, dy = rng.uniform(13, 18), rng.uniform(0, 2 * np.pi), rng.choice([-1, 1]), *rng.uniform(-4, 4, 2)
        a = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]]) @ np.diag([flip, 1.0]) * zoom * STEP
        c = SIDE // 2
        picture = cv2.warpAffine(im, np.column_stack([a, 320 + np.array([dx, dy]) * zoom - a @ [c, c]]), (640, 640), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        low, high = np.nanpercentile(picture, [1, 99.7])
        cv2.imwrite(str(folder / f"{number:02}.png"), (np.clip((picture - low) / (high - low), 0, 1) * 255).astype(np.uint8))
        # the point of the ground at (0, 0) falls at x0, y0 of the picture, which is turned by `turn` degrees after the mirror
        centre = {"x0": round(320 + dx * zoom, 1), "y0": round(320 + dy * zoom, 1), "turn": round(np.degrees(turn), 2), "mirror": flip}
        answers.append({"picture": number, "photo": name, "pixels_per_metre": round(zoom, 3), "metres_per_photo_pixel": pixel, "published_m": wide, **centre})
    with (HERE / "cache" / "third" / "rim-answers.csv").open("w", encoding="utf8", newline="") as f:
        table = csv.DictWriter(f, list(answers[0]))
        table.writeheader()
        table.writerows(answers)
    print(len(answers), "pictures")


def compare() -> None:
    """The circles of change-8-1-blind.csv in metres. A picture with no published size is the place."""
    read = lambda name: list(csv.DictReader((HERE / "hunts" / name).open(encoding="utf8")))  # noqa: E731
    ours = {m[1]: [float(q) for q in m.groups()[1:]] for m in re.finditer(r"(M\d+[LR]) .*'size': ([\d.]+).*'x': (-?[\d.]+), 'y': (-?[\d.]+)", (HERE / "hunts" / "change-8-1.txt").read_text(encoding="utf8"))}
    seen = []
    for a, b in zip(read("change-8-1-blind-key.csv"), read("change-8-1-blind.csv"), strict=True):
        assert int(a["picture"]) == int(b["picture"])
        what = f"{a['picture']:>2} {a['photo']} {'published ' + a['published_m'] + ' m' if a['published_m'] else 'the place'}"
        if not b["diameter_px"]:
            print(what, b["word"])
            seen.append((a["published_m"], None, None))
            continue
        zoom, turn = float(a["pixels_per_metre"]), np.radians(float(a["turn"]))
        east, south = (float(b["x"]) - float(a["x0"])) / zoom, (float(b["y"]) - float(a["y0"])) / zoom
        x, y = (np.cos(turn) * east + np.sin(turn) * south) * int(a["mirror"]), np.cos(turn) * south - np.sin(turn) * east
        wide, away, mine = float(b["diameter_px"]) / zoom, float(np.hypot(x, y)), ours.get(a["photo"])
        seen.append((a["published_m"], wide, away))
        print(what, f"circle {wide:.1f} m, {away:.1f} m from the point given", f"| the program {mine[0]} m, centres {np.hypot(x - mine[1], y - mine[2]):.1f} m apart" if mine else "| the program: none")
    place = [w for p, w, _ in seen if not p]
    print(f"\nthe place: {sum(w is None for w in place)} of {len(place)} cannot tell, circles {min(filter(None, place)):.1f} to {max(filter(None, place)):.1f} m")
    program = np.median([ours[n][0] for n in HIGH if n != BEFORE]) / 0.99  # 0.99: the median of the answer key, in change-8-1.txt
    for words, limit in (("the rule, every circle", np.inf), (f"only circles within {NEAR:.0f} m of the point given", NEAR)):
        ratio = [w / float(p) for p, w, away in seen if p and w and away <= limit]
        eyes = np.median([w for p, w, away in seen if not p and w and away <= limit]) / np.median(ratio)
        print(f"{words}: {len(ratio)} published, circle over published: median {np.median(ratio):.2f}, from {min(ratio):.2f} to {max(ratio):.2f}, spread {np.std(ratio):.2f}")
        print(f"  the place, corrected: {eyes:.1f} m, the program {program:.1f} m, {100 * (eyes / program - 1):+.0f} per cent")


def main() -> None:
    sources.PARTS = 2  # never more than two connections
    if sys.argv[1] == "key":
        key(sys.argv[2:] or ["blind", "blind2"])
    elif sys.argv[1] == "blind":
        blind(Path(sys.argv[2]))
    elif sys.argv[1] == "compare":
        compare()
    else:
        for name, im in crater().items():
            photo = lookup(name)
            print(photo.date, name, f"{photo.across:.2f} m per pixel, Sun {photo.incidence:.0f}, measured", size(im, photo.across), flush=True)


if __name__ == "__main__":
    main()
