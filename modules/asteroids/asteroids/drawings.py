"""The pictures of the daily story, 960 by 600. There are no words in them: the page has two languages."""

import io
import math
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 960, 600
MIDDLE, MIDDLE_NOW = 500, 640  # on a wide screen the page cuts the sides, more in the two older pictures: what matters stays in here
FINE = 2  # thin things are drawn twice as large and then made small
ROCK, EARTH, WHITE = (255, 176, 66), (92, 170, 255), (235, 240, 255)
FLAT = 0.5  # the sine of how high above the paths of the planets we look from
PLANETS = (0.387, 0.723, 1.0, 1.524, 5.203, 9.54, 19.2, 30.1)  # mean distances to the Sun


def webp(picture: Image.Image, most: int = 118_000) -> bytes:
    for quality in (86, 78, 70, 60, 50, 38, 25):
        out = io.BytesIO()
        picture.convert("RGB").save(out, "WEBP", quality=quality, method=6)
        if out.tell() <= most:
            return out.getvalue()
    raise ValueError("the picture does not fit in 120 kB")


def plate(pixels: np.ndarray) -> Image.Image:
    """A glass plate as it looks in the hand: black stars on light glass. The rows go from south to north."""
    dark, light = np.percentile(pixels, [30, 99.8])
    tone = np.clip((pixels - dark) / max(1, light - dark), 0, 1) ** 0.75
    glass, ink = np.array([232, 226, 208]), np.array([24, 22, 26])
    rgb = glass + (ink - glass) * tone[::-1, :, None]
    return Image.fromarray(rgb.astype("uint8")).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.5))


def glow(picture: Image.Image, x: float, y: float, radius: float, color: tuple, strength: float = 1.0) -> Image.Image:
    yy, xx = np.mgrid[0:H, 0:W]
    fall = np.exp(-((np.hypot(xx - x, yy - y) / radius) ** 1.3)) * strength
    base = np.asarray(picture.convert("RGB"), dtype=float)
    return Image.fromarray((base + fall[..., None] * np.array(color)).clip(0, 255).astype("uint8"))


def over(picture: Image.Image, draw) -> Image.Image:
    """Draws on a layer twice as large, for clean edges."""
    layer = Image.new("RGBA", (W * FINE, H * FINE), (0, 0, 0, 0))
    draw(ImageDraw.Draw(layer))
    return Image.alpha_composite(picture.convert("RGBA"), layer.resize((W, H), Image.LANCZOS)).convert("RGB")


def dot(pen: ImageDraw.ImageDraw, x: float, y: float, r: float, color: tuple) -> None:
    pen.ellipse([(x - r) * FINE, (y - r) * FINE, (x + r) * FINE, (y + r) * FINE], fill=color)


def path(sky: Image.Image, places: np.ndarray) -> Image.Image:
    """The rock walking over a real photo of the sky: one dot for each moment, the last one the brightest."""
    a = np.asarray(sky.convert("RGB").resize((W, H), Image.LANCZOS), dtype=float)
    a = a * min(0.9, 34 / max(1.0, a.mean())) + np.array([4, 6, 16])
    picture = Image.fromarray(a.clip(0, 255).astype("uint8"))
    n = len(places)

    def draw(pen):
        pen.line([(x * FINE, y * FINE) for x, y in places], fill=(*ROCK, 120), width=3 * FINE)
        for k, (x, y) in enumerate(places):
            dot(pen, x, y, 6 + 6 * k / (n - 1), (*ROCK, 130 + round(125 * k / (n - 1))))

    picture = over(picture, draw)
    x, y = places[-1]
    picture = glow(picture, x, y, 26, ROCK, 0.8)
    return over(picture, lambda pen: dot(pen, x, y, 9, (255, 246, 225, 255)))


def ellipse(a: float, e: float, i: float, node: float, peri: float, n: int = 720) -> np.ndarray:
    """A whole orbit around the Sun, in astronomical units. The angles are in degrees."""
    t = np.linspace(0, 2 * np.pi, n + 1)
    x, y = a * (np.cos(t) - e), a * math.sqrt(1 - e * e) * np.sin(t)
    i, node, peri = np.radians([i, node, peri])
    u, v = x * np.cos(peri) - y * np.sin(peri), x * np.sin(peri) + y * np.cos(peri)
    return np.stack([u * np.cos(node) - v * np.cos(i) * np.sin(node), u * np.sin(node) + v * np.cos(i) * np.cos(node), v * np.sin(i)], 1)


def seen(points: np.ndarray, unit: float) -> np.ndarray:
    """From above, and a little from the side: pixels."""
    p = np.atleast_2d(points)
    return np.stack([W / 2 + p[:, 0] * unit, H / 2 - (p[:, 1] * FLAT + p[:, 2] * math.sqrt(1 - FLAT**2)) * unit], 1)


def today(name: str, orbit: np.ndarray, rock: np.ndarray, earth: np.ndarray) -> Image.Image:
    """The Solar System on that day: the Sun, the paths of the planets, us in blue and the rock in orange. Paths to scale, bodies not."""
    whole = np.vstack([orbit, ellipse(1, 0, 0, 0, 0), rock, earth])
    unit = 1.0
    at = seen(whole, unit) - [W / 2, H / 2]
    unit = min((MIDDLE_NOW / 2) / np.abs(at[:, 0]).max(), (H / 2 - 45) / np.abs(at[:, 1]).max())
    dice = np.random.default_rng(zlib.crc32(name.encode()))
    picture = Image.new("RGB", (W, H), (7, 9, 22))
    stars = [(dice.uniform(0, W), dice.uniform(0, H), dice.uniform(0.5, 1.4), int(dice.uniform(50, 170))) for _ in range(230)]
    picture = over(picture, lambda pen: [dot(pen, x, y, r, (200, 210, 255, light)) for x, y, r, light in stars])
    picture = glow(picture, W / 2, H / 2, 70, (255, 176, 80), 0.8)

    def paths(pen):
        for far in PLANETS:
            if far * unit > 16:  # closer than this it is lost in the light of the Sun
                line = seen(ellipse(far, 0, 0, 0, 0), unit) * FINE
                pen.line([tuple(p) for p in line], fill=(*EARTH, 210) if far == 1 else (150, 165, 210, 70), width=(4 if far == 1 else 3) * FINE)
        pen.line([tuple(p) for p in seen(orbit, unit) * FINE], fill=(*ROCK, 230), width=4 * FINE)

    picture = over(picture, paths)
    (rx, ry), (ex, ey) = seen(rock, unit)[0], seen(earth, unit)[0]
    picture = glow(glow(picture, rx, ry, 30, ROCK, 0.9), ex, ey, 22, EARTH, 0.8)

    def bodies(pen):
        dot(pen, W / 2, H / 2, 13, (255, 236, 190, 255))
        dot(pen, ex, ey, 12, (150, 205, 255, 255))
        dot(pen, rx, ry, 15, (255, 214, 150, 255))

    return over(picture, bodies)


def ring(picture: Image.Image, x: float, y: float, r: float, color: tuple = (214, 96, 20)) -> Image.Image:
    return over(picture, lambda pen: pen.ellipse([(x - r) * FINE, (y - r) * FINE, (x + r) * FINE, (y + r) * FINE], outline=(*color, 255), width=5 * FINE))


def portrait(photo: Image.Image, about: tuple, cell: tuple | None = None) -> Image.Image:
    """A picture taken from close by. `about` is where the subject is, in pixels: it goes whole to the middle.
    `cell` is the piece to use, when many pictures come in one."""
    photo = photo.convert("RGB")
    x0, y0, x1, y1 = about
    if cell:
        photo, x0, y0, x1, y1 = photo.crop(cell), x0 - cell[0], y0 - cell[1], x1 - cell[0], y1 - cell[1]
    unit = min(MIDDLE / (x1 - x0), 0.95 * H / (y1 - y0))

    def place(size, centre, frame):  # inside the photo if it is large enough, else on black
        return min(0, max(frame - size, frame / 2 - centre)) if size >= frame else (frame - size) / 2 if cell else frame / 2 - centre

    big = photo.resize((round(photo.width * unit), round(photo.height * unit)), Image.LANCZOS)
    picture = Image.new("RGB", (W, H), (0, 0, 0))
    picture.paste(big, (round(place(big.width, (x0 + x1) / 2 * unit, W)), round(place(big.height, (y0 + y1) / 2 * unit, H))))
    return picture
