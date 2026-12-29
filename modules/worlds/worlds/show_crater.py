"""The photos of the place 8-1 for a person to look at: the same ground, the same scale of brightness, and the Sun of each one.

    uv run python -m worlds.new_crater && uv run python -m worlds.show_crater DIR
"""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import new_crater
from .pairs import HERE, lookup

GROUND = 60.0  # metres
BOX, FOOT = 620, 96
PAIRS = {"alto": ("M185404625R", "M1207882665R", (0.85, 1.75)), "baixo-leste": ("M1107803953L", "M1289046522L", (0.55, 1.6)), "baixo-oeste": ("M1113687364L", "M1455743028L", (0.55, 1.6))}
SIDES = ("norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste")


def panel(name: str, im: np.ndarray, tones: tuple[float, float], box: int = BOX) -> Image.Image:
    photo, frame, half = lookup(name), lookup(new_crater.FRAME), round(GROUND / 2 / new_crater.STEP)
    c = new_crater.SIDE // 2
    y, x = np.mgrid[: im.shape[0], : im.shape[1]] - c
    away = np.hypot(x, y) * new_crater.STEP
    cut = im[c - half : c + half, c - half : c + half] / float(np.nanmedian(im[(away > 20) & (away < 35)]))
    grey = (np.clip((np.nan_to_num(cut, nan=1.0) - tones[0]) / (tones[1] - tones[0]), 0, 1) * 255).astype(np.uint8)
    out = Image.new("L", (box, box + FOOT), 0)
    out.paste(Image.fromarray(cv2.resize(grey, (box, box), interpolation=cv2.INTER_CUBIC)), (0, 0))
    pen, big, small = ImageDraw.Draw(out), ImageFont.truetype("arialbd.ttf", 25), ImageFont.truetype("arial.ttf", 19)
    to = new_crater.sun(photo, frame)
    a, b = np.array([56, 56]) - 34 * to, np.array([56, 56]) + 34 * to
    pen.line([*a, *b], fill=255, width=4)
    pen.ellipse([*(b - 8), *(b + 8)], fill=255)  # the Sun is at the side of the dot
    pen.line([box - 20 - 10 * box / GROUND, box - 20, box - 20, box - 20], fill=255, width=5)
    pen.text((box - 20, box - 28), "10 m", 255, small, anchor="rs")
    day = "/".join(reversed(photo.date.split("-")))
    pen.text((10, box + 6), day, 255, big)
    pen.text((10, box + 38), f"Sol a {90 - photo.incidence:.0f}° do chão, vindo do {SIDES[round(photo.sun_from / 45) % 8]}", 255, small)
    pen.text((10, box + 64), f"{name}, {photo.across:.2f} m por ponto".replace(".", ","), 255, small)
    return out


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    seen = np.load(HERE / "cache" / "third" / "new-crater.npz")
    for label, (before, after, tones) in PAIRS.items():
        both = Image.new("L", (2 * BOX + 12, BOX + FOOT), 255)
        both.paste(panel(before, seen[before], tones), (0, 0))
        both.paste(panel(after, seen[after], tones), (BOX + 12, 0))
        both.save(folder / f"8-1-{label}.png")
    names = sorted(new_crater.PHOTOS, key=lambda n: lookup(n).date)
    every = Image.new("L", (4 * (BOX + 12) - 12, 3 * (BOX + FOOT + 12) - 12), 255)
    for i, name in enumerate(names):
        tones = (0.85, 1.75) if lookup(name).incidence < 40 else (0.55, 1.6)
        every.paste(panel(name, seen[name], tones), (i % 4 * (BOX + 12), i // 4 * (BOX + FOOT + 12)))
    every.resize((every.width * 2 // 3, every.height * 2 // 3), Image.Resampling.LANCZOS).save(folder / "8-1-todas.png")


if __name__ == "__main__":
    main()
