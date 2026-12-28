"""Looks for the candidate in two deep photos taken 178 seconds apart, on 30 January 2020, with the Dark Energy Camera in Chile.

    uv run --group build python -m asteroids.chile fetch   # two files, 334 MB each
    uv run --group build python -m asteroids.chile gate    # known asteroids only, away from the line. Used to try the program out
    uv run --group build python -m asteroids.chile look    # the line, the fakes, the wrong lines and the wrong way
    uv run --group build python -m asteroids.chile second  # the same, from the other dot of December

The rule is in hunts/third-night.md. Stars stay, asteroids move by about two pixels between the two photos.
"""

import json
import sys
import urllib.request
import warnings

import numpy as np

from . import fetch
from .adopt import offsets, shifted
from .orbit import CANDIDATE
from .third_night import DECEMBER, NEAR, RED, SECOND, SEED, SHOTS, bright, cloud, ours, places

# ---- Fixed before any of the two photos was downloaded ----
FILES = ["db3be0cbab3d543c8963430d1afa9cf7", "031f26079e287457c1601686e9ab00f9"]
SIGNAL = 5.0  # in each photo
MOVE, SURE = 0.3, 4.0  # arcseconds from the motion of the orbit, on each axis, and how many times its own error the motion must be
MAG, SAME = 0.7, 0.5  # magnitudes, from the orbit and between the photos
KNOWN = 5.0  # arcseconds
LOST = 60.0  # arcseconds. Added after the look: without a ceiling, a lost asteroid with an error of 85 degrees "explained" any dot
ORBITS, FAKES = 3000, 60
WRONG = [k * d for d in np.linspace(30, 330, 10) for k in (-1, 1)]  # arcseconds north, for the 20 wrong lines
AWAY = 60.0  # arcseconds from the line, for the trials
# -----------------------------------------------------------

FOLDER = fetch.CACHE / "chile"
ZERO, PIXEL = 31.03, 0.2626


def download() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        path = FOLDER / f"{name}.fits.fz"
        if not path.exists():
            ask = urllib.request.Request(f"https://astroarchive.noirlab.edu/api/retrieve/{name}/", headers={"User-Agent": "python"})
            part = path.with_suffix(".part")
            with urllib.request.urlopen(ask, timeout=300) as answer, part.open("wb") as out:
                while block := answer.read(1 << 20):
                    out.write(block)
            part.replace(path)
        print(path.name, round(path.stat().st_size / 1e6), "MB", flush=True)


class Chip:
    """The same chip in both photos, with its dots measured: place, brightness and signal."""

    def __init__(self, hdus, name):
        from astropy.wcs import WCS

        self.name, self.data, self.wcs, self.noise, self.soft = name, [], [], [], []
        for f in hdus:
            h = f[name]
            a = np.asarray(h.data, "f4")
            self.wcs.append(WCS(h.header))
            bad = ~np.isfinite(a)
            tall, wide = a.shape
            box = a[: tall // 64 * 64, : wide // 64 * 64].reshape(tall // 64, 64, wide // 64, 64)
            level = np.nanmedian(box, (1, 3))
            near = lambda n, m: np.clip((np.arange(n) - 31.5) / 64, 0, m - 1)
            y, x = near(tall, level.shape[0]), near(wide, level.shape[1])
            y0, x0 = np.minimum(y.astype(int), level.shape[0] - 2), np.minimum(x.astype(int), level.shape[1] - 2)
            fy, fx = (y - y0)[:, None], (x - x0)[None]
            sky = (level[y0][:, x0] * (1 - fy) + level[y0 + 1][:, x0] * fy) * (1 - fx) + (level[y0][:, x0 + 1] * (1 - fy) + level[y0 + 1][:, x0 + 1] * fy) * fx
            a = np.where(bad, 0, a - sky)
            self.data.append(a.astype("f4"))
            self.zero = float(f[0].header.get("MAGZERO", ZERO))
        self.sigma = float(np.median([h[name].header.get("FWHM", 5.0) for h in hdus])) / 2.355
        for a in self.data:
            self.soften(a)

    def soften(self, a, keep=True):
        r = np.arange(-9, 10)
        k = np.exp(-0.5 * (r / self.sigma) ** 2)
        k = (k / k.sum()).astype("f4")
        for axis in (0, 1):
            p = np.pad(a, [(9, 9) if i == axis else (0, 0) for i in (0, 1)])
            a = sum(w * np.take(p, np.arange(i, i + a.shape[axis]), axis) for i, w in enumerate(k))
        a = a * 4 * np.pi * self.sigma**2  # light of a dot centred on each pixel
        if keep:
            self.soft.append(a)
            self.noise.append(1.4826 * float(np.median(np.abs(a - np.median(a)))))
        return a

    def dots(self, which, x0, x1, y0, y1, soft=None):
        """Every peak in a box: x, y, light, signal."""
        a = self.soft[which] if soft is None else soft
        tall, wide = a.shape
        x0, y0, x1, y1 = max(3, int(x0)), max(3, int(y0)), min(wide - 3, int(x1)), min(tall - 3, int(y1))
        if x1 <= x0 or y1 <= y0:
            return np.zeros((0, 4))
        c = a[y0:y1, x0:x1]
        top = c > SIGNAL * self.noise[which]
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                if i or j:
                    top &= c >= a[y0 + j : y1 + j, x0 + i : x1 + i]
        y, x = np.nonzero(top)
        y, x = y + y0, x + x0
        left, right, down, up, m = a[y, x - 1], a[y, x + 1], a[y - 1, x], a[y + 1, x], a[y, x]
        dx, dy = (0.5 * (p - q) / np.minimum(p + q - 2 * m, -1e-6) for p, q in ((left, right), (down, up)))
        return np.c_[x + np.clip(dx, -0.5, 0.5), y + np.clip(dy, -0.5, 0.5), m, m / self.noise[which]]

    def place(self, which, d):
        return np.stack(self.wcs[which].all_pix2world(d[:, 0], d[:, 1], 0), -1) if len(d) else np.zeros((0, 2))

    def spot(self, which, sky):
        return np.stack(self.wcs[which].all_world2pix(sky[:, 0], sky[:, 1], 0, quiet=True), -1)

    def inside(self, sky, edge=20):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            p = [self.spot(w, sky) for w in (0, 1)]
        tall, wide = self.data[0].shape
        return np.all([(q[:, 0] > edge) & (q[:, 0] < wide - edge) & (q[:, 1] > edge) & (q[:, 1] < tall - edge) for q in p], 0)

    def lined(self, x, y):
        """How far the stars around seem to move between the photos, in arcseconds. A real star does not."""
        a = self.dots(0, x - 500, x + 500, y - 500, y + 500)
        a = a[(a[:, 3] > 30) & (a[:, 3] < 1500)]
        sky = self.place(0, a)
        if len(a) < 8:
            return np.zeros(2), np.inf
        p = self.spot(1, sky)
        b = self.dots(1, p[:, 0].min() - 5, p[:, 0].max() + 5, p[:, 1].min() - 5, p[:, 1].max() + 5)
        b = b[b[:, 3] > 25]
        d = np.hypot(p[:, None, 0] - b[None, :, 0], p[:, None, 1] - b[None, :, 1])
        k = d.argmin(1)
        ok = d.min(1) < 4
        m = offsets(self.place(1, b[k[ok]]), sky[ok])
        middle = np.median(m, 0)
        return middle, float(1.4826 * np.median(np.abs(m - middle)))


def movers(chip, x0, x1, y0, y1, orbit_places, orbit_moves, orbit_mags, soft=(None, None)) -> list[dict]:
    """Dots of the first photo near one of the orbits, that are in the second where the same orbit says."""
    a = chip.dots(0, x0, x1, y0, y1, soft[0])
    if not len(a):
        return []
    sky, found = chip.place(0, a), []
    for k in range(len(a)):
        d = np.hypot(*offsets(orbit_places, sky[k][None]).T)
        close = np.flatnonzero(d < NEAR)
        if not len(close):
            continue
        mag = chip.zero - 2.5 * np.log10(a[k, 2])
        close = close[np.abs(orbit_mags[close] - mag) < MAG]
        if not len(close):
            continue
        p = chip.spot(1, sky[k][None])[0]
        b = chip.dots(1, p[0] - 8, p[0] + 9, p[1] - 8, p[1] + 9, soft[1])
        if not len(b):
            continue
        still, spread = chip.lined(*a[k, :2])
        move = offsets(chip.place(1, b), sky[k][None]) - still
        for j in range(len(b)):
            miss = np.abs(orbit_moves[close] - move[j]).max(1)
            error = chip.sigma * PIXEL * np.hypot(1 / a[k, 3], 1 / b[j, 3])
            other = chip.zero - 2.5 * np.log10(b[j, 2])
            if miss.min() < MOVE and np.hypot(*move[j]) > SURE * np.hypot(error, 0.02) and abs(other - mag) < SAME:
                i = close[np.argmin(np.hypot(d[close] / NEAR, miss / MOVE))]
                found.append({"ra": float(sky[k, 0]), "dec": float(sky[k, 1]), "mag": float(mag), "mag2": float(other), "signal": [float(a[k, 3]), float(b[j, 3])],
                              "move": move[j].round(3).tolist(), "says": orbit_moves[i].round(3).tolist(), "says_mag": float(orbit_mags[i]), "away": float(d[i]),
                              "orbit": int(i), "error": float(error), "stars": round(spread, 3), "chip": chip.name, "x": float(a[k, 0]), "y": float(a[k, 1])})  # fmt: skip
    return found


def chips():
    from astropy.io import fits

    hdus = [fits.open(FOLDER / f"{f}.fits.fz") for f in FILES]
    for h in hdus[0][1:]:
        if h.name in [x.name for x in hdus[1][1:]]:
            yield h.name, hdus


def corners(hdus, name):
    from astropy.wcs import WCS

    h = hdus[0][name].header
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.array(WCS(h).all_pix2world([[0, 0], [h["NAXIS1"], 0], [h["NAXIS1"], h["NAXIS2"]], [0, h["NAXIS2"]]], 0))


def listed() -> list[dict]:
    """Known asteroids at both moments, seen from Chile, with their motion."""
    path = FOLDER / "known.json"
    if not path.exists():
        got = []
        for jd in SHOTS:
            ask = {"-ep": f"{jd:.8f}", "-ra": 92.4, "-dec": 22.05, "-rd": 1.6, "-mime": "text", "-output": "object",
                   "-observer": "W84", "-objFilter": 100, "-filter": 0, "-from": "python"}  # fmt: skip
            text = fetch.get(fetch.SKYBOT, ask).decode("utf8")
            if not text.startswith("# Flag: 1"):
                raise RuntimeError(text[:300])
            rows = {}
            for line in text.splitlines():
                c = [x.strip() for x in line.split("|")]
                if line.startswith("#") or len(c) < 8:
                    continue
                h, d = c[2].split(), c[3].split()
                rows[c[1]] = {"ra": 15 * (int(h[0]) + int(h[1]) / 60 + float(h[2]) / 3600), "dec": int(d[0]) + int(d[1]) / 60 + float(d[2]) / 3600,
                              "V": float(c[5]), "error": float(c[6])}  # fmt: skip
            got.append(rows)
        at = lambda o: np.array([[o["ra"], o["dec"]]])
        out = [{"name": n, **o, "move": offsets(at(got[1][n]), at(o))[0].tolist()} for n, o in got[0].items() if n in got[1]]
        path.write_text(json.dumps(out), "utf8")
    return json.loads(path.read_text("utf8"))


def line(second=False):
    """The 3,000 orbits: place in the first photo, motion to the second and brightness. `second` starts from the other dot of December."""
    path = FOLDER / ("line-second.npz" if second else "line.npz")
    if not path.exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        december, red = (SECOND, (22.5, 23.0)) if second else (DECEMBER, RED)
        size = ours(december, red)[2]
        orbits, chi = cloud(CANDIDATE, december, n=ORBITS)
        print(f"chi squared {chi:.1f}, H in red {size:.1f}")
        p = places(orbits, CANDIDATE.jd, SHOTS, "ctio")
        np.savez(path, orbits=orbits, places=p[:, 0, :2], moves=offsets(p[:, 1, :2], p[:, 0, :2]), mags=size + bright(p[:, 0, 2], p[:, 0, 3], SHOTS[0]))
    d = np.load(path)
    return d["orbits"], d["places"], d["moves"], d["mags"]


def boxes(chip, sky, side=400):
    """Boxes of the chip, `side` pixels wide, that hold some of these places."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p = chip.spot(0, sky)
    tall, wide = chip.data[0].shape
    far = NEAR / PIXEL + 2
    out = {}
    for k in np.flatnonzero((p[:, 0] > -far) & (p[:, 0] < wide + far) & (p[:, 1] > -far) & (p[:, 1] < tall + far)):
        for x in {int((p[k, 0] - far) // side), int((p[k, 0] + far) // side)}:
            for y in {int((p[k, 1] - far) // side), int((p[k, 1] + far) // side)}:
                out.setdefault((x, y), []).append(k)
    return [(x * side, (x + 1) * side, y * side, (y + 1) * side, np.array(v)) for (x, y), v in out.items()]


def sweep(chip, sky, moves, mags) -> list[dict]:
    found = []
    for x0, x1, y0, y1, k in boxes(chip, sky):
        found += movers(chip, x0, x1, y0, y1, sky[k], moves[k], mags[k])
    return found


def gate() -> None:
    """Known asteroids, all of them away from the line."""
    _, sky, _, _ = line()
    good = []
    for name, hdus in chips():
        c = corners(hdus, name)
        some = [o for o in listed() if o["error"] < 1 and 18 < o["V"] < 22.5 and c[:, 0].min() < o["ra"] < c[:, 0].max() and c[:, 1].min() < o["dec"] < c[:, 1].max()]
        some = [o for o in some if np.hypot(*offsets(sky, np.array([[o["ra"], o["dec"]]])).T).min() > AWAY]
        if not some:
            continue
        chip = Chip(hdus, name)
        for o in some:
            here = np.array([[o["ra"], o["dec"]]])
            if not chip.inside(here)[0]:
                continue
            x, y = chip.spot(0, here)[0]
            got = [m for v in (o["V"] - 0.6, o["V"], o["V"] + 0.6) for m in movers(chip, x - 60, x + 60, y - 60, y + 60, here, np.array([o["move"]]), np.array([v]))]
            got = [m for m in got if m["away"] < 2]
            good.append(bool(got))
            print(
                o["name"],
                name,
                o["V"],
                "motion",
                np.round(o["move"], 2),
                *(f"found {m['mag']:.2f} signal {m['signal'][0]:.0f} motion {m['move']} away {m['away']:.2f} stars {m['stars']}" for m in got[:1]),
                flush=True,
            )
    print(f"gate: {sum(good)} of {len(good)}")


def look(second=False) -> None:
    _, sky, moves, mags = line(second)
    g = np.random.default_rng([SEED, 9])
    known_ones, result = listed(), {"line": [], "wrong": [[] for _ in WRONG], "back": [], "fakes": []}
    chosen, inside = g.choice(len(sky), FAKES, replace=False), np.zeros(len(sky), bool)
    for name, hdus in chips():
        c = corners(hdus, name)
        tilt = c[:, 1].min() - 0.1 < sky[:, 1].max() and c[:, 1].max() + 0.1 > sky[:, 1].min() and c[:, 0].min() < sky[:, 0].max() and c[:, 0].max() > sky[:, 0].min()
        if not tilt:
            continue
        chip = Chip(hdus, name)
        here = chip.inside(sky)
        inside |= here
        result["line"] += sweep(chip, sky, moves, mags)
        result["back"] += sweep(chip, sky, -moves, mags)
        for n, up in enumerate(WRONG):
            result["wrong"][n] += sweep(chip, sky + [0, up / 3600], moves, mags)
        for k in chosen:  # one fake at a time, on its own copy of a small box
            if not here[k]:
                continue
            soft, spots = [], []
            for w in (0, 1):
                at = np.stack(shifted(sky[k, 0], sky[k, 1], *(moves[k] * w)))[None]
                x, y = chip.spot(w, at)[0]
                i, j = round(x), round(y)
                a = chip.data[w][max(0, j - 60) : j + 61, max(0, i - 60) : i + 61].copy()
                yy, xx = np.mgrid[: a.shape[0], : a.shape[1]]
                light = 10 ** (0.4 * (chip.zero - mags[k]))
                a += light * np.exp(-((xx - x + max(0, i - 60)) ** 2 + (yy - y + max(0, j - 60)) ** 2) / 2 / chip.sigma**2) / (2 * np.pi * chip.sigma**2)
                full = chip.soft[w].copy()
                s = chip.soften(a, keep=False)
                full[max(0, j - 60) + 12 : max(0, j - 60) + s.shape[0] - 12, max(0, i - 60) + 12 : max(0, i - 60) + s.shape[1] - 12] = s[12:-12, 12:-12]
                soft.append(full)
                spots.append((x, y))
            x, y = spots[0]
            got = movers(chip, x - 4, x + 5, y - 4, y + 5, sky[k : k + 1], moves[k : k + 1], mags[k : k + 1], soft)
            result["fakes"].append([float(mags[k]), bool([m for m in got if m["away"] < 1])])
        print(
            name,
            f"sigma {chip.sigma:.1f} pixels, limit {chip.zero - 2.5 * np.log10(SIGNAL * chip.noise[0]):.1f}",
            len(result["line"]),
            "on the line,",
            sum(map(len, result["wrong"])),
            "on the wrong ones,",
            len(result["back"]),
            "the wrong way",
            flush=True,
        )
    for m in [*result["line"], *(m for w in result["wrong"] for m in w), *result["back"]]:
        d = [(np.hypot(*offsets(np.array([[o["ra"], o["dec"]]]), np.array([[m["ra"], m["dec"]]]))[0]), o) for o in known_ones]
        near = [o["name"] for far, o in d if far < max(KNOWN, min(3 * o["error"], LOST)) and np.abs(np.array(o["move"]) - m["move"]).max() < MOVE]
        m["known"] = near[0] if near else None
    result["inside"] = float(inside.mean())
    (FOLDER / ("result-second.json" if second else "result.json")).write_text(json.dumps(result, indent=1), "utf8")
    free = [m for m in result["line"] if not m["known"]]
    print(f"{inside.mean():.0%} of the orbits are inside a chip; fakes back: {sum(f[1] for f in result['fakes'])} of {len(result['fakes'])}")
    print("on the line:", len(result["line"]), "of which known", len(result["line"]) - len(free))
    print("wrong lines, unknown dots in each:", [sum(not m["known"] for m in w) for w in result["wrong"]], "known:", sum(bool(m["known"]) for w in result["wrong"] for m in w))
    print("the wrong way:", len(result["back"]))
    for m in result["line"]:
        print(m)


if __name__ == "__main__":
    {"fetch": download, "gate": gate, "look": look, "second": lambda: look(second=True)}[sys.argv[1]]()
