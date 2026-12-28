"""Hunt 2, the checks on one image: same place as on a later plate, brightness, passing asteroids, the date of the night, and the picture.

uv run --group build python -X utf8 -m stars.early_check 1986G
"""
import sys
import urllib.parse
import urllib.request

import numpy as np
from astropy.time import Time

from . import api, before
from .early import listed, moment
from .early_run import HERE, OUT, jobs, places

MIDDLE = (before.BOX - 1) / 2
# The plate with the image, the later plate to compare with (if the method could use one), the plates of the picture,
# and a plate of the same night with asteroids on it
CASES = {
    "1986G": {"plate": "dsb01964", "later": "dsb01975", "show": ["dsb01949", "dsb01964", "dsb01975", "dsb02016"], "night": ("dsb01960", 156.9, 0.1)},
    "1985L": {"plate": "dnb04736", "later": None, "show": ["dnb04041", "dnb04736", "dnb04753", "dnb04777"], "night": ("dnb04737", 235.7, 13.2)},
    "1983U": {"plate": "dnb03813", "later": "dnb03839", "show": ["dnb03038", "dnb03813", "dnb03839", "dnb03850"], "night": None},
    "1982R": {"plate": "dsb00973", "later": None, "show": ["dsb00640", "dsb00812", "dsb00973", "dsb00976"], "night": None},
    # The dot is 17 arcseconds from the place of the rule, outside its circle of 15. "dot" says where to look, in arcseconds.
    "1981A": {"plate": "dsb00676", "later": "dsb00687", "show": ["dsb00429", "dsb00642", "dsb00676", "dsb00687"], "night": None, "dot": (17, 0)},
}


def centre(z: np.ndarray, x: float, y: float, half: int = 7) -> tuple[np.ndarray, np.ndarray]:
    """The middle of an image, and its two widths in pixels."""
    x0, y0 = int(round(x)), int(round(y))
    w = np.clip(z[y0 - half: y0 + half + 1, x0 - half: x0 + half + 1], 0, None)
    w = np.where(w > 0.4 * w.max(), w, 0)
    yy, xx = np.mgrid[y0 - half: y0 + half + 1, x0 - half: x0 + half + 1]
    c = np.array([(w * xx).sum(), (w * yy).sum()]) / w.sum()
    xx, yy = xx - c[0], yy - c[1]
    spread = np.array([[(w * xx * xx).sum(), (w * xx * yy).sum()], [(w * xx * yy).sum(), (w * yy * yy).sum()]]) / w.sum()
    return c, np.sqrt(np.linalg.eigvalsh(spread))


def brightness(sn, plate: dict, others: list[dict], reach: float) -> tuple[float, float]:
    """The magnitude of the catalogue stars that stand as high as the image, and how much those stars differ."""
    a = before.cutout(plate, sn.ra, sn.dec)
    place, _, _ = before.anchor(a, plate, sn.ra, sn.dec)
    stars = before.sky(sn.ra, sn.dec, plate["limit"] + 0.3)
    out = []
    for o in others:
        _, d, even, info = before.rest(a, before.cutout(o, sn.ra, sn.dec))
        if not info["fits"]:
            continue
        mine = before.score(d, *(MIDDLE + place), reach / before.PIXEL)[0]
        high, mags = [], []
        for x, y, _, m in stars:
            lonely = np.sum((np.hypot(stars[:, 0] - x, stars[:, 1] - y) < 25) & (stars[:, 3] < m + 1.5)) == 1
            v = before.score(even, x + place[0], y + place[1], 4)[0]
            if lonely and np.isfinite(v) and v > 0:
                high.append(v)
                mags.append(m)
        near = np.argsort(np.abs(np.log(np.array(high) / mine)))[:7]
        out.append((np.median(np.array(mags)[near]), np.std(np.array(mags)[near])))
    return tuple(np.median(out, axis=0))


def asteroids(ra: float, dec: float, jd: float, wide: float) -> dict[str, tuple[float, float, float]]:
    """Every known asteroid near a place at a moment (SkyBoT, IMCCE): position and magnitude."""
    kept = api.CACHE / f"skybot-{ra:.3f}-{dec:.3f}-{jd:.4f}-{wide}.txt"
    if not kept.exists():
        ask = urllib.parse.urlencode({"-ep": f"{jd:.5f}", "-ra": ra, "-dec": dec, "-rd": wide, "-mime": "text", "-output": "basic", "-loc": "500", "-from": "old-light"})
        for left in (3, 2, 1, 0):  # wide questions often time out, and the next try is quick
            try:
                text = urllib.request.urlopen(f"https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?{ask}", timeout=170).read()
                break
            except OSError:
                if not left:
                    raise
        if b"# Flag: 1" not in text:
            raise RuntimeError(text[:200])
        kept.write_bytes(text)
    out = {}
    for line in kept.read_text(encoding="utf8").splitlines():
        c = [x.strip() for x in line.split("|")]
        if line.startswith("#") or len(c) < 6:
            continue
        h, d = [float(x) for x in c[2].split()], c[3].split()
        south = -1 if d[0].startswith("-") else 1
        out[c[1]] = (15 * (h[0] + h[1] / 60 + h[2] / 3600), south * (abs(float(d[0])) + float(d[1]) / 60 + float(d[2]) / 3600), float(c[5]))
    return out


def night(number: str, ra: float, dec: float, near: float) -> None:
    """Asteroids move about 15 arcminutes a day. Is each one where the written date says, and not a day earlier or later?"""
    since, until = (Time(near + k, format="jd").isot[:19] + "Z" for k in (-8, 8))
    row = next(r for r in api.table(api.ask("queryexps", ra_deg=ra, dec_deg=dec, midpoint_min=since, midpoint_max=until)) if r["series"] + r["platenum"].zfill(5) == number)
    jd, limit = moment(row), float(row["limMagApass"])
    middle = round(float(row["ra"]), 3), round(float(row["dec"]), 3)
    days = {"day before": asteroids(*middle, jd - 1, 11), "date": asteroids(*middle, jd, 10), "day after": asteroids(*middle, jd + 1, 11)}
    print("night:", number, row["expdate"])
    for name, (a, d, m) in sorted(days["date"].items(), key=lambda p: p[1][2])[:12]:
        if m > limit - 0.5:
            continue
        plate = {"plate": number, "solution": int(row["solnum"]), "limit": limit}
        try:
            picture = before.cutout(plate, a, d)
        except Exception:
            continue  # off the glass
        place, tied, scatter = before.anchor(picture, plate, a, d)
        if tied < 6 or scatter > 6:
            continue
        seen, words = before.images(picture, 5), []
        for when, bodies in days.items():
            if name not in bodies:
                continue
            x = MIDDLE - (bodies[name][0] - a) * np.cos(np.radians(d)) * 3600 / before.PIXEL + place[0]
            y = MIDDLE + (bodies[name][1] - d) * 3600 / before.PIXEL + place[1]
            if 0 < x < before.BOX and 0 < y < before.BOX:
                words.append(f"{when} {np.hypot(seen[:, 0] - x, seen[:, 1] - y).min() * before.PIXEL:.0f}\"")
        print("  ", name, m, "nearest image to the predicted place:", ", ".join(words))


def main() -> None:
    from PIL import Image, ImageDraw

    name = sys.argv[1]
    case, (ra, dec, exact) = CASES[name], places()[name]
    sn = next(s for s in listed() if s.name == name)
    sn.ra, sn.dec = round(ra, 5), round(dec, 5)
    todo = {j[2]["plate"]: j for j in jobs(sn, 30, exact)}
    shown, dot = {}, np.array(case.get("dot", (0, 0))) / before.PIXEL
    for number in filter(None, (case["plate"], case["later"])):
        _, _, plate, others, _, reach, _ = todo[number]
        r = before.compare(plate, others, sn.ra, sn.dec, reach, sn.mag)
        where, wide = centre(r["map"], *(MIDDLE + r["place"] + dot))
        shown[number] = (r["picture"], where)
        mag, spread = brightness(sn, plate, others, reach + np.hypot(*dot) * before.PIXEL / 2)
        print(number, Time(plate["jd"], format="jd").isot[:16], "widths", np.round(wide, 1), f"as high as stars of B {mag:.1f} (they differ by {spread:.1f})")
    if case["later"]:
        (a, ca), (b, cb) = shown[case["plate"]], shown[case["later"]]
        move, stars, scatter = before.shift(before.images(a), before.images(b))
        print("the two images are", round(float(np.hypot(*(ca - cb - move)) * before.PIXEL), 1), "arcseconds apart, by", stars, "stars that fit within", round(scatter, 1))
    jd = todo[case["plate"]][2]["jd"]
    try:
        near = [(np.hypot((a - sn.ra) * np.cos(np.radians(sn.dec)), d - sn.dec) * 60, m, n) for n, (a, d, m) in asteroids(sn.ra, sn.dec, jd, 1).items()]
        print("asteroids within a degree:", len(near), "nearest:", f"{min(near)[0]:.0f} arcminutes," if near else "none,", "brightest:", min((m, n) for _, m, n in near) if near else "none")
    except (OSError, RuntimeError) as error:
        print("the asteroid service did not answer:", error)
    sheet, half = Image.new("L", (4 * 400, 424), 255), 75
    for i, number in enumerate(case["show"]):
        plate = todo[number][2]
        a = before.cutout(plate, sn.ra, sn.dec)
        x, y = np.round(MIDDLE + before.anchor(a, plate, sn.ra, sn.dec)[0] + dot).astype(int)
        low, high = np.percentile(a, [20, 99.7])
        tile = a[y - half: y + half, x - half: x + half][::-1]
        tile = Image.fromarray(np.uint8(255 - np.clip((tile - low) / (high - low), 0, 1) * 235)).resize((396, 396), Image.BICUBIC)
        d = ImageDraw.Draw(tile)
        d.line([(120, 198), (165, 198)], 0, 2)
        d.line([(231, 198), (276, 198)], 0, 2)
        sheet.paste(tile, (i * 400, 24))
        ImageDraw.Draw(sheet).text((i * 400 + 6, 6), f"{Time(plate['jd'], format='jd').isot[:16].replace('T', ' ')} UT   plate {number}", 0)
    sheet.save(OUT / f"{name}.png", optimize=True)
    print("picture:", (OUT / f"{name}.png").relative_to(HERE), (OUT / f"{name}.png").stat().st_size // 1024, "KB")
    if case["night"]:
        try:
            night(*case["night"], jd)
        except (OSError, RuntimeError) as error:  # wide fields often time out. Our answers are in asteroids.csv
            print("the asteroid service did not answer:", error)


if __name__ == "__main__":
    main()
