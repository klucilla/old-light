"""Hunt 3: how a paper is found in Crossref, and how an erratum is tied to it. No internet needed."""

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
