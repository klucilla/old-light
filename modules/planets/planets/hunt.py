"""Hunt 1: does each listed value fit its neighbours? The rule is in hunts/01-other-columns.md.

    uv run python -m planets.hunt --half A      counts, false alarm and the largest flags of one half
    uv run python -m planets.hunt --half A --write   also writes hunts/01-half-a.csv.gz
"""

import argparse
import csv
import gzip
import hashlib
import io
import math
import random
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from planets import catalogs
from planets.catalogs import ABSOLUTE, Planet, key
from planets.rules import R_SUN_AU, YEAR

EARTHS_IN_JUPITER_RADIUS = 71492 / 6378.1
EARTHS_IN_JUPITER_MASS = 317.83
JUPITERS_IN_SUN = 1047.57
SUN_IN_JUPITER_RADIUS = 695700 / 71492
SIGMAS = 3
OUT = catalogs.ROOT / "hunts"

Get = Callable[[str], float]


def kepler(g: Get) -> float:
    return (g("st_mass") * (g("period") / YEAR) ** 2) ** (1 / 3)


def warmth(g: Get) -> float:
    return g("st_teff") * math.sqrt(g("st_rad") * R_SUN_AU / (2 * kepler(g)))


def wobble_mass(g: Get) -> float:
    """Mass x sin i, in Jupiters, from the star's wobble in m/s."""
    return g("k") / 203.29 * math.sqrt(1 - g("e") ** 2) * g("st_mass") ** (2 / 3) * g("period") ** (1 / 3)


def seen_mass(g: Get) -> float:
    return g("mass") * math.sin(math.radians(min(max(g("inc"), 1), 179)))


@dataclass(frozen=True)
class Check:
    name: str
    needs: tuple[str, ...]
    listed: Callable[[Get], float]
    expected: Callable[[Get], float]
    normal: tuple[float, float]
    catalogs: tuple[str, ...]
    allowed: Callable[[Planet], bool] = lambda p: True


def one_star(p: Planet) -> bool:
    return not p.two_stars


def calm(p: Planet) -> bool:
    return one_star(p) and p.transits and not p.imaged and p.values.get("e", (0,))[0] <= 0.5


def sharp(p: Planet) -> bool:
    error = p.values["plx"][1]
    return error is not None and error < 0.2


STAR = ("st_mass", "period")
CHECKS = [
    Check("temperature", ("teq", "st_teff", "st_rad", *STAR), lambda g: g("teq"), warmth, (0.7, 1.4), ("NASA", "EU", "OEC"), calm),
    Check("size", ("radius_earth", "ratio", "st_rad"), lambda g: g("radius_earth"), lambda g: g("ratio") * g("st_rad") * SUN_IN_JUPITER_RADIUS * EARTHS_IN_JUPITER_RADIUS, (0.8, 1.25), ("NASA",)),
    Check("size-units", ("radius_earth", "radius"), lambda g: g("radius_earth"), lambda g: g("radius") * EARTHS_IN_JUPITER_RADIUS, (0.97, 1.03), ("NASA",)),
    Check("mass-units", ("mass_earth", "anymass"), lambda g: g("mass_earth"), lambda g: g("anymass") * EARTHS_IN_JUPITER_MASS, (0.97, 1.03), ("NASA",)),
    Check("mass", ("msini", "k", *STAR), lambda g: g("msini"), wobble_mass, (0.67, 1.5), ("NASA", "EU"), one_star),
    Check("mass", ("mass", "inc", "k", *STAR), seen_mass, wobble_mass, (0.67, 1.5), ("NASA", "EU"), one_star),
    Check("density", ("density", "anymass", "radius"), lambda g: g("density"), lambda g: 1.2408 * g("anymass") / g("radius") ** 3, (0.5, 2), ("NASA",), lambda p: p.label == "Mass"),
    Check("gravity", ("logg", "mass", "radius"), lambda g: 10 ** g("logg"), lambda g: 2479 * g("mass") / g("radius") ** 2, (0.5, 2), ("EU",)),
    Check("orbit", ("a", *STAR), lambda g: g("a"), kepler, (0.8, 1.25), ("NASA", "EU", "OEC"), one_star),
    Check("orbit-in-stars", ("a_stars", "st_rad", *STAR), lambda g: g("a_stars"), lambda g: kepler(g) / (g("st_rad") * R_SUN_AU), (0.67, 1.5), ("NASA",), one_star),
    Check("distance", ("dist", "plx"), lambda g: g("dist"), lambda g: 1000 / g("plx"), (0.8, 1.25), ("NASA",), sharp),
    Check("angle", ("angle", "a", "dist"), lambda g: g("angle"), lambda g: g("a") / g("dist"), (0.8, 1.25), ("EU",)),
]  # fmt: skip
# units are fixed numbers, so an error bar says nothing about them
UNITS = ("size-units", "mass-units")
# numbers that a slip leaves behind. Only where the ratio is one value to the first power.
SLIPS = {1000: "x1000", 100: "x100", 10: "x10", 317.83: "Earth and Jupiter masses", 11.209: "Earth and Jupiter sizes", 3.2616: "light years and parsecs", 2: "x2"}
STRAIGHT = ("size", "size-units", "mass", "mass-units", "density", "orbit", "orbit-in-stars", "distance", "angle")


def slip(ratio: float, shift: float = 1) -> str:
    x = max(ratio, 1 / ratio)
    return next((name for f, name in SLIPS.items() if abs(x / (f * shift) - 1) <= 0.03), "")


def by_chance(ratios: list[float]) -> float:
    """How many flags land near a slip number that means nothing."""
    shifts = (1.1, 1.2, 1 / 1.1, 1 / 1.2)
    return sum(bool(slip(x, s)) for x in ratios for s in shifts) / len(shifts)


@dataclass(frozen=True)
class Result:
    check: Check
    planet: Planet
    listed: float
    expected: float
    sigma: float
    partial: bool  # at least one value has no published error

    @property
    def r(self) -> float:
        return self.listed / self.expected

    @property
    def outside(self) -> bool:
        return not self.check.normal[0] <= self.r <= self.check.normal[1]

    @property
    def flag(self) -> bool:
        return self.outside and abs(math.log(self.r)) > SIGMAS * self.sigma

    @property
    def slip(self) -> str:
        return slip(self.r) if self.check.name in STRAIGHT else ""


def typical_errors(planets: Iterable[Planet]) -> dict[str, float]:
    seen = defaultdict(list)
    for p in planets:
        for name, (_, error, _) in p.values.items():
            if error is not None:
                seen[name].append(error)
    return {name: statistics.median(v) for name, v in seen.items()}


def getter(p: Planet, change: dict[str, float] | None = None) -> Get:
    change = change or {}

    def g(name: str) -> float:
        if name in change:
            return change[name]
        if name in p.values:
            return p.values[name][0]
        return {"e": 0.0, "inc": 90.0}[name]

    return g


def ready(c: Check, p: Planet) -> bool:
    return p.catalog in c.catalogs and all(n in p.values or (n == "inc" and p.transits) for n in c.needs) and c.allowed(p)


def moved(name: str, v: float, step: float) -> float:
    x = v + step if name in ABSOLUTE else v * (1 + step)
    return min(max(x, 0), 0.95) if name == "e" else x


def run(c: Check, p: Planet, typical: dict[str, float], change: dict[str, float] | None = None) -> Result:
    g = getter(p, change)
    listed, expected = c.listed(g), c.expected(g)
    base, total, partial = math.log(listed / expected), 0.0, False
    if c.name in UNITS:  # one number written in two units: only the rounding may differ
        room = sum(p.rounding.get(n, 0) / g(n) for n in c.needs)
        return Result(c, p, listed, expected, room / SIGMAS, False)
    used = [n for n in dict.fromkeys((*c.needs, "e")) if n in p.values and (n != "e" or c.name == "mass")]
    for n in used:
        error = p.values[n][1]
        if error is None:
            error, partial = typical.get(n, 0.0), True
        sides = [getter(p, (change or {}) | {n: moved(n, g(n), step)}) for step in (error, -error if n in ABSOLUTE else max(-error, -0.95))]
        total += max(abs(math.log(c.listed(h) / c.expected(h)) - base) for h in sides) ** 2
    return Result(c, p, listed, expected, math.sqrt(total), partial)


def run_all(planets: Iterable[Planet], typical: dict[str, float]) -> list[Result]:
    return [run(c, p, typical) for p in planets for c in CHECKS if ready(c, p)]


# false alarm


def only_errors(results: list[Result], typical: dict[str, float], draws: int = 50, seed: int = 1) -> dict[tuple[str, str], tuple[float, float]]:
    """Make each check true, move the values inside their errors. Mean flags per run: (range alone, full rule)."""
    rng = random.Random(seed)
    counts = defaultdict(lambda: [0, 0])
    for r in results:
        if r.check.name in UNITS:
            continue
        p, base = r.planet, math.log(r.r)
        g = getter(p)
        used = [n for n in dict.fromkeys((*r.check.needs, "e")) if n in p.values and (n != "e" or r.check.name == "mass")]
        for _ in range(draws):
            change = {}
            for n in used:
                error = p.values[n][1]
                step = rng.gauss(0, typical.get(n, 0.0) if error is None else error)
                change[n] = moved(n, g(n), step if n in ABSOLUTE else max(step, -0.95))
            h = getter(p, change)
            x = math.log(r.check.listed(h) / r.check.expected(h)) - base
            out = not math.log(r.check.normal[0]) <= x <= math.log(r.check.normal[1])
            counts[p.catalog, r.check.name][0] += out
            counts[p.catalog, r.check.name][1] += out and abs(x) > SIGMAS * r.sigma
    return {k: (a / draws, b / draws) for k, (a, b) in counts.items()}


def planted(results: list[Result], typical: dict[str, float], count: int = 500, seed: int = 2) -> dict[tuple[str, str], tuple[int, int]]:
    """Multiply one value of a quiet row by 3, 10, 1/3 or 1/10. How many are caught: (caught, planted)."""
    rng = random.Random(seed)
    groups = defaultdict(list)
    for r in results:
        if not r.flag:
            groups[r.planet.catalog, r.check.name].append(r)
    out = {}
    for name, rows in groups.items():
        caught = 0
        picks = rng.choices(rows, k=count)
        for r in picks:
            n = rng.choice([n for n in r.check.needs if n not in ABSOLUTE])
            fake = {n: r.planet.values[n][0] * rng.choice((3, 10, 1 / 3, 1 / 10))}
            caught += run(r.check, r.planet, typical, fake).flag
        out[name] = (caught, count)
    return out


# the same planet in two catalogs

COMPARED = {"period": 1.05, "a": 1.25, "radius": 1.25, "mass": 1.5, "msini": 1.5, "teq": 1.4, "dist": 2}


@dataclass(frozen=True)
class Pair:
    first: Planet
    second: Planet
    what: str
    sigma: float

    @property
    def values(self) -> tuple[float, float]:
        return self.first.values[self.what][0], self.second.values[self.what][0]

    @property
    def r(self) -> float:
        a, b = self.values
        return b / a

    @property
    def flag(self) -> bool:
        x = abs(math.log(self.r))
        return x > math.log(COMPARED[self.what]) and x > SIGMAS * self.sigma


def apart(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Arcminutes between two places in the sky. Good for small angles."""
    dx = (a[0] - b[0] + 180) % 360 - 180
    return math.hypot(dx * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 60


def match(first: list[Planet], second: list[Planet]) -> tuple[list[tuple[Planet, Planet]], int]:
    """Same name and same place. Returns the pairs and how many names matched with another place."""
    names = {k: p for p in second for k in p.keys}
    pairs, elsewhere = [], 0
    for p in first:
        found = next((names[k] for k in sorted(p.keys) if k in names), None)
        if not found:
            continue
        if p.position and found.position and apart(p.position, found.position) <= 2:
            pairs.append((p, found))
        else:
            elsewhere += 1
    return pairs, elsewhere


def compare(pairs: list[tuple[Planet, Planet]], typical: dict[str, dict[str, float]]) -> list[Pair]:
    out = []
    for a, b in pairs:
        for what in COMPARED:
            if what in a.values and what in b.values and (what != "teq" or a.transits):
                errors = [typical[p.catalog].get(what, 0.0) if p.values[what][1] is None else p.values[what][1] for p in (a, b)]
                errors = [-math.log(1 - min(e, 0.95)) for e in errors]
                out.append(Pair(a, b, what, math.hypot(*errors)))
    return out


# loading


def half(star: str) -> str:
    return "AB"[hashlib.sha256(key(star).lower().encode()).digest()[0] % 2]


@dataclass
class World:
    planets: dict[str, list[Planet]]
    papers: dict[str, list[Planet]]  # NASA's ps, by planet
    typical: dict[str, dict[str, float]]


def load() -> World:
    planets = {
        "NASA": catalogs.from_nasa(catalogs.table("pscomppars")),
        "EU": catalogs.from_eu(catalogs.table("eu")),
        "OEC": catalogs.from_oec(ET.fromstring(gzip.decompress((catalogs.RAW / "oec.xml.gz").read_bytes()))),
    }
    for p in planets["NASA"]:
        p.half = half(p.star)
    for c in ("EU", "OEC"):  # a planet that NASA also has goes to NASA's half
        for p in planets[c]:
            p.half = half(p.star)
        for a, b in match(planets["NASA"], planets[c])[0]:
            b.half = a.half
    papers = defaultdict(list)
    for p in catalogs.from_nasa(catalogs.table("ps")):
        papers[p.name].append(p)
    return World(planets, papers, {c: typical_errors(v) for c, v in planets.items()})


def label(r: Result, w: World) -> str:
    """Does the check also fail with the numbers of one paper at a time?"""
    if r.planet.catalog != "NASA":
        return ""
    each = [run(r.check, p, w.typical["NASA"]) for p in w.papers[r.planet.name] if ready(r.check, p)]
    if not each:
        return "cannot tell"
    return "one paper" if any(x.flag for x in each) else "mixed"


def second_opinion(p: Pair, w: World) -> str:
    """Does some paper in NASA's list give the value of the other catalog?"""
    nasa = p.first if p.first.catalog == "NASA" else None
    if not nasa:
        return ""
    other = p.values[1]
    known = [q.values[p.what][0] for q in w.papers[nasa.name] if p.what in q.values]
    if any(abs(v / other - 1) <= 0.02 for v in known):
        return "another paper"
    if p.what == "period":
        for q in w.planets["NASA"]:
            if q.star == nasa.star and q is not nasa and "period" in q.values and abs(q.values["period"][0] / other - 1) <= 0.01:
                return f"period of {q.name}"
    return "unexplained"


def odd_one(p: Pair, w: World) -> str:
    """The catalog that is alone, when the planet is in all three and the other two agree."""
    group = {p.first.catalog: p.first, p.second.catalog: p.second}
    third = next(c for c in ("NASA", "EU", "OEC") if c not in group)
    for q in w.planets[third]:
        if q.keys & (p.first.keys | p.second.keys) and p.what in q.values:
            v, cut = q.values[p.what][0], COMPARED[p.what]
            close = [c for c, x in group.items() if 1 / cut <= x.values[p.what][0] / v <= cut]
            return next(c for c in group if c != close[0]) if len(close) == 1 else ""
    return ""


FIELDS = ("half", "catalog", "check", "planet", "listed", "expected", "ratio", "sigma", "flag", "label", "slip", "partial")


def rows_of(results: list[Result], w: World) -> Iterable[dict]:
    for r in results:
        yield dict(zip(FIELDS, (r.planet.half, r.planet.catalog, r.check.name, r.planet.name, f"{r.listed:.4g}", f"{r.expected:.4g}", f"{r.r:.3g}", f"{r.sigma:.2g}", int(r.flag), label(r, w) if r.flag else "", r.slip if r.flag else "", int(r.partial))))  # fmt: skip


def write(name: str, rows: list[dict]) -> None:
    text = io.StringIO()
    out = csv.DictWriter(text, rows[0], lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    (OUT / name).write_bytes(gzip.compress(text.getvalue().encode("utf-8"), 9, mtime=0))
    print(f"{name}: {len(rows)} rows")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Hunt 1: does each listed value fit its neighbours?")
    p.add_argument("--half", choices="AB", required=True)
    p.add_argument("--list", type=int, default=10, metavar="N")
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    w = load()
    mine = {c: [x for x in v if x.half == a.half] for c, v in w.planets.items()}
    results = [r for c, v in mine.items() for r in run_all(v, w.typical[c])]
    groups = defaultdict(list)
    for r in results:
        groups[r.planet.catalog, r.check.name].append(r)
    errors, caught = {}, {}
    for c in mine:
        some = [r for r in results if r.planet.catalog == c]
        errors |= only_errors(some, w.typical[c])
        caught |= planted(some, w.typical[c])

    print(f"half {a.half}: " + ", ".join(f"{c} {len(v)} planets" for c, v in mine.items()))
    print("catalog check           checked outside flagged | mixed one-paper cannot-tell | errors alone: range, rule | planted caught")
    for g, rows in groups.items():
        flags = [r for r in rows if r.flag]
        names = Counter(label(r, w) for r in flags)
        e = errors.get(g, (0, 0))
        print(f"{g[0]:7} {g[1]:15} {len(rows):7} {sum(r.outside for r in rows):7} {len(flags):7} | {names['mixed']:5} {names['one paper']:9} {names['cannot tell']:11} | {e[0]:10.1f} {e[1]:6.2f}       | {caught[g][0] / caught[g][1]:.0%}")

    print("\none paper against itself (ps, every row of the same planets)")
    alone = [run(c, q, w.typical["NASA"]) for x in mine["NASA"] for q in w.papers[x.name] for c in CHECKS if ready(c, q)]
    for name in dict.fromkeys(r.check.name for r in alone):
        some = [r for r in alone if r.check.name == name]
        print(f"  {name:15} {sum(r.flag for r in some):5} of {len(some)}")

    print("\ntwo catalogs")
    disagree = []
    for x, y in (("NASA", "EU"), ("NASA", "OEC"), ("EU", "OEC")):
        pairs, elsewhere = match(mine[x], w.planets[y])
        both = compare(pairs, w.typical)
        print(f"  {x} and {y}: {len(pairs)} planets in both, {elsewhere} names with another place in the sky")
        for what in COMPARED:
            some = [q for q in both if q.what == what]
            flags = [q for q in some if q.flag]
            names = Counter(second_opinion(q, w) for q in flags)
            swapped = sum(n for k, n in names.items() if k.startswith("period of"))
            print(f"    {what:7} {len(flags):5} of {len(some):5} | another paper {names['another paper']}, unexplained {names['unexplained']}, swapped letters {swapped}, slips {sum(bool(slip(q.r)) for q in flags)} (by chance {by_chance([q.r for q in flags]):.1f})")
        disagree += both

    print("\nslips inside one catalog, and how many would land there by chance")
    for c in mine:
        ratios = [r.r for r in results if r.planet.catalog == c and r.flag and r.check.name in STRAIGHT]
        print(f"  {c}: {dict(Counter(slip(x) for x in ratios if slip(x)))} of {len(ratios)}, by chance {by_chance(ratios):.1f}")

    print("\nlargest flags")
    for g, rows in groups.items():
        for r in sorted((r for r in rows if r.flag), key=lambda r: -abs(math.log(r.r)))[: a.list]:
            sources = "; ".join(f"{n}={r.planet.values[n][0]:g} [{r.planet.values[n][2]}]" for n in r.check.needs if n in r.planet.values)
            print(f"  {g[0]} {g[1]}: {r.planet.name} {r.listed:.4g} against {r.expected:.4g} ({r.r:.3g}x, {abs(math.log(r.r)) / (r.sigma or 1e-9):.0f} sigma, {label(r, w)} {r.slip}) {sources} {r.planet.paper}")
    for what in COMPARED:
        some = [q for q in disagree if q.flag and q.what == what and q.first.catalog == "NASA" and second_opinion(q, w) != "another paper"]
        for q in sorted(some, key=lambda q: -abs(math.log(q.r)))[: 2 * a.list]:
            print(f"  NASA/{q.second.catalog} {what}: {q.first.name} {q.values[0]:g} against {q.values[1]:g} ({q.r:.3g}x) {second_opinion(q, w)}; alone: {odd_one(q, w) or '?'}; {slip(q.r)}")

    if a.write:
        write(f"01-half-{a.half.lower()}.csv.gz", list(rows_of(results, w)))
        write(f"01-half-{a.half.lower()}-two-catalogs.csv.gz", [
            {"half": a.half, "first": q.first.catalog, "second": q.second.catalog, "what": q.what, "planet": q.first.name, "first_value": f"{q.values[0]:.5g}", "second_value": f"{q.values[1]:.5g}", "ratio": f"{q.r:.3g}", "flag": int(q.flag), "label": second_opinion(q, w) if q.flag else "", "alone": odd_one(q, w) if q.flag else "", "slip": slip(q.r) if q.flag else ""}
            for q in disagree
        ])  # fmt: skip


if __name__ == "__main__":
    main()
