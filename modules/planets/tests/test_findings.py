"""The cards of the page of findings, the steps they stand at, and the outbox. The rules are in docs/findings.md."""

import io
import json
import re
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from planets import findings

ROOT = Path(__file__).parents[3]
CARDS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "site/src/scenes/planets/findings").glob("*.json")}
CLAIMS = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "claims").glob("planets-*.yaml")}
DRAFTS = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "modules/planets/drafts").glob("*.md")}
CATALOGS = re.compile(r"NASA|Exoplanet|ExoFOP|TOI|HD |K2|Kepler|GJ|Gl ", re.I)


def header(text: str) -> dict[str, str]:
    assert text.startswith("---\n")
    return dict(x.split(": ", 1) for x in text[4 : text.index("\n---\n", 4)].split("\n"))


def told() -> set[str]:
    """Only what the text of a message speaks of. The first message to the Open Exoplanet Catalogue speaks of one of the five papers of
    planets-paper-tables, so it does not name that claim: the step would say more than we did."""
    heads = [header(t) for t in DRAFTS.values()]
    return {c for h in heads if h["state"] in ("sent", "answered", "corrected") for c in h["claims"].strip("[]").split(", ")}


def test_every_find_is_in_one_card():
    assert sorted(c for card in CARDS.values() for c in card["claims"]) == sorted(CLAIMS)
    assert 5 <= len(CARDS) <= 7
    assert sorted(c["order"] for c in CARDS.values()) == list(range(1, len(CARDS) + 1))


def test_a_card_stands_at_one_step():
    for name, card in CARDS.items():
        steps = {("\nchecks:" in CLAIMS[c], c in told(), "\nconfirmed_by:" in CLAIMS[c]) for c in card["claims"]}
        assert len(steps) == 1, name
    assert sum("\nconfirmed_by:" in t for t in CLAIMS.values()) == 3


def test_the_words_are_short_and_plain():
    for language in ("en", "pt"):
        assert len({c["question"][language] for c in CARDS.values()}) == len(CARDS)
        for name, card in CARDS.items():
            question, sentence = card["question"][language], card["sentence"][language]
            assert len(question) <= 60 and len(sentence) <= 110, name
            assert question.endswith("?") and not CATALOGS.search(question + sentence), name
            words = [question, sentence, card["before"]["alt"][language], card["after"]["alt"][language]] + [x[language] for x in card["see"] + card["wrong"]]
            assert not re.search(r"discover|descobert|\u2014|\u2013", " ".join(words), re.I), name
            assert 1 <= len(card["see"]) <= 3 and 2 <= len(card["wrong"]) <= 4, name


def test_the_pictures():
    for name, card in CARDS.items():
        assert card["drawn"] is True
        for when in ("before", "after"):
            assert ("date" in card[when]) != ("label" in card[when])
            body = (findings.OUT / name / card[when]["file"]).read_bytes()
            assert len(body) <= findings.MOST and Image.open(io.BytesIO(body)).size == (640, 640), name


def test_each_pair_is_easy_to_tell_apart():
    sky = Image.new("RGB", (640, 640), (8, 10, 20))
    assert set(findings.pairs()) == set(CARDS)
    for name, (_, draw) in findings.pairs().items():
        before, after = (np.asarray(p, dtype=float) for p in draw(sky))
        assert (np.abs(before - after).max(axis=2) > 40).mean() > 0.015, name


def test_the_outbox():
    sent = {"exoplanet-eu", "exoplanet-eu-2", "nasa-email", "open-exoplanet-catalogue"}
    for name, text in DRAFTS.items():
        h = header(text)
        assert ("sent" in h) == (name in sent) == (h["state"] in ("sent", "answered", "corrected")), name
        assert all(c in CLAIMS for c in h["claims"].strip("[]").split(", ")), name


@pytest.mark.parametrize("claim", sorted(CLAIMS))
def test_every_find_was_read_twice(claim):
    assert re.search(r"\nchecks:\n  - date: 2026-12-2[89]\n    what: .+\n    limits: .+\n", CLAIMS[claim])
