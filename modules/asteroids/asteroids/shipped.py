"""The files the browser downloads, read the same way the browser reads them."""

import gzip
import json
from pathlib import Path

import numpy as np

from .stack import Photos, smooth

FOLDER = Path(__file__).resolve().parents[3] / "site/public/data/asteroids"
SIGMA = 0.80
MOST = 7  # a pixel is a whole number from -7 to 7, so two fit in one byte


def meta() -> dict:
    return json.loads((FOLDER / "night.json").read_text("utf8"))


def raw() -> np.ndarray:
    """Every photo, in levels around zero. The photo from the middle of the night comes first."""
    m = meta()
    data = b"".join(gzip.decompress((FOLDER / name).read_bytes()) for name in m["files"])
    pairs = np.frombuffer(data, "u1")
    return np.stack([pairs >> 4, pairs & 15], -1).reshape(-1, m["h"], m["w"]).astype("f4") - 8


def whole(a: np.ndarray) -> np.ndarray:
    """Whole numbers. What each pixel loses goes to its neighbours, so a faint dot survives the rounding (Floyd and Steinberg, 1976)."""
    rest, out = np.array(a, "f4"), np.zeros(a.shape, "f4")
    h, w = a.shape[-2:]
    for y in range(h):
        for x in range(w):
            out[..., y, x] = np.clip(np.round(rest[..., y, x]), -MOST, MOST)
            lost = rest[..., y, x] - out[..., y, x]
            for dy, dx, share in ((0, 1, 7), (1, -1, 3), (1, 0, 5), (1, 1, 1)):
                if y + dy < h and 0 <= x + dx < w:
                    rest[..., y + dy, x + dx] += lost * share / 16
    return out


def photos(levels: np.ndarray, m: dict) -> Photos:
    """`noise` is what one empty photo adds to a sum, after smoothing, so signal over noise comes out as 1."""
    signal = smooth(levels, SIGMA) / m["noise"]
    weight = np.ones((len(levels), 1, 1), "f4")
    return Photos(signal, weight, np.array(m["hours"]), np.array(m["dx"]), np.array(m["dy"]))
