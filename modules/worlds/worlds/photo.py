"""Which photo of the day is worth showing? Plain rules, no AI.

First the words that come with each photo (camera, size, where it looks), then the picture itself:
sky on top, ground with rocks below, nothing black, nothing burnt, no piece of the rover in front.

The colour camera sends most photos grey, with the colour still folded into the sensor's own pattern
(red, green / green, blue). `colour` unfolds it. The idea is well known; see the module README.
"""

from __future__ import annotations

import cv2
import numpy as np

LOOK_DOWN, LOOK_UP = -12.0, 6.0  # degrees from the rover's own level: the band where the horizon is
GOOD = 0.35  # below this score a photo is not shown
ARM = "ZCAM05"  # the family of sequences that photographs the rover's own arm and drill


def wanted(item: dict) -> bool:
    """The words only: a full colour photo that looks at the landscape."""
    name = item.get("imageid", "")
    more = item.get("extended") or {}
    try:
        tilt = float(more["mastEl"])
        width, height = (int(x) for x in more["dimension"].strip("()").split(","))
        kind = name.split("_")[3][3:]
    except (KeyError, IndexError, TypeError, ValueError):
        return False
    return (
        item.get("sample_type") == "Full"
        and name.startswith("ZL0")
        and kind == "ECM"
        and ARM not in name
        and width >= 1600
        and height >= 1100
        and LOOK_DOWN <= tilt <= LOOK_UP
    )


def measure(picture: np.ndarray) -> dict[str, float]:
    """Numbers of a small copy of the photo, in grey or in colour."""
    grey = picture if picture.ndim == 2 else cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)
    h, w = grey.shape
    grey = grey[int(h * 0.02) : int(h * 0.98), int(w * 0.03) : int(w * 0.97)]
    grey = cv2.resize(grey, (400, 300), interpolation=cv2.INTER_AREA).astype(np.float32)
    detail = np.abs(grey - cv2.GaussianBlur(grey, (0, 0), 2))
    busy = cv2.blur(detail, (9, 5))
    # The sky is the smooth part that starts at the top edge. Column by column, how far down does it go?
    limit = max(1.0, 0.35 * float(np.median(busy[200:])))
    rough = busy > limit
    depth = np.where(rough.any(axis=0), rough.argmax(axis=0), 300)
    sky = float(np.median(depth)) / 300
    edge = cv2.medianBlur(depth.astype(np.float32).reshape(1, -1), 5).ravel()
    jumps = float((np.abs(np.diff(edge)) > 12).sum())
    top = grey[: max(4, int(sky * 300 * 0.8))]
    ground = grey[min(290, int(sky * 300) + 8) :]
    return {
        "sky": sky,
        "jumps": jumps,
        "dark": float((grey < 45).mean()),
        "burnt": float((grey > 250).mean()),
        "rocks": float(np.percentile(detail[min(290, int(sky * 300) + 8) :], 90)),
        "step": float(np.median(top) - np.median(ground)),
        "spread": float(ground.std()),
    }


def score(m: dict[str, float]) -> float:
    """From 0 to about 1. Zero is a photo that must not be shown."""
    if m["dark"] > 0.03 or m["burnt"] > 0.02 or m["jumps"] > 8 or not 0.06 <= m["sky"] <= 0.62 or m["step"] < 5:
        return 0.0
    place = float(np.exp(-(((m["sky"] - 0.28) / 0.22) ** 2)))
    rocks = min(1.0, m["rocks"] / 14)
    return place * (0.25 + 0.75 * rocks)


def colour(picture: np.ndarray) -> np.ndarray:
    """The full-size photo in colour. A photo that already has colour comes back as it is."""
    if picture.ndim == 3:
        if np.abs(picture[::7, ::7, 0].astype(int) - picture[::7, ::7, 2]).mean() > 2:
            return picture
        picture = picture[..., 0]
    return cv2.cvtColor(picture, cv2.COLOR_BayerRGGB2BGR)
