"""Hunt 3: how a paper is found in Crossref, and how an erratum is tied to it. No internet needed."""

from pathlib import Path

import pytest

from planets import errata


@pytest.mark.parametrize(
    ("bibcode", "where"),
    [
        ("2021AJ....162...54H", ("AJ", "162", "54")),
        ("2012A&A...548A.118L", ("A&A", "548", "A118")),
        ("2013ApJ...772L..15R", ("ApJ", "772", "L15")),
        ("2008ApJ...682.1283W", ("ApJ", "682", "1283")),
        ("2024PASP..136e4402B", ("PASP", "136", "54402")),
        ("2026MNRAS.548ag512L", ("MNRAS", "548", "stag512")),
        ("2015arXiv150907750N", None),
        ("2026MNRAS.tmp.1622L", None),
    ],
)
def test_the_place_of_a_paper(bibcode: str, where: tuple[str, str, str] | None) -> None:
    assert errata.place(bibcode) == where


def test_the_page_is_written_in_many_ways() -> None:
    assert [
        errata.first_page({"page": p})
        for p in ("1661-1672", "054402", "L15", "A118", "")
    ] == ["1661", "54402", "L15", "A118", ""]
    assert errata.first_page({"article-number": "stag512"}) == "stag512"


@pytest.mark.parametrize(
    "name",
    [
        "Hedges et al. 2021",
        "Hedges & Hughes 2021",
        "Hedges, Hughes 2021",
        "Hedges 2021",
    ],
)
def test_the_first_author(name: str) -> None:
    assert errata.surname(name) == "Hedges"


@pytest.mark.parametrize(
    ("title", "is_one"),
    [
        ("Erratum: “A planet” (2021, AJ, 162, 54)", True),
        ("A planet around a star (Corrigendum)", True),
        ("A planet around a star. Corrigendum", True),
        ("Publisher Correction: A planet", True),
        ("Correction to: A planet", True),
        ("Correction of the light curve of a planet", False),
        ("Bias corrections for planets", False),
    ],
)
def test_what_is_a_notice(title: str, is_one: bool) -> None:
    assert bool(errata.IS_NOTICE.search(title)) == is_one


def test_italics_do_not_hide_a_notice() -> None:
    assert errata.IS_NOTICE.search(
        errata.title({"title": ["Period spacings in red giants <i>(Corrigendum)</i>"]})
    )


def test_an_erratum_is_tied_by_title_and_by_place() -> None:
    paper = {
        "paper": "2007ApJ...659.1661F",
        "title": "Planetary Radii across Five Orders of Magnitude",
        "authors": ["Fortney", "Marley"],
    }
    by_title = {
        "issn": "0004-637X",
        "title": ["Erratum: “Planetary Radii across Five Orders of Magnitude”"],
        "authors": ["Fortney"],
    }
    by_place = {
        "issn": "0004-637X",
        "title": ["Erratum: Radii (<i>ApJ</i>, 659, 1661 [2007])"],
        "authors": [],
    }
    assert errata.matches(paper, by_title) and not errata.matches(
        paper, by_title | {"authors": ["Smith"]}
    )
    assert errata.same_doi(
        "10.1051/0004-6361/201629235", "10.1051/0004-6361/201629235e"
    )
    assert not errata.same_doi(
        "10.1051/0004-6361/20162923", "10.1051/0004-6361/201629235e"
    )
    assert errata.cites_place(paper, by_place) and not errata.cites_place(
        paper | {"paper": "2007ApJ...659.1662F"}, by_place
    )


def test_a_title_may_differ_by_a_letter_or_two() -> None:
    paper = {
        "title": "The first planet detected in the WTS: an inflated hot Jupiter in a 3.35 d orbit around a late F star",
        "authors": ["Cappetta"],
    }
    notice = {
        "title": [
            "Erratum: The first planet detected in the WTS: an inflated hot-Jupiter in a 3.35 day orbit around a late F-star"
        ],
        "authors": ["Cappetta"],
    }
    other = "The first moon detected in the WTS: an old hot Jupiter in a 9.1 d orbit around a late K star"
    assert errata.matches(paper, notice)
    assert not errata.matches(paper | {"title": other}, notice)


def test_a_short_page_is_not_the_end(monkeypatch: pytest.MonkeyPatch) -> None:
    answers = [
        {"items": [1, 2], "total-results": 3, "next-cursor": "a"},
        {"items": [3], "total-results": 3, "next-cursor": "b"},
    ]
    monkeypatch.setattr(errata, "ask", lambda **_: answers.pop(0))
    assert errata.pages({}) == [1, 2, 3]


def test_an_answer_that_stops_before_the_end_is_not_an_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answers = [
        {"items": [1, 2], "total-results": 3, "next-cursor": "a"},
        {"items": [], "total-results": 3, "next-cursor": "b"},
    ]
    monkeypatch.setattr(errata, "ask", lambda **_: answers.pop(0))
    with pytest.raises(RuntimeError):
        errata.pages({})


def test_a_strange_line_break_inside_a_title(tmp_path: Path) -> None:
    file = tmp_path / "a.jsonl"
    file.write_text('{"title": "one\u2028two"}\n{"title": "b"}\n', encoding="utf-8")
    assert len(errata.read(file)) == 2


def test_the_place_alone_is_not_enough_without_an_author() -> None:
    assert not errata.share_author({"authors": ["Dong"]}, {"authors": ["Dijeau"]})
    assert errata.share_author({"authors": ["Dong"]}, {"authors": []})


def test_the_name_of_a_star_that_starts_with_to() -> None:
    whole = "TOI-2076 and TOI-1807: Two Young, Comoving Planetary Systems within 50 pc"
    notice = {
        "title": [f"Erratum: “{whole}” (2021, AJ, 162, 54)"],
        "authors": ["Hedges"],
    }
    assert errata.matches({"title": whole, "authors": ["Hedges"]}, notice)
