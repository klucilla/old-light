"""Small tools for the photos of the daily story: download, colour balance, cut, and a light WebP."""

from __future__ import annotations

import time
import urllib.error
import urllib.request

import cv2
import numpy as np

AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
WIDE, TALL, MOST = 1200, 800, 118_000

# Raw photos come with no colour balance: one camera sees Mars pink, another sees it green.
# One fixed gain per camera (blue, green, red) brings them near the look of the main colour camera.
GAIN = {
    "NL": (1.02, 0.92, 1.10),
    "FL": (1.02, 0.92, 1.10),
    "ED": (0.72, 1.00, 1.04),
    "EA": (1.00, 1.00, 1.00),
    "EU": (0.72, 1.00, 1.04),
    "ES": (2.10, 0.86, 1.18),
}


def get(url: str, tries: int = 3, start: int | None = None, end: int | None = None, pause: float = 0.4) -> bytes:
    """One polite request. It waits before each one, and tries again only when the site is slow or busy."""
    head = {"User-Agent": AGENT}
    if start is not None:
        head["Range"] = f"bytes={start}-{end}"
    for turn in range(tries):
        time.sleep(pause)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=60) as r:
                if start is not None and r.status != 206:
                    raise OSError(f"{url.split('/')[2]} does not send pieces of a file")
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 504) or turn == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if turn == tries - 1:
                raise
        time.sleep(5 * 3**turn)
    raise AssertionError


def balance(picture: np.ndarray, name: str, light: float = 1.0) -> np.ndarray:
    if name[:2] not in GAIN and light == 1:
        return picture
    raw = picture.astype(np.float32)
    out = np.clip(raw * np.array(GAIN.get(name[:2], (1, 1, 1)), np.float32) * light, 0, 255)
    if name.startswith("E"):  # the landing cameras: where the sensor was full there is no colour to correct, white stays white
        full = np.clip((raw.max(axis=2, keepdims=True) - 235) / 20, 0, 1)
        out = out * (1 - full) + out.max(axis=2, keepdims=True) * full
    return out.astype(np.uint8)


def lift(picture: np.ndarray) -> np.ndarray:
    """More light and contrast, the same for the three colours, so no colour changes sides. Never more than 1.6 times."""
    grey = cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)
    low, high = np.percentile(grey, (0.5, 99.5))
    gain = min(1.6, 225 / max(1.0, high - 0.7 * low))
    return np.clip((picture.astype(np.float32) - 0.7 * low) * gain, 0, 255).astype(np.uint8)


def cut(picture: np.ndarray, x: float = 0.5, y: float = 0.5, wide: float = 1.0) -> np.ndarray:
    """A 3 by 2 piece, as big as it fits, moved so that it never leaves the photo."""
    h, w = picture.shape[:2]
    cw = min(w * wide, h * WIDE / TALL)
    ch = cw * TALL / WIDE
    left = min(max(0, x * w - cw / 2), w - cw)
    top = min(max(0, y * h - ch / 2), h - ch)
    return picture[int(top) : int(top + ch), int(left) : int(left + cw)]


def webp(picture: np.ndarray, most: int = MOST) -> bytes:
    """The best quality that fits. Rough ground is heavy, so the size goes down before the quality gets poor."""
    h, w = picture.shape[:2]
    for wide in (1200, 1080, 960, 840, 720):
        wide = min(wide, w)
        small = cv2.resize(picture, (wide, round(wide * h / w)), interpolation=cv2.INTER_AREA) if wide < w else picture
        for quality in (84, 76, 68, 60):
            body = cv2.imencode(".webp", small, [cv2.IMWRITE_WEBP_QUALITY, quality])[1].tobytes()
            if len(body) <= most:
                return body
    raise ValueError("the photo does not fit in the limit")
