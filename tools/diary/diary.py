"""Diary of three planet catalogs: what changed since yesterday, and whether somebody fixed one of our possible errors.

    python tools/diary/diary.py --state <folder> [--summary file] [--pull-request file]

It reads the NASA Exoplanet Archive, Exoplanet.eu and the Open Exoplanet Catalogue, compares each with the copy in the state
folder (the branch `catalogs`) and writes down only what changed. Then it looks at every cell of our claims in `claims/`.
A cell that is no longer what we saw goes to `corrections.csv`, for a person to check. It never edits a claim.

Only the standard library, so that the daily run installs nothing.
"""

import argparse
import csv
import datetime
import gzip
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLANETS = ROOT / "modules" / "planets"
CORRECTIONS = Path(__file__).with_name("corrections.csv")
NASA, EU, OEC = "NASA Exoplanet Archive", "Exoplanet.eu", "Open Exoplanet Catalogue"
FILES = {NASA: "nasa.csv", EU: "exoplanet-eu.csv", OEC: "open-exoplanet-catalogue.csv"}
FLOOR = {NASA: 6000, EU: 8000, OEC: 5000}  # planets. A shorter answer is a broken download
SHRINK = 0.95  # and so is one that lost more than 5% since the last copy
PATIENCE = 7  # days without reading a catalog before the run goes red, with exit code 3
CLOSE = 0.10  # a new value this near the right one can count as the paper's
HALFWAY = 0.5  # and it has to leave at least half of the slip behind, or any change to a tiny slip would look like a fix
LABELS_LEFT = 0.90  # the lost labels are one slip of a program, so they are looked at together

NASA_VALUES = (
    "pl_orbper pl_orbsmax pl_orbeccen pl_orbincl pl_radj pl_rade pl_bmassj pl_bmasse pl_dens pl_eqt pl_insol pl_rvamp "
    "pl_ratror pl_ratdor pl_imppar pl_trandep pl_trandur st_teff st_rad st_mass st_met st_logg st_age st_lum"
).split()
NASA_COLUMNS = ["pl_name", "hostname", "discoverymethod", "disc_year", "pl_controv_flag", "pl_bmassprov", "sy_dist", "sy_plx"]
NASA_COLUMNS += [c + end for c in NASA_VALUES for end in ("", "err1", "err2", "lim", "_reflink")]
OEC_SKIP = {"name", "list", "lastupdate", "description", "image", "imagedescription", "new", "planet", "star", "binary", "satellite", "asteroid"}

# Findings that are not in the tables of the hunts.
EXTRA = [
    {"claim": "planets-toi-6478-b", "catalog": NASA, "planet": "TOI-6478 b", "name_in_catalog": "TOI-6478 b", "column": "pl_insol",
     "listed": "0.0003", "right": 0.35},
]  # fmt: skip
LABELS = "planets-oec-nasa-labels"
# Possible errors with no single cell to look at. Each one needs its reason here, and a test checks it.
NOT_WATCHED = {"planets-exofop-energies": "A share of 150 in 811 planets, to be counted again by hand"}


# ---------------------------------------------------------------- reading the catalogs


def fetch(url: str) -> bytes:
    for wait in (5, 20, 0):
        try:
            with urllib.request.urlopen(url, timeout=120) as reply:
                body = reply.read()
            return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body
        except (OSError, EOFError):
            if not wait:
                raise
            time.sleep(wait)
    raise AssertionError


def read_nasa(body: bytes) -> dict[str, dict]:
    out = {}
    for r in csv.DictReader(io.StringIO(body.decode("utf-8"))):
        for c in NASA_VALUES:  # a link to the paper, in HTML. The name is enough
            r[f"{c}_reflink"] = re.sub(r"\s+", " ", re.sub(r"<[^>]*>|&nbsp;", " ", r[f"{c}_reflink"] or "")).strip()
        out[r["pl_name"]] = r
    return out


def read_eu(body: bytes) -> dict[str, dict]:
    return {r["name"]: {c: v for c, v in r.items() if c != "updated"} for r in csv.DictReader(io.StringIO(body.decode("utf-8")))}


def read_oec(body: bytes) -> dict[str, dict]:
    def cells(node: ET.Element, before: str = ""):
        for x in node:
            if x.tag in OEC_SKIP:
                continue
            yield before + x.tag, (x.text or "").strip()
            for a, v in x.attrib.items():
                yield f"{before}{x.tag} {a}", v

    def names(node: ET.Element) -> str:
        return "|".join(x.text for x in node.findall("name") if x.text)

    out = {}
    for system in ET.fromstring(body).iter("system"):
        for host in system.iter():
            for p in host.findall("planet"):
                row = {"names": names(p), "lists": "|".join(sorted(x.text or "" for x in p.findall("list"))), "star names": names(host)}
                row |= dict(cells(p))
                if host.tag == "star":
                    row |= dict(cells(host, "star "))
                if system.findtext("distance"):
                    row["distance"] = system.findtext("distance")
                out[row["names"].split("|")[0]] = row
    return out


SOURCES = {
    NASA: ("https://exoplanetarchive.ipac.caltech.edu/TAP/sync?"
           + urllib.parse.urlencode({"query": f"select {','.join(NASA_COLUMNS)} from pscomppars", "format": "csv"}), read_nasa),
    EU: ("https://exoplanet.eu/catalog/csv/", read_eu),
    OEC: ("https://github.com/OpenExoplanetCatalogue/oec_gzip/raw/master/systems.xml.gz", read_oec),
}  # fmt: skip


def whole(catalog: str, rows: dict[str, dict], before: dict[str, dict]) -> str:
    """Why this download cannot be trusted, or nothing."""
    if len(rows) < max(FLOOR[catalog], SHRINK * len(before)):
        return f"only {len(rows)} planets"
    columns = {c for r in rows.values() for c in r}
    lost = {w["column"] for w in watched() if w["catalog"] == catalog} - columns
    return f"lost the columns {', '.join(sorted(lost))}" if lost else ""


def read(catalog: str, before: dict[str, dict]) -> tuple[dict[str, dict], str]:
    url, parse = SOURCES[catalog]
    try:
        rows = parse(fetch(url))
    except (OSError, EOFError, ValueError, KeyError, TypeError, ET.ParseError, csv.Error) as error:
        return {}, f"{type(error).__name__}: {str(error)[:120]}"
    return rows, whole(catalog, rows, before)


# ---------------------------------------------------------------- what changed


def number(text) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def same(a, b) -> bool:
    """0.50 and 0.5 are the same number, and an empty cell is the same as no cell."""
    a, b = a or "", b or ""
    x, y = number(a), number(b)
    return a == b or (x is not None and y is not None and abs(x - y) <= 1e-9 * max(abs(x), abs(y)))


def changes(before: dict[str, dict], now: dict[str, dict]):
    """(planet, what, column, before, now). A planet that comes or goes is one line."""
    for planet in sorted(before.keys() | now.keys()):
        if planet not in now:
            yield planet, "gone", "", "", ""
        elif planet not in before:
            yield planet, "new", "", "", ""
        else:
            old, new = before[planet], now[planet]
            for column in sorted(old.keys() | new.keys()):
                if not same(old.get(column), new.get(column)):
                    yield planet, "changed", column, old.get(column) or "", new.get(column) or ""


def load(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r.pop("planet"): r for r in csv.DictReader(f)}


def save(path: Path, rows: dict[str, dict]) -> None:
    """Plain text in a fixed order, so that git stores only the lines that changed."""
    columns = sorted({c for r in rows.values() for c in r})
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, ["planet", *columns], restval="", lineterminator="\n")
        out.writeheader()
        out.writerows({"planet": name, **rows[name]} for name in sorted(rows))


# ---------------------------------------------------------------- our possible errors


def table(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def possible_errors() -> set[str]:
    """The claims about planets to keep an eye on: all but the withdrawn. A confirmed one stays, because the cell may still be
    wrong, and because its correction has to be written down even when a person was faster."""
    texts = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "claims").glob("planets-*.yaml")}
    return {name for name, t in texts.items() if re.search(r"^status: *possible-error", t, re.M)}


def watched() -> list[dict]:
    """Every cell of our findings, with the right value in the unit of the column."""
    sys.path.insert(0, str(PLANETS))
    from planets.slips import UNITS

    out = []
    for r in table(PLANETS / "hunts" / "01-slips.csv"):
        out.append(r | {"right": float(r["published"]) * UNITS[r["published_unit"]] / UNITS[r["listed_unit"]]})
    for r in table(PLANETS / "hunts" / "01-other-quantity.csv"):
        out.append(r | {"right": float(r["expected"])})
    open_claims = possible_errors()
    return [r for r in out + EXTRA if r["claim"] in open_claims]


def cell(rows: dict[str, dict], name: str, column: str) -> str | None:
    """The text in the catalog, or None when the planet (or the star, for its own columns) is not there."""
    if name in rows:
        return rows[name].get(column) or ""
    where = "star names" if column.startswith("star ") else "names"
    return next((r.get(column) or "" for r in rows.values() if name in (r.get(where) or "").split("|")), None)


def outcome(listed: str, now: str | None, right: float) -> str:
    """Four answers that are never mixed. Only the first counts as a correction, and "emptied" when the number did not belong there."""
    if now is None:
        return "not found"
    if same(listed, now):
        return ""
    value = number(now)
    if value is None:
        return "emptied"
    allowed = min(CLOSE * abs(right), HALFWAY * abs(float(listed) - right))
    return "now as in the paper" if abs(value - right) <= allowed else "changed to something else"


def written(right: float, listed: str) -> str:
    """The right value with 4 digits, or with as many as it takes to tell it from the listed one."""
    enough = abs(float(listed) - right) / 100
    return next(s for n in range(4, 18) if abs(float(s := f"{right:.{n}g}") - right) <= enough)


def bare_labels(rows: dict[str, dict]) -> tuple[int, int]:
    """How many of the masses that lost their label are still there, plain, with the same number."""
    ours = table(PLANETS / "hunts" / "02-oec-labels.csv")
    left = [r for r in ours if same(r["mass"], cell(rows, r["planet"], "mass")) and not cell(rows, r["planet"], "mass upperlimit")]
    return len(left), len(ours)


FIELDS = ["date", "claim", "catalog", "planet", "name_in_catalog", "column", "listed", "now", "right", "outcome"]


def look(catalogs: dict[str, dict], known: list[dict], today: str) -> list[dict]:
    """The cells of our findings that are not what we saw, except the ones already written down with the same value."""
    out = []
    for w in watched():
        if w["catalog"] not in catalogs:
            continue
        now = cell(catalogs[w["catalog"]], w["name_in_catalog"], w["column"])
        if what := outcome(w["listed"], now, w["right"]):
            out.append({k: w[k] for k in FIELDS if k in w} | {"date": today, "now": now or "", "right": written(w["right"], w["listed"]), "outcome": what})
    if OEC in catalogs and LABELS in possible_errors():
        left, total = bare_labels(catalogs[OEC])
        if left < LABELS_LEFT * total:
            out.append({
                "date": today, "claim": LABELS, "catalog": OEC, "planet": f"{total} planets", "name_in_catalog": "", "column": "mass",
                "listed": f"{total} without a label", "now": "fewer without a label", "right": "0", "outcome": "changed to something else",
            })  # fmt: skip
    place = ("claim", "catalog", "name_in_catalog", "column", "outcome")
    return [r for r in out if not any(all(r[k] == k2[k] for k in place) and same(r["now"], k2["now"]) for k2 in known)]


# ---------------------------------------------------------------- the daily run


def markdown(rows: list[dict]) -> str:
    lines = ["| Claim | Planet | Column | We saw | Now | Right value | |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        lines.append(f"| `{r['claim']}` | {r['planet']} | {r['column']} | {r['listed']} | {r['now'] or '(empty)'} | {r['right']} | **{r['outcome']}** |")
    return "\n".join(lines)


def pull_request(rows: list[dict]) -> str:
    return f"""A catalog changed {len(rows)} of the cells that we listed as possible errors. The daily robot wrote this, and nobody has checked it yet.

{markdown(rows)}

**For the maestro, before merging**

1. Open the page of each planet in the catalog and the paper in the claim. Is it fixed, or did the number only change?
2. "Now as in the paper" counts as a correction, if we had told the catalog: add `confirmed_by` to the claim, with the date, how many `rows` `of` how many, and `which`. "Emptied" counts when the number did not belong in that column. What is still open goes to `could_be_wrong`.
3. "Not found" is often a new name. Then change `name_in_catalog` in the table of the hunt.
4. This pull request only adds lines to `tools/diary/corrections.csv`. The scoreboard changes when `confirmed_by` does.
5. The lines go in even if nothing was fixed. The robot asks again every day until they are in the main branch.
6. GitHub runs no tests on a pull request of a robot. Take the lines to a branch of yours, open a pull request with it, and close this one after the merge.

🤖 Written by `.github/workflows/catalog-diary.yml`
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--pull-request", type=Path)
    args = parser.parse_args()
    state, today = args.state, datetime.datetime.now(datetime.UTC).date()
    (state / "changes").mkdir(parents=True, exist_ok=True)
    seen_file = state / "last-read.json"
    seen = json.loads(seen_file.read_text(encoding="utf-8")) if seen_file.exists() else {}
    before = {c: load(state / f) for c, f in FILES.items()}
    with ThreadPoolExecutor() as pool:
        answers = dict(zip(SOURCES, pool.map(lambda c: read(c, before[c]), SOURCES)))

    good, diary, said, late = {}, [], [f"# Diary of the catalogs, {today}", ""], False
    for catalog, (rows, problem) in answers.items():
        since = seen.get(catalog, "")
        if problem:  # the old copy stays, so tomorrow is compared with the last good day
            days = (today - datetime.date.fromisoformat(since)).days if since else 0
            late |= days >= PATIENCE
            said.append(f"- **{catalog}: not read today** ({problem}). Last read: {since or 'never'}.")
            continue
        good[catalog] = rows
        found = list(changes(before[catalog], rows)) if before[catalog] else []
        diary += [[today, since, catalog, *f] for f in found]
        kinds = {k: sum(f[1] == k for f in found) for k in ("new", "gone", "changed")}
        first = "" if before[catalog] else " First copy."
        said.append(f"- **{catalog}:** {len(rows)} planets, {kinds['new']} new, {kinds['gone']} gone, {kinds['changed']} cells changed.{first}")
        save(state / FILES[catalog], rows)
        seen[catalog] = str(today)
    seen_file.write_text(json.dumps(seen, indent=2) + "\n", encoding="utf-8")
    if diary:
        month = state / "changes" / f"{today:%Y-%m}.csv"
        fresh = not month.exists()
        with month.open("a", encoding="utf-8", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            if fresh:
                out.writerow(["date", "since", "catalog", "planet", "what", "column", "before", "now"])
            out.writerows(diary)

    known = table(CORRECTIONS)
    corrected = look(good, known, str(today))
    cells = sum(w["catalog"] in good for w in watched())
    said += ["", f"**Our possible errors:** {cells} cells looked at, {len(corrected)} not what we saw."]
    if OEC in good:
        left, total = bare_labels(good[OEC])
        said.append(f"Masses still without a label in the Open Exoplanet Catalogue: {left} of {total}.")
    if corrected:
        said += ["", markdown(corrected)]
        with CORRECTIONS.open("a", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, FIELDS, lineterminator="\n").writerows(corrected)
        if args.pull_request:
            args.pull_request.write_text(pull_request(corrected), encoding="utf-8")
    text = "\n".join(said) + "\n"
    print(text)
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as f:
            f.write(text)
    return 3 if late else 0


if __name__ == "__main__":
    sys.exit(main())
