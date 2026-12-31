"""The test with new photos, one time (README, "New photos, one time"). The originals go in cache/photos/new-NN.jpg.

`python -m sky.once <name>...` looks at those photos to the end of the search, writes one line for each in tests/once.jsonl, and refuses a photo that already has one.
`python -m sky.once` counts.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

from .look import gray, job, look

HERE = Path(__file__).resolve().parents[1]
KEY = HERE / "tests" / "new-photos.json"
OUT = HERE / "tests" / "once.jsonl"
NEAR = 0.02  # of the longest side
SECONDS = (5, 10, math.inf)


def judge(name: str, photo: dict) -> dict:
    raw = (HERE / "cache" / "photos" / f"{name}.jpg").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == photo["sha256"], name
    im = gray(raw)
    got = look([job(name, im, marks=photo["expect"])])[0]
    place = got["place"]
    row = {"name": name, "ms": got["ms"], "place": bool(place), "why": got.get("why")}
    if place:
        off = []
        for want, at in zip(photo["expect"], got["marks"]):
            x, y = at["at"] or (math.inf, math.inf)
            off.append(math.hypot((x - want["at"][0]) * im.width, (y - want["at"][1]) * im.height) / max(im.size))
        row |= {"mirrored": place["mirrored"], "off": off, "matches": place["matches"], "wide": place["wide"], "ra": place["ra"], "dec": place["dec"]}
        row["right"] = not place["mirrored"] and max(off) < NEAR
    return row


if __name__ == "__main__":
    photos = json.loads(KEY.read_text("utf8"))["photos"]
    done = [json.loads(line) for line in OUT.read_text("utf8").splitlines()] if OUT.exists() else []
    for name in sys.argv[1:]:
        assert name not in {r["name"] for r in done}, f"{name} was already looked at"
        row = judge(name, photos[name])
        with OUT.open("a", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(row) + "\n")
    if not sys.argv[1:]:
        for s in SECONDS:
            here = [r for r in done if r["place"] and r["ms"] <= s * 1000]
            print(f"within {s} s: {sum(r['right'] for r in here)} right, {sum(not r['right'] for r in here)} wrong, of {len(done)}")
