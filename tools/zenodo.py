"""What Zenodo shows about a release: writes .zenodo.json, and the title and the abstract of CITATION.cff from the same text.

    python tools/zenodo.py            writes both again
    python tools/zenodo.py --check    writes nothing, and stops with 1 when one of them is not valid or is old

Nobody types a number. The words are in docs/releases/description.html and notes.html, with a name in braces where a number goes, and
the numbers come from claims/, from the tables of the hunts and from the scoreboard of each page. Some sentences there also say
something that has no number, for example that every confirmation is of a planet. `untrue` says when one of those has to be written again.
The author, the license and the words to search by are read from CITATION.cff. When .zenodo.json is in a release, Zenodo does not read CITATION.cff.
"""
import argparse
import csv
import gzip
import html
import io
import json
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).parents[1]
JSON, CFF = ".zenodo.json", "CITATION.cff"
WORDS = "docs/releases/description.html", "docs/releases/notes.html"
EN = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
PT = ("nenhum", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez")
TAGS = {"p", "strong", "em", "ul", "li", "a", "br"}  # simple, and all of them allowed by Zenodo
KEYS = {"title", "upload_type", "description", "notes", "creators", "license", "keywords"}
WEAK = {"witness-sn-2024jz", "stars-1986g"}  # the text says these by name


class Wrong(Exception):
    """The file cannot be made: something that the text says is not so any more."""


@dataclass
class Files:
    """The files of the repository, or of a release: their names, and how to read one."""

    names: list[str]
    read: Callable[[str], bytes]

    def text(self, name: str) -> str:
        return self.read(name).decode("utf-8-sig").replace("\r\n", "\n")

    def table(self, name: str) -> list[dict]:
        raw = gzip.decompress(self.read(name)) if name.endswith(".gz") else self.read(name)
        return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def on_disk(root: Path = ROOT) -> Files:
    names = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root, check=True, capture_output=True).stdout.decode().split("\0")
    return Files([n for n in names if n], lambda n: (root / n).read_bytes())


# ---------------------------------------------------------------- the numbers

def findings(files: Files) -> list[dict]:
    """The files of claims/ that are still standing. `rows` counts the rows that a catalogue corrected."""
    out = []
    for n in sorted(n for n in files.names if re.fullmatch(r"claims/[a-z][\w-]*\.yaml", n)):
        text = files.text(n)
        block = re.search(r"^confirmed_by:.*\n((?:[ -].*\n?)*)", text, re.M)
        one = {"id": n[7:-5], "module": re.search(r"^module: *(\w+)", text, re.M)[1], "status": re.search(r"^status: *([\w-]+)", text, re.M)[1], "weak": "Weak candidate" in text}
        one |= {"by": re.findall(r"^\s+(?:- )?url: *(\S+)", block[1], re.M) if block else [], "rows": sum(map(int, re.findall(r"^\s+rows: *(\d+)", block[1], re.M))) if block else 0}
        if one["status"] != "withdrawn":
            out.append(one)
    return out


def numbers(files: Files) -> dict[str, int]:
    claims, t = findings(files), files.table
    board = {n.split("/")[3]: json.loads(files.text(n))["hunt"]["searched"] for n in files.names if re.fullmatch(r"site/src/scenes/\w+/content\.json", n) and "hunt" in json.loads(files.text(n))}
    ztf = t("modules/witness/hunts/nearby-supernovas-results.csv") + t("modules/witness/hunts/nearby-supernovas-2-results.csv")
    films = [r for r in t("modules/witness/hunts/tess-films-results.csv") if r["name"] != "2020cxd"]  # the known case, opened before the cut was written
    plates = [r for d in (3, 10, 30) for r in t(f"modules/stars/hunts/2026-12-before-discovery/verdicts-{d}.csv")]
    strips = t("modules/worlds/hunts/hunt.csv") + t("modules/worlds/hunts/hunt2.csv")
    pieces = t("modules/worlds/hunts/hunt-pieces.csv") + t("modules/worlds/hunts/hunt2-pieces.csv")
    seen = t("modules/worlds/hunts/hunt-seen.csv") + t("modules/worlds/hunts/hunt2-seen.csv")
    fixed = [c for c in claims if c["rows"]]
    out = {
        "modules": len(board),
        "findings": len(claims),
        "confirmed": sum(bool(c["by"]) for c in claims),
        "rows": sum(c["rows"] for c in fixed),
        "corrected": len(fixed),
        "noted": sum(bool(c["by"]) and not c["rows"] for c in claims),
        "pages": sum(bool(re.fullmatch(r"site/src/scenes/\w+/findings/[\w-]+\.json", n)) for n in files.names),
        "planets": board["planets"],  # the tables have one name for each catalogue, and only the program with the raw catalogues joins them
        "star_distances": len(t("modules/planets/hunts/04-distances.csv.gz")),
        "planet_files": sum(c["module"] == "planets" for c in claims),
        "ztf": len(ztf),
        "ztf_no_photo": sum(r["verdict"] == "no photo" for r in ztf),
        "ztf_candidates": sum(c["module"] == "witness" for c in claims),
        "tess": sum(r["searched"] == "yes" for r in films),
        "tess_blind": sum(r["searched"] == "blind" for r in films),
        "stars": sum(r["searched"] == "1" for r in t("modules/stars/hunts/2026-12-500-stars/table.csv")),
        "plates": len(plates),
        "plates_tested": sum(r["verdict"] != "not tested" for r in plates) + sum(r["verdict"] != "not tested" for r in t("modules/stars/hunts/2026-12-better-places/verdicts.csv")),
        "strips": len(strips),
        "strips_km2": round(sum(float(r["km2"]) for r in pieces if not r["refused"])),
        "moon_changes": sum(r["word"] == "mark" for r in seen),
    }
    if bad := untrue(claims, board, out, files):
        raise Wrong("\n".join(bad))
    return out


def untrue(claims: list[dict], board: dict[str, int], n: dict[str, int], files: Files) -> list[str]:
    """What the text says without a number, and is not so any more. The text has to change first."""
    many = lambda module: sum(c["module"] == module for c in claims)  # noqa: E731
    said = {
        "every confirmation is of a planet, by Exoplanet.eu": all(c["module"] == "planets" and all(u.startswith("https://exoplanet.eu/") for u in c["by"]) for c in claims if c["by"]),
        "no photo that we call a candidate was confirmed": not any(c["by"] for c in claims if c["status"] == "candidate"),
        "the weak candidates are SN 2024jz and SN 1986G": {c["id"] for c in claims if c["weak"]} == WEAK,
        "every candidate of Witness is a supernova in ZTF photos": all(c["id"].startswith("witness-sn-") for c in claims if c["module"] == "witness"),
        "Stars has one candidate, Asteroids one and Worlds none": [many("stars"), many("asteroids"), many("worlds")] == [1, 1, 0],
        "the asteroids are one piece of sky": board["asteroids"] == 1,
        "there is something confirmed, corrected and with a note": min(n["confirmed"], n["corrected"], n["noted"]) > 0,
        f"the scoreboard of Witness is {n['ztf']} + {n['tess']}": board["witness"] == n["ztf"] + n["tess"],
        f"the scoreboard of Stars is {n['stars']} + {n['plates_tested']}": board["stars"] == n["stars"] + n["plates_tested"],
        f"the scoreboard of Worlds is {n['strips']}": board["worlds"] == n["strips"],
        f"the hunts of Planets say {n['planets']:,}": f"{n['planets']:,}" in files.text("modules/planets/hunts/02-density.md"),
    }
    return [f"not so any more: {what}. Change the words in {WORDS[0]}, or the check in tools/zenodo.py" for what, so in said.items() if not so]


def written(n: dict[str, int]) -> dict[str, str]:
    """Every way in which a text may ask for a number."""
    out = {}
    for name, x in n.items():
        en, pt = (words[x] if x < len(words) else str(x) for words in (EN, PT))
        out |= {name: f"{x:,}", f"{name}_pt": f"{x:,}".replace(",", "."), f"{name}_word": en, f"{name}_word_pt": pt, name.capitalize(): en.capitalize(), f"{name.capitalize()}_pt": pt.capitalize()}
    return out


# ---------------------------------------------------------------- the two files

def cff(text: str) -> dict:
    """The few fields of CITATION.cff that are used here."""
    one = lambda k: re.search(rf"^{k}: *\"?(.+?)\"?$", text, re.M)[1]  # noqa: E731
    authors = re.findall(r"^  - family-names: (.+)\n    given-names: (.+)\n    orcid: https://orcid\.org/(\S+)$", text, re.M)
    block = re.search(r"^abstract: (?:\|-\n((?:(?:  .*)?\n)+)|(.+)\n)", text, re.M)
    return {
        "title": one("title"), "license": one("license"), "keywords": re.findall(r"^  - ([^:\n]+)$", text[text.index("\nkeywords:"):], re.M),
        "creators": [{"name": f"{family}, {given}", "orcid": orcid} for family, given, orcid in authors],
        "abstract": re.sub(r"^  ", "", block[1], flags=re.M).strip() if block[1] else block[2],
    }


def plain(page: str) -> str:
    """The same words without the marks of HTML: a paragraph for each paragraph, and the address after each link."""
    page = re.sub(r'<a href="([^"]+)">(.*?)</a>', r"\2 (\1)", page)
    page = re.sub(r"</p>|</ul>", "\n\n", re.sub(r"<li>", "- ", re.sub(r"</li>\s*", "\n", re.sub(r">\s+<", "><", page))))
    return re.sub(r"\n{3,}", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", page))).strip()


def make(files: Files) -> tuple[str, str]:
    """(.zenodo.json, CITATION.cff) as they should be."""
    say = written(numbers(files))
    try:
        description, notes = (re.sub(r"\{(\w+)\}", lambda m: say[m[1]], files.text(name)).strip() for name in WORDS)
    except KeyError as e:
        raise Wrong(f"the text asks for {e}, and there is no such number") from None
    old = files.text(CFF)
    c = cff(old)
    body = {"title": c["title"], "upload_type": "software", "description": description, "notes": notes, "creators": c["creators"], "license": c["license"], "keywords": c["keywords"]}
    abstract = "abstract: |-\n" + "".join(f"  {line}\n" if line else "\n" for line in plain(description).split("\n"))
    new = re.sub(r"^abstract: (?:\|-\n(?:(?:  .*)?\n)+|.+\n)", lambda _: abstract, old, count=1, flags=re.M)
    return json.dumps(body, ensure_ascii=False, indent=2) + "\n", new


# ---------------------------------------------------------------- what is refused

def is_orcid(orcid: str) -> bool:
    """The last digit of an ORCID is made from the others."""
    if not re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", orcid):
        return False
    total = 0
    for d in orcid.replace("-", "")[:-1]:
        total = (total + int(d)) * 2
    return "0123456789X"[(12 - total % 11) % 11] == orcid[-1]


class Page(HTMLParser):
    """Simple HTML: few kinds of mark, each one closed, and links that lead to https."""

    def __init__(self, name: str, page: str) -> None:
        super().__init__()
        self.name, self.open, self.bad = name, [], []
        self.feed(page)
        self.close()
        self.bad += [f"{name}: <{t}> is not closed" for t in self.open]

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag not in TAGS:
            self.bad.append(f"{self.name}: <{tag}> is not simple HTML")
        if [k for k, _ in attrs] != (["href"] if tag == "a" else []) or any(not (v or "").startswith("https://") for _, v in attrs):
            self.bad.append(f"{self.name}: <{tag}> with something else inside")
        if tag != "br":
            self.open.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if not self.open or self.open.pop() != tag:
            self.bad.append(f"{self.name}: </{tag}> is out of place")


def invalid(text: str) -> list[str]:
    """Why Zenodo would refuse the file, or show it badly."""
    try:
        body = json.loads(text)
    except ValueError as e:
        return [f"{JSON} does not open: {e}"]
    if not isinstance(body, dict):
        return [f"{JSON} is not an object"]
    out = [f"{JSON}: no {k}" for k in sorted(KEYS) if not body.get(k)] + [f"{JSON}: {k} should not be there" for k in body if k not in KEYS]
    for k in KEYS - {"creators", "keywords"}:
        if k in body and not isinstance(body[k], str):
            out.append(f"{JSON}: {k} is not a text")
    if out:
        return out
    for k in ("description", "notes"):
        out += Page(f"{JSON}, {k}", body[k]).bad
        if left := re.findall(r"\{\w*\}", body[k]):
            out.append(f"{JSON}, {k}: {left[0]} has no number")
    people, words = body["creators"], body["keywords"]
    if not (isinstance(people, list) and all(isinstance(p, dict) and set(p) == {"name", "orcid"} and re.fullmatch(r"[^,]+, [^,]+", str(p["name"])) and is_orcid(str(p["orcid"])) for p in people)):
        out.append(f"{JSON}: an author needs `Family, Given` and a good ORCID")
    if not (isinstance(words, list) and all(isinstance(w, str) and w.strip() for w in words) and len(set(words)) == len(words)):
        out.append(f"{JSON}: the keywords are not a list of different words")
    if body["upload_type"] != "software" or body["license"] != "Apache-2.0" or len(body["title"]) < 3:
        out.append(f"{JSON}: the kind, the license or the title is not right")
    return out


def problems(files: Files) -> list[str]:
    """For release.py: why the release cannot go out like this. Nothing when it can."""
    if JSON not in files.names:
        return [f"missing: {JSON}"]
    text = files.text(JSON)
    if bad := invalid(text):
        return bad
    try:
        should, citation = make(files)
    except Wrong as e:
        return str(e).split("\n")
    out = []
    if json.loads(text) != json.loads(should):
        a, b = json.loads(text), json.loads(should)
        for k in sorted(KEYS):
            if a[k] != b[k]:
                pair = next(((x, y) for x, y in zip(str(a[k]).split("\n"), str(b[k]).split("\n")) if x != y), (str(a[k]), str(b[k])))
                out.append(f"{JSON}: {k} is old. It has {different(*pair)}")
    if files.text(CFF) != citation:
        out.append(f"{CFF}: the title or the abstract is not the one of {JSON}")
    return out + ["run: python tools/zenodo.py"] * bool(out)


def different(a: str, b: str) -> str:
    """The first place where two lines are not the same, with a little of what is around."""
    n = next((i for i, (x, y) in enumerate(zip(a, b, strict=False)) if x != y), min(len(a), len(b)))
    return f"{a[max(0, n - 25):n + 25]!r}, and now it is {b[max(0, n - 25):n + 25]!r}"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    files = on_disk()
    if p.parse_args().check:
        bad = problems(files)
        print("\n".join(bad) or f"{JSON} and {CFF}: valid, and with the numbers of today")
        return 1 if bad else 0
    try:
        body, citation = make(files)
    except Wrong as e:
        print(e)
        return 1
    if bad := invalid(body):
        print("\n".join(bad))
        return 1
    (ROOT / JSON).write_text(body, "utf8", newline="\n")
    (ROOT / CFF).write_text(citation, "utf8", newline="\n")
    print(f"wrote {JSON} and {CFF}: {numbers(files)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
