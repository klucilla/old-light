"""Find planet-catalogue values that cannot all be true at once.

Standard library only, no network. Get the two public inputs first:

    curl -o planets.csv "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+pl_name,pl_orbper,pl_rade,pl_trandep,pl_insol,pl_insol_reflink,pl_eqt,pl_eqt_reflink,st_teff,st_rad,st_mass+from+pscomppars+where+tran_flag=1&format=csv"
    git clone https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue

Then:

    python planets_check.py energy  planets.csv
    python planets_check.py kepler  open_exoplanet_catalogue
    python planets_check.py history open_exoplanet_catalogue --since 2014-01-01

Add --list N to print the N worst rows of each check. On Windows, use python -X utf8.

A flag means "the listed values disagree with each other". It does not mean that
a paper is wrong: NASA's composite table mixes values from different papers and
says so. Check a row by hand, at the source, before calling it an error.
"""

import argparse
import csv
import html
import io
import math
import os
import re
import subprocess
import tarfile
import xml.etree.ElementTree as ET
from collections import Counter

T_EARTH = 278.3          # K, no reflection, heat spread over the whole planet, 1 au from the Sun
T_SUN = 5772.0           # K, IAU nominal
R_SUN_IN_EARTH = 109.08  # IAU nominal solar radius / equatorial Earth radius
YEAR = 365.25            # days


def number(text):
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and value > 0 else None


def factor(x):
    """How many times too large or too small. 1 means agreement."""
    return x if x >= 1 else 1 / x


def orbit_au(star_mass, period_days):
    """Kepler's third law, planet mass ignored."""
    return (star_mass * (period_days / YEAR) ** 2) ** (1 / 3)


def plain(cell):
    """The name inside a reference link, for example 'ExoFOP'."""
    return html.unescape(re.sub(r"<[^>]+>", "", cell or "")).strip()


def fits_star(r):
    """Does the listed temperature match the star and the period?"""
    return 0.7 <= r["Teq"] / (T_EARTH * r["S_star"] ** 0.25) <= 1.4


def show(rows, n, line):
    for row in sorted(rows, key=lambda r: -factor(r["ratio"]))[:n]:
        print("       ", line(row))


def by_source(rows, flagged):
    """Which papers or lists do the flagged energy values come from?"""
    total, bad = Counter(r["source"] for r in rows), Counter(r["source"] for r in flagged)
    for source, k in bad.most_common(4):
        if source:
            print(f"    energy from {source}: {k} of {total[source]} ({100 * k / total[source]:.1f}%)")


def energy(path, n):
    with open(path, newline="", encoding="utf-8") as f:
        table = list(csv.DictReader(f))
    print(f"{len(table)} planets in {os.path.basename(path)}")
    temp, star, depth = [], [], []
    for r in table:
        source, t_source = plain(r.get("pl_insol_reflink")), plain(r.get("pl_eqt_reflink"))
        S, Teq = number(r["pl_insol"]), number(r["pl_eqt"])
        P, M, R, T = (number(r[k]) for k in ("pl_orbper", "st_mass", "st_rad", "st_teff"))
        d, Rp = number(r["pl_trandep"]), number(r["pl_rade"])
        S_star = R ** 2 * (T / T_SUN) ** 4 / orbit_au(M, P) ** 2 if P and M and R and T else None
        row = dict(name=r["pl_name"], source=source, t_source=t_source, S=S, Teq=Teq, S_star=S_star)
        if S and Teq:
            temp.append(row | dict(ratio=Teq / (T_EARTH * S ** 0.25)))
        if S and S_star:
            star.append(row | dict(ratio=S / S_star))
        if d and Rp and R:
            d_star = 100 * min(1, Rp / R_SUN_IN_EARTH / R) ** 2  # a planet can be bigger than a white dwarf
            depth.append(row | dict(ratio=d / d_star, d=d, d_star=d_star))

    bad = [r for r in temp if not 0.7 <= r["ratio"] <= 1.4]
    print(f"\nEnergy against temperature: {len(bad)} of {len(temp)} outside 0.7 to 1.4")
    by_source(temp, bad)
    known = [r for r in bad if r["S_star"]]
    fits = Counter(r["source"] for r in known if fits_star(r))
    print(f"    the temperature fits the star, so the energy is the odd one: {sum(fits.values())} of {len(known)}")
    if fits["ExoFOP"]:
        print(f"    the same, for energy from ExoFOP: {fits['ExoFOP']} of {sum(r['source'] == 'ExoFOP' for r in known)}")
        pair = [r for r in temp if r["source"] == r["t_source"] == "ExoFOP"]
        blind = sum(factor(r["S"] / r["S_star"]) > 2 for r in pair if r["S_star"])
        print(f"    both values from ExoFOP: {len(pair)} planets, {sum(r in bad for r in pair)} flagged here, {blind} more than 2x off the star")
    show(bad, n, lambda r: f"{r['name']}: energy {r['S']:g}, temperature {r['Teq']:g} K, ratio {r['ratio']:.2f}")

    for limit in (2, 5):
        off = [r for r in star if factor(r["ratio"]) > limit]
        print(f"\nEnergy against star and period: {len(off)} of {len(star)} off by more than {limit}x")
        by_source(star, off)
    paper = [r for r in off if r["source"] == "ExoFOP" and r["Teq"] and r["t_source"] != "ExoFOP"]
    if paper:
        fit = [r for r in paper if fits_star(r)]
        print(f"    of those from ExoFOP, {len(paper)} have a temperature from a paper, and it fits the star in {len(fit)} ({len({r['t_source'] for r in fit})} papers)")
    show(star, n, lambda r: f"{r['name']}: listed {r['S']:g}, expected {r['S_star']:.3g} (Earth = 1)")

    two, five = (sum(factor(r["ratio"]) > k for r in depth) for k in (2, 5))
    print(f"\nTransit depth against radii: {two} of {len(depth)} off by more than 2x, {five} by more than 5x")
    show(depth, n, lambda r: f"{r['name']}: listed {r['d']:g}%, expected {r['d_star']:.3g}%")


def value(node, tag):
    """Value and symmetric relative error of a tag, or (None, None)."""
    child = node.find(tag)
    v = number(child.text) if child is not None else None
    if v is None:
        return None, None
    errors = [e for e in (number(child.get(k)) for k in ("errorminus", "errorplus")) if e]
    return v, (sum(errors) / len(errors) / v if errors else None)


def planets(texts):
    """Yield (star, planet) from XML texts. Planets that circle a pair of stars are left out."""
    for text in texts:
        for star in ET.fromstring(text).iter("star"):
            for planet in star.findall("planet"):
                yield star, planet


def current(folder):
    systems = os.path.join(folder, "systems")
    for name in sorted(os.listdir(systems)):
        if name.endswith(".xml"):
            with open(os.path.join(systems, name), "rb") as f:
                yield f.read()


def kepler(folder, n):
    rows, certain = [], 0
    for star, planet in planets(current(folder)):
        (M, eM), (P, eP), (a, ea) = value(star, "mass"), value(planet, "period"), value(planet, "semimajoraxis")
        if not (M and P and a):
            continue
        ratio = a / orbit_au(M, P)
        rows.append(dict(name=planet.findtext("name"), ratio=ratio, a=a, a_star=orbit_au(M, P)))
        if ea and factor(ratio) > 1.1:
            sigma = math.sqrt(ea ** 2 + ((eM or 0) / 3) ** 2 + ((eP or 0) * 2 / 3) ** 2)
            certain += abs(math.log(ratio)) > 5 * sigma
    print(f"Kepler's third law: {len(rows)} planets with orbit size, period and star mass")
    for limit in (1.1, 1.25, 2):
        print(f"    off by more than {limit}x: {sum(factor(r['ratio']) > limit for r in rows)}")
    print(f"    off by more than 1.1x and by more than 5 sigma: {certain}")
    show(rows, n, lambda r: f"{r['name']}: listed {r['a']:g} au, expected {r['a_star']:.3g} au")


def history(folder, since, n):
    def git(*args):
        return subprocess.run(["git", "-C", folder, *args], capture_output=True, check=True).stdout

    commit = git("rev-list", "-1", f"--before={since}T00:00:00Z", "HEAD").decode().strip()
    with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", commit, "systems"))) as t:
        old_texts = [t.extractfile(m).read() for m in t.getmembers() if m.isfile() and m.name.endswith(".xml")]

    def table(texts):
        out = {}
        for _, planet in planets(texts):
            data = {k: value(planet, k)[0] for k in ("mass", "radius")}
            for name in planet.findall("name"):
                out[(name.text or "").strip()] = (planet.findtext("name"), data)
        return out

    now, seen, rows = table(current(folder)), set(), []
    for name, (first, old) in table(old_texts).items():
        match = now.get(first) or now.get(name)
        if first in seen or not match:
            continue
        changes = [(factor(match[1][k] / old[k]), k) for k in old if old[k] and match[1][k]]
        if changes:
            seen.add(first)
            rows.append(dict(name=first, ratio=max(changes)[0], what=max(changes)[1]))
    print(f"History since {since} (commit {commit[:9]}): {len(rows)} planets with a mass or radius then and now")
    for limit in (1.01, 1.2, 2):
        k = sum(r["ratio"] > limit for r in rows)
        print(f"    mass or radius changed by more than {limit}x: {k} ({100 * k / len(rows):.0f}%)")
    show(rows, n, lambda r: f"{r['name']}: {r['what']} changed {r['ratio']:.1f}x")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Find planet-catalogue values that disagree with each other.")
    p.add_argument("check", choices=("energy", "kepler", "history"))
    p.add_argument("path")
    p.add_argument("--list", type=int, default=0, metavar="N")
    p.add_argument("--since", default="2014-01-01")
    a = p.parse_args()
    if a.check == "energy":
        energy(a.path, a.list)
    elif a.check == "kepler":
        kepler(a.path, a.list)
    else:
        history(a.path, a.since, a.list)
