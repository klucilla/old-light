"""The photos of the place 8-1 for a person to look at: the same ground, the same scale of brightness, and the Sun of each one.

    uv run python -m worlds.spot && uv run python -m worlds.show_spot DIR       the words in English. With `pt` at the end, in Portuguese

hunts/change-8-1.webp is 8-1-para-ver.png in English, made smaller.
"""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import spot
from .pairs import HERE, lookup

GROUND = 60.0  # metres
BOX, FOOT, GAP = 720, 176, 12  # pixels
HIGH, LOW = (0.85, 1.75), (0.55, 1.6)  # the darkest and the brightest tone, against the ground around
PAIRS = (("M185404625R", "M1207882665R", HIGH), ("M1107803953L", "M1289046522L", LOW))
RINGED = "M1207882665R"  # the first photo with it. Metres to the right and down from the point given, and across, from hunts/change-8-1.txt
RINGS = ((3.0, 1.9, 7.0, 7.0), (3.3, 2.4, 5.3, 6.5))  # the last is the size of all five photos, corrected by the published craters
INK = (255, 170, 40)
PT = "pt" in sys.argv[2:]
SIDES = ("norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste") if PT else ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WHEN, WHO = (("Antes: ", "Depois: "), ("Nosso programa", "Outra sessão, a olho")) if PT else (("Before: ", "After: "), ("Our program", "Another session, by eye"))


def day(date: str) -> str:
    y, m, d = date.split("-")
    return f"{d}/{m}/{y}" if PT else f"{int(d)} {MONTHS[int(m) - 1]} {y}"


def comma(text: str) -> str:
    return text.replace(".", ",") if PT else text


def panel(name: str, im: np.ndarray, tones: tuple[float, float], when: str = "") -> Image.Image:
    photo, frame, half = lookup(name), lookup(spot.FRAME), round(GROUND / 2 / spot.STEP)
    c = spot.SIDE // 2
    y, x = np.mgrid[: im.shape[0], : im.shape[1]] - c
    away = np.hypot(x, y) * spot.STEP
    cut = im[c - half : c + half, c - half : c + half] / float(np.nanmedian(im[(away > 20) & (away < 35)]))
    grey = (np.clip((np.nan_to_num(cut, nan=1.0) - tones[0]) / (tones[1] - tones[0]), 0, 1) * 255).astype(np.uint8)
    out = Image.new("L", (BOX, BOX + FOOT), 0)
    out.paste(Image.fromarray(cv2.resize(grey, (BOX, BOX), interpolation=cv2.INTER_CUBIC)), (0, 0))
    pen, big, small, tiny = ImageDraw.Draw(out), ImageFont.truetype("arialbd.ttf", 62), ImageFont.truetype("arial.ttf", 38), ImageFont.truetype("arial.ttf", 26)
    to = spot.sun(photo, frame)
    a, b = np.array([70, 70]) - 44 * to, np.array([70, 70]) + 44 * to
    pen.line([*a, *b], fill=255, width=6)
    pen.ellipse([*(b - 11), *(b + 11)], fill=255)  # the Sun is at the side of the dot
    pen.line([BOX - 24 - 10 * BOX / GROUND, BOX - 24, BOX - 24, BOX - 24], fill=255, width=7)
    pen.text((BOX - 24, BOX - 36), "10 m", 255, small, anchor="rs")
    pen.text((14, BOX + 10), when + day(photo.date), 255, big)
    pen.text((14, BOX + 84), f"Sol a {90 - photo.incidence:.0f}° do chão, do {SIDES[round(photo.sun_from / 45) % 8]}" if PT else f"Sun {90 - photo.incidence:.0f}° high, from the {SIDES[round(photo.sun_from / 45) % 8]}", 255, small)
    pen.text((14, BOX + 134), comma(f"{name}, {photo.across:.2f} m {'por ponto' if PT else 'per pixel'}"), 200, tiny)
    return out


def ringed(im: np.ndarray, who: str, x: float, y: float, wide: float, size: float) -> Image.Image:
    """The same photo at twice the zoom, with one circle on it: where that measurement put the ring, and how wide."""
    c, half = spot.SIDE // 2, round(GROUND / 4 / spot.STEP)
    away = np.hypot(*(np.mgrid[: im.shape[0], : im.shape[1]] - c)) * spot.STEP
    cut = im[c - half : c + half, c - half : c + half] / float(np.nanmedian(im[(away > 20) & (away < 35)]))
    grey = (np.clip((np.nan_to_num(cut, nan=1.0) - HIGH[0]) / (HIGH[1] - HIGH[0]), 0, 1) * 255).astype(np.uint8)
    out, scale = Image.new("RGB", (BOX, BOX + FOOT)), 2 * BOX / GROUND
    out.paste(Image.fromarray(cv2.resize(grey, (BOX, BOX), interpolation=cv2.INTER_CUBIC)), (0, 0))
    pen, big, small, tiny = ImageDraw.Draw(out), ImageFont.truetype("arialbd.ttf", 52), ImageFont.truetype("arial.ttf", 38), ImageFont.truetype("arial.ttf", 26)
    at, r = np.array([x, y]) * scale + BOX / 2, wide / 2 * scale
    pen.ellipse([*(at - r), *(at + r)], outline=INK, width=5)
    pen.line([BOX - 24 - 5 * scale, BOX - 24, BOX - 24, BOX - 24], fill="white", width=7)
    pen.text((BOX - 24, BOX - 36), "5 m", "white", small, anchor="rs")
    pen.text((14, BOX + 14), who, "white", big)
    pen.text((14, BOX + 84), comma(f"Anel de {wide:.1f} m nesta foto" if PT else f"Ring of {wide:.1f} m in this photo"), INK, small)
    pen.text((14, BOX + 134), comma(f"{size} m com as cinco fotos e a correção" if PT else f"{size} m with the five photos and the correction"), (200, 200, 200), tiny)
    return out


def sheet(panels: list[Image.Image], wide: int) -> Image.Image:
    out = Image.new(panels[-1].mode, (wide * (BOX + GAP) - GAP, -(-len(panels) // wide) * (BOX + FOOT + GAP) - GAP), "white")
    for i, p in enumerate(panels):
        out.paste(p, (i % wide * (BOX + GAP), i // wide * (BOX + FOOT + GAP)))
    return out


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    seen = np.load(HERE / "cache" / "third" / "spot-8-1.npz")
    both = [panel(name, seen[name], tones, when) for before, after, tones in PAIRS for name, when in zip((before, after), WHEN)]
    sheet(both, 2).save(folder / "8-1-antes-e-depois.png")
    sheet(both + [ringed(seen[RINGED], who, *ring) for who, ring in zip(WHO, RINGS)], 2).save(folder / "8-1-para-ver.png")
    names = sorted(spot.PHOTOS, key=lambda n: lookup(n).date)
    every = sheet([panel(n, seen[n], HIGH if lookup(n).incidence < 40 else LOW) for n in names], 4)
    every.resize((every.width // 2, every.height // 2), Image.Resampling.LANCZOS).save(folder / "8-1-todas.png")


if __name__ == "__main__":
    main()
