"""Which photo of the day is worth showing? Plain rules, no AI.

First the words that come with each photo (camera, size, where it looks), then the picture itself.
There are three ways in, in this order of preference:

    colour camera, with a horizon: sky on top, rocks below
    wide camera, with a horizon
    colour camera, no sky, but with big rocks

Nothing black, nothing burnt, no piece of the rover in front.

The colour camera sends most photos grey, with the colour still folded into the sensor's own pattern
(red, green / green, blue). `colour` unfolds it. The idea is well known; see the module README.
"""

from __future__ import annotations

import cv2
import numpy as np

GOOD = 0.35  # below this score a photo is not shown
ARM = "ZCAM05"  # the family of sequences that photographs the rover's own arm and drill
BIG = 10.0  # how strong the large shapes must be when there is no sky


def camera(item: dict) -> str | None:
    """From the words only: "colour", "wide", or None when the photo cannot be a landscape."""
    name = item.get("imageid") or ""
    more = item.get("extended") or {}
    try:
        tilt = float(more["mastEl"])
        side = (float(more["mastAz"]) + 180) % 360 - 180  # 0 is ahead, 180 is behind
        width, height = (int(x) for x in more["dimension"].strip("()").split(","))
        kind = name.split("_")[3][3:]
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        return None
    if item.get("sample_type") != "Full" or kind != "ECM":
        return None
    if name.startswith("ZL0") and width >= 1600 and height >= 1100 and ARM not in name:
        behind = abs(side) > 140 and tilt < -5  # the power source is there
        return "colour" if -12 <= tilt <= 6 and not behind else None
    if name.startswith("NLF") and width >= 1200 and height >= 900:
        clear = -100 <= side <= -20 or 20 <= side <= 115  # the arm is ahead, the deck is behind
        return "wide" if -25 <= tilt <= 3 and clear else None
    return None


def frame(picture: np.ndarray, kind: str) -> np.ndarray:
    """Cuts what is never landscape: the black edge, the dark corners and the strip where the rover's deck shows."""
    h, w = picture.shape[:2]
    top, bottom, left, right = (0.02, 0.98, 0.03, 0.97) if kind == "colour" else (0.05, 0.87, 0.09, 0.95)
    return picture[int(h * top) : int(h * bottom), int(w * left) : int(w * right)]


def measure(picture: np.ndarray, kind: str) -> dict[str, float]:
    """Numbers of a small copy of the photo, in grey or in colour."""
    grey = picture if picture.ndim == 2 else cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)
    grey = cv2.resize(frame(grey, kind), (400, 300), interpolation=cv2.INTER_AREA).astype(np.float32)
    detail = np.abs(grey - cv2.GaussianBlur(grey, (0, 0), 2))
    busy = cv2.blur(detail, (9, 5))
    # The sky is the smooth part that starts at the top edge. Column by column, how far down does it go?
    limit = max(1.0, 0.35 * float(np.median(busy[200:])))
    rough = busy > limit
    depth = np.where(rough.any(axis=0), rough.argmax(axis=0), 300)
    sky = float(np.median(depth)) / 300
    edge = cv2.medianBlur(depth.astype(np.float32).reshape(1, -1), 5).ravel()
    line = int(sky * 300)
    top = grey[: max(4, int(line * 0.8))]
    ground = slice(min(290, line + 8), None)
    return {
        "sky": sky,
        "jumps": float((np.abs(np.diff(edge)) > 12).sum()),
        "dark": float((grey < 45).mean()),
        "burnt": float((grey > 250).mean()),
        "rocks": float(np.percentile(detail[ground], 90)),
        "step": float(np.median(top) - np.median(grey[ground])),
        "big": float((cv2.GaussianBlur(grey, (0, 0), 4) - cv2.GaussianBlur(grey, (0, 0), 30)).std()),
    }


def score(m: dict[str, float], kind: str) -> float:
    """From 0 to about 1. Zero is a photo that must not be shown."""
    if m["dark"] > 0.03 or m["burnt"] > 0.02:
        return 0.0
    if 0.06 <= m["sky"] <= 0.62 and m["jumps"] <= 8 and (kind == "wide" or m["step"] >= 5):
        place = float(np.exp(-(((m["sky"] - 0.28) / 0.22) ** 2)))
        value = place * (0.25 + 0.75 * min(1.0, m["rocks"] / 14))
        if kind == "wide":
            return 0.85 * value
        if value >= GOOD:
            return value
    if kind == "colour" and m["sky"] < 0.06 and m["big"] >= BIG:
        return min(0.5, GOOD + (m["big"] - BIG) / 100)
    return 0.0


def colour(picture: np.ndarray) -> np.ndarray:
    """The full-size photo in colour. A photo that already has colour comes back as it is."""
    if picture.ndim == 3:
        if np.abs(picture[::7, ::7, 0].astype(int) - picture[::7, ::7, 2]).mean() > 2:
            return picture
        picture = picture[..., 0]
    return cv2.cvtColor(picture, cv2.COLOR_BayerRGGB2BGR)
