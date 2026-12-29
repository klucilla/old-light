"""The pairs of photos on the page of findings."""

import json

import numpy as np

from witness import findings, hunt

SITE = findings.OUT.parents[2]


def test_every_claim_has_a_pair_and_a_card_with_its_dates():
    claims = {p.stem.removeprefix("witness-sn-") for p in (SITE.parent / "claims").glob("witness-*.yaml")}
    cards = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (SITE / "src/scenes/witness/findings").glob("*.json")}
    assert claims == set(findings.PAIRS) == set(cards)
    for name, pair in findings.PAIRS.items():
        for side, nights in (("before", pair.before), ("after", pair.after)):
            assert {f"{e[:4]}-{e[4:6]}-{e[6:8]}" for e in nights} == {cards[name][side]["date"]}
        text = (SITE.parent / f"claims/witness-sn-{name}.yaml").read_text(encoding="utf-8")
        assert any(e in text for e in pair.after)


def test_the_two_photos_go_through_the_same_steps():
    grain = np.random.default_rng(1).normal(0, 1, (findings.SIDE, findings.SIDE))
    down, right = np.mgrid[0 : findings.SIDE, 0 : findings.SIDE] - findings.SIDE // 2
    star = 50 * np.exp(-(down**2 + right**2) / 200)
    before, after = findings.shades(grain, grain + star, findings.Pair("", [], [], 64))
    away = down**2 + right**2 > 100**2
    assert abs(before[away].astype(int) - after[away]).max() <= 1  # what did not change looks the same
    middle = findings.SIDE // 2
    assert after[middle, middle] > 200 > 60 > before[middle, middle]


def test_the_sky_ignores_a_bright_galaxy():
    light = np.random.default_rng(2).normal(7, 3, (400, 400))
    light[:100] += 500
    level, grain = findings.sky(light)
    assert abs(level - 7) < 0.3 and abs(grain - 3) < 0.5


def test_the_cutouts_stay_out_of_the_repository():
    assert findings.CACHE.parent == hunt.CACHE.parent
