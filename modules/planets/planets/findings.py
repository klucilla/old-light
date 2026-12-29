"""The pairs of drawings for the page of findings: what the list said, and what the paper says.

    uv run python -m planets.findings              # writes site/public/data/findings/<card>/before.webp and after.webp
    uv run python -m planets.findings hot-as-its-star

Each pair has the same sky, the same place and the same scale. Only the number in question changes. There is nothing written on them.
The numbers come from the tables of the hunts. The sky behind is a real photo of the place of the star, asked again each time.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from planets import daily, scenes
from planets.scenes import WHITE, blend, ellipse, glow, globe, line, put

SIDE = 640
MOST = 90_000  # bytes
OUT = Path(__file__).parents[3] / "site" / "public" / "data" / "findings"
HUNTS = Path(__file__).parents[1] / "hunts"
LIGHT_YEARS = 3.26156  # in one parsec
WARM = (255, 190, 110)


def cell(claim: str, planet: str, column: str) -> tuple[float, float]:
    """(the number of the list, the number of the paper), each in the unit of its own column."""
    for name, right in (("01-slips.csv", "published"), ("01-other-quantity.csv", "expected")):
        for r in daily.table(HUNTS / name):
            if (r["claim"], r["planet"], r["column"]) == (claim, planet, column):
                return float(r["listed"]), float(r[right])
    raise KeyError((claim, planet, column))


def night(photo: Image.Image, light: float = 0.8) -> Image.Image:
    return scenes.night(photo, light, (SIDE, SIDE))


def grew(photo, earths: float) -> Image.Image:
    """How wide the planet is, beside the Earth."""
    earth = 132  # pixels for one Earth
    picture = night(photo)
    put(picture, globe("Earth", earth), 104, 396)
    put(picture, globe("HIP 41378 b", round(earths * earth)), 408, 300)
    return picture


def glued(photo, apart: float) -> Image.Image:
    """How far from its star a world is. `apart` goes from 0 to 1, the widest of the pair."""
    x, y, a, flat, t = 320, 320, 262, 0.72, 0.62
    picture = line(night(photo), ellipse(x, y, a * apart, a * apart * flat), WHITE, 4)
    picture = glow(picture, x, y, 58, WARM, 1)
    put(picture, globe("star", 56, 4200), x, y)
    put(picture, globe("HD 30246 b", 44), x + a * apart * np.cos(t), y + a * apart * flat * np.sin(t))
    return picture


def hot(photo, kelvin: float, star: float) -> Image.Image:
    """The planet beside its star, each in the colour of its heat. The two sizes are ours."""
    picture = night(photo)
    for name, x, y, size, k in (("star", 214, 250, 270, star), ("TOI-2236 b", 462, 408, 190, kelvin)):
        tint = blend([(255, 60, 10), (255, 150, 60), (255, 240, 210)], np.array(min(1, k / 6000)))
        picture = glow(picture, x, y, size * (0.42 + k / 30_000), tint, 0.85)
        put(picture, globe(name, size, k, gas=False), x, y)
    return picture


def light(photo, suns: float) -> Image.Image:
    """A planet and the light that falls on it. The eye sees the light by its powers, and so does this drawing."""
    picture = glow(night(photo), 96, 150, 66, (255, 120, 60), 1)
    put(picture, globe("star", 74, 3230), 96, 150)
    ball = globe("TOI-6478 b", 380)
    rgb = np.asarray(ball, dtype=float)
    rgb[..., :3] *= min(1.0, 1.25 * suns**0.33)
    put(picture, Image.fromarray(rgb.clip(0, 255).astype("uint8"), "RGBA"), 390, 350)
    return picture


def path(photo, e: float) -> Image.Image:
    """Round or stretched. The star stays, and the length of the path is the same."""
    x, y, a = 320, 320, 156  # the star of the photo is in the middle too
    way = ellipse(x + a * e, y, a, a * (1 - e**2) ** 0.5)
    picture = line(night(photo), way, WHITE, 5)
    picture = glow(picture, x, y, 34, WARM, 1)
    put(picture, globe("star", 28, 4200), x, y)
    put(picture, globe("HD 134113 b", 46), *way[80])
    return picture


def heavier(photo, jupiters: float) -> Image.Image:
    """The planet and Jupiter on a balance. The heavier one goes down. The tilt says which, and not by how much."""
    picture = night(photo, 0.1)  # toward the middle of the Milky Way the sky is full of stars
    x, y, arm, tilt = 320, 190, 196, 0.26 if jupiters > 1 else -0.26
    metal, dark = (214, 222, 236), (150, 160, 182)
    picture = line(picture, np.array([[x, y], [x, 560]]), dark, 12)
    picture = line(picture, np.array([[x - 92, 562], [x + 92, 562]]), dark, 16)
    step = np.array([np.cos(tilt), -np.sin(tilt)]) * arm
    left, right = np.array([x, y]) - step, np.array([x, y]) + step
    picture = line(picture, np.array([left, right]), metal, 11)
    picture = line(picture, ellipse(x, y, 7, 7), metal, 14)
    for (px, py), name, size in ((left, "KMT-2023-BLG-1431L b", 104), (right, "Jupiter", 150)):
        pan = py + 196
        for side in (-84, 84):
            picture = line(picture, np.array([[px, py], [px + side, pan]]), metal, 3)
        put(picture, jupiter(size) if name == "Jupiter" else globe(name, size), px, pan - size / 2 + 2)
        bowl = np.linspace(0, np.pi, 60)
        picture = line(picture, np.stack([px + 88 * np.cos(bowl), pan + 24 * np.sin(bowl)], axis=1), metal, 7)
        picture = line(picture, np.array([[px - 91, pan], [px + 91, pan]]), metal, 6)
    return picture


def jupiter(size: int) -> Image.Image:
    """Our own drawing of Jupiter: light and dark bands, and the red spot."""
    n = size * 2
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    z = np.sqrt(np.clip(1 - x**2 - y**2, 0, 1))
    up = y * 0.995 - x * 0.1
    wave = 0.5 + 0.5 * np.sin(up * 15 + 0.35 * np.sin(x * 9 + up * 20) + 0.6)
    rgb = blend([(168, 108, 72), (214, 170, 128), (246, 230, 204)], wave)
    spot = np.exp(-((((x - 0.22) / 0.2) ** 2 + ((up - 0.36) / 0.11) ** 2) ** 2))[..., None]
    rgb = rgb * (1 - spot) + np.array([196, 74, 44]) * spot
    shade = 0.05 + 1.15 * np.clip(x * scenes.SUN[0] + y * scenes.SUN[1] + z * scenes.SUN[2], 0, 1) ** 0.8
    alpha = np.clip((1 - np.hypot(x, y)) * n / 2, 0, 1) * 255
    return Image.fromarray(np.dstack([(rgb * shade[..., None]).clip(0, 255), alpha]).astype("uint8"), "RGBA").resize((size, size), Image.LANCZOS)


def far(photo, light_years: float) -> Image.Image:
    """The way from the Earth to a star, with one bead for each year that light takes."""
    start, end, most = np.array([92.0, 456.0]), np.array([556.0, 96.0]), 22.4  # the label of the page covers the last 100 pixels
    place = lambda years: start + (end - start) * years / most  # noqa: E731
    picture = night(photo, 0.6)
    picture = line(picture, np.array([start, place(light_years)]), (120, 150, 200), 2)
    x, y = place(light_years)
    for k in range(3, int(light_years) + 1):  # the first two are behind the Earth
        if light_years - k > 0.45:
            put(picture, globe("marble", 15), *place(k))
    picture = glow(picture, x, y, 62, (255, 130, 70), 1)
    put(picture, globe("star", 60, 3379), x, y)
    put(picture, globe("Earth", 112), *start)
    return picture


def pairs() -> dict:
    """card: (the place in the sky, a function of the photo that gives the two drawings)."""
    size = cell("planets-single-cells", "HIP 41378 b", "radius")
    apart = cell("planets-eu-wobble-angle", "HD 30246 b", "angular_distance")[0] * 1000 / 40.4  # both in the paper, in thousandths of an arcsecond
    heat = cell("planets-oec-star-temperature", "TOI-2236 b", "temperature")
    shape = cell("planets-digits", "HD 134113 b", "eccentricity")
    weight = cell("planets-eu-earth-masses", "KMT-2023-BLG-1431L b", "mass")
    away = cell("planets-nasa-old-distance", "Gl 725 B c", "sy_dist")
    return {
        "grew-in-a-day": ((126.61667, 10.08028), lambda p: (grew(p, size[0] * daily.WIDE), grew(p, 0.232 * daily.WIDE))),  # 0.232: the list on 28 December
        "glued-to-its-star": ((71.62661, 15.47204), lambda p: (glued(p, apart), glued(p, 1))),
        "hot-as-its-star": ((20.16601, -86.97997), lambda p: (hot(p, heat[0], 6248), hot(p, heat[1], 6248))),
        "lights-out": ((149.99181, -16.15979), lambda p: (light(p, 0.0003), light(p, 0.34))),  # the list, and what the star and the year give
        "round-or-stretched": ((226.94583, 8.87972), lambda p: (path(p, shape[0]), path(p, shape[1]))),
        "heavier-than-jupiter": ((271.18333, -29.74389), lambda p: (heavier(p, weight[0]), heavier(p, weight[1] / daily.JUPITER))),
        "pushed-far-away": ((280.69535, 59.82706), lambda p: (far(p, away[0] * LIGHT_YEARS), far(p, away[1] * LIGHT_YEARS))),  # beside the star, so that there is only one
    }


def main() -> None:
    for name, (place, draw) in pairs().items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        photo = daily.sky(*place, wide=0.1, size=(SIDE, SIDE))
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        for when, picture in zip(("before", "after"), draw(photo)):
            body = scenes.webp(picture, MOST)
            (folder / f"{when}.webp").write_bytes(body)
            print(name, when, picture.size, len(body))


if __name__ == "__main__":
    main()
