"""The answer key of the AI check: the draw comes out the same, the numbers are the frozen ones, and no case gives its answer away.
Nothing here needs raw/ or the internet."""

import csv
import json
import random
import re

import pytest

from planets import search
from planets.ai_key import EACH, FILE, MOST, NOT_REAL, REAL, ROWS, SEED, draw
from planets.catalogs import EXO_EU
from planets.hunt import OUT

KEY = json.loads(FILE.read_text(encoding="utf-8"))
CASES = {c["lead"]["id"]: c for c in KEY["cases"]}
# what would tell the answer, in the two languages
VERDICT = r"\b(errors?|erros?|errad[oa]s?|wrong|mistakes?|slips?|typos?|corrig\w*|corre[ctç]\w*|explain\w*|explic\w*|real|really|fals[eoa]\w*|true|verdad\w*|candidat\w*|known|conhecid\w*|limits?|limites?|notice|aviso|claims?|hunts?|planets-\w+|refut\w*|confirm\w*|fixed|old light|our|nosso?s?)\b"


def table(name: str) -> list[dict]:
    return list(csv.DictReader((OUT / name).open(encoding="utf-8")))


def text(case: dict) -> str:
    return json.dumps([case["lead"], case["again"]], ensure_ascii=False)


def test_the_draw_comes_out_the_same():
    assert KEY["seed"] == SEED
    names = {REAL: {r.id for r in ROWS if r.truth == REAL}, NOT_REAL: {r.id for r in ROWS if r.truth == NOT_REAL}}
    assert all(set(v) <= names[t] for t, v in KEY["eligible"].items())
    assert draw([n for v in KEY["eligible"].values() for n in v], random.Random(SEED)) == list(CASES)


def test_the_first_draw_has_not_moved():
    """With everybody in, 6 of each, it was these 12. So the order is the one of the first commit."""
    first = "hip-60865-angle hd-97334-orbit hat-p-26-temperature toi-2379-mass 2mass-j2057-plus-1406-angle gu-psc-gravity k2-43-orbit rik-72-temperature k2-309-a-too-dense hd-22946-mass toi-402-a-temperature"
    assert {f"eu-{x}" for x in first.split()} | {"nasa-kepler-210-orbit-in-stars"} <= set(draw([r.id for r in ROWS], random.Random(SEED)))


def test_every_case_passes_the_rule_of_today():
    """`far` as in hunts/daily-rows.md. The other shapes have no size, and say it in the words."""
    for c in CASES.values():
        assert c["lead"]["id"] in KEY["eligible"][c["truth"]]
        n = c["lead"]["numbers"]
        assert (n["times"] >= search.FAR and n["sigma"] >= search.STRONG) or "neighbour" in c["lead"]["what"]["en"]


def test_no_place_twice_and_the_limits():
    rows = {r.id: r for r in ROWS}
    for truth in (REAL, NOT_REAL):
        some = [rows[n] for n, c in CASES.items() if c["truth"] == truth]
        assert 0 < len(some) <= EACH and len(some) == len({r.star for r in some})
        groups = [r.group for r in some]
        assert all(groups.count(g) <= MOST.get(g, 1) for g in groups)


def test_every_case_has_the_same_shape():
    for c in CASES.values():
        assert list(c) == ["lead", "again", "rule", "truth", "who", "proof", "url"]
        assert list(c["lead"]) == ["id", "what", "numbers", "links"] and list(c["lead"]["what"]) == ["en", "pt"]
        assert list(c["again"]) == ["numbers", "data", "about"] and all(c["again"]["about"])
        assert c["again"]["numbers"] == c["lead"]["numbers"] and list(c["lead"]["numbers"]) == ["listed", "expected", "times", "sigma"]
        assert all(list(x) == ["name", "value", "unit", "source"] for x in c["again"]["data"])
        assert c["again"]["data"][-1]["value"] == c["lead"]["numbers"]["expected"]
        assert c["rule"] == search.RULE and c["who"] in ("outside", "this project") and c["proof"].endswith(".") and c["url"].startswith("https://")


@pytest.mark.parametrize("name", CASES)
def test_no_case_gives_its_answer_away(name):
    assert not re.findall(VERDICT, text(CASES[name]), re.I)
    assert len(CASES[name]["lead"]["links"]) == 1 and re.fullmatch(r"https://arxiv\.org/abs/\d{4}\.\d{4,5}", CASES[name]["lead"]["links"][0])


def test_the_names_start_with_the_planet_and_have_its_star():
    rows = {r.id: r for r in ROWS}
    for n, c in CASES.items():
        assert c["again"]["about"][0] == rows[n].planet and rows[n].star in c["again"]["about"]
    assert "Gliese 229 Bb" in CASES["eu-gj-229-orbit"]["again"]["about"]  # as its paper writes it


def test_the_list_of_words_works():
    for bad in ("a possible error", "foi corrigido", "an upper limit", "after our notice", "já conhecido", "planets-solar-radii"):
        assert re.search(VERDICT, bad, re.I)


def test_the_real_ones_have_the_number_from_before_the_correction():
    """The same number that the tables of 27 December have, and one that the sum used."""
    names = {c: search.SAID[n] for n, c in EXO_EU.items()} | {"angular_distance": search.SAID["angle"]}
    listed = {(r["name_in_catalog"], *names[r["column"]]): (float(r["listed"]), r["url"]) for f in ("01-slips.csv", "01-other-quantity.csv") for r in table(f) if r["catalog"] == "Exoplanet.eu"}
    for c in (c for c in CASES.values() if c["truth"] == REAL):
        found = [listed[k] == (x["value"], c["lead"]["links"][0]) for x in c["again"]["data"] if (k := (x["source"].partition(", row of ")[2], x["name"], x["unit"])) in listed]
        assert found == [True], c["lead"]["id"]


def test_the_others_were_explained_in_the_tables():
    known = {(r["catalog"], r["planet"]): r["source"] for f in ("01-sources.csv", "01-sources-rest.csv") for r in table(f) if r["verdict"] == "explained"}
    dense = {r["planet"] for r in table("02-sources.csv") if r["verdict"] == "explained"}
    for r in (r for r in ROWS if r.truth == NOT_REAL):
        if r.check == "too-dense":
            assert r.planet in dense
        else:
            assert known[search.CATALOGS[r.catalog], r.planet] == f"https://arxiv.org/abs/{r.paper}"
