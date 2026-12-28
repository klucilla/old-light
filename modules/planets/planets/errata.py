"""Hunt 3: errata that did not reach the catalogs. The rule is in hunts/03-errata.md.

uv run python -m planets.errata fetch     # asks Crossref, slowly. Stops and continues where it was
uv run python -m planets.errata count     # how many papers have an erratum
uv run python -m planets.errata count --write
"""

import argparse
import csv
import functools
import gzip
import html
import http.client
import io
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parents[1]
CACHE = ROOT / "cache" / "crossref"
API = "https://api.crossref.org/works"
WAIT = 1.3  # seconds between requests. Crossref allows one a second
FIELDS = "DOI,title,volume,page,article-number,published,author,updated-by,update-to"

ISSN = {
    "A&A": ["0004-6361", "1432-0746"], "AJ": ["0004-6256", "1538-3881"], "ApJ": ["0004-637X", "1538-4357", "2041-8205"],
    "ApJS": ["0067-0049", "1538-4365"], "MNRAS": ["0035-8711", "1365-2966", "1745-3925", "1745-3933"],
    "Natur": ["0028-0836"], "NatAs": ["2397-3366"], "NatSR": ["2045-2322"], "Sci": ["0036-8075"], "SciA": ["2375-2548"],
    "PASP": ["0004-6280", "1538-3873"], "PASJ": ["0004-6264"], "PASA": ["1323-3580"], "PSJ": ["2632-3338"], "RNAAS": ["2515-5172"],
    "AN": ["0004-6337"], "PNAS": ["0027-8424"], "RAA": ["1674-4527"], "Ap&SS": ["0004-640X"], "NewAR": ["1387-6473"],
}  # fmt: skip
WORDS = r"(?:publisher|author)?[’'`s ]*\s*(?:errat(?:um|a)|corrigend(?:um|a)|correction|addend(?:um|a)|retraction(?: note)?)\b"
IS_NOTICE = re.compile(
    rf"^\W*{WORDS}\s*(?:$|[:;.,\-–—(\[“\"‘']|to\b|for\b|and\b|in\b)|[(\[]\s*{WORDS}[^()\[\]]*[)\]]\W*$|[.:]\s*{WORDS}\W*$",
    re.I,
)


def papers() -> dict[str, dict]:
    """Every paper that NASA cites for a planet, by bibcode or, without one, by its link."""
    out: dict[str, dict] = {}
    with gzip.open(ROOT / "raw" / "ps.csv.gz", "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ref = html.unescape(row["pl_refname"])
            code = re.search(r"/abs/([^/\s]+)", ref)
            link = re.search(r"href=(\S+)", ref)
            key = urllib.parse.unquote(code[1]) if code else link[1] if link else ref
            paper = out.setdefault(
                key, {"name": re.sub(r"<[^>]+>", "", ref).strip(), "planets": set()}
            )
            paper["planets"].add(row["pl_name"])
    return out


def place(bibcode: str) -> tuple[str, str, str] | None:
    """Journal, volume and first page of a bibcode, with the page as Crossref writes it."""
    if len(bibcode) != 19 or not bibcode[:4].isdigit():
        return None
    journal, volume, mark, page = (
        bibcode[4:9].strip("."),
        bibcode[9:13].strip("."),
        bibcode[13],
        bibcode[14:18].strip("."),
    )
    if journal not in ISSN or not volume.isdigit() or not page:
        return None
    if journal == "MNRAS" and mark.islower():
        return journal, volume, f"st{mark}{page}"
    if journal in ("PASP", "PASJ", "RAA") and mark in "abcdefghijkl":
        return journal, volume, f"{ord(mark) - 96}{page.zfill(4)}"
    return journal, volume, (mark if mark in "AL" else "") + page.lstrip("0")


def first_page(item: dict) -> str:
    page = re.split(
        r"[-–,\s]", (item.get("page") or item.get("article-number") or "").strip()
    )[0]
    return page.lstrip("0")


@functools.cache
def plain(text: str) -> str:
    """Letters and digits only, to compare titles."""
    text = unicodedata.normalize(
        "NFKD", re.sub(r"<[^>]+>", "", html.unescape(text or ""))
    )
    return re.sub(r"[^a-z0-9]", "", text.encode("ascii", "ignore").decode().lower())


def title(item: dict) -> str:
    return (item.get("title") or [""])[0]


def surname(name: str) -> str:
    return re.split(r"\s+et\.?\s+al|\s*&|\s+and\s|,|\s+\(?\d{4}", name)[0].strip()


def ask(**query: str | int) -> dict:
    """One polite request. Raises after four failures, so that the paper stays as not checked."""
    url = f"{API}?{urllib.parse.urlencode(query)}"
    for attempt in range(4):
        time.sleep(WAIT * 4**attempt if attempt else WAIT)
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "python-urllib"}
            )
            with urllib.request.urlopen(request, timeout=90) as answer:
                return json.load(answer)["message"]
        except (OSError, http.client.HTTPException, json.JSONDecodeError) as error:
            problem = error
    raise RuntimeError(f"no answer: {problem}")


def pages(query: dict, most: int = 100) -> list[dict]:
    """Every page of an answer, up to `most` thousand records."""
    cursor, items = "*", []
    for _ in range(most):
        message = ask(**(query | {"rows": 1000}), cursor=cursor, select=FIELDS)
        items += message["items"]
        if len(message["items"]) < 1000:
            break
        cursor = message["next-cursor"]
    return items


def one(doi: str) -> dict:
    """The record of one DOI, in the same shape as an answer to a search."""
    return ask(filter=f"doi:{doi}", rows=1, select=FIELDS)["items"][0]


def found(hits: list[dict]) -> dict:
    links = [u for i in hits for u in i.get("updated-by") or []]
    authors = [a.get("family", "") for a in hits[0].get("author") or []]
    return {
        "status": "found",
        "doi": hits[0]["DOI"],
        "title": title(hits[0]),
        "authors": authors[:3],
        "updated_by": links,
    }


def find(bibcode: str, name: str) -> dict:
    if "exoplanetarchive.ipac" in bibcode or "exofop.ipac" in bibcode:
        return {"status": "not a paper", "why": "a table of the Kepler or TESS teams"}
    if nature := re.search(
        r"nature\.com/.*?(nature\d+|s4\d{4}-\d{3}-\d{5}-\w)", bibcode
    ):
        return found([one(f"10.1038/{nature[1]}")])
    where = place(bibcode)
    if not where:
        return {
            "status": "not checked",
            "why": "no journal, volume and page that we can look up",
        }
    journal, volume, page = where
    year = int(bibcode[:4])
    dates = f"from-pub-date:{year - 1},until-pub-date:{year + 1}"
    journals = ",".join(f"issn:{i}" for i in ISSN[journal])
    tries: list[dict[str, str | int]] = [
        {"query.author": surname(name), "filter": f"{journals},{dates}", "rows": 1000},
        {
            "query.bibliographic": f"{surname(name)} {year} {volume} {page}",
            "filter": f"{journals},{dates}",
            "rows": 1000,
        },
    ]
    for query in tries:
        items = pages(query, most=5)
        hits = [i for i in items if i.get("volume") == volume and first_page(i) == page]
        if len({plain(title(i)) for i in hits}) == 1:
            return found(hits)
    return {
        "status": "not checked",
        "why": "not found in Crossref by journal, volume and page",
    }


def read(path: Path) -> list[dict]:
    return (
        [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        if path.exists()
        else []
    )


def fetch() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    notices, skipped, in_a_row = CACHE / "notices.jsonl", 0, 0
    finished = {(r["issn"], r["way"]) for r in read(notices) if r.get("end")}
    for issn in sorted({i for group in ISSN.values() for i in group}):
        ways = {"marked": {"filter": f"issn:{issn},is-update:true"}}
        ways["title"] = {
            "filter": f"issn:{issn},from-pub-date:1995",
            "query.title": "erratum corrigendum correction addendum retraction",
        }
        for way, query in ways.items():
            if (issn, way) in finished:
                continue
            lines = []
            try:
                items = pages(query)
            except RuntimeError as error:
                print(issn, way, error, flush=True)
                skipped += 1
                continue
            for i in items:
                if way == "marked" or IS_NOTICE.search(title(i)):
                    kept = {
                        k: i.get(k)
                        for k in (
                            "DOI",
                            "title",
                            "volume",
                            "page",
                            "published",
                            "update-to",
                        )
                    }
                    kept["authors"] = [
                        a.get("family", "") for a in i.get("author") or []
                    ][:3]
                    lines.append({"issn": issn, "way": way, **kept})
            lines.append({"issn": issn, "way": way, "end": True})
            with notices.open("a", encoding="utf-8") as f:
                f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in lines)
    done = {r["paper"] for r in read(CACHE / "papers.jsonl")}
    with (CACHE / "papers.jsonl").open("a", encoding="utf-8") as f:
        for key, paper in papers().items():
            if key in done:
                continue
            try:
                answer = find(key, paper["name"])
            except (
                RuntimeError
            ) as error:  # not written down, so the next run asks again
                print(key, error, flush=True)
                skipped, in_a_row = skipped + 1, in_a_row + 1
                if in_a_row == 5:
                    print(
                        "STOPPED: five papers in a row without an answer. Run it again later",
                        flush=True,
                    )
                    return
                continue
            in_a_row = 0
            f.write(
                json.dumps(
                    {"paper": key, "name": paper["name"], **answer}, ensure_ascii=False
                )
                + "\n"
            )
            f.flush()
    print(
        f"NOT COMPLETE: {skipped} without an answer. Run it again"
        if skipped
        else "finished",
        flush=True,
    )


def matches(paper: dict, notice: dict) -> bool:
    """By title: the notice carries the title of the paper, and shares one of its first three authors."""
    whole = plain(paper["title"])
    same = len(whole) >= 20 and whole in plain(title(notice))
    one, other = (
        {plain(a) for a in x.get("authors") or []} - {""} for x in (paper, notice)
    )
    return same and (not one or not other or bool(one & other))


def same_doi(doi: str, notice: str) -> bool:
    """By DOI: Astronomy & Astrophysics gives an erratum the DOI of the paper with an e at the end."""
    return bool(re.fullmatch(re.escape(doi.lower()) + r"e\d*", notice.lower()))


def cites_place(paper: dict, notice: dict) -> bool:
    """By place: the title of the notice carries volume and page, as in (ApJ, 659, 1661 [2007])."""
    where = place(paper["paper"])
    if not where or notice["issn"] not in ISSN[where[0]]:
        return False
    text = re.sub(r"<[^>]+>|\[/?[A-Z]+\]", "", title(notice))
    return (
        bool(
            re.search(
                rf"\b{where[1]}\b\W+(?:\(?\d{{4}}\)?\W+)?(?:id\.?\s*)?0*{re.escape(where[2])}\b",
                text,
            )
        )
        and paper["paper"][:4] in text
    )


def link() -> tuple[list[dict], bool]:
    """Each paper with the notices that correct it, and whether every question was asked."""
    known = {r["paper"]: r for r in read(CACHE / "papers.jsonl")}
    lines = read(CACHE / "notices.jsonl")
    ends = sum(1 for x in lines if x.get("end"))
    everything = ends == 2 * len({i for group in ISSN.values() for i in group})
    notices = {x["DOI"].lower(): x for x in lines if not x.get("end")}
    rows = []
    for key, paper in papers().items():
        answer = known.get(key) or {
            "status": "not checked",
            "why": "Crossref did not answer",
        }
        everything &= key in known
        row = {
            "paper": key,
            "name": paper["name"],
            "planets": len(paper["planets"]),
            "status": answer["status"],
            "why": answer.get("why", ""),
        }
        tied: dict[str, set[str]] = {}
        if answer["status"] == "found":
            for u in answer["updated_by"]:
                tied.setdefault(u["DOI"].lower(), set()).add("updated-by")
            for doi, n in notices.items():
                if doi == answer["doi"].lower():
                    continue
                if any(
                    u["DOI"].lower() == answer["doi"].lower()
                    for u in n.get("update-to") or []
                ):
                    tied.setdefault(doi, set()).add("updated-by")
                if same_doi(answer["doi"], doi):
                    tied.setdefault(doi, set()).add("doi")
                if matches(answer, n):
                    tied.setdefault(doi, set()).add("title")
                if cites_place(answer | {"paper": key}, n):
                    tied.setdefault(doi, set()).add("place")
        row |= {
            "doi": answer.get("doi", ""),
            "notices": " ".join(sorted(tied)),
            "ways": " ".join(sorted(set().union(*tied.values()))),
        }
        rows.append(row)
    return rows, everything


def count(write: bool) -> None:
    rows, everything = link()
    print("complete" if everything else "NOT COMPLETE: run fetch again")
    print(
        len(rows),
        "papers.",
        Counter(r["status"] for r in rows),
        Counter(r["why"] for r in rows if r["why"]),
    )
    having = [r for r in rows if r["notices"]]
    print(
        len(having), "papers with a notice. By way:", Counter(r["ways"] for r in having)
    )
    linked = [r for r in having if "updated-by" in r["ways"]]
    journal = lambda r: r["paper"][4:9].strip(".")
    print("by journal, papers and notices:")
    for name, many in Counter(map(journal, rows)).most_common(12):
        here = [r for r in linked if journal(r) == name]
        by_us = sum(
            bool({"title", "place", "doi"} & set(r["ways"].split())) for r in here
        )
        share = (
            f"{by_us} of {len(here)}"
            if len(here) >= 10
            else f"not measured, only {len(here)} linked"
        )
        print(
            f"  {name:6} {many:5} {sum(journal(r) == name for r in having):4}   our own ways find {share}"
        )
    if write:
        out = io.StringIO()
        table = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
        (ROOT / "hunts" / "03-papers.csv.gz").write_bytes(
            gzip.compress(out.getvalue().encode(), mtime=0)
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=["fetch", "count"])
    parser.add_argument("--write", action="store_true")
    arguments = parser.parse_args()
    fetch() if arguments.what == "fetch" else count(arguments.write)
