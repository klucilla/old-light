"""What must never fit: gives the program of the page what is not a sky, and writes each answer down. The rule is in the README.

    python -m sky.never <part> <parts> <what> ...

`what` is scramble, points, dark or photos. The photos come from cache/photos, and the answers go to cache/never, one line for each case.
A case that already has an answer is skipped, so it can stop and start again.
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from .look import gray, job, look

HERE = Path(__file__).resolve().parents[1]
PHOTOS, OUT = HERE / "cache" / "photos", HERE / "cache" / "never"
SEED = 20261230
SKIES = [f"sky-{i:02}" for i in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14)]
SIZES = [(3000, 2250), (3000, 2000), (2250, 3000), (3000, 1688)]


def dark(i: int) -> Image.Image:
    """A photo with the cap on: noise, and hot pixels that the camera smears when it makes the colors and the JPEG."""
    r = np.random.default_rng([SEED, 1, i])
    w, h = SIZES[r.integers(len(SIZES))]
    im = r.normal(r.uniform(2, 30), r.uniform(0.5, 6), (h, w))
    n = int(10 ** r.uniform(1.5, 4))
    x, y, light = r.integers(1, w - 1, n), r.integers(1, h - 1, n), np.minimum(255, 8 + r.exponential(r.uniform(15, 90), n))
    side, corner = r.uniform(0.25, 0.7), r.uniform(0.05, 0.4)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            np.add.at(im, (y + dy, x + dx), light * (1 if not dx and not dy else side if not dx or not dy else corner))
    raw = io.BytesIO()
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(raw, "JPEG", quality=int(r.integers(80, 97)))
    return gray(raw.getvalue())


def chance(i: int) -> dict:
    """From 12 to 200 points anywhere, the first one the brightest."""
    r = np.random.default_rng([SEED, 2, i])
    w, h = SIZES[r.integers(len(SIZES))]
    n = int(r.integers(12, 201))
    x, y = r.uniform(0, w, n), r.uniform(0, h, n)
    return {"w": w, "h": h, "points": [[round(float(a), 2), round(float(b), 2)] for a, b in zip(x, y)]}


def cases(what: str) -> list[tuple[str, callable]]:
    if what == "scramble":
        return [(f"{k}/{s}", lambda k=k, s=s: job(k, gray((PHOTOS / f"{k}.jpg").read_bytes()), scramble=[SEED + s])) for s in range(100) for k in SKIES]
    if what == "points":
        return [(f"points/{i}", lambda i=i: job("points", **chance(i))) for i in range(1000)]
    if what == "dark":
        return [(f"dark/{i}", lambda i=i: job("dark", dark(i))) for i in range(200)]
    names = [p.stem for p in sorted(PHOTOS.glob("*.jpg")) if not p.stem.startswith(("sky", "new")) and "closed" not in p.stem]
    return [(k, lambda k=k: job(k, gray((PHOTOS / f"{k}.jpg").read_bytes()))) for k in names]


def main(part: int, parts: int, kinds: list[str], most: int) -> None:
    OUT.mkdir(exist_ok=True)
    book = OUT / f"part-{part}.jsonl"
    done = {json.loads(line)["case"] for p in OUT.glob("part-*.jsonl") for line in p.read_text("utf8").splitlines()}
    for what in kinds:
        for i, (name, make) in enumerate(cases(what)[:most]):
            if i % parts != part or name in done:
                continue
            a = look([make()])[0]
            with book.open("a", encoding="utf8", newline="\n") as f:
                f.write(json.dumps({"case": name, "what": what, **{k: a[k] for k in ("points", "ms", "why", "tried", "place")}}) + "\n")


if __name__ == "__main__":
    first = [a for a in sys.argv[3:] if not a.isdigit()]
    main(int(sys.argv[1]), int(sys.argv[2]), first, next((int(a) for a in sys.argv[3:] if a.isdigit()), 10**9))
