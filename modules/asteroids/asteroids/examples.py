"""Makes the pictures of the examples of the page, from ZTF's public photos. Everything on them was already known.

    uv run --group build python -m asteroids.examples two-tails
    uv run --group build python -m asteroids.examples from-another-star
    uv run --group build python -m asteroids.examples close-call
    uv run --group build python -m asteroids.examples all-the-same-way   # large: 49 whole photos, about 350 MB
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import fetch

OUT = fetch.CACHE.parents[2] / "site/public/data/asteroids"
WORK = fetch.CACHE / "ex"
HORIZONS = "https://ssd.jpl.nasa.gov/api/horizons.api"

GAULT = [f"20190208{f}" for f in (
    "255914 258877 261829 264803 267755 270729 273692 276655 279630 282616 285590 288576 291574 294572 303634 306667 309722 312766 319132 "
    "322280 325463 328669 338310 341516 344734 347940 357546 363935 367118 370301 373472 376644 379815 382975 386123 389271 392419 395556"
).split()]  # fmt: skip
# Photo (date and fraction of the day), field, filter, CCD, quadrant
VISITOR = [("20250628292905", 332, "zg", 5, 4), ("20250628335312", 332, "zr", 5, 4)]
PASS = [("20200816457280", 601, "zr", 3, 4), ("20200816457743", 551, "zr", 15, 1), ("20200816458206", 601, "zr", 3, 4),
        ("20200816468600", 551, "zr", 15, 1), ("20200816469537", 601, "zr", 3, 4)]  # fmt: skip

CROWD = [f"20190209{f}" for f in (
    "252975 255856 258727 261609 264491 267373 270266 273148 276042 278935 281840 284734 287639 290544 293449 296366 299282 302199 305116 "
    "312280 315185 318102 321019 323958 326910 329850 332894 335961 339005 342014 345000 347986 350972 353947 356921 359907 362870 365833 "
    "368785 371748 374688 377627 380567 383484 386412 389329 392245 400949 406736"
).split()]  # fmt: skip
CLEAR = "20190209270266"  # the deepest of them, for the stars


def patient(url: str) -> bytes:
    """When the archive is busy (503), waits longer each time."""
    for attempt in range(40):
        try:
            with urllib.request.urlopen(url, timeout=60) as answer:
                return answer.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(1.5 * min(3 + attempt, 20))
    raise RuntimeError(f"no answer: {url}")


def moment(photo) -> float:
    """Julian date of the middle of a 30 second photo."""
    day, part = photo[0][:8], float("0." + photo[0][8:])
    y, m, d = int(day[:4]), int(day[4:6]), int(day[6:])
    a = (14 - m) // 12
    number = d + (153 * (m + 12 * a - 3) + 2) // 5 + 365 * (y + 4800 - a) + (y + 4800 - a) // 4 - (y + 4800 - a) // 100 + (y + 4800 - a) // 400 - 32045
    return number - 0.5 + part + 15 / 86400


def places(what: str, jd) -> np.ndarray:
    """RA and Dec seen from Palomar, from JPL Horizons."""
    out = []
    for k in range(0, len(jd), 40):
        ask = {
            "format": "text", "COMMAND": f"'{what}'", "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'", "CENTER": "'I41@399'",
            "TLIST": " ".join(f"'{t:.7f}'" for t in jd[k : k + 40]), "QUANTITIES": "'1'", "ANG_FORMAT": "'DEG'", "CSV_FORMAT": "'YES'", "CAL_FORMAT": "'JD'", "EXTRA_PREC": "'YES'",
        }  # fmt: skip
        text = patient(f"{HORIZONS}?{urllib.parse.urlencode(ask)}").decode()
        for line in text[text.index("$$SOE") + 5 : text.index("$$EOE")].strip().splitlines():
            c = line.split(",")
            out.append((float(c[3]), float(c[4])))
    return np.array(out)


def cut(photo, ra: float, dec: float, side: int):
    """A square of a photo, `side` arcseconds wide, with its map of the sky."""
    from astropy.io import fits
    from astropy.wcs import WCS

    day, field, band, ccd, quadrant = photo
    file = WORK / f"{day}-{side}.fits"
    if not file.exists():
        WORK.mkdir(parents=True, exist_ok=True)
        name = f"ztf_{day}_{field:06d}_{band}_c{ccd:02d}_o_q{quadrant}_sciimg.fits"
        file.write_bytes(patient(f"{fetch.IBE}/data/ztf/products/sci/{day[:4]}/{day[4:8]}/{day[8:]}/{name}?center={ra:.6f},{dec:.6f}&size={side}arcsec&gzip=false"))
    with warnings.catch_warnings(), fits.open(file) as opened:
        warnings.simplefilter("ignore")
        hdu = next(h for h in opened if h.data is not None)
        return np.asarray(hdu.data, float), WCS(hdu.header), 10 ** (0.4 * (26 - hdu.header["MAGZP"]))


def grid(ra0, dec0, w, h, scale):
    """RA and Dec of the pixels of a flat picture with north up. Without `w`, turns places into pixels instead."""
    x, y = np.meshgrid(np.arange(w) - w / 2 + 0.5, np.arange(h) - h / 2 + 0.5)
    xi, eta, d = np.radians(-x * scale / 3600), np.radians(-y * scale / 3600), np.radians(dec0)
    c = np.cos(d) - eta * np.sin(d)
    return ra0 + np.degrees(np.arctan2(xi, c)), np.degrees(np.arctan2(np.sin(d) + eta * np.cos(d), np.hypot(xi, c)))


def pixel(ra, dec, ra0, dec0, w, h, scale) -> list[float]:
    a, d, d0 = np.radians(ra - ra0), np.radians(dec), np.radians(dec0)
    c = np.sin(d0) * np.sin(d) + np.cos(d0) * np.cos(d) * np.cos(a)
    x, y = np.cos(d) * np.sin(a) / c, (np.cos(d0) * np.sin(d) - np.sin(d0) * np.cos(d) * np.cos(a)) / c
    return [round(float(w / 2 - np.degrees(x) * 3600 / scale), 2), round(float(h / 2 - np.degrees(y) * 3600 / scale), 2)]


def onto(got, ra, dec) -> tuple[np.ndarray, float]:
    """The photo on that grid, without the glow of the sky, and its noise. Both at one common brightness scale."""
    a, wcs, scale = got
    bad = ~np.isfinite(a)
    level = np.median(a[~bad])
    noise = 1.4826 * np.median(np.abs(a[~bad] - level))
    a = np.where(bad, level, a) - level
    x, y = (v.reshape(ra.shape) for v in wcs.all_world2pix(ra.ravel(), dec.ravel(), 0))
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < a.shape[1] - 1) & (j < a.shape[0] - 1)
    u, v, i, j = x - i, y - j, np.where(ok, i, 0), np.where(ok, j, 0)
    out = (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v
    return np.where(ok, out, np.nan) * scale, noise * scale


def ink(z, low, high, soft=2.0) -> np.ndarray:
    """From signal to grey, 0 to 255. Faint light is lifted, bright light is held back."""
    f = lambda v: np.arcsinh(np.asarray(v) / soft)  # noqa: E731
    return (255 * np.clip((f(np.nan_to_num(z)) - f(low)) / (f(high) - f(low)), 0, 1)).astype("u1")


def save(name: str, grey: np.ndarray, quality=82) -> None:
    from PIL import Image

    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(grey).save(path, quality=quality, method=6)
    print(name, grey.shape, path.stat().st_size)


def note(name: str, data) -> None:
    (OUT / name).write_text(json.dumps(data, separators=(",", ":")), "utf8")


def smooth(a: np.ndarray, sigma: float) -> np.ndarray:
    r = np.arange(-int(3 * sigma + 1), int(3 * sigma + 1) + 1)
    k = np.exp(-0.5 * (r / sigma) ** 2)
    for axis in (0, 1):
        a = np.apply_along_axis(np.convolve, axis, a, k / k.sum(), "same")
    return a


def visitor() -> None:
    """Two photos of the same stars, in two colours: what moved in between is blue in one place and orange in the other."""
    jd = [moment(p) for p in VISITOR]
    at = places("DES=C/2025 N1;", jd)
    ra0, dec0, w, h = float(at[:, 0].mean()), float(at[0, 1]), 900, 860
    ra, dec = grid(ra0, dec0, w, h, 1.0)
    (a, na), (b, nb) = (onto(cut(p, ra0, dec0, 900), ra, dec) for p in VISITOR)
    blue, red = ink(a / na, 0.6, 150).astype(float), ink(b / nb, 0.6, 150).astype(float)
    save("from-another-star/both.webp", np.dstack([red, (blue + red) / 2, blue]).astype("u1"), 86)
    save("from-another-star/first.webp", ink(a / na, 0.6, 110), 78)
    n, squares = 240, []
    for place in at:  # each place, seven times larger, in both photos
        r, d = grid(*place, n, n, 0.25)
        for p in VISITOR:
            z, noise = onto(cut(p, ra0, dec0, 900), r, d)
            squares.append(ink(smooth(np.nan_to_num(z / noise), 2.0), 0.4, 16))
    save("from-another-star/near.webp", np.hstack(squares), 82)
    clock = lambda t: "{:02d}:{:02d}".format(*divmod(round((t + 0.5) % 1 * 1440), 60)) + " UTC"  # noqa: E731
    note("from-another-star/pair.json", {"w": w, "h": h, "near": n, "times": [clock(t) for t in jd],
                                         **{k: pixel(*p, ra0, dec0, w, h, 1.0) for k, p in zip(("first", "second"), at)}})  # fmt: skip


def flyby() -> None:
    """Five photos in 18 minutes. The stars are the middle value of the five, the streaks are what only one photo has."""
    ra0, dec0, w, h = 8.2603, 22.4878, 1360, 860
    ra, dec = grid(ra0, dec0, w, h, 1.0)
    z = np.array([np.divide(*onto(cut(p, ra0, dec0, 1380), ra, dec)) for p in PASS])
    sky = np.nanmedian(z, 0)
    save("close-call/sky.webp", ink(sky, 0.5, 90), 80)
    jd = np.array([moment(p) for p in PASS])
    ends = np.array([pixel(*x, ra0, dec0, w, h, 1.0) for x in places("DES=2020 QG;", np.sort(np.r_[jd - 15 / 86400, jd + 15 / 86400]))]).reshape(-1, 2, 2)
    streaks, (Y, X) = np.zeros((h, w)), np.mgrid[:h, :w]
    for one, (p, q) in zip(z, ends):
        along = (q - p) / np.hypot(*(q - p))
        u, v = (X - p[0]) * along[0] + (Y - p[1]) * along[1], (Y - p[1]) * along[0] - (X - p[0]) * along[1]
        near = (u > -5) & (u < np.hypot(*(q - p)) + 5) & (np.abs(v) < 5)
        streaks = np.where(near, np.nan_to_num(one - sky), streaks)
    save("close-call/streaks.webp", ink(streaks, 0.8, 18), 88)
    clock = lambda t: "{:02d}:{:02d}".format(*divmod(round((t + 0.5) % 1 * 1440), 60)) + " UTC"  # noqa: E731
    note("close-call/pass.json", {"w": w, "h": h, "dashes": [{"from": p.tolist(), "to": q.tolist(), "at": clock(t)} for (p, q), t in zip(ends, jd)]})


def crowd(size=1500, scale=2.05) -> None:
    """The known asteroids of one square of the camera that really show up when the photos of the night are added up along their paths."""
    from astropy.io import fits
    from astropy.wcs import WCS

    ra0, dec0 = 146.48677, 18.43037
    folder = WORK / "crowd"
    folder.mkdir(parents=True, exist_ok=True)

    def whole(day: str, kind: str):
        file = folder / (f"570-20-{day}.fits.fz" if kind.endswith("fz") else "crowd-sci.fits")
        if not file.exists():
            file.write_bytes(patient(f"{fetch.IBE}/data/ztf/products/sci/{day[:4]}/{day[4:8]}/{day[8:]}/ztf_{day}_000570_zr_c06_o_q1_{kind}"))
        with warnings.catch_warnings(), fits.open(file) as opened:
            warnings.simplefilter("ignore")
            hdu = next(h for h in opened if h.data is not None)
            return np.where(np.isfinite(hdu.data) & (hdu.data > -1000), hdu.data, np.nan).astype(float), WCS(hdu.header), 1.0

    a, wcs, _ = whole(CLEAR, "sciimg.fits")
    parts = [np.divide(*onto((a, wcs, 1.0), *grid(ra0 + dx * scale / 7200, dec0 + dy * scale / 7200, size, size, scale))) for dx in (0, 1) for dy in (0, 1)]
    sky = np.nan_to_num(np.max(parts, 0))
    low = np.median(sky.reshape(size // 10, 10, size // 10, 10), (1, 3))  # wide pale stains are reflections inside the camera
    save("all-the-same-way/sky.webp", ink(sky - np.maximum(np.kron(low, np.ones((10, 10))), 0), 1.0, 110), 74)  # the brightest of 4, so that no small star is lost

    jd = np.array([moment((f,)) for f in CROWD])
    ends = [jd[0], (jd[0] + jd[-1]) / 2, jd[-1]]
    before = fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS
    fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS = folder, ra0, dec0, 0.7
    try:
        lists = [{o["name"]: o for o in fetch.known(t)} for t in ends]
    finally:
        fetch.CACHE, fetch.RA, fetch.DEC, fetch.RADIUS = before
    half, edge, R = size * scale / 7200, 0.012, 14
    names = [n for n, o in lists[1].items() if n in lists[0] and n in lists[2] and o["error"] < 5 and o["V"] < 23.5
             and all(abs(q[n]["ra"] - ra0) * np.cos(np.radians(dec0)) < half - edge and abs(q[n]["dec"] - dec0) < half - edge for q in lists)]  # fmt: skip
    path = np.array([[[q[n]["ra"], q[n]["dec"]] for q in lists] for n in names])
    k = (jd - jd[0]) / (jd[-1] - jd[0])
    sums, seen = np.zeros((len(names), 2 * R + 1, 2 * R + 1)), np.zeros((len(names), 2 * R + 1, 2 * R + 1))
    for f, u in zip(CROWD, k):
        a, wcs, _ = whole(f, "scimrefdiffimg.fits.fz")
        level = np.nanmedian(a)
        noise = 1.4826 * np.nanmedian(np.abs(a - level))
        where = path[:, 0] * (1 - u) + path[:, 2] * u
        for m, (x, y) in enumerate(wcs.all_world2pix(where, 0)):
            j, i = np.mgrid[-R : R + 1, -R : R + 1]
            i, j = i + round(x), j + round(y)
            ok = (i >= 0) & (j >= 0) & (i < a.shape[1]) & (j < a.shape[0])
            z = np.where(ok, a[np.where(ok, j, 0), np.where(ok, i, 0)], np.nan) - level
            sums[m] += np.nan_to_num(np.clip(z / noise, -8, 40))
            seen[m] += np.isfinite(z)
    rocks, at_all = [], [pixel(*p, ra0, dec0, size, size, scale) for p in path[:, 0]]
    for m, n in enumerate(names):
        z = smooth(sums[m] / np.sqrt(np.maximum(seen[m], 1)), 0.8)
        spread = 1.4826 * np.median(np.abs(z - np.median(z)))
        signal = float(z[R - 3 : R + 4, R - 3 : R + 4].max() / spread)
        if signal > 7 and seen[m].mean() > 0.6 * len(CROWD):
            rocks.append([*at_all[m], *pixel(*path[m, 2], ra0, dec0, size, size, scale), lists[1][n]["V"]])
        print(n, lists[1][n]["V"], round(signal, 1))
    rocks.sort(key=lambda r: r[4])
    print(len(rocks), "of", len(names), "show up")
    note("all-the-same-way/rocks.json", {"size": size, "hours": round((jd[-1] - jd[0]) * 24, 1), "listed": len(names), "rocks": rocks})


def tails(size=960, scale=0.5) -> None:
    """One photo, and sums of more and more photos that follow the asteroid. The stars are taken out of the sums."""
    photos = [(f, 367, "zr", 7, 4) for f in GAULT]
    at = places("6478;", [moment(p) for p in photos])
    with ThreadPoolExecutor(2) as pool:
        got = list(pool.map(lambda x: cut(x[0], *x[1], 480), zip(photos, at)))
    # Where the stars are: the middle value of all photos on one fixed map of the sky
    middle, n = at.mean(0), 1240
    fixed = np.array([np.divide(*onto(g, *grid(*middle, n, n, scale))) for g in got], "f4")
    stars = np.nanmedian(fixed, 0)
    stars = np.where(np.isfinite(stars), stars, 0)
    mask = smooth((stars > 1.0).astype(float), 2.0) > 0.12
    follow, noise = [], []
    for g, (ra0, dec0) in zip(got, at):
        ra, dec = grid(ra0, dec0, size, size, scale)
        z, s = onto(g, ra, dec)
        x = n / 2 - 0.5 - (ra - middle[0]) * np.cos(np.radians(dec)) * 3600 / scale
        y = n / 2 - 0.5 - (dec - middle[1]) * 3600 / scale
        i, j = (np.clip(np.round(v).astype(int), 0, n - 1) for v in (x, y))
        near = np.hypot(*np.meshgrid(np.arange(size) - size / 2, np.arange(size) - size / 2)) < 9
        follow.append(np.where(mask[j, i] & ~near, np.nan, z))
        noise.append(s)
        if len(follow) == 1:
            save("two-tails/photo.webp", ink(z / s, 0.8, 60), 80)
    follow, weight = np.array(follow), 1 / np.array(noise)[:, None, None] ** 2
    order = np.random.default_rng(1).permutation(len(follow))
    counts = [4, 12, len(follow)]
    for c in counts:
        part, w = follow[order[:c]], weight[order[:c]]
        ok = np.isfinite(part)
        total = np.where(ok, part, 0)
        if c > 4:  # leaves out what one photo alone has, such as cosmic rays
            mid = np.nanmedian(part, 0)
            spread = 1 / np.sqrt(w)
            ok &= np.abs(part - mid) < 4 * spread
            total = np.where(ok, part, 0)
        sum_, seen = (total * w).sum(0), (ok * w).sum(0)
        image = np.where(seen > 0, sum_ / np.maximum(seen, 1e-9), 0) * np.sqrt(w.sum())
        image = smooth(image, 1.2)
        level = np.median(image)
        print(c, "photos, noise", 1.4826 * np.median(np.abs(image - level)))
        save(f"two-tails/sum-{c}.webp", ink(image - level, 0.7, 60 * np.sqrt(c / len(follow))), 82)
    note("two-tails/night.json", {"counts": counts, "at": [size / 2, size / 2]})


if __name__ == "__main__":
    {"two-tails": tails, "from-another-star": visitor, "close-call": flyby, "all-the-same-way": crowd}[sys.argv[1]]()
