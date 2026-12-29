"""The drawings of the daily story. Everything is drawn over a real photo of the sky around the star, and every size is to scale.

Each function returns a picture of 960 by 600. `world` is the value drawn as the real thing and `ghost` the other one, a dashed ring.
There are no words in the pictures: the page has two languages.
"""

import functools
import io
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 960, 600
LEFT, RIGHT = 228, W - 228  # on a computer the page shows only the middle of a picture: what matters stays between these two
FINE = 2  # everything thin is drawn twice as large and then reduced
GOLD, WHITE = (255, 200, 92), (255, 255, 255)
EARTH = Path(__file__).parents[1] / "daily" / "earth.webp"
SUN = np.array([-0.62, -0.42, 0.66])  # where the light comes from: left, above, in front


def webp(picture: Image.Image, most: int = 118_000) -> bytes:
    for quality in (86, 78, 70, 60, 50, 38, 25):
        out = io.BytesIO()
        picture.convert("RGB").save(out, "WEBP", quality=quality, method=6)
        if out.tell() <= most:
            return out.getvalue()
    raise ValueError("the picture does not fit in 120 kB")


def night(photo: Image.Image, light: float = 0.8, size: tuple[int, int] = (W, H)) -> Image.Image:
    """The real sky, a little darker, so that the drawing stands out."""
    sky = np.asarray(photo.convert("RGB").resize(size, Image.LANCZOS), dtype=float)
    light = min(light, 22 / max(1, sky.mean()))  # toward the middle of the Milky Way the stars would hide the drawing
    sky = sky * light + np.array([5, 8, 18])
    return Image.fromarray(sky.clip(0, 255).astype("uint8"))


# ---------------------------------------------------------------- worlds


def noise(name: str, w: int, h: int, stretch: float = 1.0) -> np.ndarray:
    """Soft random spots from 0 to 1, always the same for the same name. `stretch` turns them into bands."""
    dice = np.random.default_rng(zlib.crc32(name.encode()))
    total = np.zeros((h, w))
    for k in range(2, 7):
        rows, columns = 2**k, max(2, int(2 ** (k + 1) / stretch))
        spots = dice.random((rows, columns)).astype("float32")
        spots = np.concatenate([spots, spots[:, :1]], axis=1)  # the two edges of the map meet
        total += np.asarray(Image.fromarray(spots).resize((w, h), Image.BICUBIC)) / 1.7**k
    return (total - total.min()) / np.ptp(total)


def blend(colors: list[tuple], x: np.ndarray) -> np.ndarray:
    at = np.linspace(0, 1, len(colors))
    return np.stack([np.interp(x, at, [c[i] for c in colors]) for i in range(3)], axis=-1)


@functools.cache
def earth_map() -> np.ndarray:
    return np.asarray(Image.open(EARTH).convert("RGB"), dtype=float)


# What a world of that temperature could look like. It is a drawing: nobody has seen the surface of these planets.
LOOKS = [
    (0, [(150, 190, 225), (225, 240, 250), (255, 255, 255)], 0),  # frozen
    (273, [(140, 92, 60), (205, 160, 110), (238, 214, 170)], 0),  # dry and warm, up to boiling water
    (373, [(92, 40, 26), (176, 84, 44), (232, 150, 84)], 0),  # hotter than boiling water
    (650, [(40, 14, 12), (120, 26, 16), (255, 96, 24)], 0.45),  # rock begins to glow
    (1300, [(120, 14, 6), (222, 56, 10), (255, 150, 36)], 0.8),
    (2300, [(226, 84, 10), (255, 158, 44), (255, 226, 130)], 1),
    (3900, [(255, 206, 110), (255, 238, 180), (255, 255, 240)], 1),
    (5600, [(255, 240, 200), (255, 252, 240), (255, 255, 255)], 1),
]


def look_of(kelvin: float) -> int:
    """Which of the looks above. Two temperatures with the same one cannot be told apart."""
    return max(i for i, (k, _, _) in enumerate(LOOKS) if kelvin >= k)


def surface(name: str, kelvin: float | None, gas: bool) -> tuple[np.ndarray, float]:
    """(map of colours, how much of the light is its own)."""
    if name == "Earth":
        return earth_map(), 0
    if name == "marble":  # an Earth too small to show its continents
        return np.full((36, 72, 3), (96.0, 168.0, 255.0)), 0.35
    if name == "star" and kelvin and kelvin < 1300:  # a star this cold would give no light at all
        return blend([(12, 9, 9), (34, 24, 22), (58, 42, 36)], noise(name, 720, 360)), 0
    if kelvin is not None:
        _, colors, own = LOOKS[look_of(kelvin)]
        return blend(colors, noise(name, 720, 360, 3 if gas else 1)), own
    choices = [
        [(66, 88, 140), (120, 152, 196), (206, 222, 236)],
        [(112, 72, 58), (190, 138, 100), (240, 214, 180)],
        [(58, 104, 110), (126, 170, 166), (222, 232, 214)],
    ]
    return blend(choices[zlib.crc32(name.encode()) % 3], noise(name, 720, 360, 7 if gas else 1)), 0


def globe(name: str, size: int, kelvin: float | None = None, gas: bool = True) -> Image.Image:
    """One world, lit from the left, on a transparent square."""
    n = max(4, size) * (FINE if size < 500 else 1)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r2 = x**2 + y**2
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    colors, own = surface(name, kelvin, gas)
    h, w = colors.shape[:2]
    tilt = 0.35
    up, across = y * np.cos(tilt) - x * np.sin(tilt), x * np.cos(tilt) + y * np.sin(tilt)
    row = ((np.arcsin(np.clip(up, -1, 1)) / np.pi + 0.5) * (h - 1)).astype(int)
    column = ((np.arctan2(across, z) / (2 * np.pi) + (0.56 if name == "Earth" else 0.5)) * w).astype(int) % w
    light = np.clip(x * SUN[0] + y * SUN[1] + z * SUN[2], 0, 1) ** 0.8
    light = own * (0.55 + 0.45 * z) + (1 - own) * (0.05 + 1.15 * light)
    rgb = (colors[row, column] * light[..., None]).clip(0, 255)
    alpha = np.clip((1 - np.sqrt(r2)) * n / 2, 0, 1) * 255
    return Image.fromarray(np.dstack([rgb, alpha]).astype("uint8"), "RGBA").resize((max(4, size),) * 2, Image.LANCZOS)


def glow(picture: Image.Image, x: float, y: float, radius: float, color: tuple, strength: float = 1.0) -> Image.Image:
    yy, xx = np.mgrid[0 : picture.height, 0 : picture.width]
    fall = np.exp(-((np.hypot(xx - x, yy - y) / radius) ** 1.3)) * strength
    base = np.asarray(picture.convert("RGB"), dtype=float)
    return Image.fromarray((base + fall[..., None] * np.array(color)).clip(0, 255).astype("uint8"))


def put(picture: Image.Image, thing: Image.Image, x: float, y: float) -> None:
    picture.paste(thing, (round(x - thing.width / 2), round(y - thing.height / 2)), thing)


def ellipse(cx: float, cy: float, a: float, b: float, n: int = 720) -> np.ndarray:
    t = np.linspace(0, 2 * np.pi, n + 1)
    return np.stack([cx + a * np.cos(t), cy + b * np.sin(t)], axis=1)


def line(picture: Image.Image, points: np.ndarray, color: tuple, width: float, dashed: float = 0) -> Image.Image:
    """A smooth line. `dashed` is the length of a dash, in pixels of the final picture."""
    over = Image.new("RGBA", (picture.width * FINE, picture.height * FINE), (*color[:3], 0))
    pen = ImageDraw.Draw(over)
    p = points * FINE
    if dashed:
        far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        dashes = max(8, round(far[-1] / (dashed * FINE * 1.8)))
        for k in range(dashes):
            s = np.linspace((k + 0.0) / dashes, (k + 0.56) / dashes, 12) * far[-1]
            pen.line([(np.interp(v, far, p[:, 0]), np.interp(v, far, p[:, 1])) for v in s], fill=(*color[:3], 255), width=round(width * FINE))
    else:
        pen.line([tuple(q) for q in p], fill=(*color[:3], 255), width=round(width * FINE), joint="curve")
    return Image.alpha_composite(picture.convert("RGBA"), over.resize(picture.size, Image.LANCZOS)).convert("RGB")


# ---------------------------------------------------------------- the seven kinds of picture


def size(photo, name: str, values: tuple[float, float], world: float, ghost: float | None = None, kelvin=None) -> Image.Image:
    """How wide the planet is, beside the Earth. `values` are the two sizes of the story, in Earths: they fix the scale."""
    small, big = min(values), max(values)
    earth = max(min(400 / big, 170 / max(small, 1)), min(64 / small, 170))  # pixels for one Earth
    picture = night(photo)
    r, far = max(earth / 2, 22), big * earth / 2
    home = np.array([LEFT + 8 + r, H - 44 - r])  # the Earth, below on the left
    x, y = home + np.array([0.8, -0.6]) * (far + r + 18)
    spare = max(0, min(RIGHT - x - far, y - far - 30)) / 2
    home, x, y = home + np.array([spare, -spare]), x + spare, y - spare
    put(picture, globe(name, round(world * earth), kelvin, gas=max(values) > 2), x, y)
    put(picture, globe("Earth", round(earth)), *home)
    if earth < 24:  # a dot this small would be lost among the stars
        picture = ring(picture, *home, 22, WHITE, width=2)
    if ghost:
        r = ghost * earth / 2 + (4 if ghost > world else 0)
        picture = line(picture, ellipse(x, y, r, r), GOLD, 4, 16)
    return picture


def mass(photo, name: str, values: tuple[float, float], world: float, ghost: float | None = None) -> Image.Image:
    """How heavy the planet is, as a heap of Earths. The golden ones are the other number."""
    most = max(values)
    step = min(110.0, (W * H / 0.9 / most) ** 0.5)
    ball = globe("Earth" if step > 60 else "marble", max(6, round(step * 1.06)))
    gold = Image.composite(Image.new("RGBA", ball.size, (*GOLD, 255)), ball, Image.new("L", ball.size, 150))
    gold.putalpha(ball.getchannel("A"))
    y, x = np.mgrid[0 : int(H / step / 0.87) + 2, 0 : int(W / step) + 2].astype(float)
    x = (x + 0.5 * (y % 2)).ravel() * step
    y = y.ravel() * step * 0.87
    order = np.argsort(np.hypot((x - W / 2) / 1.6, y - H / 2))  # the heap grows from the middle
    n, marked = max(1, round(world)), round(ghost) if ghost and ghost < world else 0
    picture = night(photo, 0.55)
    if n < most / 2:
        picture = glow(picture, W / 2, H / 2, step * n**0.5 * 0.9 + 60, (70, 130, 220), 0.7)
    for k in order[:n][::-1]:
        put(picture, ball, x[k], y[k])
    for k in order[:marked]:
        put(picture, gold, x[k], y[k])
    if ghost and ghost > world:
        k = order[: round(ghost)]
        picture = line(picture, ellipse(W / 2, H / 2, np.ptp(x[k]) / 2 + step / 2, np.ptp(y[k]) / 2 + step / 2), GOLD, 4, 16)
    return picture


def heat(photo, name: str, world: float, ghost: float | None = None, star: bool = False) -> Image.Image:
    """The colour of a world of that temperature. With a ghost, the right half is the other number."""
    d, x, y = 440, W / 2, H / 2
    label = "star" if star else name

    def one(kelvin):
        picture = night(photo)
        if kelvin >= 1300:
            picture = glow(picture, x, y, 190 + kelvin / 30, blend([(255, 60, 10), (255, 150, 60), (255, 240, 210)], np.array(min(1, kelvin / 6000))), 0.85)
        put(picture, globe(label, d, kelvin, gas=not star and kelvin > 650), x, y)
        return picture

    picture = one(world)
    if ghost:
        picture.paste(one(ghost).crop((W // 2, 0, W, H)), (W // 2, 0))
        picture = line(picture, np.array([[W / 2, 30], [W / 2, H - 30]]), GOLD, 4, 16)
    return picture


def orbit(photo, name: str, values: tuple[float, float], world: float, ghost: float | None = None, star: float | None = None) -> Image.Image:
    """The path around the star, seen from the side and above. `star` is the radius of the star in the same unit, when known."""
    unit, flat = 236 / max(values), 0.72
    picture = night(photo)
    cx, cy = W / 2, H / 2
    if ghost:
        picture = line(picture, ellipse(cx, cy, ghost * unit, ghost * unit * flat), GOLD, 4, 16)
    picture = line(picture, ellipse(cx, cy, world * unit, world * unit * flat), WHITE, 4)
    s = max(7, (star or 0) * unit)
    picture = glow(picture, cx, cy, s * 1.9 + 10, (255, 190, 110), 0.9)
    put(picture, globe("star", round(s * 2), 4200), cx, cy)
    t = 0.62
    put(picture, globe(name, 46), cx + world * unit * np.cos(t), cy + world * unit * flat * np.sin(t))
    return picture


def shape(photo, name: str, values: tuple[float, float], world: float, ghost: float | None = None) -> Image.Image:
    """Round or stretched: the path of the planet with the star in its place, off the middle."""
    a = min(236, (RIGHT - LEFT - 20) / (2 + max(values)))
    cx, cy = W / 2 - a * max(values) / 2, H / 2  # the star never moves: the path does
    picture = night(photo)

    def path(e):
        return ellipse(cx + a * e, cy, a, a * (1 - e**2) ** 0.5)

    if ghost is not None:
        picture = line(picture, path(ghost), GOLD, 4, 16)
    picture = line(picture, path(world), WHITE, 5)
    picture = glow(picture, cx, cy, 50, (255, 190, 110), 1)
    put(picture, globe("star", 40, 4200), cx, cy)
    put(picture, globe(name, 54), *path(world)[80])
    return picture


def walk(photo, name: str, far: float, world: float, ghost: float | None = None) -> Image.Image:
    """How far the star goes in some time, in widths of the Earth. `far` is the longest way of the story."""
    x0, y = LEFT + 20, 400
    earth = min(170, (RIGHT - 34 - x0) / max(world, ghost or 0, far))
    picture = night(photo)
    put(picture, globe("Earth", round(earth)), x0 + earth / 2, 190)
    if ghost:
        end = x0 + ghost * earth
        picture = line(picture, np.array([[x0, y + 62], [end, y + 62]]), GOLD, 5, 16)
        picture = line(picture, np.array([[end, y + 36], [end, y + 88]]), GOLD, 5)
    end = x0 + world * earth
    if end - x0 > 12:  # the light it leaves behind, brighter near the star
        yy, xx = np.mgrid[0:H, 0:W]
        trail = np.clip((xx - x0) / (end - x0), 0, 1) * (xx <= end) * np.exp(-(((yy - y) / 15) ** 2))
        base = np.asarray(picture, dtype=float) + (trail[..., None] * np.array([255, 190, 110]))
        picture = Image.fromarray(base.clip(0, 255).astype("uint8"))
    picture = line(picture, np.array([[x0, y - 60], [x0, y + 24]]), WHITE, 3, 9)
    picture = glow(picture, end, y, 46, (255, 200, 130), 1)
    put(picture, globe("star", 58, 4200), end, y)
    return picture


def shadow(photo, values: tuple[float, float], world: float, ghost: float | None = None) -> Image.Image:
    """The planet in front of its star, as a share of the star's width."""
    d = min(480, 500 / max(1, max(values)))
    picture = glow(night(photo), W / 2, H / 2, d * 0.75, (255, 170, 80), 0.9)
    put(picture, globe("star", round(d), 4600), W / 2, H / 2)
    x = W / 2 - (d * 0.2 if world < 1 else 0)
    r = d * world / 2
    over = Image.new("L", (W * FINE, H * FINE), 0)
    ImageDraw.Draw(over).ellipse([(x - r) * FINE, (H / 2 - r) * FINE, (x + r) * FINE, (H / 2 + r) * FINE], fill=255)
    picture.paste((6, 7, 14), (0, 0), over.resize((W, H), Image.LANCZOS))
    if ghost:
        r = d * ghost / 2
        picture = line(picture, ellipse(x, H / 2, r, r), GOLD, 4, 14 if r > 60 else 6)
    return picture


def plate(photo: np.ndarray) -> Image.Image:
    """An old glass plate as it looks in the hand: black stars on a light glass. Rows go from south to north."""
    dark, light = np.percentile(photo, [30, 99.7])
    tone = np.clip((photo - dark) / max(1, light - dark), 0, 1) ** 0.8
    glass, ink = np.array([232, 226, 208]), np.array([24, 22, 26])
    rgb = glass + (ink - glass) * tone[::-1, :, None]
    return Image.fromarray(rgb.astype("uint8")).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.6))


def ring(picture: Image.Image, x: float, y: float, r: float, color: tuple = GOLD, dashed: float = 0, width: float = 4) -> Image.Image:
    return line(picture, ellipse(x, y, r, r), color, width, dashed)
