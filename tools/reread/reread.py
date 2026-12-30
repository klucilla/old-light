"""Once a week: did the sources behind our findings change? Order of the owner, 30 December 2026. Only code, and nothing here changes a finding.

    python tools/reread/reread.py --out reread.json [--only witness-sn-2020xqj ...]

For each finding that stands, except the ones of Planets, which the diary of the catalogs reads every day (tools/diary):
- a supernova: its page in the Transient Name Server (TNS), as a guest, 12 seconds between two pages. The first detection has to be the one written in the claim,
  the type has to be a supernova, and a note linked there has to be one that somebody of the project read: read.csv;
- the star of 1986: its row in VSX has to be the one of read.csv;
- the dot of 2020: is there now an asteroid at that place and speed at JPL, or a loose report of that night in the file of the Minor Planet Center?

A source that does not answer is "no answer". It is never "nothing changed", and it is never asked in another way.
A difference stays in the notice of every Monday until a session corrects the claim, writes the note in read.csv, or decides it in modules/<name>/hunts/decided.csv.
"""
import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import gzip
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "modules/witness"))
from witness import tns  # noqa: E402  only what reads a page. It needs nothing installed

AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
PAUSE = 12  # seconds between two pages of the TNS
VSX = "https://vsx.aavso.org/index.php?view=api.object&format=json&ident="
JPL = "https://ssd-api.jpl.nasa.gov/sb_ident.api?"
LOOSE = "https://www.minorplanetcenter.net/iau/ITF/itf.txt.gz"
# The dot of claims/asteroids-20200114.yaml: where it was, and how fast it moved, in arcseconds per hour on the sky
DOT = {"jd": 2458862.791667, "ra": 95.179, "dec": 22.321, "east": -28.0, "north": 1.0}
NEAR, ALIKE, NIGHT = 30.0, 4.0, 0.3  # arcseconds from the dot, arcseconds per hour from its speed, and days from its middle hour. The nearest known asteroid of that hour is 74 arcseconds away


class NoAnswer(Exception):
    pass


def get(url: str, timeout=60) -> bytes:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise NoAnswer(f"HTTP {e.code}") from None
    except OSError as e:
        raise NoAnswer(type(e).__name__) from None


def read(root: Path = ROOT) -> dict[tuple[str, str], set[str]]:
    out: dict[tuple[str, str], set[str]] = {}
    for r in csv.DictReader((root / "tools/reread/read.csv").read_text("utf8").splitlines()):
        out.setdefault((r["claim"], r["what"]), set()).add(r["value"])
    return out


def when(t: str) -> str:
    return f"{dt.datetime.fromisoformat(t):%d/%m/%Y, %H:%M}"


# ---------------------------------------------------------------- one function for each kind of source. Each gives the differences, as (a short key, a sentence in Portuguese)

def supernova(text: str, page: str, notes: set[str]) -> list[tuple[str, str]]:
    """The claim and the page of the TNS today."""
    said = re.search(r"First detection on (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", text)[1]
    ours = "{} {}:00".format(*re.search(r"ztf_\d+\S*, (\d{4}-\d\d-\d\d) (\d\d:\d\d) UTC", text).groups())
    seen = tns.detections(page)
    if not seen:
        raise NoAnswer("a page without the table")  # a page that asks if we are a person, for example
    out, first = [], seen[0][0]
    if first != said:
        out.append((f"first-{first}", f"A primeira detecção no TNS agora é de {when(first)} UTC. No nosso achado é de {when(said)}." + (" É mais antiga que a nossa foto." if first <= ours else "")))
    kind = re.search(r"field-type.{0,120}?<b>(.*?)</b>", page, re.S)
    if kind and not kind[1].startswith("SN"):
        out.append((f"type-{kind[1]}", "O TNS não chama mais de supernova."))
    out += [(f"note-{n}", f"O TNS liga a ela a nota {n}, que ninguém do projeto leu ainda.") for n in sorted(set(re.findall(r"astronotes/astronote/(\d{4}-\d+)", page)) - notes)]
    return out


def variable(answer: dict, rows: set[str]) -> list[tuple[str, str]]:
    x = answer.get("VSXObject")
    if not x:
        raise NoAnswer("no row")
    row = " | ".join(str(x.get(k, "")) for k in ("Name", "Discoverer", "Epoch", "VariabilityType"))
    return [] if row in rows else [(f"vsx-{row}", "A linha dela no VSX mudou.")]


def apart(ra: float, dec: float, jd: float) -> float:
    """Arcseconds from the dot at that time."""
    hours = (jd - DOT["jd"]) * 24
    x = (ra - DOT["ra"]) * math.cos(math.radians(DOT["dec"])) * 3600 - DOT["east"] * hours
    return math.hypot(x, (dec - DOT["dec"]) * 3600 - DOT["north"] * hours)


def degrees(h: str, m: str, s: str) -> float:
    return abs(float(h)) + float(m) / 60 + float(s) / 3600


def known(answer: dict) -> list[tuple[str, str]]:
    """The asteroids that JPL knows today at the place of the dot."""
    names, rows = answer.get("fields_second"), answer.get("data_second_pass")
    if not names or rows is None:
        raise NoAnswer("no table")
    at = {k: next(i for i, n in enumerate(names) if n.startswith(k)) for k in ("Object name", "Astrometric RA", "Astrometric Dec", "RA rate", "Dec rate")}
    out = []
    for r in rows:
        ra, dec = 15 * degrees(*re.split(r"[: ]", r[at["Astrometric RA"]].strip())), degrees(*re.split(r"[: '\"]+", r[at["Astrometric Dec"]].strip(" \"+-"))[:3])
        fast = math.hypot(float(r[at["RA rate"]]) - DOT["east"], float(r[at["Dec rate"]]) - DOT["north"])
        if apart(ra, dec, DOT["jd"]) < NEAR and fast < ALIKE:
            out.append((f"jpl-{r[at['Object name']]}", f"O JPL agora tem um asteroide nesse lugar e com essa velocidade: {r[at['Object name']].strip()}."))
    return out


def loose(lines) -> list[tuple[str, str]]:
    """The reports that the Minor Planet Center could not tie to an orbit: one of that night, at the place of the dot?"""
    n, found = 0, {}
    for line in lines:
        n += 1
        if not line.startswith("2020 01 14", 15):
            continue
        try:
            jd = dt.date(2020, 1, 1).toordinal() + 1721423.5 + float(line[23:32])
            ra, dec = 15 * degrees(line[32:34], line[35:37], line[38:44]), degrees(line[45:47], line[48:50], line[51:56]) * (-1 if line[44] == "-" else 1)
        except ValueError:
            continue
        if abs(jd - DOT["jd"]) < NIGHT and apart(ra, dec, jd) < NEAR:
            found[line[:12].strip()] = line[77:80]
    if n < 1000:
        raise NoAnswer("an empty file")
    return [(f"mpc-{k}", f"O MPC agora tem um relato solto dessa noite nesse lugar, do observatório {v}.") for k, v in found.items()]


# ---------------------------------------------------------------- asking

def stream(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r, gzip.open(r, "rt", encoding="latin1") as f:
        yield from f


def of_mpc() -> list[tuple[str, str]]:
    try:
        return loose(stream(LOOSE))
    except (OSError, EOFError) as e:
        raise NoAnswer(type(e).__name__) from None


def of_jpl() -> list[tuple[str, str]]:
    ask = {"sb-kind": "a", "mpc-code": "I41", "obs-time": f"{DOT['jd']}", "mag-required": "false", "fov-ra-center": "06-20-42.96", "fov-dec-center": "22-19-15.6", "fov-ra-hwidth": "0.1", "fov-dec-hwidth": "0.1", "two-pass": "true", "suppress-first-pass": "true"}
    return known(json.loads(get(JPL + urllib.parse.urlencode(ask), 540)))


def standing(root: Path = ROOT) -> dict[str, str]:
    """The findings to ask about, with the text of each claim."""
    texts = {f.stem: f.read_text("utf8") for f in sorted((root / "claims").glob("[!_]*.yaml"))}
    return {k: t for k, t in texts.items() if not k.startswith("planets-") and not re.search(r"^status: withdrawn", t, re.M)}


def ask(root: Path = ROOT, only=(), sleep=time.sleep) -> list[dict]:
    """One line for each question: the finding, the source, and what it said."""
    texts, notes = standing(root), read(root)

    def one(claim: str, source: str, url: str, question) -> dict:
        line = {"claim": claim, "source": source, "url": url}
        try:
            return line | {"answer": "yes", "changes": [{"id": f"again-{claim}-{re.sub(r'[^A-Za-z0-9]+', '-', key)}", "text": text} for key, text in question()]}
        except NoAnswer as e:
            return line | {"answer": "no", "why": str(e)}
        except (ValueError, KeyError, TypeError, IndexError, StopIteration) as e:  # the source changed its shape
            return line | {"answer": "no", "why": f"we could not read it ({type(e).__name__})"}

    def supernovas() -> list[dict]:
        out = []
        for claim in (c for c in texts if c.startswith("witness-")):
            if len(out) > 1 and all(x["answer"] == "no" for x in out[-2:]):
                out.append({"claim": claim, "source": "TNS", "url": out[-1]["url"], "answer": "no", "why": "not asked: two pages before it did not answer"})
                continue
            sleep(PAUSE)
            url = f"{tns.SITE}/object/{re.search(r'wis-tns.org/object/(\w+)', texts[claim])[1]}"
            out.append(one(claim, "TNS", url, lambda u=url, c=claim: supernova(texts[c], get(u).decode("utf8", "replace"), notes.get((c, "note"), set()))))
        return out

    texts = {k: t for k, t in texts.items() if not only or k in only}
    jobs = [supernovas]
    if "stars-1986g" in texts:
        url = VSX + urllib.parse.quote("SN 1986G")
        jobs.append(lambda: [one("stars-1986g", "VSX", url, lambda: variable(json.loads(get(url)), notes[("stars-1986g", "vsx")]))])
    if "asteroids-20200114" in texts:
        jobs.append(lambda: [one("asteroids-20200114", "JPL", "https://ssd.jpl.nasa.gov/tools/sb_ident.html", of_jpl)])
        jobs.append(lambda: [one("asteroids-20200114", "MPC", "https://www.minorplanetcenter.net/iau/ECS/MPCAT-OBS/MPCAT-OBS.html", of_mpc)])
    with cf.ThreadPoolExecutor(len(jobs)) as pool:  # one worker for each site, so none sees more than one connection
        return [x for part in pool.map(lambda j: j(), jobs) for x in part]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--only", nargs="*", default=())
    a = parser.parse_args()
    lines = ask(only=a.only)
    if a.out:
        a.out.write_text(json.dumps(lines, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")
    for x in lines:
        print(x["claim"], x["source"], "no answer: " + x["why"] if x["answer"] == "no" else "; ".join(c["text"] for c in x["changes"]) or "the same")
    return 0


if __name__ == "__main__":
    sys.exit(main())
