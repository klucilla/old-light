"""One orbit through both nights, and where it says the dot must be on other nights.

    uv run --group build python -m asteroids.third_night check   # the same forecast for known asteroids. No photo is opened
    uv run --group build python -m asteroids.third_night look    # adds up the photos of 18 December 2019

The rule is in hunts/third-night.md.
"""

import csv
import io
import json
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import adopt
from .adopt import BAD, COLOUR, Cut, cut, horizons, offsets, patient, together
from .orbit import CANDIDATE, Dot, axes, elements, observer
from .orbit import look as seen_from

# ---- Fixed before any of these photos was opened ----
DECEMBER = Dot(2458836.820909, 100.86145, 22.13893, -30.16, 1.24)  # what the search of 19 December 2019 found
SECOND = Dot(2458836.820909, 100.65053, 22.13511, -29.65, 1.27)  # the other dot of that search
RED = (22.5, 22.8)  # magnitude in the red filter in January and in December
FIELD, CCD, QUADRANT, NIGHT = 564, 15, 2, 2458835.5  # 18 December 2019
SIDE = 800  # arcseconds of each cut
NORTH = [k * d for d in range(20, 260, 10) for k in (-1, 1)]  # arcseconds north, for the 48 empty places
SAMPLES, SEED = 300, 1803
SHOTS = [2458878.62532407, 2458878.62738426]  # middle of the two photos of the Dark Energy Camera, 30 January 2020
NEAR = 12.0  # arcseconds, from the line
# ------------------------------------------------------


def state(p, jd):
    """Place and speed in space from RA, Dec, speed east and north, distance and approach."""
    o, ov = observer(np.array([jd]))
    p = np.atleast_2d(p)
    to, e, n = axes(p[:, 0], p[:, 1])
    turn = (p[:, 2:3] * e + p[:, 3:4] * n) * 24 / 206264.80625
    return o + p[:, 4:5] * to, ov + p[:, 5:6] * to + p[:, 4:5] * turn, jd - p[:, 4] / 173.144632674


def places(p, jd0, times, place="palomar"):
    """RA, Dec, distance from here and from the Sun, for each orbit at each time."""
    r, v, t0 = state(p, jd0)
    return np.stack([np.stack(seen_from(r, v, t0, t, place), -1) for t in times], 1)


def fit(first: Dot, second: Dot):
    """The orbit that agrees best with two dots, its errors, and how well it agrees (chi squared, 2 degrees of freedom)."""

    def miss(p):
        out = places(p, first.jd, [second.jd - 1 / 24, second.jd, second.jd + 1 / 24])
        d = offsets(out[:, 1, :2], np.array([[second.ra, second.dec]]))
        speed = offsets(out[:, 2, :2], out[:, 0, :2]) / 2
        c = np.cos(np.radians(first.dec))
        return np.c_[(p[:, 0] - first.ra) * 3600 * c / first.place_error, (p[:, 1] - first.dec) * 3600 / first.place_error,
                     (p[:, 2] - first.east) / first.speed_error, (p[:, 3] - first.north) / first.speed_error,
                     d / second.place_error, (speed - [second.east, second.north]) / second.speed_error]  # fmt: skip

    step = np.array([1e-5, 1e-5, 0.01, 0.01, 1e-4, 1e-6])
    best = None
    for far, closing in ((f, c) for f in (0.8, 1.2, 1.6, 2.0, 2.5, 3.0) for c in (-0.006, 0.0, 0.006, 0.012)):  # so as not to stop at a wrong one
        p, push = np.array([first.ra, first.dec, first.east, first.north, far, closing]), 1e-2
        old = (miss(p[None])[0] ** 2).sum()
        for _ in range(200):
            m = miss(np.vstack([p, p + np.diag(step)]))
            J = ((m[1:] - m[0]) / step[:, None]).T
            A = J.T @ J
            q = p - np.linalg.solve(A + push * np.diag(np.diag(A)), J.T @ m[0])
            new = (miss(q[None])[0] ** 2).sum() if 0.2 < q[4] < 6 else np.inf
            if new < old:
                done, p, old, push = old - new < 1e-9, q, new, push / 5
                if done:
                    break
            else:
                push *= 5
        if best is None or old < best[1]:
            best = p, old, np.linalg.inv(J.T @ J)
    return best


def cloud(first: Dot, second: Dot, n=SAMPLES):
    """Orbits drawn from the errors of the fit. The first is the best one."""
    p, chi, errors = fit(first, second)
    draw = np.random.default_rng(SEED).multivariate_normal(np.zeros(6), errors, 20 * n, method="svd") + p
    r, v, _ = state(draw, first.jd)
    a, e, _ = elements(r, v)
    ok = np.isfinite(a) & (a > 1.5) & (a < 5.5) & (e < 0.6) & (draw[:, 4] > 0.3)
    return np.vstack([p, draw[ok][: n - 1]]), chi


def bright(far, sun, jd):
    """How much fainter than at one au from both, with the usual dimming away from the point opposite to the Sun."""
    here = np.linalg.norm(observer(np.atleast_1d(jd))[0], axis=-1)
    angle = np.arccos(np.clip((far**2 + sun**2 - here**2) / (2 * far * sun), -1, 1))
    t = np.tan(angle / 2)
    return 5 * np.log10(far * sun) - 2.5 * np.log10(0.85 * np.exp(-3.33 * t**0.63) + 0.15 * np.exp(-1.87 * t**1.22))


def palomar() -> list[dict]:
    """The usable photos that ZTF took of the place on 18 December 2019, from the archive's own list."""
    file = adopt.WORK / "palomar.json"
    if not file.exists():
        columns = ("field", "rcid", "ccdid", "qid", "filtercode", "imgtypecode", "obsjd", "exptime", "seeing", "maglimit", "infobits", "filefracday")
        where = f"field={FIELD} AND ccdid={CCD} AND qid={QUADRANT} AND obsjd BETWEEN {NIGHT} AND {NIGHT + 1} AND infobits<{BAD} AND filtercode='zr'"
        url = f"{adopt.IBE}/search/ztf/products/sci?" + urllib.parse.urlencode({"WHERE": where, "COLUMNS": ",".join(columns), "ct": "csv"})
        rows = list(csv.DictReader(io.StringIO(patient(url).decode("utf8"))))
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(sorted(rows, key=lambda r: r["filefracday"])), "utf8")
    return json.loads(file.read_text("utf8"))


def ours(december: Dot = DECEMBER, red=RED):
    orbits, chi = cloud(CANDIDATE, december)
    far = places(orbits[:1], CANDIDATE.jd, [CANDIDATE.jd, december.jd])[0]
    size = float(np.mean([m - bright(f[2], f[3], jd)[0] for m, f, jd in zip(red, far, (CANDIDATE.jd, december.jd))]))
    return orbits, chi, size


def check(name: str) -> bool:
    """The same forecast for an asteroid JPL knows well: two dots with errors like ours, then JPL's place on 30 January against our line."""
    g = np.random.default_rng([SEED, sum(map(ord, name))])
    who = f"'DES={name};'"
    dots = []
    for like in (CANDIDATE, DECEMBER):
        h = horizons([like.jd - 1 / 24, like.jd, like.jd + 1 / 24], COMMAND=who)
        speed = offsets(h[2, :2], h[0, :2]) / 2 + g.normal(0, like.speed_error, 2)
        d = g.normal(0, like.place_error, 2) / 3600
        dots.append(Dot(like.jd, h[1, 0] + d[0] / np.cos(np.radians(h[1, 1])), h[1, 1] + d[1], *speed))
    orbits, chi = cloud(*dots, n=3000)
    line = places(orbits, dots[0].jd, SHOTS)
    move = offsets(line[:, 1, :2], line[:, 0, :2])
    true = horizons(SHOTS, COMMAND=who)[:, :2]  # both seen from Palomar, because this only tests the orbit
    away = offsets(line[:, 0, :2], true[0][None])
    k = int(np.argmin(np.hypot(*away.T)))
    print(f"{name}: chi squared {chi:.1f}; JPL's place is {np.hypot(*away[0]):.0f} arcseconds from the best orbit and {np.hypot(*away[k]):.1f} from the nearest one; "
          f"motion between the photos off by {np.round(move[k] - offsets(true[1:], true[:1])[0], 2)} arcseconds", flush=True)  # fmt: skip
    return bool(np.hypot(*away[k]) < NEAR)


def look() -> None:
    """Adds up the photos of 18 December along each drawn orbit, there and in empty places north and south."""
    orbits, _, size = ours()
    photos = palomar()
    jd = np.array([float(x["obsjd"]) + float(x["exptime"]) / 172800 for x in photos])
    where = places(orbits, CANDIDATE.jd, jd)
    centre, V = where[0, :, :2], size + bright(where[0, :, 2], where[0, :, 3], jd) - COLOUR["zr"]
    spread = offsets(where[..., :2], centre[None])
    middle = centre.mean(0)
    with ThreadPoolExecutor(2) as pool:
        got = list(pool.map(lambda x: cut(x, *middle, SIDE), photos))
    use = [k for k, g in enumerate(got) if g is not None]
    cuts = [Cut({**photos[k], "V": V[k]}, *got[k]) for k in use]
    centre, spread = centre[use], spread[:, use]
    here = together(cuts, centre, spread)
    empty = sorted((together(cuts, centre, spread, (0, s))["signal"] for s in NORTH), reverse=True)
    expected = float(np.sqrt(sum((c.model / c.noise) ** 2 for c in cuts)))
    out = {"photos": len(cuts), "expected": round(expected, 2), **here, "empty": [round(v, 2) for v in empty]}
    out["higher"] = sum(v >= here["signal"] for v in empty)
    (adopt.WORK / "18-december.json").write_text(json.dumps(out, indent=1), "utf8")
    print(json.dumps(out))


NAMES = ("2014 OW52", "2015 BX73", "2013 JB82", "2014 UE234", "2005 YH78")
if __name__ == "__main__":
    {"look": look, "check": lambda: [check(n) for n in NAMES]}[sys.argv[1]]()
