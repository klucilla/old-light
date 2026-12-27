"""Writes the light files of the scene: 144 small photos, the stars, and what is known to be there.

    uv run --group build python -m asteroids.build
"""

import gzip
import json

import numpy as np

from . import fetch
from .night import CLIP, Night
from .shipped import FOLDER, SIGMA, photos, whole
from .stack import stack

X, Y, W, H = 104, 268, 304, 184  # the piece of the patch that goes to the site
LEVELS = 0.54  # levels per unit of noise. The sums lose 4% of their signal, and the download is less than half
PER_FILE = 36


def crop(a, dx=0, dy=0):
    return a[..., Y + dy : Y + dy + H, X + dx : X + dx + W]


def pack(name: str, a: np.ndarray) -> int:
    data = gzip.compress(a.astype("u1").tobytes(), 9, mtime=0)
    (FOLDER / name).write_bytes(data)
    return len(data)


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for old in FOLDER.iterdir():
        old.unlink()  # only our own output lives here
    n = Night()
    still, spread = n.clean()
    order = np.argsort(np.abs(n.hours), kind="stable")  # from the middle of the night outwards
    reference = np.median(n.sigma)
    levels = np.empty((len(order), H, W), "f4")
    for i, k in enumerate(order):
        z = np.clip((n.cube[k] - still) / spread, -CLIP, CLIP) * n.good[k]
        levels[i] = crop(z / spread) * reference / n.sigma[k] * LEVELS
    levels = whole(levels)
    # The noise of one photo, measured in sums of all of them in the wrong order: there, nothing adds up
    p = photos(levels, {"noise": 1.0, "hours": n.hours[order], "dx": n.dx[order], "dy": n.dy[order]})
    wrong = np.stack([stack(p.shuffled(200 + k), 25 + k / 2, k / 5 - 3) for k in range(30)])
    noise = 1.4826 * float(np.median(np.abs(wrong - np.median(wrong, (1, 2), keepdims=True))))
    names, total = [], 0
    for i in range(0, len(order), PER_FILE):
        names.append(f"photos-{i // PER_FILE}.bin")
        nibbles = (levels[i : i + PER_FILE] + 8).astype("u1").reshape(-1, 2)
        total += pack(names[-1], nibbles[:, 0] * 16 + nibbles[:, 1])

    sci = Night("sci")
    flat = np.stack([(a - np.median(a)) / (1.4826 * np.median(np.abs(a - np.median(a)))) for a in sci.cube])
    stars = np.median(flat, 0)
    middle = int(np.argmin(np.abs(sci.hours)))
    # Half a unit of noise per level. The stars start at 0, the untouched photo at 20
    total += pack("sky.bin", np.stack([np.clip(np.round(crop(stars) * 2), 0, 255), np.clip(np.round(crop(flat[middle]) * 2 + 20), 0, 255)]))

    known = []
    for o in n.known():
        x, y, reach = o["x"] - X, o["y"] - Y, float(np.abs(n.hours).max())
        if all(4 < x + o["vx"] * t < W - 4 and 4 < y + o["vy"] * t < H - 4 for t in (-reach, 0, reach)):
            known.append({k: round(v, 3) if isinstance(v, float) else v for k, v in {**o, "x": x, "y": y}.items()})
    night = {
        "w": W, "h": H, "files": names, "noise": round(noise, 4),
        "known": known,
        "singlePhoto": sci.rows[middle]["filefracday"],
        "hours": [round(float(n.hours[k]), 5) for k in order],
        "dx": [round(float(n.dx[k]), 3) for k in order],
        "dy": [round(float(n.dy[k]), 3) for k in order],
    }
    (FOLDER / "night.json").write_text(json.dumps(night, separators=(",", ":")), "utf8", newline="\n")
    print(f"{len(order)} photos, {total / 1e6:.2f} MB, noise {noise:.3f}, known {[o['name'] for o in known]}")


if __name__ == "__main__":
    main()
