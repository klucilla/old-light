"""Has somebody already seen the candidate? Three looks, all by reading public lists. Nothing is sent anywhere.

    uv run --group build python -m asteroids.who_else tw38      # is it 2023 TW38, a known asteroid with a poor orbit?
    uv run --group build python -m asteroids.who_else orbits    # is it any other known asteroid with a poor orbit?
    uv run --group build python -m asteroids.who_else reports   # is it a loose report in the Minor Planet Center's file?

`tw38` reads the photos of the night from cache/ (see fetch.py). The other two ask the web, and keep the answers in cache/.
"""

import csv
import datetime
import gzip
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from . import fetch
from .orbit import CANDIDATE, look, orbits

HORIZONS = "https://ssd.jpl.nasa.gov/api/horizons.api?"
LOOSE = "https://www.minorplanetcenter.net/iau/ITF/itf.txt.gz"
TABLE = Path(__file__).parents[1] / "hunts" / "poor-orbits.csv"
AROUND = 8  # degrees around the dot
NEAR_SPEED = 5  # arcseconds per hour


def get(url: str, timeout=600) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python"}), timeout=timeout) as answer:
        return answer.read()


def jpl(name: str, *jd: float) -> list[dict]:
    """Place, speed, brightness and the 3-sigma error ellipse from NASA/JPL Horizons, seen from Palomar."""
    ask = {
        "format": "text", "COMMAND": f"'DES={name};'", "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'", "CENTER": "'I41@399'",
        "TLIST": " ".join(f"'{t:.6f}'" for t in jd), "QUANTITIES": "'1,3,9,36,37'", "ANG_FORMAT": "'DEG'", "CSV_FORMAT": "'YES'", "EXTRA_PREC": "'YES'",
    }
    text = get(HORIZONS + urllib.parse.urlencode(ask), 60).decode()
    out = []
    for line in text[text.find("$$SOE") + 5 : text.find("$$EOE")].strip().splitlines():
        c = [x.strip() for x in line.split(",")]
        out.append(dict(zip(("ra", "dec", "east", "north", "V"), map(float, c[3:8]))) | dict(zip(("long", "short", "tilt"), map(float, c[11:14]))))
    return out


def apart(ra, dec, o) -> tuple[float, float]:
    """East and north, in arcseconds, from the asteroid to a place."""
    return (ra - o["ra"]) * 3600 * np.cos(np.radians(dec)), (dec - o["dec"]) * 3600


def reach(ra, dec, o) -> float:
    """How far a place is from the asteroid, 1 being the edge of the 3-sigma ellipse. Takes the kinder of the two senses of the tilt."""
    x, y = apart(ra, dec, o)
    t = np.radians(o["tilt"])
    return min(np.hypot((x * np.cos(s) + y * np.sin(s)) / o["long"], (y * np.cos(s) - x * np.sin(s)) / o["short"]) for s in (t, -t))


def tw38() -> None:
    from .measure import fit
    from .night import CLIP, Night, photos
    from .stack import stack

    n = Night()
    still, spread = n.clean()
    stars = photos(n.cube, n.good, still, spread, n.sigma, n.hours, n.dx, n.dy)
    there = jpl("2023 TW38", n.jd0)[0]
    m = n.matrix()
    back = np.linalg.inv(m)
    vx0, vy0 = m @ np.array([-there["east"], -there["north"]])
    row = int(n.place(there["ra"], there["dec"])[1])
    # every dot at about that speed in a strip of 40 pixels to each side of JPL's line, which runs almost along the rows
    peaks: list[tuple] = []
    for vx in vx0 + np.arange(-1, 1.1, 0.5):
        for vy in vy0 + np.arange(-1, 1.1, 0.5):
            strip = np.nan_to_num(stack(stars, vx, vy)[row - 40 : row + 41])
            peaks += [(float(strip[y, x]), int(x), int(y) + row - 40, vx, vy) for y, x in np.argwhere(strip > 6)]
    flat = np.clip(n.cube - still, -CLIP * spread, CLIP * spread) * n.sigma[:, None, None]
    noise = np.where(n.good, n.sigma[:, None, None] * spread, 1e6)
    seen: list[tuple] = []
    for top, x, y, vx, vy in sorted(peaks, reverse=True):
        if any(np.hypot(x - u, y - w) < 25 for u, w in seen):
            continue
        seen.append((x, y))
        p, e = fit(flat, noise, n.hours, n.dx, n.dy, x, y, vx, vy)
        a, v = back @ (p[1:3] - n.size // 2), back @ p[3:5]
        dec = fetch.DEC - a[1] / 3600
        ra = fetch.RA - a[0] / 3600 / np.cos(np.radians(dec))
        same = np.hypot(-v[0] - there["east"], -v[1] - there["north"]) < 1.5
        print(f"dot: RA {ra:.5f}, Dec {dec:.5f}, east {-v[0]:.2f}, north {-v[1]:.2f}, signal {p[0] / e[0]:.1f}, {'SAME SPEED' if same else 'another speed'}")
        if same:
            six = [float(stack(stars.part(k), vx, vy)[y - 1 : y + 2, x - 1 : x + 2].max()) for k in np.array_split(np.argsort(n.hours), 6)]
            print(f"  signal in the sum {top:.1f}, in the six parts of the night", *np.round(six, 1), f"magnitude {np.median(n.zero) - 2.5 * np.log10(p[0]):.1f}")
            print("  minus NASA/JPL, arcseconds east and north: %.0f %.1f" % apart(ra, dec, there), f", {reach(ra, dec, there):.2f} of the way to the 3-sigma edge")
    print("NASA/JPL:", there)
    print(f"candidate: {reach(CANDIDATE.ra, CANDIDATE.dec, there):.1f} times the way to that edge")


def poor() -> None:
    saved = fetch.CACHE / f"skybot-{AROUND}-degrees.txt"
    if not saved.exists():
        ask = {"-ep": CANDIDATE.jd, "-ra": CANDIDATE.ra, "-dec": CANDIDATE.dec, "-rd": AROUND, "-mime": "text", "-output": "all", "-observer": "I41", "-objFilter": 100, "-filter": 0, "-from": "python"}
        saved.write_bytes(get(fetch.SKYBOT + "?" + urllib.parse.urlencode(ask)))
    rows = [[c.strip() for c in line.split("|")] for line in saved.read_text("utf8").splitlines() if line and not line.startswith("#")]
    names = []
    for c in rows:
        h, d = c[2].split(), c[3].split()
        ra = 15 * (int(h[0]) + int(h[1]) / 60 + float(h[2]) / 3600)
        dec = (-1 if d[0][0] == "-" else 1) * (abs(int(d[0])) + int(d[1]) / 60 + float(d[2]) / 3600)
        away = np.hypot(*apart(CANDIDATE.ra, CANDIDATE.dec, {"ra": ra, "dec": dec}))
        if float(c[6]) > 60 and away < 3 * float(c[6]) and 20.5 < float(c[5]) < 24.5:
            names.append(c[1])
    print(f"{len(rows)} known within {AROUND} degrees, {len(names)} of the right brightness with an error that could reach the dot")

    def ask(name):
        try:
            return name, jpl(name, CANDIDATE.jd)[0]
        except (ValueError, IndexError, OSError):
            return name, None

    with ThreadPoolExecutor(2) as pool:
        found = list(pool.map(ask, names))
    print("without an error from NASA/JPL:", [n for n, o in found if o is None])
    near = [(n, o, reach(CANDIDATE.ra, CANDIDATE.dec, o)) for n, o in found if o]
    near = sorted((x for x in near if x[2] <= 1), key=lambda x: x[1]["long"])
    TABLE.parent.mkdir(exist_ok=True)
    with TABLE.open("w", encoding="utf8", newline="") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow("name,V,ra,dec,east,north,ellipse_long,ellipse_short,share_of_ellipse,arcsec_from_candidate".split(","))
        for n, o, r in near:
            out.writerow([n, o["V"], o["ra"], o["dec"], round(o["east"], 2), round(o["north"], 2), round(o["long"]), round(o["short"]), round(r, 2), round(np.hypot(*apart(CANDIDATE.ra, CANDIDATE.dec, o)))])
    alike = [x for x in near if abs(x[1]["east"] - CANDIDATE.east) < NEAR_SPEED and abs(x[1]["north"] - CANDIDATE.north) < NEAR_SPEED]
    print(f"{len(near)} have the dot inside their 3-sigma ellipse, {len(alike)} of them move within {NEAR_SPEED} arcseconds per hour of it. Table: {TABLE.name}")


def reports() -> None:
    saved = fetch.CACHE / "itf.txt.gz"
    if not saved.exists():
        saved.write_bytes(get(LOOSE))
    r, v, t0, *_ = orbits(CANDIDATE, n=1_000_000)
    tracks, magnitudes, lines = defaultdict(list), [], 0
    with gzip.open(saved, "rt", encoding="latin1") as file:
        for line in file:
            if line[14] in "sSrRvV" or line[15:19] not in ("2019", "2020"):
                continue
            try:
                jd = datetime.date(int(line[15:19]), int(line[20:22]), 1).toordinal() + 1721423.5 + float(line[23:32])
                ra = 15 * (int(line[32:34]) + int(line[35:37]) / 60 + float(line[38:44]) / 3600)
                dec = (-1 if line[44] == "-" else 1) * (int(line[45:47]) + int(line[48:50]) / 60 + float(line[51:56]) / 3600)
            except ValueError:
                continue
            if abs(jd - CANDIDATE.jd) > 45:
                continue
            lines += 1
            tracks[line[:12], line[77:80], round(jd)].append((jd, ra, dec))
            brightness = line[65:70].strip()
            if brightness:
                magnitudes.append((float(brightness), line[77:80]))
    deep = [site for m, site in magnitudes if m >= 22.3]
    print(f"{lines} positions in {len(tracks)} loose reports within 45 days; {len(deep) / len(magnitudes):.0%} as faint as 22.3, from {len(set(deep))} observatories")
    box = hits = 0
    days: dict[int, tuple] = {}
    for (name, site, _), seen in sorted(tracks.items(), key=lambda x: x[0][2]):
        seen.sort()
        jd, ra, dec = seen[0]
        day = round(jd)
        if day not in days:  # a thinned family is enough to say where to look that day
            w = look(r[::40], v[::40], t0[::40], day)
            days[day] = w[0].min() - 1.6, w[0].max() + 1.6, w[1].min() - 0.8, w[1].max() + 0.8
        w = days[day]
        if not (w[0] < ra < w[1] and w[2] < dec < w[3]):
            continue
        a = look(r, v, t0, jd)
        if not (a[0].min() - 1 < ra < a[0].max() + 1 and a[1].min() - 0.5 < dec < a[1].max() + 0.5):
            continue
        box += 1
        b, c = look(r, v, t0, jd + 1 / 24), np.cos(np.radians(dec))
        away = np.maximum(abs(a[0] - ra) * 3600 * c, abs(a[1] - dec) * 3600)
        hours = (seen[-1][0] - jd) * 24
        ok = away < 30
        if hours > 0.2:
            off = max(0.5, 1.5 / hours)
            ok &= abs((b[0] - a[0]) * 3600 * c - (seen[-1][1] - ra) * 3600 * c / hours) < off
            ok &= abs((b[1] - a[1]) * 3600 - (seen[-1][2] - dec) * 3600 / hours) < off
        hits += bool(ok.any())
        print(f"in the wide box: {name.strip()} from {site}, JD {jd:.3f}, {away.min():.0f} arcseconds from the nearest orbit{', MATCH' if ok.any() else ''}")
    print(f"{box} in the wide box, {hits} that one of our orbits explains")


if __name__ == "__main__":
    {"tw38": tw38, "orbits": poor, "reports": reports}[sys.argv[1]]()
