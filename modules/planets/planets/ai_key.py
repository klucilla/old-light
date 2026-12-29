"""Cases with a known answer, to test the check that the AI makes: hunts/ai-key.json.

    uv run python -m planets.ai_key --list    # who is in the list, and who the rule of today would mark, without drawing
    uv run python -m planets.ai_key           # draws and writes the file

Each case is a lead of the daily search, made by the same functions, from the tables of 27 December 2026 in raw/.
The rule was written before the first draw. What changed since then is in "Changes".

- **Only what hunts 1 and 2 marked.** `rule` is the rule that marked the row: the daily one if it would mark it today, else the one
  of its hunt. `today` says which, and it is not for the AI. That the row is already in our findings does not count here, as in the
  answer key of the search.
- **Real:** rows of Exoplanet.eu that the catalog corrected or explained after our notice. Left out: K2-168, too small to be a flag, and 11 of the 17 rows with the wobble of the star. The page
  of those 11 cites their paper with an address that opens another paper, so nobody could check them from the link. And the
  cells that the catalog did not touch: LHS 1610 b, TOI-677 b and TOI-2374 b.
- **Not real:** alarms that a paper explained, 1.5 times away or more, with the paper on arXiv and cited by the catalog for that
  planet. Left out: Kepler-62 c and Kepler-953 Ab, because the catalog does not cite
  the paper, and every row where the paper only prints the number, or prints numbers that do not fit each other. There the
  catalog is right and the number may still be wrong, so the case has no clean answer. Kepler-445 and Kepler-446 are like that. Also
  out: TOI-2374, two objects in one row, and three rows of the Open Exoplanet Catalogue that lost the mark of a limit, which is
  one of our own findings.
- **One for each star and check,** the largest, as in the daily search.
- **The limits:** 1 for each star and 2 for each reason, up to 8 of each kind.
- **The draw:** the names in order, shuffled with the seed, and taken in that order while the limits allow, after the four of `STAY`.
  The ones taken are shuffled again. When fewer fit, fewer come out: none is forced in.
- **Links:** only the paper that the number came from. A real lead also has the page of the catalog and up to 3 papers.

## Changes

All on 29 December 2026, before any call to the AI, and asked by the session that runs the check. The list and its shuffled order
never changed.

1. 6 and 6, among all the flags of hunts 1 and 2, 1 for each reason and 2 with the wobble of the star.
2. 8 and 8, only among what the daily rule marks. Only 3 and 1 fit. GJ 229 Ba lost its place when the paper was read again: the sum is
   explained, but the mass in the row is not the one of the paper.
3. 8 and 8, among all the flags again, 2 for each reason. The four of the second draw stay, and the order goes on from there. We knew
   the names in the order when this was written.
"""

import argparse
import json
import random
import sys
from collections import Counter
from collections.abc import Iterable
from typing import NamedTuple

from planets import hunt, search, search_alarm
from planets.search import Lead, Sky

SEED = 20261229
EACH = 8
FILE = hunt.OUT / "ai-key.json"
REAL, NOT_REAL = "real", "not real"
PAGE = "https://exoplanet.eu/catalog/"
NASA = "https://exoplanetarchive.ipac.caltech.edu/overview/"
STAY = ("eu-toi-2379-mass", "eu-hip-60865-angle", "eu-2mass-j2057-plus-1406-angle", "eu-gj-229-orbit")  # the second draw
NO_ANSWER = {"eu-gj-229-mass"}  # the row has 33.4 Jupiter masses for both brown dwarfs, and the paper has 38.1 and 34.4
MOST = 2  # of one group
HUNTS = {"too-dense": "modules/planets/hunts/02-density.md"}  # the check: its rule. All the others are of hunt 1
HUNT_1 = "modules/planets/hunts/01-other-columns.md"


class Row(NamedTuple):
    truth: str
    planet: str
    star: str
    check: str
    group: str  # the reason
    paper: str  # on arXiv
    who: str
    url: str
    proof: str
    catalog: str = "EU"

    @property
    def id(self) -> str:
        return Lead("far", self.check, ((self.catalog, self.planet),), self.star, 1, 1, 0).id


def corrected(planet: str, star: str, check: str, group: str, paper: str, page: str, proof: str) -> Row:
    return Row(REAL, planet, star, check, group, paper, "outside", f"{PAGE}{page}/", proof)


def wobble(planet: str, star: str, paper: str, page: str, mas: str) -> Row:
    return corrected(planet, star, "angle", "wobble", paper, page, f"After our notice the catalog took the number out of the column. In the paper {mas} mas is the wobble of the star, not the orbit of the planet.")


def suns(planet: str, star: str, page: str) -> Row:
    return corrected(planet, star, "orbit", "solar radii", "1907.08244", page, "After our notice the page of the catalog has a note: this orbit comes from the a/R* of Hedges et al. 2019, and the law of Kepler gives another one. The number in the column is still the old one.")


def explained(planet: str, star: str, check: str, group: str, paper: str, proof: str, catalog: str = "EU") -> Row:
    return Row(NOT_REAL, planet, star, check, group, paper, "this project", f"https://arxiv.org/abs/{paper}", proof, catalog)


def limit(planet: str, star: str, paper: str, nasa: str, who: str) -> Row:
    return Row(NOT_REAL, planet, star, "too-dense", "limit", paper, "outside", f"{NASA}{nasa}", f"The mass is an upper limit in {who}, and NASA has the same number marked as a limit. So it says nothing about the density.")


ROWS = (
    corrected("TOI-2379 b", "TOI-2379", "mass", "10 m/s", "2409.01239", "toi_2379_b--10714", "After our notice the catalog changed the speed of the star from 10002 to 1002.5 m/s, the number of the paper."),
    corrected("TOI-402 Ab", "TOI-402 A", "temperature", "3109 K", "1903.05419", "toi_402_ab--7046", "After our notice the catalog changed the temperature from 3109 to 1006 K, the number of the paper."),
    corrected("HIP 41378 b", "HIP 41378", "too-dense", "0.054", "2502.04436", "hip_41378_b--3974", "After our notice the catalog changed the size from 0.054 to 0.232 Jupiter radii, the number of the paper."),
    corrected("K2-309 Ac", "K2-309 A", "too-dense", "0.0428", "2111.08660", "k2_309_ac--7200", "After our notice the catalog changed the size from 0.0428 to 0.4505 Jupiter radii, the number of the paper."),
    wobble("2MASS J2057+1406 b", "2MASS J2057+1406", "2606.29001", "2mass_j2057_1406_b--12362", "0.37"),
    wobble("HIP 105707 b", "HIP 105707", "2606.29001", "hip_105707_b--12363", "0.91"),
    wobble("TYC 198-493-1 b", "TYC 198-493-1", "2606.29001", "tyc_198_493_1_b--12364", "1.22"),
    wobble("HIP 60865 b", "HIP 60865", "2606.29001", "hip_60865_b--12365", "0.98"),
    wobble("TYC 4998-437-1 b", "TYC 4998-437-1", "2606.29001", "tyc_4998_437_1_b--8999", "0.4"),
    wobble("HD 30246 b", "HD 30246", "2609.08590", "hd_30246_b--9421", "1.6"),
    suns("K2-43 b", "K2-43", "k2_43_b--7312"),
    suns("K2-43 c", "K2-43", "k2_43_c--7313"),
    suns("K2-198 b", "K2-198", "k2_198_b--7316"),
    suns("K2-198 c", "K2-198", "k2_198_c--7317"),
    suns("K2-198 d", "K2-198", "k2_198_d--7318"),
    explained("RIK 72 b", "RIK 72", "temperature", "own heat", "1901.05532", "The paper measures 2722 K in the light of the brown dwarf itself. It is young and gives off its own heat, so the star does not set its temperature."),
    limit("Kepler-37 c", "Kepler-37", "1401.4195", "Kepler-37%20c", "Marcy et al. 2014"),
    limit("Kepler-20 Af", "Kepler-20 A", "1112.4550", "Kepler-20%20f", "Fressin et al. 2012"),
    limit("Kepler-408 b", "Kepler-408", "1401.4195", "Kepler-408%20b", "Marcy et al. 2014"),
    explained("Kepler-54 Ac", "Kepler-54 A", "too-dense", "limit", "1208.3499", "The mass is the largest one that the paper allows, in its Table 4, and not a measure. So it says nothing about the density."),
    explained("HD 22946 b", "HD 22946", "mass", "limit", "2306.04468", "The speed of the star is an upper limit in the paper, and the mass in the row is an estimate from the size. The two are not measures of one thing."),
    explained("HD 22946 d", "HD 22946", "mass", "limit", "2306.04468", "The speed of the star is an upper limit in the paper, and the mass in the row is an estimate from the size. The two are not measures of one thing."),
    explained("GJ 229 Ba", "GJ 229", "mass", "another body", "2410.11953", "It goes around the other brown dwarf of the pair, as the paper says. The mass of the star in the row belongs to the star that both go around, so the sum does not hold."),
    explained("GJ 229 Bb", "GJ 229", "orbit", "another body", "2410.11953", "The 0.0424 au are the number of the paper. It goes around the other brown dwarf of the pair, and the mass of the star in the row belongs to the star that both go around, so the sum does not hold."),
    explained("HD 97334 C", "HD 97334", "orbit", "another body", "1406.1184", "The two brown dwarfs go around each other, as the paper says. The mass of the star in the row belongs to the star that both go around, so the sum does not hold."),
    explained("E-592049", "E-592049", "gravity", "model", "2611.34388", "In the paper the gravity comes from the light, and the mass and the size from a model of how brown dwarfs cool. The two ways are apart in the paper itself."),
    explained("GU Psc b", "GU Psc", "gravity", "model", "1405.2932", "In the paper the light gives a gravity of 4.5 to 5, and a model of how planets cool gives 4.2 to 4.4. The row has the gravity of the light beside the mass and the size of the model."),
    explained("Kepler-210 b", "Kepler-210", "orbit-in-stars", "oval orbits", "1403.3238", "The number is the one of the paper, Table 2, from the shape of the shadow. The paper says itself that it does not fit the star, and gives very oval orbits as the most likely cause.", "NASA"),
    explained("Kepler-210 c", "Kepler-210", "orbit-in-stars", "oval orbits", "1403.3238", "The number is the one of the paper, Table 2, from the shape of the shadow. The paper says itself that it does not fit the star, and gives very oval orbits as the most likely cause.", "NASA"),
    explained("HAT-P-26 b", "HAT-P-26", "temperature", "heat of the air", "2303.03610", "The paper reads 590 K in the light that crosses the air of the planet. It is not the average heat that comes from the star."),
)  # fmt: skip


def leads(sky: Sky, papers) -> dict[str, Lead]:
    """What the daily rule would mark in these tables, by name. The largest of each name, as in the daily search."""
    out = {}
    for _, lead in search.every(sky):
        if lead and (lead.id not in out or lead.times > out[lead.id].times) and not search.explained(lead, sky, papers):
            out[lead.id] = lead
    return out


def flag(row: Row, sky: Sky) -> Lead:
    """The row as its hunt marked it."""
    p = sky.find(row.catalog, row.planet)
    r = next(hunt.run(c, p, sky.typical[row.catalog]) for c in search.CHECKS if c.name == row.check and hunt.ready(c, p))
    lead = Lead("far", row.check, ((row.catalog, row.planet),), p.star, r.listed, r.expected, search.strength(r.r, r.sigma), search.uses(r))
    assert lead.id == row.id and r.flag, row.planet
    return lead


def eligible(sky: Sky, papers) -> dict[str, tuple[Row, Lead, bool]]:
    """Every name of the list with an answer: the row, the largest of its star, how it was marked, and if the daily rule marks it."""
    marked, out = leads(sky, papers), {}
    for row in ROWS:
        lead = flag(row, sky)
        if row.id not in NO_ANSWER and (row.id not in out or lead.times > out[row.id][1].times):
            today = row.id in marked and marked[row.id].rows == lead.rows
            out[row.id] = row, marked[row.id] if today else lead, today
    return out


def draw(names: Iterable[str], rng: random.Random) -> list[str]:
    """All the names in order, shuffled, and taken while the limits allow. Real first, and then all in a new order."""
    kept, allowed = [], set(names)
    for truth in (REAL, NOT_REAL):
        some = {r.id: r for r in ROWS if r.truth == truth}
        order = sorted(some)
        rng.shuffle(order)
        groups, stars = Counter(), Counter()
        taken = []
        for name in dict.fromkeys([n for n in STAY if n in some] + order):
            r = some[name]
            if name in allowed and len(taken) < EACH and groups[r.group] < MOST and not stars[r.star]:
                taken.append(name)
                groups[r.group] += 1
                stars[r.star] += 1
        kept += taken
    rng.shuffle(kept)
    return kept


def case(row: Row, lead: Lead, today: bool, sky: Sky) -> dict:
    """In `again` there is nothing about passing or not, because that alone could tell the two kinds apart."""
    return {
        "lead": {"id": lead.id, "what": search.words(lead), "numbers": lead.numbers, "links": [f"https://arxiv.org/abs/{row.paper}"]},
        "again": {"numbers": lead.numbers, "data": search.data(lead, sky), "about": search.about(lead, sky)},
        "rule": search.RULE if today else HUNTS.get(row.check, HUNT_1),
        "today": today, "truth": row.truth, "who": row.who, "proof": row.proof, "url": row.url,
    }  # fmt: skip


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description="Cases with a known answer.")
    a.add_argument("--list", action="store_true")
    a = a.parse_args()
    planets = {c: list({p.name: p for p in search.READ[c][1](search_alarm.disk(search_alarm.FILES[c]))}.values()) for c in search.ORDER}
    sky = Sky(planets)
    pool = eligible(sky, search_alarm.Papers())
    if a.list:
        for row, lead, today in sorted(pool.values(), key=lambda x: (x[0].truth, x[0].id)):
            print(f"{row.truth:8} {row.id:32} {row.planet:20} {row.group:16} {lead.times:6.2f} times {lead.sigma:6.1f} sigma {'today' if today else ''}")
        return
    names = draw(pool, random.Random(SEED))
    out = {
        "seed": SEED,
        "eligible": {t: sorted(n for n, (row, *_) in pool.items() if row.truth == t) for t in (REAL, NOT_REAL)},
        "cases": [case(*pool[n], sky) for n in names],
    }
    FILE.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(names)} cases: {dict(Counter(pool[n][0].truth for n in names))}")


if __name__ == "__main__":
    main()
