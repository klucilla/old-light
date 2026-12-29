"""How often the daily search rings when it should not, and what it catches. The rule is in hunts/daily-rows.md.

    uv run python -m planets.catalogs            # the three files and NASA's list of papers, into raw/
    uv run python -m planets.search_alarm        # the counts
    uv run python -m planets.search_alarm --list   # and every place that rings
"""

import argparse
import csv
import datetime as dt
import gzip
import math
import random
import sys
import urllib.parse
from collections import Counter, defaultdict

from planets import catalogs, hunt, search
from planets.archive import TAP
from planets.catalogs import key
from planets.search import ORDER, Lead, Sky

DAYS = 90
FILES = {"NASA": "pscomppars.csv.gz", "EU": "eu.csv.gz", "OEC": "oec.xml.gz"}


def disk(name: str) -> bytes:
    return gzip.decompress((catalogs.RAW / name).read_bytes())


class Papers:
    """NASA's list of papers from the disk, in place of one question for each planet."""

    def __init__(self):
        text = disk("ps.csv.gz").decode("utf-8")
        self.head, *rows = text.splitlines(keepends=True)
        self.rows = defaultdict(list)
        for line, r in zip(rows, csv.DictReader([self.head, *rows])):
            self.rows[r["pl_name"]].append(line)

    def __call__(self, url: str) -> bytes:
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["query"][0]
        planet = query.partition("pl_name='")[2][:-1].replace("''", "'")
        return (self.head + "".join(self.rows[planet])).encode()


def recent(last: str) -> dict[str, set[str]]:
    """The planets with a change in the last days. The Open Exoplanet Catalogue does not say, and almost never changes."""
    since = f"{dt.date.fromisoformat(last) - dt.timedelta(days=DAYS)}"
    path = catalogs.RAW / "ps-dates.csv.gz"
    if not path.exists():
        catalogs.download(f"{TAP}?{urllib.parse.urlencode({'query': 'select pl_name,rowupdate,releasedate from ps', 'format': 'csv'})}", path.name)
    nasa = {r["pl_name"] for r in search.table(disk(path.name)) if since < max(r["rowupdate"] or "", r["releasedate"] or "")[:10] <= last}
    return {"NASA": nasa, "EU": {r["name"] for r in catalogs.table("eu") if r["updated"] > since}, "OEC": set()}


def ringing(checks: list, sky: Sky, who: dict[str, set[str]], claimed: set, papers: Papers) -> tuple[list[Lead], int]:
    """(the leads when all these rows are new, how many of them have something to compare)."""
    found, looked = [], set()
    for stands_on, lead in checks:
        here = {(c, name) for c, name, _ in stands_on if name in who[c]}
        looked |= here
        if here and lead and not search.is_ours(lead, sky, claimed) and not search.explained(lead, sky, papers):
            found.append(lead)
    return search.pick(found)[0], len(looked)


def planted(sky: Sky, count: int, rng: random.Random) -> dict[str, tuple[int, int]]:
    """A slip of each kind in rows that are quiet. How many ring in any shape."""
    out = {}
    quiet = [(c, p) for c in ORDER for p in sky.planets[c] if not any(hunt.run(k, p, sky.typical[c]).flag for k in search.CHECKS if hunt.ready(k, p))]
    kinds = {
        "Earths in a column of Jupiters, mass": (("mass", "msini"), lambda v, p: v * hunt.EARTHS_IN_JUPITER_MASS),
        "Earths in a column of Jupiters, size": (("radius",), lambda v, p: v * hunt.EARTHS_IN_JUPITER_RADIUS),
        "km/s in a column of m/s": (("k",), lambda v, p: v / 1000),
        "the point one place away": (("period", "a", "radius", "mass", "msini", "teq", "dist"), lambda v, p: v * rng.choice((10, 0.1))),
        "one wrong digit in the period": (("period",), wrong_digit(rng)),
        "the number of the neighbour": (("period", "a", "radius", "mass", "msini", "k"), None),
        "the heat of the star": (("teq",), lambda v, p: p.values["st_teff"][0] if "st_teff" in p.values else v),
    }
    partners = defaultdict(list)
    for (a, b), pairs in sky.pairs.items():
        for x, y in pairs:
            partners[a, x.name].append((x, y, 0))
            partners[b, y.name].append((x, y, 1))
    for kind, (names, slip) in kinds.items():
        caught = tried = 0
        while tried < count:
            c, p = rng.choice(quiet)
            some = [n for n in names if n in p.values]
            family = [q for q in sky.stars[c][p.star] if q is not p]
            if not some or (c == "NASA" and "teq" in some and "ExoFOP" in p.values["teq"][2]):
                continue
            n = rng.choice(some)
            if slip is None:
                family = [q for q in family if n in q.values]
                if not family:
                    continue
                new = rng.choice(family).values[n][0]
            else:
                new = slip(p.values[n][0], p)
            if math.isclose(new, p.values[n][0], rel_tol=1e-9):
                continue
            tried += 1
            values = dict(p.values) | {n: (new, *p.values[n][1:])}
            if c == "NASA" and n in ("mass", "msini"):
                values["anymass"] = values[n]
            fake = catalogs.Planet(**(p.__dict__ | {"values": values}))
            caught += bool(rings(fake, p, sky, partners[c, p.name]))
        out[kind] = (caught, tried)
    return out


def rings(fake, real, sky: Sky, partners: list) -> bool:
    family = sky.stars[fake.catalog][fake.star]
    if any(search.shape(hunt.run(k, fake, sky.typical[fake.catalog]), family) for k in search.CHECKS if hunt.ready(k, fake)):
        return True
    pairs = [(fake, y) if side == 0 else (x, fake) for x, y, side in partners]
    return any(q.flag and search.pair_shape(q, sky) for q in hunt.compare(pairs, sky.typical))


def wrong_digit(rng: random.Random):
    def slip(v: float, p) -> float:
        text = f"{v:.7g}"
        where = [i for i, x in enumerate(text) if x.isdigit()][: 2 if v >= 10 else 1]  # a digit that matters
        if "e" in text or v < 1:
            return v
        i = rng.choice(where)
        return float(text[:i] + rng.choice([d for d in "123456789" if d != text[i]]) + text[i + 1 :])

    return slip


def by_chance(sky: Sky, rng: random.Random) -> dict[str, float]:
    flags = [q for pairs in sky.pairs.values() for q in hunt.compare(pairs, sky.typical) if q.flag]
    shifts = (1.1, 1.2, 1 / 1.1, 1 / 1.2)
    ratios = [q.r for q in flags]
    digit = sum(search.one_digit(q.values[0], float(f"{q.values[0] * rng.choice(ratios):.{search.digits(f'{q.values[1]:.12g}')}g}")) for _ in range(20) for q in flags) / 20
    return {"flagged pairs": len(flags), "digit, as they are": sum(search.one_digit(*q.values) for q in flags), "digit, shuffled": digit,
            "unit, as they are": sum(search.unit(r) for r in ratios), "unit, near other numbers": sum(search.unit(r, s) for r in ratios for s in shifts) / len(shifts)}  # fmt: skip


def answer_key(checks: list, sky: Sky) -> tuple[Counter, Counter]:
    """How many planets of our claims ring, by claim. The list of what is ours is off, and the filters too."""
    names = defaultdict(set)
    short = {v: k for k, v in search.CATALOGS.items()}
    for file in ("01-slips.csv", "01-other-quantity.csv"):
        for r in csv.DictReader((hunt.OUT / file).open(encoding="utf-8")):
            names[r["claim"]].add((short[r["catalog"]], key(r["name_in_catalog"])))
    loud = {(c, k) for _, lead in checks if lead for c, name in lead.rows for k in sky.find(c, name).keys}
    return Counter({c: len(v & loud) for c, v in names.items()}), Counter({c: len(v) for c, v in names.items()})


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser()
    a.add_argument("--list", action="store_true")
    a.add_argument("--last", default="2026-12-27", help="the day of the files in raw/")
    a = a.parse_args()
    planets = {c: list({p.name: p for p in search.READ[c][1](disk(FILES[c]))}.values()) for c in ORDER}
    sky, papers, claimed, rng = Sky(planets), Papers(), search.ours(), random.Random(1)
    checks, moved = search.every(sky), recent(a.last)

    def report(title: str, who: dict[str, set[str]]) -> None:
        found, looked = ringing(checks, sky, who, claimed, papers)
        rows = sum(len(who[c] & {p.name for p in planets[c]}) for c in ORDER)
        print(f"{title}: {rows} rows, {looked} with something to compare, {len(found)} ring {dict(Counter(x.shape for x in found))}")
        for x in found if a.list else ():
            print(f"    {x.shape:9} {x.check:12} {x.rows} {x.listed:.6g} against {x.expected:.6g}, {x.times:.4g} times, {x.sigma:.1f} sigma")

    for c in ORDER[:2]:
        report(f"{c}, changed in the last {DAYS} days", {k: moved[k] if k == c else set() for k in ORDER})
    report("both together", moved)
    still = [(c, p.name) for c in ORDER for p in planets[c] if p.name not in moved[c]]
    drawn = rng.sample(still, 2000)
    report("2,000 rows with no change", {c: {n for k, n in drawn if k == c} for c in ORDER})
    report("every row with no change", {c: {n for k, n in still if k == c} for c in ORDER})
    print("by chance:", {k: round(v, 1) for k, v in by_chance(sky, rng).items()})
    loud, all_of = answer_key(checks, sky)
    print(f"answer key: {sum(loud.values())} of {sum(all_of.values())}")
    for c in sorted(all_of):
        print(f"    {c}: {loud[c]} of {all_of[c]}")
    for kind, (n, of) in planted(sky, 500, rng).items():
        print(f"planted, {kind}: {n / of:.0%}")


if __name__ == "__main__":
    main()
