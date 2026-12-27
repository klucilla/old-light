"""The files the browser downloads, read the same way the browser reads them."""

import gzip
import json
from pathlib import Path

import numpy as np

from .stack import Photos, smooth

FOLDER = Path(__file__).resolve().parents[3] / "site/public/data/asteroids"
SIGMA = 0.80


def meta() -> dict:
    return json.loads((FOLDER / "night.json").read_text("utf8"))


def raw() -> np.ndarray:
    """Every photo, in levels around zero. The photo from the middle of the night comes first."""
    m = meta()
    data = b"".join(gzip.decompress((FOLDER / name).read_bytes()) for name in m["files"])
    return np.frombuffer(data, "u1").reshape(-1, m["h"], m["w"]).astype("f4") - 128


def photos(levels: np.ndarray, m: dict) -> Photos:
    """`noise` is what one empty photo has left after smoothing, so signal over noise comes out as 1."""
    signal = smooth(levels, SIGMA) / m["noise"]
    weight = np.ones((len(levels), 1, 1), "f4")
    return Photos(signal, weight, np.array(m["hours"]), np.array(m["dx"]), np.array(m["dy"]))
