"""Hunt 2: can a planet with this mass and this size exist? The rule is in hunts/02-density.md.

    uv run python -m planets.density            # the count and every flag
    uv run python -m planets.density --write    # and the tables in hunts/
"""

import argparse
import csv
import gzip
import io
import math
import random
import re
import sys
from collections import defaultdict
from collections.abc import Iterable

from planets import catalogs, hunt
from planets.catalogs import Planet
from planets.hunt import EARTHS_IN_JUPITER_MASS, EARTHS_IN_JUPITER_RADIUS, SIGMAS, Check, Get, Result, moved, run

JUPITER = 1.2408  # g/cm3, one Jupiter mass in one Jupiter radius of 71,492 km
FLUFFIEST = 0.03  # g/cm3
FACTOR = 2
SMALLEST = 0.01 / EARTHS_IN_JUPITER_MASS  # the iron formula starts here
NO_END = 1e99


def density(mass: float, radius: float) -> float:
    return JUPITER * mass / radius**3


def iron_radius(mass: float) -> float:
    """Radius of a ball of cold iron, both in Jupiters. Fortney et al. 2007, equation 8, with the corrected numbers."""
    x = math.log10(mass * EARTHS_IN_JUPITER_MASS)
    return (0.0975 * x * x + 0.4938 * x + 0.7932) / EARTHS_IN_JUPITER_RADIUS


def listed(g: Get) -> float:
    return density(g("mass"), g("radius"))


NEEDS = ("mass", "radius")
WHERE = ("EU", "OEC", "NASA")
big_enough = lambda p: p.values["mass"][0] >= SMALLEST
CHECKS = (
    Check("too-dense", NEEDS, listed, lambda g: density(g("mass"), iron_radius(g("mass"))), (1 / NO_END, FACTOR), WHERE, big_enough),
    Check("too-light", NEEDS, listed, lambda g: FLUFFIEST, (1 / FACTOR, NO_END), WHERE, big_enough),
)
# the four ways to swap Earths and Jupiters: (mass, radius) after the repair
REPAIRS = {
    "mass in Earths": (1 / EARTHS_IN_JUPITER_MASS, 1),
    "radius in Earths": (1, 1 / EARTHS_IN_JUPITER_RADIUS),
    "mass divided twice": (EARTHS_IN_JUPITER_MASS, 1),
    "radius divided twice": (1, EARTHS_IN_JUPITER_RADIUS),
    "both in Earths": (1 / EARTHS_IN_JUPITER_MASS, 1 / EARTHS_IN_JUPITER_RADIUS),
}
OPENED = r"^(TOI-261|K2-321|Kepler-125|HD 40503|HD 164604|K2-123|K2-153|K2-174|K2-166|2M0437|USco1621|HD 187129)\b"


def repair(p: Planet) -> str:
    """The unit swaps that would make the density an ordinary one. A hint, never a verdict."""
    m, r = (p.values[n][0] for n in NEEDS)
    return " or ".join(name for name, (a, b) in REPAIRS.items() if 0.3 <= density(m * a, r * b) <= 12)


def looked_at(rows: list[dict]) -> set[str]:
    """The planets on our screen before the rule, by the same conditions as the command of that day."""
    names = set()
    for r in rows:
        if re.search(OPENED, r["name"]):
            names.add(r["name"])
        try:
            m, x = float(r["mass"] or r["mass_sini"]), float(r["radius"])
        except ValueError:
            continue
        if 1.326 * m / x**3 > 100 and x < 0.7:
            names.add(r["name"])
    return names


def known_names() -> set[str]:
    names = {"HD 110113 b", "K2-166 c", "EPIC 22881391 b"}  # the last one is K2-137 b, with digits missing
    for table in ("01-slips.csv", "01-other-quantity.csv"):
        for r in csv.DictReader((hunt.OUT / table).open(encoding="utf-8")):
            names |= {r["planet"], r["name_in_catalog"]}
    return set(map(catalogs.key, names))


def shaken(r: Result, typical: dict[str, float], rng: random.Random) -> Result:
    p, change = r.planet, {}
    for n in NEEDS:
        error = p.values[n][1]
        change[n] = moved(n, p.values[n][0], max(rng.gauss(0, typical[n] if error is None else error), -0.95))
    return run(r.check, p, typical, change)


def false_alarm(results: list[Result], typical: dict[str, float], draws: int = 50, seed: int = 1) -> tuple[float, float]:
    """Flags that errors alone make. First with the listed values as the truth, then with every planet right on the limit."""
    rng = random.Random(seed)
    quiet = [r for r in results if not r.flag]
    as_listed = sum(shaken(r, typical, rng).flag for r in quiet for _ in range(draws)) / draws
    worst = 0
    for r in results:
        for _ in range(draws):
            x = math.log(shaken(r, typical, rng).r / r.r)
            low, high = map(math.log, r.check.normal)
            worst += not low <= x <= high and abs(x) > SIGMAS * r.sigma
    return as_listed, worst / draws


def planted(results: list[Result], typical: dict[str, float], count: int = 500, seed: int = 2) -> dict[str, float]:
    """Put each unit swap in quiet rows. The share that is caught by either check."""
    rng = random.Random(seed)
    quiet = defaultdict(list)
    for r in results:
        quiet[id(r.planet)].append(r)
    rows = [v for v in quiet.values() if not any(r.flag for r in v)]
    out = {}
    for name, (a, b) in REPAIRS.items():
        caught = 0
        for some in rng.choices(rows, k=count):
            m, r = (some[0].planet.values[n][0] for n in NEEDS)
            caught += any(run(x.check, x.planet, typical, {"mass": m / a, "radius": r / b}).flag for x in some)
        out[name] = caught / count
    return out


def at_nasa(p: Planet, w: hunt.World) -> str:
    """Mass and radius of the same planet at NASA, in Jupiters."""
    q = next((q for q in w.planets["NASA"] if q.keys & p.keys), None)
    return " / ".join(f"{q.values[n][0]:.4g}" if n in q.values else "-" for n in NEEDS) if q else ""


def different(names: set[tuple[str, str]], w: hunt.World) -> int:
    """How many different planets, when the same one is in more than one catalog. The same join as in hunt 1."""
    same = {}
    for a, b in (("NASA", "EU"), ("NASA", "OEC"), ("EU", "OEC")):
        for x, y in hunt.match(w.planets[a], w.planets[b])[0]:
            same.setdefault((b, y.name), (a, x.name))

    def root(k):
        while k in same:
            k = same[k]
        return k

    return len({root(k) for k in names})


FIELDS = ("catalog", "check", "planet", "mass", "radius", "density", "limit", "ratio", "sigma", "flag", "seen_before", "repair", "nasa_mass_radius", "partial")


def rows_of(results: list[Result], w: hunt.World, known: set[str]) -> Iterable[dict]:
    for r in results:
        m, x = (r.planet.values[n][0] for n in NEEDS)
        extra = (int(bool(r.planet.keys & known)), repair(r.planet), at_nasa(r.planet, w)) if r.flag else ("", "", "")
        yield dict(zip(FIELDS, (r.planet.catalog, r.check.name, r.planet.name, f"{m:.5g}", f"{x:.5g}", f"{r.listed:.4g}", f"{r.expected:.4g}", f"{r.r:.3g}", f"{r.sigma:.2g}", int(r.flag), *extra, int(r.partial))))  # fmt: skip


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description="Hunt 2: can a planet with this mass and this size exist?")
    a.add_argument("--write", action="store_true")
    a = a.parse_args()
    w, every = hunt.load(), []
    known = known_names() | set(map(catalogs.key, looked_at(catalogs.table("eu"))))
    for p in w.planets["EU"]:  # the other names of the same planets
        if p.keys & known:
            known |= p.keys
    for c in WHERE:
        typical = w.typical[c]
        results = [run(k, p, typical) for p in w.planets[c] for k in CHECKS if hunt.ready(k, p)]
        every += results
        print(f"\n{c}: {len(results) // len(CHECKS)} planets with a mass and a size. Typical errors: " + ", ".join(f"{n} {typical[n]:.0%}" for n in NEEDS))
        for k in CHECKS:
            some = [r for r in results if r.check is k]
            flags = [r for r in some if r.flag]
            one, two = false_alarm(some, typical)
            print(f"  {k.name}: {sum(r.outside for r in some)} outside, {len(flags)} flags, {sum(not r.planet.keys & known for r in flags)} never seen. Errors alone: {one:.1f}, at most {two:.1f}")
        print("  planted and caught: " + ", ".join(f"{n} {x:.0%}" for n, x in planted(results, typical).items()))
    table = list(rows_of(every, w, known))
    print()
    for r in sorted((r for r in table if r["flag"] and r["catalog"] != "NASA"), key=lambda r: (r["catalog"], r["check"], -abs(math.log(float(r["ratio"]))))):
        print(f"{r['catalog']:4} {r['check']:9} {r['planet']:26} m {r['mass']:9} r {r['radius']:8} density {r['density']:9} ratio {r['ratio']:8} sigma {r['sigma']:5} {'seen' if r['seen_before'] else 'NEW '} NASA {r['nasa_mass_radius']:18} {r['repair']}")
    old = {(c, p.name) for c in w.planets for p in w.planets[c] if any(hunt.ready(k, p) for k in hunt.CHECKS)}
    here = {(r.planet.catalog, r.planet.name) for r in every if r.planet.catalog != "NASA"}
    print(f"\nhunt 1: {different(old, w)} planets. This one: {different(here, w)}. Together: {different(old | here, w)}")
    if a.write:
        text = io.StringIO()
        out = csv.DictWriter(text, FIELDS, lineterminator="\n")
        out.writeheader()
        out.writerows(table)
        (hunt.OUT / "02-density.csv.gz").write_bytes(gzip.compress(text.getvalue().encode("utf-8"), 9, mtime=0))
        print(f"02-density.csv.gz: {len(table)} rows")


if __name__ == "__main__":
    main()
