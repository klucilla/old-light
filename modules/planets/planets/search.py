"""Every day: the rows that are new or changed in three catalogs. The rule is in hunts/daily-rows.md.

    uv run --locked python -X utf8 -m planets.search --day 2026-12-30 --state <folder> --out <empty folder>
    uv run --locked python -X utf8 -m planets.search --day 2026-12-30 --state <folder> --out <empty folder> --again <id>

Ends with 0 when it searched, 3 when there was nothing new to search (also on the first day, which only keeps the copy: the state
has to be kept then too), and 1 when it could not, with the reason in the last line.
"""

import argparse
import csv
import gzip
import http.client
import http.cookiejar
import io
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from planets import catalogs, density, hunt
from planets.archive import TAP
from planets.catalogs import EXO_EU, NASA, NASA_SYSTEM, OEC_PLANET, OEC_STAR, Planet, key
from planets.hunt import Result, run

RULE = "modules/planets/hunts/daily-rows.md"
OF = {"en": "rows of planets in three lists", "pt": "linhas de planetas em três listas"}
AGENT = {"User-Agent": "OldLight/1.0 (+https://oldlight.refute.science)"}
CATALOGS = {"NASA": "NASA Exoplanet Archive", "EU": "Exoplanet.eu", "OEC": "Open Exoplanet Catalogue"}
ORDER = tuple(CATALOGS)
WHOLE = 0.95  # a shorter file is a broken download
FLOOR = {"NASA": 6000, "EU": 7500, "OEC": 4500}  # planets, on the first day
MOST = 5  # leads in one day
NAMES = 12  # of one planet, for the check
AGAIN = (300, 150)  # seconds for all the downloads of one lead measured again, and without a word from a site. The robot gives it 480
OTHER = (120, 60)  # of these, for a catalog that the lead does not come from
ASK = 20  # shapes in one day before NASA is asked for a paper. In 90 days of changed rows there were 2
SIMPLE = r"https://[\w.-]+/[^\s<>()|\"'`\[\]]{0,400}"  # the only addresses that the robot takes

FAR, STRONG = 9.7, 5
UNITS = (10, 100, 1000, hunt.EARTHS_IN_JUPITER_MASS, hunt.EARTHS_IN_JUPITER_RADIUS)
NEAR = 0.03
COPIED = ("period", "a", "radius", "radius_earth", "mass", "msini", "anymass", "mass_earth", "k", "ratio")
SHAPES = ("unit", "digit", "neighbour", "far")  # the first one that fits gives the lead its name
CHECKS = (*hunt.CHECKS, *density.CHECKS)
STAR = ("st_mass", "st_rad", "st_teff", "dist", "plx")

Fetch = Callable[[str], bytes]


class Down(Exception):
    """A site that did not answer, or that answered with half a file."""


def fetch(url: str, each: float = 240, end: float = math.inf) -> bytes:
    """Up to three tries, of `each` seconds without a word from the site, and nothing after `end`, on the clock of time.monotonic."""
    for wait in (5, 30, 0):
        try:
            body = bytearray()  # Exoplanet.eu comes in 3 million pieces, and adding to bytes copies everything at each one
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=max(0.1, min(each, end - time.monotonic()))) as reply:
                while piece := reply.read1(1 << 20):  # a site that gives one letter at a time would never reach `each`
                    body += piece
                    if time.monotonic() > end:
                        raise TimeoutError("too slow")
                if reply.length:
                    raise EOFError("half a file")
            return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else bytes(body)
        except (OSError, EOFError, http.client.HTTPException) as error:
            if not wait or time.monotonic() + wait >= end:
                raise Down(f"{type(error).__name__}: {str(error)[:100]}") from error
            time.sleep(wait)
    raise AssertionError


def in_time(seconds: float, each: float, end: float = math.inf) -> Fetch:
    """`fetch` with one clock for all that is asked through it, which starts now."""
    end = min(end, time.monotonic() + seconds)
    return lambda url: fetch(url, each, end)


def politely(get: Fetch, pause: float = 1) -> Fetch:
    """The same address only once, a pause between two, and no more questions after the first one without an answer."""
    known, silent = {}, []

    def ask(url: str) -> bytes:
        if silent:
            raise Down(silent[0])
        if url not in known:
            if known:
                time.sleep(pause)
            try:
                known[url] = get(url)
            except Down as error:
                silent.append(str(error))
                raise
        return known[url]

    return ask


def table(body: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(body.decode("utf-8"))))


def nasa_url(which: str, planet: str = "") -> str:
    quoted = planet.replace("'", "''")
    where = f" where pl_name='{quoted}'" if planet else ""
    return f"{TAP}?{urllib.parse.urlencode({'query': catalogs.nasa_query(which) + where, 'format': 'csv'})}"


READ = {
    "NASA": (nasa_url("pscomppars"), lambda b: catalogs.from_nasa(table(b))),
    "EU": (catalogs.EU, lambda b: catalogs.from_eu(table(b))),
    "OEC": (catalogs.OEC, lambda b: catalogs.from_oec(ET.fromstring(b))),
}


# what the robot remembers


def kind(p: Planet) -> str:
    marks = [name for name, on in (("transits", p.transits), ("imaged", p.imaged), ("two stars", p.two_stars)) if on]
    return "; ".join([*marks, p.label]).strip("; ")


def written(p: Planet) -> dict[str, str]:
    return {"kind": kind(p)} | {n: f"{v[0]:.12g}" for n, v in p.values.items()}


def same(a: str, b: str) -> bool:
    if a == b or not a or not b:
        return a == b
    try:
        return math.isclose(float(a), float(b), rel_tol=1e-9)
    except ValueError:
        return False


def changed(before: dict[str, str], now: dict[str, str]) -> set[str]:
    return {n for n in before.keys() | now.keys() if not same(before.get(n, ""), now.get(n, ""))}


def load(path: Path) -> dict[str, dict[str, str]] | None:
    if not path.exists():
        return None
    with path.open(encoding="utf-8", newline="") as f:
        return {r.pop("planet"): {k: v for k, v in r.items() if v} for r in csv.DictReader(f)}


def save(path: Path, rows: dict[str, dict[str, str]]) -> None:
    """Plain text in a fixed order, so that git stores only the lines that changed."""
    columns = sorted({c for r in rows.values() for c in r})
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, ["planet", *columns], restval="", lineterminator="\n")
        out.writeheader()
        out.writerows({"planet": name, **rows[name]} for name in sorted(rows))


def news(before: dict[str, dict[str, str]], planets: list[Planet]) -> dict[str, set[str]]:
    """planet: the names of its numbers that are new. A planet that only changed its name is compared with its old row."""
    here = {p.name for p in planets}
    gone = {key(name): name for name in before if name not in here}
    out = {}
    for p in planets:
        old = before[p.name] if p.name in before else next((before[gone[k]] for k in sorted(p.keys) if k in gone), None)
        now = written(p)
        what = set(now) | {"new"} if old is None else changed(old, now)
        if what:
            out[p.name] = set(now) if "kind" in what else what
    return out


# the shapes of a lead


@dataclass(frozen=True)
class Lead:
    shape: str
    check: str
    rows: tuple[tuple[str, str], ...]  # (catalog, planet), one or two
    star: str
    listed: float
    expected: float
    sigma: float
    uses: frozenset = field(default=frozenset())  # (catalog, planet, number) that it stands on

    @property
    def id(self) -> str:
        name = "-".join((*(c for c, _ in self.rows), self.star, self.check))
        return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("+", " plus ")).strip("-")

    @property
    def times(self) -> float:
        return max(self.listed / self.expected, self.expected / self.listed)

    @property
    def numbers(self) -> dict[str, float]:
        def short(x: float) -> float:
            return float(f"{x:.6g}")

        return {"listed": float(f"{self.listed:.12g}"), "expected": float(f"{self.expected:.12g}"), "times": short(self.times), "sigma": short(self.sigma)}


def digits(text: str) -> int:
    return len(text.replace(".", "").replace("-", "").strip("0"))


def one_digit(a: float, b: float) -> bool:
    """The same number but for one digit: 347 and 547. With the digits that both have."""
    x, y = (f"{v:.12f}".rstrip("0") for v in (a, b))
    places = min(len(x.partition(".")[2]), len(y.partition(".")[2]))
    x, y = f"{a:.{places}f}", f"{b:.{places}f}"
    return len(x) == len(y) and min(digits(x), digits(y)) >= 3 and sum(i != j for i, j in zip(x, y)) == 1


def unit(ratio: float, shift: float = 1) -> bool:
    x = max(ratio, 1 / ratio)
    return any(abs(x / (u * shift) - 1) <= NEAR for u in UNITS)


def strength(ratio: float, sigma: float) -> float:
    return abs(math.log(ratio)) / max(sigma, 1e-6)


def copied(r: Result, siblings: list[Planet]) -> bool:
    v = r.planet.values
    if r.check.name == "temperature" and abs(v["teq"][0] / v["st_teff"][0] - 1) <= NEAR:
        return True
    ours = [n for n in r.check.needs if n in COPIED and n in v and digits(f"{v[n][0]:.12g}") >= 3]
    return any(n in q.values and math.isclose(q.values[n][0], v[n][0], rel_tol=1e-9) for q in siblings if q.name != r.planet.name for n in ours)


def shape(r: Result, siblings: list[Planet]) -> str:
    if not r.flag:
        return ""
    if copied(r, siblings):
        return "neighbour"
    return "far" if max(r.r, 1 / r.r) >= FAR and strength(r.r, r.sigma) >= STRONG else ""


def uses(r: Result) -> frozenset:
    names = [n for n in (*r.check.needs, "e") if n in r.planet.values and (n != "e" or r.check.name == "mass")]
    return frozenset((r.planet.catalog, r.planet.name, n) for n in names)


def stars(planets: list[Planet]) -> dict[str, list[Planet]]:
    out = defaultdict(list)
    for p in planets:
        out[p.star].append(p)
    return out


@dataclass
class Sky:
    planets: dict[str, list[Planet]]
    typical: dict[str, dict[str, float]] = field(default_factory=dict)
    pairs: dict[tuple[str, str], list[tuple[Planet, Planet]]] = field(default_factory=dict)

    def __post_init__(self):
        self.typical = {c: hunt.typical_errors(v) for c, v in self.planets.items()}
        here = [c for c in ORDER if c in self.planets]
        self.pairs = {(a, b): hunt.match(self.planets[a], self.planets[b])[0] for i, a in enumerate(here) for b in here[i + 1 :]}
        self.stars = {c: stars(v) for c, v in self.planets.items()}

    def find(self, catalog: str, name: str) -> Planet | None:
        return next((p for p in self.planets.get(catalog, []) if p.name == name), None)


def every(sky: Sky) -> list[tuple[frozenset, Lead | None]]:
    """All the checks of the day: what each one stands on, and its lead, if it has the shape of one."""
    out = []
    for c, planets in sky.planets.items():
        for p in planets:
            for check in CHECKS:
                if hunt.ready(check, p):
                    r = run(check, p, sky.typical[c])
                    s = shape(r, sky.stars[c][p.star])
                    out.append((uses(r), Lead(s, check.name, ((c, p.name),), p.star, r.listed, r.expected, strength(r.r, r.sigma), uses(r)) if s else None))
    for pairs in sky.pairs.values():
        for q in hunt.compare(pairs, sky.typical):
            both = frozenset((p.catalog, p.name, q.what) for p in (q.first, q.second))
            s = pair_shape(q, sky) if q.flag else ""
            rows = ((q.first.catalog, q.first.name), (q.second.catalog, q.second.name))
            out.append((both, Lead(s, q.what, rows, q.first.star, *q.values, strength(q.r, q.sigma), both) if s else None))
    return out


def pair_shape(q: hunt.Pair, sky: Sky) -> str:
    s = "unit" if unit(q.r) else "digit" if one_digit(*q.values) else ""
    return "" if s and q.what not in STAR and swapped(q, sky) else s


def swapped(q: hunt.Pair, sky: Sky) -> bool:
    """The number of one catalog is the one of another planet of the same star in the other catalog."""
    a, b = q.values
    for p, v in ((q.first, b), (q.second, a)):
        for other in sky.stars[p.catalog][p.star]:
            if other.name != p.name and q.what in other.values and abs(other.values[q.what][0] / v - 1) <= 0.01:
                return True
    return False


# what does not come out


def cells() -> list[tuple[str, set[tuple[str, str, str]]]]:
    """(claim, the same cell under each of its names) for every cell of the two tables behind claims/. A cell is (catalog, planet as
    `key` writes it, number). The weight has several numbers here, because the checks use the one that the row has."""
    short = {v: k for k, v in CATALOGS.items()}
    names = {
        "NASA": {c: n for n, c in (NASA | NASA_SYSTEM).items()},
        "EU": {c: n for n, c in EXO_EU.items()} | {"angular_distance": "angle"},
        "OEC": {c: n for n, c in OEC_PLANET.items()} | {f"star {c}": n for n, c in OEC_STAR.items()} | {"star temperature": "st_teff", "mass": "mass", "distance": "dist"},
    }  # fmt: skip
    weights = {"mass": ("mass", "msini", "anymass"), "msini": ("mass", "msini", "anymass"), "anymass": ("mass", "msini", "anymass", "mass_earth")}
    out = []
    for file in ("01-slips.csv", "01-other-quantity.csv"):
        for r in csv.DictReader((hunt.OUT / file).open(encoding="utf-8")):
            c = short[r["catalog"]]
            number = names[c].get(r["column"])
            out.append((r["claim"], {(c, key(r[x]), n) for x in ("planet", "name_in_catalog") for n in weights.get(number, (number,)) if n}))
    return out


def ours() -> set[tuple[str, str, str]]:
    """Every cell that is already in claims/."""
    out = {x for _, cell in cells() for x in cell}
    for r in csv.DictReader((hunt.OUT / "02-oec-labels.csv").open(encoding="utf-8")):
        out |= {("OEC", key(r["planet"]), n) for n in ("mass", "msini")}
    return out


def stands_on_cells(lead: Lead, sky: Sky) -> set[tuple[str, str, str]]:
    out = set()
    for c, name, number in lead.uses:
        p = sky.find(c, name)
        out |= {(c, k, number) for k in (*p.keys, key(p.star), key(p.name))}
    return out


def is_ours(lead: Lead, sky: Sky, known: set) -> bool:
    exofop = any(number == "teq" and "ExoFOP" in sky.find(c, name).values["teq"][2] for c, name, number in lead.uses)
    return exofop or bool(stands_on_cells(lead, sky) & known)


def papers_of(planet: str, get: Fetch) -> list[Planet]:
    body = get(nasa_url("ps", planet))
    if not body.startswith(b"pl_name"):
        raise Down("NASA did not give the papers")
    return catalogs.from_nasa(table(body))


def in_nasa(lead: Lead, sky: Sky) -> Planet | None:
    """The same planet at NASA, if NASA has it and answered today."""
    first = sky.find(*lead.rows[0])
    if first.catalog == "NASA":
        return first
    return next((a for a, b in sky.pairs.get(("NASA", first.catalog), []) if b is first), None)


def explained(lead: Lead, sky: Sky, get: Fetch) -> str:
    """Why this is not a lead, from the papers in NASA's list. Nothing when they do not explain it."""
    planet = in_nasa(lead, sky)
    if planet is None or (len(lead.rows) == 1 and lead.rows[0][0] != "NASA"):
        return ""
    papers = papers_of(planet.name, get)
    if len(lead.rows) == 1:
        check = next(c for c in CHECKS if c.name == lead.check and hunt.ready(c, planet))
        each = [run(check, p, sky.typical["NASA"]) for p in papers if hunt.ready(check, p)]
        return "each paper agrees with itself, only the mix fails" if each and not any(r.flag for r in each) else ""
    known = [p.values[lead.check][0] for p in papers if lead.check in p.values]
    asked = [lead.expected] if lead.rows[0][0] == "NASA" else [lead.listed, lead.expected]
    return "another paper gives the other number" if all(any(abs(v / x - 1) <= 0.02 for v in known) for x in asked) else ""


# the words and the links

NOUNS = {
    "temperature": ("temperature", "a temperatura"), "size": ("size", "o tamanho"), "size-units": ("size", "o tamanho"), "radius": ("size", "o tamanho"),
    "mass": ("weight", "o peso"), "msini": ("weight", "o peso"), "mass-units": ("weight", "o peso"), "teq": ("temperature", "a temperatura"),
    "density": ("density", "a densidade"), "too-dense": ("density", "a densidade"), "too-light": ("density", "a densidade"), "gravity": ("gravity", "a gravidade"),
    "orbit": ("distance from its star", "a distância até a estrela"), "orbit-in-stars": ("distance from its star", "a distância até a estrela"),
    "a": ("distance from its star", "a distância até a estrela"), "angle": ("distance from its star", "a distância até a estrela"),
    "distance": ("distance from us", "a distância até nós"), "dist": ("distance from us", "a distância até nós"), "period": ("year", "o ano"),
}  # fmt: skip


def words(lead: Lead) -> dict[str, str]:
    en, pt = NOUNS[lead.check]
    n = (f"{lead.times:.1f}" if lead.times < 9.5 else f"{lead.times:,.0f}") if lead.times < 1e6 else ""
    times_en, times_pt = (f"about {n} times", f"cerca de {n.translate(str.maketrans(',.', '.,'))} vezes") if n else ("more than a million times", "mais de um milhão de vezes")
    if lead.check == "too-dense":  # what these two compare with is not another number of the row
        return {"en": f"In a world list, the weight and the size of a planet make it {times_en} as dense as a ball of iron of the same weight.", "pt": f"Em uma lista mundial, o peso e o tamanho de um planeta dão {times_pt} a densidade de uma bola de ferro do mesmo peso."}
    if lead.check == "too-light":
        return {"en": f"In a world list, the weight and the size of a planet make it {times_en} less dense than the puffiest planets that we know.", "pt": f"Em uma lista mundial, o peso e o tamanho de um planeta dão uma densidade {times_pt} menor que a dos planetas mais fofos que conhecemos."}
    return {
        "unit": {"en": f"Two world lists disagree by {times_en} on the {en} of the same planet.", "pt": f"Duas listas mundiais discordam em {times_pt} sobre {pt} do mesmo planeta."},
        "digit": {"en": f"Two world lists give the {en} of the same planet with one digit of difference.", "pt": f"Duas listas mundiais dão {pt} do mesmo planeta com um algarismo de diferença."},
        "neighbour": {"en": f"In a world list, the {en} of a planet does not fit, and one of its numbers is the same as its neighbour's.", "pt": f"Em uma lista mundial, {pt} de um planeta não encaixa, e um dos números dele é igual ao do vizinho."},
        "far": {"en": f"In a world list, the {en} of a planet is {times_en} away from what its other numbers give.", "pt": f"Em uma lista mundial, {pt} de um planeta está a {times_pt} do que os outros números dele dão."},
    }[lead.shape]  # fmt: skip


SAID = {
    "teq": ("temperature of the planet", "K"), "radius_earth": ("size of the planet", "Earth radii"), "radius": ("size of the planet", "Jupiter radii"),
    "mass_earth": ("mass of the planet", "Earth masses"), "anymass": ("mass of the planet", "Jupiter masses"), "mass": ("mass of the planet", "Jupiter masses"),
    "msini": ("mass of the planet × sin of the inclination", "Jupiter masses"), "density": ("density of the planet", "g/cm³"),
    "logg": ("gravity of the planet", "log10 of cm/s²"), "a": ("orbit", "au"), "a_stars": ("orbit", "radii of the star"), "angle": ("orbit, as seen from here", "arcseconds"),
    "k": ("speed of the star, pulled by the planet", "m/s"), "period": ("period", "days"), "e": ("eccentricity", ""), "inc": ("inclination", "degrees"),
    "ratio": ("size of the planet / size of the star", ""), "st_teff": ("temperature of the star", "K"), "st_rad": ("size of the star", "Suns"),
    "st_mass": ("mass of the star", "Suns"), "dist": ("distance from us", "parsecs"), "plx": ("parallax", "milliarcseconds"),
}  # fmt: skip
SUMS = {  # check: what it compares, the unit, and how the expected value is worked out
    "temperature": ("temperature of the planet", "K", "temperature of the star × √(size of the star / (2 × orbit)), with the orbit from Kepler's third law"),
    "size": ("size of the planet", "Earth radii", "size of the star × the ratio of the two sizes"),
    "size-units": ("size of the planet", "Earth radii", "the size in Jupiter radii × 11.209"),
    "mass-units": ("mass of the planet", "Earth masses", "the mass in Jupiter masses × 317.83"),
    "mass": ("mass of the planet × sin of the inclination", "Jupiter masses", "the speed and the mass of the star, the period and the eccentricity"),
    "density": ("density of the planet", "g/cm³", "the mass and the size of the planet"),
    "gravity": ("gravity of the planet", "cm/s²", "the mass and the size of the planet"),
    "orbit": ("orbit", "au", "Kepler's third law, with the mass of the star and the period"),
    "orbit-in-stars": ("orbit", "radii of the star", "Kepler's third law, with the mass of the star and the period, divided by the size of the star"),
    "distance": ("distance from us", "parsecs", "1000 / parallax"),
    "angle": ("orbit, as seen from here", "arcseconds", "the orbit / the distance from us"),
    "too-dense": ("density of the planet", "g/cm³", "a ball of iron with the mass of the planet"),
    "too-light": ("density of the planet", "g/cm³", "the lowest density that the rule takes"),
}


def data(lead: Lead, sky: Sky) -> list[dict]:
    """The numbers that the sum used, as the catalogs have them, and what the sum gives. Of two catalogs, the two numbers."""

    def item(name: str, value: float, unit: str, source: str) -> dict:
        return {"name": name, "value": float(f"{value:.12g}"), "unit": unit, "source": source}

    out = []
    for c, planet in lead.rows:
        values = sky.find(c, planet).values
        used = [n for n in SAID if (c, planet, n) in lead.uses]
        out += [item(SAID[n][0], values[n][0], SAID[n][1], ", ".join(filter(None, (f"{CATALOGS[c]}, row of {planet}", values[n][2])))) for n in used]
    if len(lead.rows) == 2:
        return out
    if lead.check == "mass":  # what `hunt.getter` takes when the row does not say
        for n, v in (("e", 0), ("inc", 90)):
            if n not in used and (n == "e" or "mass" in used):
                out.append(item(SAID[n][0], v, SAID[n][1], "not in the row, taken as this"))
    name, unit, how = SUMS[lead.check]
    if not any(x["value"] == lead.numbers["listed"] and x["unit"] == unit for x in out):
        out.append(item(f"{name}, from the row", lead.listed, unit, "the numbers above"))
    return [*out, item(f"{name}, expected", lead.expected, unit, how)]


def about(lead: Lead, sky: Sky) -> list[str]:
    """The names of the planet and then of its star, as a paper writes them, to find the right place in a long paper."""
    planets = [sky.find(*r) for r in lead.rows]
    exact = [n for p in planets for n in (p.name, *p.names)]
    letters = r"(.+?)(?: |(?<=[\dA-Z)]))\(?[A-Z]*\)?[a-z]|(.+) [B-Z]"  # TOI-402 Ab, WASP-83b, BEBOP-3 (AB)b, Gl 417 C, but not Dimidium
    stars = [p.star for p in planets] + [m[1] or m[2] for p in planets for m in (re.fullmatch(letters, n) for n in p.names) if m]
    once = {}
    for n in (x for n in (*exact, *stars) for x in dict.fromkeys((n, re.sub(r"^(GJ|Gl) ", "Gliese ", n, flags=re.I)))):
        once.setdefault(re.sub(r"[\s_\-.]+", "", n).lower(), n)
    return [n for n in once.values() if re.search(r"[A-Za-z].*\d|\d.*[A-Za-z]|([A-Za-z].*){4}", n)][:NAMES]


def ask_eu(planet: str) -> str:
    """The page of a planet at Exoplanet.eu, by the same search that the page of the catalog makes. The file has no address."""
    browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    page = "https://exoplanet.eu/catalog/"
    first = browser.open(urllib.request.Request(page, headers=AGENT), timeout=60).read().decode("utf-8")
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', first)[1]
    form = {"csrfmiddlewaretoken": token, "query_f": "", "sSearch": planet, "iDisplayStart": 0, "iDisplayLength": 50, "sEcho": 1, "iSortCol_0": 0, "sSortDir_0": "asc", "iSortingCols": 1, "iColumns": 1, "status_1": "on"}
    reply = browser.open(urllib.request.Request(f"{page}json/", urllib.parse.urlencode(form).encode(), AGENT | {"Referer": page}), timeout=60)
    for row in json.loads(reply.read())["aaData"]:
        if m := re.fullmatch(r'<a href="(/catalog/[\w.+%-]+/)">(.*)</a>', row[0]):
            if key(m[2]) == key(planet):
                return "https://exoplanet.eu" + m[1]
    return ""


def cited(page: str, most: int = 3) -> list[str]:
    """The papers on the page of a planet, the newest first, as the catalog puts them."""
    found = re.findall(r'href="\s*(https?://(?:dx\.)?(?:doi\.org|arxiv\.org)/[^"\s]+)\s*"', page)
    return list(dict.fromkeys(u.replace("http://", "https://", 1) for u in found))[:most]


def links(lead: Lead, sky: Sky, raw: dict[str, dict[str, dict]], get: Fetch, eu: Callable[[str], str] = ask_eu) -> list[str]:
    """The line in each catalog, and the papers that it cites. A site that is down only makes the list shorter."""
    out = []
    for c, name in lead.rows:
        if c == "NASA":
            out.append(f"https://exoplanetarchive.ipac.caltech.edu/overview/{urllib.parse.quote(name)}")
            row = raw["NASA"].get(name, {})
            numbers = sorted(n for k, p, n in lead.uses if (k, p) == (c, name))
            for n in numbers:
                out += re.findall(r"href=[\"']?(https?://[^\s\"'>]+)", row.get(f"{NASA.get(n)}_reflink") or "")
        elif c == "EU":
            try:
                page = eu(name)
                out += [page, *cited(get(page).decode("utf-8"))] if page else ["https://exoplanet.eu/catalog/"]
            except (OSError, ValueError, KeyError, TypeError, Down):
                out.append("https://exoplanet.eu/catalog/")
        else:  # this catalog keeps one file for each star, and cites no paper in it
            out.append(f"https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue/blob/master/systems/{urllib.parse.quote(raw['OEC'].get(name, name))}.xml")
    out = [u.replace("http://", "https://", 1) for u in out]
    return [u for u in dict.fromkeys(out) if re.fullmatch(SIMPLE, u)][:10]


# one day


def download(get: Fetch, before: dict[str, dict | None], which: tuple[str, ...] = ORDER) -> tuple[dict[str, list[Planet]], dict[str, dict], dict[str, str]]:
    """Of the catalogs in `which`: (the planets of each one that answered, its lines as they came, why the others did not)."""
    planets, raw, down = {}, {}, {}
    for c in which:
        url, parse = READ[c]
        try:
            body = get(url)
            rows = parse(body)
            least = WHOLE * len(before[c]) if before[c] else FLOOR[c]
            if len(rows) < least:
                raise Down(f"only {len(rows)} planets")
        except (Down, ValueError, KeyError, TypeError, ET.ParseError, csv.Error) as error:
            down[c] = str(error) or type(error).__name__
            continue
        planets[c] = list({p.name: p for p in rows}.values())
        if c == "NASA":
            raw[c] = {r["pl_name"]: r for r in table(body)}
        if c == "OEC":
            raw[c] = {p.findtext("name"): s.findtext("name") for s in ET.fromstring(body).iter("system") for p in s.iter("planet")}
    return planets, raw, down


def pick(leads: list[Lead]) -> tuple[list[Lead], dict[str, str]]:
    """(one lead for each planet, and for each star with the same problem; the others, with the name of the lead that speaks for them).
    The first shape comes first, and then the largest."""
    kept, others = [], {}
    for x in sorted(leads, key=lambda x: (SHAPES.index(x.shape), -x.times, x.rows)):
        first = next((k for k in kept if k.id == x.id or set(k.rows) & set(x.rows)), None)
        if first is None:
            kept.append(x)
        elif first.id != x.id:
            others[x.id] = first.id
    return sorted(kept, key=lambda x: x.id), others


def fresh(stands_on: frozenset, new: dict[str, dict[str, set[str]]]) -> bool:
    return any(number in new.get(c, {}).get(name, ()) for c, name, number in stands_on)


def search(day: str, state: Path, get: Fetch = fetch, eu: Callable[[str], str] = ask_eu) -> tuple[int, dict]:
    """(exit code, search.json). Writes the state only when the day is good."""
    state.mkdir(parents=True, exist_ok=True)
    last = json.loads((state / "last.json").read_text(encoding="utf-8")) if (state / "last.json").exists() else {}
    if last.get("day") == day:
        return last["code"], last["search"]
    before = {c: load(state / f"{c.lower()}.csv") for c in ORDER}
    planets, raw, down = download(get, before)
    if not planets:
        raise Down("no catalog answered: " + "; ".join(f"{CATALOGS[c]}, {why}" for c, why in down.items()))
    sky = Sky(planets)
    first = {c for c in planets if before[c] is None}
    new = {c: news(before[c], v) for c, v in planets.items() if c not in first}
    checks, claimed = every(sky), ours()
    known = {r["id"]: r for r in csv.DictReader((state / "known.csv").open(encoding="utf-8"))} if (state / "known.csv").exists() else {}

    for _, lead in checks:  # what already rings on the first day of a catalog is not news
        if lead and any(c in first for c, _ in lead.rows):
            known.setdefault(lead.id, line(lead, day, "first day"))

    looked, shapes, found, waiting = set(), [], [], set()
    for stands_on, lead in checks:
        if any(c in first for c, _, _ in stands_on) or not fresh(stands_on, new):
            continue
        looked |= {(c, name) for c, name, number in stands_on if number in new[c].get(name, ())}
        if lead and lead.id not in known and not is_ours(lead, sky, claimed):
            shapes.append(lead)
    if len(names := sorted({x.id for x in shapes})) > ASK:
        raise Down(f"{len(names)} places ring in one day, so something broke: {', '.join(names[:8])}")
    ask = politely(get)
    for lead in shapes:
        try:
            if not explained(lead, sky, ask):
                found.append(lead)
        except Down:
            waiting |= {(c, name) for c, name in lead.rows}
    found = [x for x in found if not waiting & set(x.rows)]
    every_one = {x.id: x for x in found}
    found, others = pick(found)
    if len(found) > MOST:
        raise Down(f"{len(found)} leads in one day, so something broke: {', '.join(x.id for x in found[:12])}")

    rows = {(c, name) for c, v in new.items() for name in v}
    left = [{"n": 1, "why": f"a catalog that did not answer: {CATALOGS[c]}"} for c in down]
    left += [{"n": 1, "why": f"a catalog read for the first time, only kept: {CATALOGS[c]}"} for c in sorted(first)]
    if waiting & rows:
        left.append({"n": len(waiting & rows), "why": "NASA did not give the papers of the planet, so its row waits for the next day"})
    if alone := rows - looked - waiting:
        left.append({"n": len(alone), "why": "a new or changed row with nothing beside its new numbers to compare"})
    out = {
        "looked": len(looked - waiting), "of": OF, "rule": RULE, "data": day, "left_out": left,
        "leads": [{"id": x.id, "what": words(x), "numbers": x.numbers, "links": links(x, sky, raw, get, eu)} for x in found],
    }  # fmt: skip
    code = 0 if out["looked"] else 3

    known |= {x.id: line(x, day, "lead") for x in found} | {k: line(every_one[k], day, f"with {v}") for k, v in others.items()}
    for c, v in planets.items():
        now = {p.name: written(p) for p in v}
        for _, name in (w for w in waiting if w[0] == c):
            now.pop(name)
            if before[c] and name in before[c]:
                now[name] = before[c][name]
        save(state / f"{c.lower()}.csv", now)
    with (state / "known.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, KNOWN, lineterminator="\n")
        w.writeheader()
        w.writerows(known[k] for k in sorted(known))
    (state / "last.json").write_text(json.dumps({"day": day, "code": code, "search": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return code, out


KNOWN = ("id", "day", "how", "shape", "check", "catalog", "planet", "catalog_2", "planet_2")


def line(x: Lead, day: str, how: str) -> dict[str, str]:
    rows = [*x.rows, ("", "")][:2]
    return dict(zip(KNOWN, (x.id, day, how, x.shape, x.check, *rows[0], *rows[1])))


def again(name: str, state: Path, get: Fetch | None = None) -> dict:
    """The same lead, from new downloads: the same names in `numbers`. `passes` says if it would still be one.

    Only what the sum uses is asked for, so a site that is down does not hold a lead of another one. The checks inside a catalog look
    at nothing else. A lead between Exoplanet.eu and the Open Exoplanet Catalogue also asks NASA, whose papers may explain it, and
    goes on without it as the search of the day does."""
    end = time.monotonic() + AGAIN[0]
    own = get or in_time(*AGAIN)
    row = next((r for r in csv.DictReader((state / "known.csv").open(encoding="utf-8")) if r["id"] == name), None)
    if row is None:
        raise Down(f"{name} is not in the state")
    rows = [(row[c], row[p]) for c, p in (("catalog", "planet"), ("catalog_2", "planet_2")) if row[c]]
    before, needed = {c: load(state / f"{c.lower()}.csv") for c in ORDER}, tuple(dict.fromkeys(c for c, _ in rows))
    planets = {}
    for c in needed:  # one at a time: the first that is down ends it, and the next one is not blamed for the time that it did not have
        got, _, down = download(own, before, (c,))
        if down:
            raise Down(f"did not answer: {CATALOGS[c]}")
        planets |= got
    if len(needed) == 2 and "NASA" not in needed:
        planets |= download(get or in_time(*OTHER, end), before, ("NASA",))[0]
    sky = Sky(planets)
    both = [sky.find(*r) for r in rows]
    if None in both:
        raise Down("the planet is not in the catalog any more")
    checks = [lead for _, lead in every(sky) if lead and lead.id == name]
    if checks:
        lead = pick(checks)[0][0]
        return {"id": name, "passes": not explained(lead, sky, own), "numbers": lead.numbers, "data": data(lead, sky), "about": about(lead, sky)}
    if len(both) == 2:
        q = next((q for q in hunt.compare([tuple(both)], sky.typical) if q.what == row["check"]), None)
        values = q and (*q.values, strength(q.r, q.sigma), frozenset((p.catalog, p.name, q.what) for p in both))
    else:
        r = next((run(c, both[0], sky.typical[both[0].catalog]) for c in CHECKS if c.name == row["check"] and hunt.ready(c, both[0])), None)
        values = r and (r.listed, r.expected, strength(r.r, r.sigma), uses(r))
    if not values:
        raise Down("the number is not in the catalog any more")
    lead = Lead("far", row["check"], tuple(rows), "", *values)
    return {"id": name, "passes": False, "numbers": lead.numbers, "data": data(lead, sky), "about": about(lead, sky)}


def main() -> int:
    a = argparse.ArgumentParser(description="The rows that are new or changed in three catalogs.")
    a.add_argument("--day", required=True)
    a.add_argument("--state", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--again", metavar="ID")
    a = a.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    try:
        if a.again:
            code, name, body = 0, "again.json", again(a.again, a.state)
        else:
            (code, body), name = search(a.day, a.state), "search.json"
    except Down as error:
        print(error)
        return 1
    (a.out / name).write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{body['looked']} rows looked at, {len(body['leads'])} leads" if name == "search.json" else f"{a.again}: {'still there' if body['passes'] else 'gone'}")
    return code


if __name__ == "__main__":
    sys.exit(main())
