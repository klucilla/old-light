"""The daily story of the planets: before, after and now. The contract is docs/daily.md. Only code: no AI and no key.

    uv run --locked python -X utf8 -m planets.daily --day 2026-12-29 --state <folder> --out <empty folder>

First, a change in a catalog, read from the diary that another robot keeps in the branch `catalogs`: a new planet, or a number that
changed enough to be seen. With no such change, one of our possible errors in `claims/`: what the paper says, what the catalog
wrote, and what the catalog has today. Each one is told once. When the list is over, it ends with code 3.
"""

import argparse
import csv
import datetime as dt
import io
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

from planets import scenes
from planets.archive import ROOT
from planets.slips import UNITS

AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
DIARY = "https://raw.githubusercontent.com/klucilla/old-light/catalogs/"
SKY = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits?"
PLATES = "https://archive.stsci.edu/cgi-bin/dss_search?"
TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?"
NASA, EU, OEC = "NASA Exoplanet Archive", "Exoplanet.eu", "Open Exoplanet Catalogue"
FILES = {NASA: "nasa.csv", EU: "exoplanet-eu.csv", OEC: "open-exoplanet-catalogue.csv"}
RECENT = 3  # days: a change older than this is not news
STALE = 2  # days: the diary has to be at least this fresh, or "now" would not be now
TROUBLE = (OSError, ValueError, KeyError, IndexError)  # a site off the air, or an answer that is not the usual one
PAUSE = 2  # seconds between two questions to the same site

DSS = (
    "The Digitized Sky Surveys were produced at the Space Telescope Science Institute under U.S. Government grant NAG W-2166. "
    "The images of these surveys are based on photographic data obtained using the Oschin Schmidt Telescope on Palomar Mountain and "
    "the UK Schmidt Telescope. The plates were processed into the present compressed digital form with the permission of these "
    "institutions. The National Geographic Society - Palomar Observatory Sky Atlas (POSS-I) was made by the California Institute of "
    "Technology with grants from the National Geographic Society. The Second Palomar Observatory Sky Survey (POSS-II) was made by the "
    "California Institute of Technology with funds from the National Science Foundation, the National Geographic Society, the Sloan "
    "Foundation, the Samuel Oschin Foundation, and the Eastman Kodak Corporation. The Oschin Schmidt Telescope is operated by the "
    "California Institute of Technology and Palomar Observatory. The UK Schmidt Telescope was operated by the Royal Observatory "
    "Edinburgh, with funding from the UK Science and Engineering Research Council (later the UK Particle Physics and Astronomy "
    "Research Council), until 1988 June, and thereafter by the Anglo-Australian Observatory. The blue plates of the southern Sky "
    "Atlas and its Equatorial Extension (together known as the SERC-J), as well as the Equatorial Red (ER), and the Second Epoch "
    "[red] Survey (SES) were all taken with the UK Schmidt. Supplemental funding for sky-survey work at the ST ScI is provided by the "
    "European Southern Observatory."
)
HIPS = "This research made use of hips2fits, a service provided by CDS."
BLUE_MARBLE = "NASA Goddard Space Flight Center Image by Reto Stöckli."
CREDIT = {
    NASA: "This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, "
    "under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program.",
    EU: "This research has made use of data obtained from or tools provided by the portal exoplanet.eu of The Extrasolar Planets Encyclopaedia.",
    OEC: "Open Exoplanet Catalogue, copyright (C) 2012 Hanno Rein, MIT licence.",
}
PAGE = {NASA: "https://exoplanetarchive.ipac.caltech.edu/", EU: "https://exoplanet.eu/", OEC: "https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue"}

# ---------------------------------------------------------------- which number makes which picture

JUPITER, SUN = UNITS["Jupiter masses"], 149.6  # Earth masses in one Jupiter; millions of km from the Earth to the Sun
WIDE = UNITS["Jupiter radii"]
COLUMNS = {
    "radius": ("size", WIDE), "pl_rade": ("size", 1), "mass": ("mass", JUPITER), "mass_sini": ("mass", JUPITER), "pl_bmasse": ("mass", 1),
    "temperature": ("heat", 1), "temp_calculated": ("heat", 1), "pl_eqt": ("heat", 1), "star temperature": ("star heat", 1),
    "semimajoraxis": ("orbit", 1), "semi_major_axis": ("orbit", 1), "pl_orbsmax": ("orbit", 1), "angular_distance": ("angle", 1),
    "pl_ratdor": ("star orbit", 1), "pl_ratror": ("shadow", 1), "k": ("walk", 1), "pl_rvamp": ("walk", 1),
    "eccentricity": ("shape", 1), "pl_orbeccen": ("shape", 1),
}  # fmt: skip
LEAST = {"size": 1.3, "mass": 2, "heat": 1.2, "star heat": 1.2, "orbit": 1.5, "angle": 1.5, "star orbit": 1.5, "shadow": 5, "walk": 2.5}
MOST = {"size": 14, "mass": 5000, "orbit": 40, "angle": 40, "star orbit": 90}  # beyond this the small one disappears
ROUND = 0.3  # eccentricities have to differ by this much
TURNS = ("size", "heat", "mass", "orbit", "walk", "shadow", "shape")  # the kinds take turns, so that two days do not look the same


def family(kind: str) -> str:
    return {"star heat": "heat", "angle": "orbit", "star orbit": "orbit"}.get(kind, kind)


def visible(kind: str, a: float, b: float) -> float:
    """How far apart two numbers look, from 1 up. 0 when nobody would see it, or when the picture would not fit it."""
    if min(a, b) <= 0 and kind != "shape":
        return 0
    if kind == "shape":
        return 1 + abs(a - b) if abs(a - b) >= ROUND and 0 <= min(a, b) and max(a, b) < 0.96 else 0
    times = max(a, b) / min(a, b)
    if kind in ("heat", "star heat") and scenes.look_of(a) == scenes.look_of(b):
        return 0
    if kind == "mass" and (max(a, b) > 5000 or any(abs(round(x) / x - 1) > 0.15 for x in (a, b))):
        return 0  # too many to draw, or half an Earth, which cannot be drawn
    return times if LEAST[kind] <= times <= MOST.get(kind, 1e9) else 0


# ---------------------------------------------------------------- words


def say(x: float, lang: str) -> str:
    """4.07 is 4.1, 45.17 is 45 and 4290.7 is 4,290. In Portuguese the marks change places."""
    if x >= 1000:
        text = f"{round(x, 2 - math.floor(math.log10(x))):,.0f}"
    elif x >= 10:
        text = f"{x:.0f}"
    elif x >= 1:
        text = f"{x:.1f}".removesuffix(".0")
    else:
        text = f"{x:.2g}"
        text = f"{x:.6f}".rstrip("0") if "e" in text else text
    return text if lang == "en" else text.translate(str.maketrans(",.", ".,"))


UNITS_PT = {
    "Earth masses": "massas da Terra", "Jupiter masses": "massas de Júpiter", "Earth radii": "raios da Terra", "Jupiter radii": "raios de Júpiter",
    "days": "dias", "years": "anos", "arcseconds": "segundos de arco", "arcseconds of the sky": "segundos de arco", "degrees": "graus",
    "radii of its star (a/R*)": "raios da estrela dele (a/R*)", "solar radii": "raios do Sol", "(radius ratio)": "(razão entre os raios)", "(size ratio)": "(razão entre os tamanhos)",
    "(mass ratio)": "(razão entre as massas)", "milliarcseconds": "milésimos de segundo de arco", "no unit": "",
}  # fmt: skip


LISTED_IN = {  # the unit of the column, for the tables that do not say it
    "radius": "Jupiter radii", "mass": "Jupiter masses", "mass_sini": "Jupiter masses", "temperature": "K", "temp_calculated": "K", "k": "m/s",
    "semimajoraxis": "au", "semi_major_axis": "au", "angular_distance": "arcseconds", "pl_rvamp": "m/s",
}  # fmt: skip


def measure(value, unit: str, lang: str) -> str:
    """A number of a table with its unit, digit by digit as it is there."""
    unit = {"mas": "milliarcseconds", "a/R* in the paper": "radii of its star (a/R*)", "m/s2": "m/s²"}.get(unit, f"({unit})" if unit.endswith(" ratio") else unit)
    if lang == "en":
        return f"{value} {'' if unit == 'no unit' else unit}".strip()
    unit = re.sub(r"\bplanet\b", "planeta", UNITS_PT.get(unit, unit).replace("Jupiter masses", "massas de Júpiter").replace("radii of the star", "raios da estrela"))
    return f"{value} {unit}".strip().replace(".", ",", 1)


def hours(fast: float) -> float:
    """A round number of hours in which the faster star goes 2 to 4 Earths to the side. `fast` in m/s."""
    earths = fast * 3600 / 12_742_000
    exact = 4.1 / earths
    size = 10 ** math.floor(math.log10(exact))
    return max(n * size for n in (1, 2, 3, 5) if n * size <= exact)


def spell(t: float, lang: str) -> str:
    """The time in the unit a person would use."""
    if math.isclose(t, 1):
        return "one hour" if lang == "en" else "uma hora"
    for limit, unit, en, pt in ((1, 1 / 60, "minutes", "minutos"), (200, 1, "hours", "horas"), (math.inf, 24, "days", "dias")):
        if t < limit:
            return f"{say(t / unit, lang)} {en if lang == 'en' else pt}"
    raise AssertionError


def fact(kind: str, v: float, other: float, lang: str) -> str:
    """The number, as a person would say it."""
    en = lang == "en"
    n = lambda x: say(x, lang)  # noqa: E731
    if kind == "size" and v < 0.95:
        return f"{n(100 * v)}% as wide as Earth" if en else f"{n(100 * v)}% da largura da Terra"
    if kind == "size":
        return f"{n(v)} times as wide as Earth" if en else f"{n(v)} vezes a largura da Terra"
    if kind == "mass":
        return f"as heavy as {n(v)} Earths" if en else f"pesa como {n(v)} Terras"
    if kind in ("heat", "star heat"):
        c = round(v - 273.15)
        c = round(c, -1) if abs(c) > 200 else c
        c = ("-" if c < 0 else "") + n(abs(c)) if c else "0"
        thing = ("a star" if en else "uma estrela") if kind == "star heat" else ("a world" if en else "um mundo")
        return f"{thing} at {c} °C" if en else f"{thing} a {c} °C"
    if kind == "orbit":
        if v < 1:
            return f"{n(v * SUN)} million km from its star" if en else f"a {n(v * SUN)} milhões de km da estrela"
        return f"{n(v)} times as far from its star as we are from the Sun" if en else f"a {n(v)} vezes a distância entre nós e o Sol"
    if kind == "angle":
        times = max(v, other) / min(v, other)
        if v > other:
            return "far from its star" if en else "longe da estrela dele"
        return f"{n(times)} times closer to its star" if en else f"{n(times)} vezes mais perto da estrela"
    if kind == "star orbit":
        if v < 3:
            return "almost touching its star" if en else "quase encostado na estrela"
        return f"{n(v / 2)} star widths away from its star" if en else f"a {n(v / 2)} larguras de estrela dela"
    if kind == "shadow":
        if v > 1:
            return "wider than its own star" if en else "mais largo que a própria estrela"
        return f"{n(100 * v)}% as wide as its star" if en else f"{n(100 * v)}% da largura da estrela"
    if kind == "walk":
        t, km = hours(max(v, other)), v * 3.6 * hours(max(v, other))
        return f"in {spell(t, lang)} the star moves {n(km)} km" if en else f"em {spell(t, lang)} a estrela anda {n(km)} km"
    if v < 0.2:
        return "a path that is almost round" if en else "um caminho quase redondo"
    if v < 0.6:
        return "a stretched path" if en else "um caminho esticado"
    return "a very stretched path" if en else "um caminho muito esticado"


def both(make) -> dict[str, str]:
    return {"en": make("en"), "pt": make("pt")}


def pick(en: str, pt: str) -> dict[str, str]:
    return {"en": en, "pt": pt}


QUESTIONS = {
    "planets-eu-earth-masses": pick("Can one swapped word change the weight of a whole world?", "Uma palavra trocada pode mudar o peso de um mundo inteiro?"),
    "planets-eu-km-per-second": pick("How does a star lose its speed on the way to a list?", "Como uma estrela perde a velocidade no caminho até uma lista?"),
    "planets-oec-earth-units": pick("Can one swapped word make a world 11 times wider?", "Uma palavra trocada pode deixar um mundo 11 vezes mais largo?"),
    "planets-oec-star-temperature": pick("Is this the heat of the planet, or of its star?", "Esse calor é do planeta ou da estrela dele?"),
    "planets-single-cells": pick("Would you notice one odd number among thousands?", "Você notaria um número estranho no meio de milhares?"),
    "planets-digits": pick("How much can a single digit change a world?", "Quanto um único algarismo pode mudar um mundo?"),
    "planets-other-line": pick("Whose number is this, really?", "De quem é esse número, afinal?"),
    "planets-paper-tables": pick("What if the slip was already in the paper?", "E se o engano já estava no artigo?"),
    "planets-eu-wobble-angle": pick("Is this the path of the planet, or the small wobble of its star?", "Isso é o caminho do planeta ou o balanço da estrela dele?"),
    "planets-solar-radii": pick("Measured with our Sun, or with its own star?", "Medido com o nosso Sol ou com a estrela dele?"),
    "corrected": pick("The authors corrected it. When will the list know?", "Os autores corrigiram. Quando a lista vai saber?"),
    "fixed": pick("Which number will be corrected next?", "Qual número vai ser corrigido agora?"),
    "changed": pick("What will the next measurement say?", "O que a próxima medida vai dizer?"),
    "new": pick("Which dot in the sky will be the next one?", "Qual pontinho do céu vai ser o próximo?"),
}
CAUSES = {
    "planets-eu-earth-masses": pick("It looks like a swapped unit: the weight counted in Earths and the weight counted in Jupiters. One Jupiter weighs 318 Earths.",
                                    "Parece uma unidade trocada: o peso contado em Terras e o peso contado em Júpiteres. Um Júpiter pesa 318 Terras."),
    "planets-eu-km-per-second": pick("It looks like a swapped unit: the paper counts kilometres per second, and the list has the same number in metres per second.",
                                     "Parece uma unidade trocada: o artigo conta em quilômetros por segundo, e a lista tem o mesmo número em metros por segundo."),
    "planets-oec-earth-units": pick("It looks like a swapped unit: the paper counts in Earths, and the list has the number in a column of Jupiters. Jupiter is 11 Earths wide.",
                                    "Parece uma unidade trocada: o artigo conta em Terras, e a lista tem o número em uma coluna de Júpiteres. Júpiter tem 11 Terras de largura."),
    "planets-oec-star-temperature": pick("It looks like the temperature of the star, written in the line of the planet.", "Parece a temperatura da estrela, escrita na linha do planeta."),
    "planets-digits": pick("It looks like one wrong digit, or a decimal point in the wrong place.", "Parece um algarismo errado, ou uma vírgula no lugar errado."),
    "planets-eu-wobble-angle": pick("It looks like the size of the small wobble of the star, and not the distance between the two.",
                                    "Parece o tamanho do pequeno balanço da estrela, e não a distância entre os dois."),
    "planets-solar-radii": pick("It looks like an orbit counted in widths of our Sun, in a column that counts widths of its own star. In most of these the slip is already in the paper.",
                                "Parece uma órbita contada em larguras do nosso Sol, em uma coluna que conta larguras da própria estrela. Na maioria, o engano já está no artigo."),
    "planets-paper-tables": pick("The slip seems to be in the table of the paper itself: this number does not fit the others beside it, and the list repeats it.",
                                 "O engano parece estar na própria tabela do artigo: esse número não combina com os outros ao lado, e a lista repete."),
    "corrected": pick("The authors published a correction, and the list still has the number from before it.", "Os autores publicaram uma correção, e a lista ainda tem o número de antes dela."),
}  # fmt: skip
SEEMS = {  # what the listed number seems to be, for the claims that mix several causes
    "orbit of planet e, with a digit more": "a órbita do planeta e, com um algarismo a mais", "mass of planet e": "a massa do planeta e",
    "mass of planet b": "a massa do planeta b", "size of the planet": "o tamanho do planeta", "gravity of the planet": "a gravidade do planeta",
    "length of the edge of the transit": "a duração da borda do trânsito", "speed of the planet and not of the star": "a velocidade do planeta, e não da estrela",
    "speed of the companion and not of the pulsar": "a velocidade do companheiro, e não do pulsar", "smallest mass ratio": "a menor razão entre as massas",
    "size of the planet divided by the size of the star": "o tamanho do planeta dividido pelo da estrela", "second fit of planet b": "outra conta do planeta b",
    "HD 168443 c": "o número de outro objeto, HD 168443 c", "direction of the companion on the sky": "a direção do companheiro no céu",
    "angle of another star of the table": "o ângulo de outra estrela da tabela", "speed of the small body and not of its stars": "a velocidade do corpo pequeno, e não das estrelas",
}  # fmt: skip
# Claims whose authors published a correction: the old paper comes first, then the correction, and the list is the "now".
# By star: the paper and its day, the correction and its day. Another star waits until somebody reads its dates.
CORRECTED = {
    "TOI-2076": ("2021-07-12", "https://doi.org/10.3847/1538-3881/ac06cd", "2022-02-23", "https://doi.org/10.3847/1538-3881/ac4477"),
    "TOI-1807": ("2021-07-12", "https://doi.org/10.3847/1538-3881/ac06cd", "2022-02-23", "https://doi.org/10.3847/1538-3881/ac4477"),
    "Kepler-538": ("2019-09-27", "https://doi.org/10.3847/1538-3881/ab3e2f", "2020-01-01", "https://doi.org/10.3847/1538-3881/ab5e5e"),
    "HD 48948": ("2024-06-24", "https://doi.org/10.1093/mnras/stae1367", "2024-10-04", "https://doi.org/10.1093/mnras/stae2228"),
}
WITH_ERRATUM = {"planets-oec-old-radii", "planets-oec-before-errata", "planets-eu-before-erratum"}
# The expected mass of these four comes from a rule of thumb and not from a paper, so there is no "before" to show.
NOT_TOLD = {"planets-eu-other-companion"}


# ---------------------------------------------------------------- asking


def fetch(url: str, tries: int = 3, timeout: int = 90) -> bytes:
    for k in range(tries):
        time.sleep(PAUSE if k == 0 else 20 * k)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=timeout) as reply:
                return reply.read()
        except urllib.error.HTTPError as error:
            if error.code == 404 or k == tries - 1:
                raise
        except OSError:
            if k == tries - 1:
                raise
    raise AssertionError


def rows_of(body: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(body.decode("utf-8"))))


class Diary:
    """The branch `catalogs`: the last good copy of three catalogs, and what changed in them. Never the catalogs themselves."""

    def __init__(self, ask=fetch):
        self.ask, self.kept = ask, {}
        self.read = json.loads(ask(DIARY + "last-read.json"))

    def catalog(self, name: str) -> dict[str, dict]:
        if name not in self.kept:
            self.kept[name] = {r["planet"]: r for r in rows_of(self.ask(DIARY + FILES[name]))}
        return self.kept[name]

    def day(self, name: str) -> str:
        return self.read[name]

    def cell(self, catalog: str, name: str, column: str) -> float | None:
        rows = self.catalog(catalog)
        where = "star names" if column.startswith("star ") else "names"
        row = rows.get(name) or next((r for r in rows.values() if name in (r.get(where) or "").split("|")), {})
        return number(row.get(column))

    def changes(self, day: dt.date) -> list[dict]:
        first = day - dt.timedelta(days=RECENT)
        out = []
        for month in sorted({f"{first:%Y-%m}", f"{day:%Y-%m}"}):
            try:
                out += rows_of(self.ask(f"{DIARY}changes/{month}.csv"))
            except urllib.error.HTTPError as error:
                if error.code != 404:  # a month without changes has no file
                    raise
        return [r for r in out if f"{first}" <= r["date"] <= f"{day}"]


def number(text) -> float | None:
    try:
        x = float(text)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def sky(ra: float, dec: float, ask=fetch, wide: float = 0.15, size: tuple[int, int] = (960, 600)) -> Image.Image:
    ask_for = {"hips": "CDS/P/DSS2/color", "ra": f"{ra:.5f}", "dec": f"{dec:.5f}", "fov": wide, "width": size[0], "height": size[1], "format": "jpg"}
    return Image.open(io.BytesIO(ask(SKY + urllib.parse.urlencode(ask_for)))).convert("RGB")


# ---------------------------------------------------------------- our possible errors


def table(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def open_claims() -> set[str]:
    out = set()
    for p in (ROOT.parents[1] / "claims").glob("planets-*.yaml"):
        text = p.read_text(encoding="utf-8")
        if re.search(r"^status: *possible-error", text, re.M) and not re.search(r"^confirmed_by:", text, re.M):
            out.add(p.stem)
    return out


def paper_date(url: str, paper: str) -> str:
    """The month comes from the number of arXiv. Without it, the year in the name of the paper."""
    if m := re.search(r"arxiv\.org/abs/(?:[a-z-]+/)?(\d\d)(\d\d)", url):
        return f"{'19' if int(m[1]) > 90 else '20'}{m[1]}-{m[2]}"
    return re.search(r"\b(?:19|20)\d\d\b", paper)[0]


def in_order(before: str, after: str) -> str | None:
    """The date of `before`, as exact as it can be without passing `after`. A list can be a few days ahead of the paper."""
    for exact in (before, before[:4]):
        if exact <= after[: len(exact)]:
            return exact
    return None


def ours() -> list[dict]:
    """Every row of our possible errors that can be drawn, with the two numbers in the unit of the picture."""
    places = {(p["catalog"], p["name_in_catalog"], p["column"]): p for p in table(ROOT / "daily" / "places.csv")}
    out, still_open = [], open_claims()
    for name in ("01-slips.csv", "01-other-quantity.csv"):
        for r in table(ROOT / "hunts" / name):
            if r["column"] not in COLUMNS or r["claim"] not in still_open or r["claim"] in NOT_TOLD:
                continue
            kind, unit = COLUMNS[r["column"]]
            derived = "expected" in r or "," in r["paper"]
            right = float(r["expected"]) * unit if "expected" in r else float(r["published"]) * UNITS[r["published_unit"]]
            in_paper = (r["in_paper"], r["paper_unit"]) if "in_paper" in r else (r["published"], r["published_unit"])
            listed = float(r["listed"]) * unit
            place = places[r["catalog"], r["name_in_catalog"], r["column"]]
            old = CORRECTED.get(star(r["planet"])) if r["claim"] in WITH_ERRATUM else None
            if r["claim"] in WITH_ERRATUM and not old:
                continue
            before = old[0] if old else in_order(paper_date(r["url"], r["paper"]), place["since"])
            if not (far := visible(kind, right, listed)) or not before:
                continue
            out.append(r | {
                "kind": kind, "unit": unit, "right": right, "wrong": listed, "far": far, "derived": derived, "number": in_paper, "ra": float(place["ra"]),
                "dec": float(place["dec"]), "dates": (before, old[2] if old else place["since"]), "corrected": old and (old[1], old[3]), "key": f"{r['claim']}/{r['planet']}",
            })  # fmt: skip
    return out


def queue(rows: list[dict]) -> list[dict]:
    """One row for each planet, the easiest to see, and the kinds of picture taking turns. Planets of the same star stay apart."""
    best = {}
    for r in sorted(rows, key=lambda r: (family(r["kind"]) == "walk", -math.log(r["far"]) if r["kind"] != "shape" else -r["far"], r["planet"])):
        best.setdefault(r["planet"], r)
    turns = {f: [r for r in best.values() if family(r["kind"]) == f] for f in TURNS}
    out = []
    while any(turns.values()):
        for f in TURNS:
            recent = {star(r["planet"]) for r in out[-6:]}
            if turns[f]:
                k = next((k for k, r in enumerate(turns[f]) if star(r["planet"]) not in recent), 0)
                out.append(turns[f].pop(k))
    return out


def star(planet: str) -> str:
    return re.sub(r" ?(\(AB\))?[b-i]$", "", planet)


def state_of(r: dict, now: float | None) -> str | None:
    """What the catalog has today: the same number, the right one, or something a person has to look at first."""
    if now is None:
        return None
    if math.isclose(now, r["wrong"], rel_tol=1e-6):
        return "same"
    allowed = min(0.1 * abs(r["right"]), 0.5 * abs(r["wrong"] - r["right"]))
    return "fixed" if abs(now - r["right"]) <= allowed else None


# ---------------------------------------------------------------- the three pictures


def draw(photo: Image.Image, kind: str, name: str, values: tuple[float, float], world: float, ghost: float | None = None) -> Image.Image:
    if kind == "size":
        return scenes.size(photo, name, values, world, ghost)
    if kind == "mass":
        return scenes.mass(photo, name, values, world, ghost)
    if kind in ("heat", "star heat"):
        return scenes.heat(photo, name, world, ghost, star=kind == "star heat")
    if kind in ("orbit", "angle", "star orbit"):
        return scenes.orbit(photo, name, values, world, ghost, star=1 if kind == "star orbit" else None)
    if kind == "walk":
        earths = 3.6 * hours(max(values)) / 12_742
        return scenes.walk(photo, name, max(values) * earths, world * earths, ghost and ghost * earths)
    if kind == "shadow":
        return scenes.shadow(photo, values, world, ghost)
    return scenes.shape(photo, name, values, world, ghost)


GHOST = {
    "size": pick("The dashed ring is {the}.", "O anel tracejado é {the}."),
    "mass": pick("The golden part is {the}.", "A parte dourada é {the}."),
    "heat": pick("On the right, {the}.", "À direita, {the}."),
    "orbit": pick("The dashed path is {the}.", "O caminho tracejado é {the}."),
    "walk": pick("The dashed line is {the}.", "A linha tracejada é {the}."),
    "shadow": pick("The dashed ring is {the}.", "O anel tracejado é {the}."),
    "shape": pick("The dashed path is {the}.", "O caminho tracejado é {the}."),
}


def ghost_words(kind: str, the: dict[str, str], world: float, ghost: float) -> dict[str, str]:
    kind = "walk" if kind == "mass" and ghost > world else family(kind)
    o = "a" if kind in ("mass", "walk") else "o"  # in Portuguese a line is "a" and a ring is "o"
    return both(lambda x: GHOST[kind][x].format(the=the[x].format(o=o)))


def capital(text: str) -> str:
    return text[:1].upper() + text[1:]


DRAWN = pick(
    "The planet, its star and the lines are drawings, to scale in the numbers of the story. {extra}The sky behind is real: the star of this planet is in the "
    "middle of the photo, made from plates taken between 1975 and 1999.",
    "O planeta, a estrela dele e as linhas são desenhos, com a escala certa nos números da história. {extra}O céu atrás é real: a estrela deste planeta está no "
    "meio da foto, feita com chapas tiradas entre 1975 e 1999.",
)
EXTRA = {
    "heat": pick("The colours are our choice for each temperature. Nobody has seen this surface. ", "As cores são escolha nossa para cada temperatura. Ninguém viu essa superfície. "),
    "walk": pick("The star is drawn small: it is much wider than the Earth. ", "A estrela está desenhada pequena: ela é muito mais larga que a Terra. "),
    "orbit": pick("The planet is drawn much larger than it would look. ", "O planeta está desenhado muito maior do que pareceria. "),
    "shape": pick("The planet is drawn much larger than it would look. ", "O planeta está desenhado muito maior do que pareceria. "),
}


def drawn_note(kind: str) -> dict[str, str]:
    extra = EXTRA.get(family(kind), pick("", ""))
    return both(lambda x: DRAWN[x].format(extra=extra[x]))


def photo_line(when: str, date: str, phrase: dict, alt: dict, name: str, url: str, credit: str, drawn: bool = True) -> dict:
    line = {"when": when, "file": f"{when}.webp", "date": date, "phrase": phrase, "alt": alt, "source": {"name": name, "url": url, "credit": credit}}
    return line | ({"drawn": True} if drawn else {})


def credits(kind: str, first: str = "") -> str:
    earth = [BLUE_MARBLE] if family(kind) in ("size", "mass", "walk") else []
    return " ".join([first] * bool(first) + earth + [DSS, HIPS])


def described(kind: str, phrase: dict[str, str]) -> dict[str, str]:
    scene = {
        "size": pick("A drawn planet beside the Earth, over a real photo of the sky.", "Um planeta desenhado ao lado da Terra, sobre uma foto real do céu."),
        "mass": pick("A heap of small Earths over a real photo of the sky.", "Um monte de Terras pequenas sobre uma foto real do céu."),
        "heat": pick("A drawn globe in the colour of its heat, over a real photo of the sky.", "Um globo desenhado na cor do calor dele, sobre uma foto real do céu."),
        "orbit": pick("The path of a planet drawn around its star, over a real photo of the sky.", "O caminho de um planeta desenhado em volta da estrela, sobre uma foto real do céu."),
        "walk": pick("A star moving to the right, beside the Earth, over a real photo of the sky.", "Uma estrela andando para a direita, ao lado da Terra, sobre uma foto real do céu."),
        "shadow": pick("A dark planet in front of its star, over a real photo of the sky.", "Um planeta escuro na frente da estrela, sobre uma foto real do céu."),
        "shape": pick("The shape of the path of a planet around its star, over a real photo of the sky.", "A forma do caminho de um planeta em volta da estrela, sobre uma foto real do céu."),
    }[family(kind)]  # fmt: skip
    return both(lambda x: f"{scene[x]} {phrase[x]}")


def claim_story(r: dict, now: float, status: str, read_on: str, photo: Image.Image) -> tuple[dict, dict]:
    """(story.json without the day, the three pictures)."""
    kind, right, wrong, values = r["kind"], r["right"], r["wrong"], (r["right"], r["wrong"])
    said = {lang: (fact(kind, right, wrong, lang), fact(kind, wrong, right, lang)) for lang in ("en", "pt")}
    if r["corrected"]:
        order = (wrong, right)
        lead = [pick("The first count: {}.", "A primeira conta: {}."), pick("The authors corrected it: {}.", "Os autores corrigiram: {}.")]
        the = pick("the corrected one", "{o} corrigid{o}")
        phrases = [both(lambda x: lead[0][x].format(said[x][1])), both(lambda x: lead[1][x].format(said[x][0]))]
    else:
        order = (right, wrong)
        paper = pick("The numbers of the paper give: {}.", "Os números do artigo dão: {}.") if r["derived"] else pick("The paper: {}.", "O artigo: {}.")
        the = pick("the paper's", "{o} do artigo")
        phrases = [both(lambda x: paper[x].format(said[x][0])), both(lambda x: pick("A list of planets: {}.", "Uma lista de planetas: {}.")[x].format(said[x][1]))]
    if status == "same":
        note = ghost_words(kind, the, wrong, right)
        still = pick("Today the list still has the first count. ", "Hoje a lista ainda tem a primeira conta. ") if r["corrected"] else pick("Today the list still says so. ", "Hoje a lista ainda diz isso. ")
        last = both(lambda x: still[x] + note[x])
    else:
        last = both(lambda x: pick("Today the list has changed: {}.", "Hoje a lista mudou: {}.")[x].format(said[x][0]))
    pictures = {
        "before": draw(photo, kind, r["planet"], values, order[0]),
        "after": draw(photo, kind, r["planet"], values, order[1]),
        "now": draw(photo, kind, r["planet"], values, *((wrong, right) if status == "same" else (right, wrong))),
    }
    seems = r.get("seems_to_be", "")
    if r["corrected"]:
        cause = CAUSES["corrected"]
    elif seems in SEEMS:
        cause = pick(f"The number in the list seems to be something else: {seems}.", f"O número da lista parece ser outra coisa: {SEEMS[seems]}.")
    elif r["claim"] == "planets-eu-km-per-second" and r["number"][1] == "m/s":
        cause = pick("It looks like a swapped unit: the number in kilometres per second, in a column of metres per second.",
                     "Parece uma unidade trocada: o número em quilômetros por segundo, em uma coluna de metros por segundo.")  # fmt: skip
    else:
        cause = CAUSES.get(r["claim"], pick("We do not know where the number in the list came from.", "Não sabemos de onde veio o número da lista."))
    catalog = r["catalog"]
    name = r["paper"].split(",")[0].removesuffix(" (erratum)")
    unit = r.get("listed_unit") or LISTED_IN.get(r["column"], "")
    listed, today = (both(lambda x, v=v: measure(v, unit, x)) for v in (r["listed"], f"{now / r['unit']:.6g}"))
    value = both(lambda x: measure(r["number"][0], r["number"][1].removesuffix(", before the erratum"), x))
    right_there = right / r["unit"]
    likely = both(lambda x: measure(f"{right_there:.0f}" if right_there >= 1000 else f"{right_there:.4g}", unit, x))
    old_number = "before the erratum" in r["number"][1]
    where = pick("In the correction", "Na correção") if r["corrected"] and not old_number else pick("In the paper", "No artigo")
    numbers = pick(
        f"{r['planet']}, in the column \"{r['column']}\" of {catalog}: {listed['en']} when we looked, and {today['en']} in the copy of {read_on}. {where['en']}, {name}: {value['en']}.",
        f"{r['planet']}, na coluna \"{r['column']}\" do catálogo {catalog}: {listed['pt']} quando olhamos, e {today['pt']} na cópia de {read_on}. {where['pt']}, {name}: {value['pt']}.",
    )
    if r["column"] == "mass_sini":
        numbers = both(lambda x: numbers[x] + pick(" Both are the smallest weight that the planet can have.", " Os dois são o menor peso que o planeta pode ter.")[x])
    if old_number:
        numbers = both(lambda x: numbers[x] + pick(f" In the correction: {likely['en']}.", f" Na correção: {likely['pt']}.")[x])
    elif r["derived"] and not math.isclose(float(r["number"][0]), right_there, rel_tol=0.01):
        numbers = both(lambda x: numbers[x] + pick(f" With the other numbers of the paper, the right value would be about {likely['en']}.",
                                                   f" Com os outros números do artigo, o valor certo seria perto de {likely['pt']}.")[x])  # fmt: skip
    fair = pick(
        "This is a possible error, and not a confirmed one. A catalog brings together thousands of numbers from many papers, and a few slips are to be expected.",
        "Isto é um possível erro, e não um erro confirmado. Um catálogo junta milhares de números de muitos artigos, e alguns enganos são de esperar.",
    )
    if status == "fixed":
        fair = pick("The number in the list is now near the one in the paper. We do not know why it changed.", "O número da lista agora está perto do artigo. Não sabemos por que mudou.")
    paper, erratum = ((name, r["url"], credits(kind)),) * 2
    if r["corrected"]:
        paper, erratum = (name, r["corrected"][0], credits(kind)), (f"{name}, erratum", r["corrected"][1], credits(kind))
    lists = (catalog, PAGE[catalog], credits(kind, CREDIT[catalog]))
    story = {
        "label": "story", "claim": r["claim"],
        "photos": [
            photo_line("before", r["dates"][0], phrases[0], described(kind, phrases[0]), *paper),
            photo_line("after", r["dates"][1], phrases[1], described(kind, phrases[1]), *(erratum if r["corrected"] else lists)),
            photo_line("now", read_on, last, described(kind, last), *lists),
        ],
        "question": QUESTIONS["fixed" if status == "fixed" else "corrected" if r["corrected"] else r["claim"]],
        "how": [numbers, cause, drawn_note(kind), fair],
    }  # fmt: skip
    return story, pictures


# ---------------------------------------------------------------- what changed in a catalog


def news(changes: list[dict], diary: Diary) -> list[dict]:
    """The numbers that changed enough to be seen, the clearest first. A cell of our own findings is told with its claim."""
    out, mine = [], {(r["catalog"], r["name_in_catalog"], r["column"]) for n in ("01-slips.csv", "01-other-quantity.csv") for r in table(ROOT / "hunts" / n)}
    papers = {(c["catalog"], c["planet"], c["column"]): c for c in changes if c["column"].endswith("_reflink")}
    for c in changes:
        if c["what"] != "changed" or c["column"] not in COLUMNS or (c["catalog"], c["planet"], c["column"]) in mine:
            continue
        kind, unit = COLUMNS[c["column"]]
        old, new = number(c["before"]), number(c["now"])
        if old is None or new is None or kind in ("walk", "star heat") or not (far := visible(kind, old * unit, new * unit)):
            continue
        row = diary.catalog(c["catalog"]).get(c["planet"], {})
        if any(number(row.get(c["column"] + end)) for end in ("lim", " upperlimit", " lowerlimit")):
            continue  # only a limit
        reference = papers.get((c["catalog"], c["planet"], c["column"] + "_reflink"), {})
        if "alculated" in reference.get("before", "") + reference.get("now", "") + row.get(c["column"] + "_reflink", ""):
            continue  # a number made by a program, which changes with every other number
        if (value := diary.cell(c["catalog"], c["planet"], c["column"])) is None or not math.isclose(value, new, rel_tol=1e-6):
            continue  # it changed again
        out.append(c | {"kind": kind, "old": old * unit, "new": new * unit, "far": far, "papers": reference, "key": f"changed/{c['catalog']}/{c['planet']}/{c['date']}"})
    return sorted(out, key=lambda c: (-min(c["far"], 12), c["planet"], c["catalog"], c["column"]))


def changed_story(c: dict, place: tuple[float, float], read_on: str, photo: Image.Image) -> tuple[dict, dict]:
    kind, old, new, catalog = c["kind"], c["old"], c["new"], c["catalog"]
    phrases = [
        both(lambda x: pick("A list of planets used to say: {}.", "Uma lista de planetas dizia: {}.")[x].format(fact(kind, old, new, x))),
        both(lambda x: pick("Then it changed: {}.", "E então mudou: {}.")[x].format(fact(kind, new, old, x))),
        both(lambda x: pick("Today. ", "Hoje. ")[x] + ghost_words(kind, pick("the old one", "{o} antig{o}"), new, old)[x]),
    ]
    numbers = pick(
        f"{c['planet']}, in the column \"{c['column']}\" of {catalog}: {c['before']} until {c['since']}, and {c['now']} since {c['date']}.",
        f"{c['planet']}, na coluna \"{c['column']}\" do catálogo {catalog}: {measure(c['before'], '', 'pt')} até {c['since']}, e {measure(c['now'], '', 'pt')} desde {c['date']}.",
    )
    if c["papers"].get("before") and c["papers"].get("now"):
        a, b = c["papers"]["before"], c["papers"]["now"]
        numbers = both(lambda x: numbers[x] + pick(f" The source changed from {a} to {b}.", f" A fonte mudou de {a} para {b}.")[x])
    why = pick(
        "A program compares the catalogs every day and writes down what changed. A new number is often a better measurement, and not a mistake in the old one.",
        "Um programa compara os catálogos todo dia e anota o que mudou. Um número novo muitas vezes é uma medida melhor, e não um engano no antigo.",
    )
    source = (catalog, PAGE[catalog], credits(kind, CREDIT[catalog]))
    values = (old, new)
    story = {
        "label": "story",
        "photos": [photo_line(w, d, p, described(kind, p), *source) for w, d, p in zip(("before", "after", "now"), (c["since"], c["date"], read_on), phrases)],
        "question": QUESTIONS["changed"],
        "how": [numbers, why, drawn_note(kind)],
    }
    return story, {
        "before": draw(photo, kind, c["planet"], values, old),
        "after": draw(photo, kind, c["planet"], values, new),
        "now": draw(photo, kind, c["planet"], values, new, old),
    }


def new_planets(changes: list[dict], diary: Diary) -> list[dict]:
    """Planets that NASA added, with a size of their own and a known distance to the star."""
    out = []
    for c in changes:
        if c["catalog"] != NASA or c["what"] != "new":
            continue
        row = diary.catalog(NASA).get(c["planet"], {})
        wide, far = number(row.get("pl_rade")), number(row.get("pl_orbsmax"))
        if wide and far and 1 / 100 <= far <= 40 and "alculated" not in row.get("pl_rade_reflink", "") and not number(row.get("pl_radelim")):
            out.append(c | {"row": row, "wide": wide, "far": far, "key": f"new/{c['planet']}"})
    return sorted(out, key=lambda c: (abs(math.log(c["wide"])) < 0.2, c["planet"]))


def old_plate(ra: float, dec: float, ask=fetch) -> tuple[Image.Image, str]:
    """The star on a glass plate, and the month it was taken. North is up."""
    survey = "poss1_red" if dec > -28 else "poss2ukstu_red"
    ask_for = {"v": survey, "r": f"{ra:.5f}", "d": f"{dec:.5f}", "e": "J2000", "h": 6, "w": 9.6, "f": "fits", "c": "none"}
    body = ask(PLATES + urllib.parse.urlencode(ask_for), tries=2, timeout=90)
    head, pixels = fits(body)
    return scenes.plate(pixels), head["DATE-OBS"][:7]


def fits(body: bytes):
    """The first picture of a FITS file of whole numbers. Enough for the plates."""
    import numpy as np

    head, at = {}, 0
    while True:
        card = body[at : at + 80].decode("latin-1")
        at += 80
        if card.startswith("END") or not card:
            break
        if card[8:10] == "= ":
            head[card[:8].strip()] = card[10:].split("/")[0].strip().strip("'").strip()
    at = -(-at // 2880) * 2880
    w, h = int(head["NAXIS1"]), int(head["NAXIS2"])
    kind = {16: ">i2", 32: ">i4", -32: ">f4"}[int(head["BITPIX"])]
    pixels = np.frombuffer(body, kind, w * h, at).reshape(h, w).astype(float)
    return head, pixels * float(head.get("BSCALE", 1)) + float(head.get("BZERO", 0))


def new_story(c: dict, ask=fetch, read_on: str = "", total: int = 0) -> tuple[dict, dict]:
    name = c["planet"].replace("'", "''")
    facts = rows_of(ask(TAP + urllib.parse.urlencode({"query": f"select ra, dec, sy_pmra, sy_pmdec, disc_pubdate, disc_refname, pl_orbper from pscomppars where pl_name = '{name}'", "format": "csv"})))[0]
    ra, dec = float(facts["ra"]), float(facts["dec"])
    plate, taken = old_plate(ra, dec, ask)
    photo = sky(ra, dec, ask)
    years = int(taken[:4]) - 2015.5  # the star moves: where was it on the day of the plate?
    east, north = (years * (number(facts[c]) or 0) / 1000 * scenes.W / (9.6 * 60) for c in ("sy_pmra", "sy_pmdec"))
    found = facts["disc_pubdate"][:7]
    year = number(facts["pl_orbper"])
    wide, far = c["wide"], c["far"]
    lap = both(lambda x: "" if not year else pick(f" One year there lasts {say(year, 'en')} days.", f" Um ano lá dura {say(year, 'pt')} dias.")[x])
    phrases = [
        pick("Just one more dot on a glass plate. Nobody knew it had a planet.", "Só mais um pontinho em uma chapa de vidro. Ninguém sabia que ele tinha um planeta."),
        both(lambda x: pick("Then a world was found there, {}.", "Depois acharam um mundo ali, com {}.")[x].format(fact("size", wide, wide, x))),
        both(lambda x: pick("Now it is on the list of known worlds.", "Agora está na lista dos mundos conhecidos.")[x] + lap[x]),
    ]
    paper = re.sub(r"\s+", " ", re.sub(r"<[^>]*>|&nbsp;", " ", facts["disc_refname"])).strip()
    link = re.search(r"href=([^\s>]+)", facts["disc_refname"])
    plates = ("Digitized Sky Survey", "https://archive.stsci.edu/dss/", DSS)
    nasa = (NASA, PAGE[NASA], credits("size", CREDIT[NASA]))
    now = (draw(photo, "orbit", c["planet"], (far, 1.0), far, 1.0), " The dashed path is the Earth's.", " O caminho tracejado é o da Terra.")
    story = {
        "label": "story",
        "photos": [
            photo_line("before", taken, phrases[0], both(lambda x: pick("Black stars on a light glass plate, with a ring around one of them.", "Estrelas pretas em uma chapa de vidro clara, com um anel em volta de uma delas.")[x]), *plates, drawn=False),
            photo_line("after", found, phrases[1], described("size", phrases[1]), paper or NASA, link[1] if link else PAGE[NASA], credits("size", CREDIT[NASA])),
            photo_line("now", read_on, phrases[2], both(lambda x: described("orbit", phrases[2])[x] + now[1 if x == "en" else 2]), *nasa),
        ],
        "question": QUESTIONS["new"],
        "how": [
            pick(f"{c['planet']} entered the list of {NASA} between {c['since']} and {c['date']}. The list has {total:,} planets in the copy of {read_on}.",
                 f"{c['planet']} entrou na lista do catálogo {NASA} entre {c['since']} e {c['date']}. A lista tem {say(total, 'pt') if total < 1000 else f'{total:,}'.replace(',', '.')} planetas na cópia de {read_on}."),
            pick(f"In that list it is {wide:g} times as wide as the Earth, and {far:g} times as far from its star as the Earth is from the Sun. In the last picture, the dashed path is the Earth's.",
                 f"Nessa lista ele tem {measure(f'{wide:g}', '', 'pt')} vezes a largura da Terra, e está a {measure(f'{far:g}', '', 'pt')} vezes a distância entre a Terra e o Sol. Na última imagem, o caminho tracejado é o da Terra."),
            pick("The first photo is a real plate, and the ring was added by us. The planet cannot be seen in it: it was found later, with other instruments.",
                 "A primeira foto é uma chapa real, e o anel é nosso. O planeta não aparece nela: foi achado depois, com outros instrumentos."),
            drawn_note("size"),
        ],
    }  # fmt: skip
    return story, {"before": scenes.ring(plate, scenes.W / 2 - east, scenes.H / 2 - north, 46, (196, 60, 30)), "after": draw(photo, "size", c["planet"], (wide, wide), wide), "now": now[0]}


def place_of(planet: str, catalog: str, diary: Diary, ask) -> tuple[float, float] | None:
    """Where the star is. Exoplanet.eu says it in its own copy, and NASA is asked for one line."""
    row = diary.catalog(EU).get(planet, {}) if catalog == EU else {}
    if number(row.get("ra")) is not None and number(row.get("dec")) is not None:
        return float(row["ra"]), float(row["dec"])
    name = planet.replace("'", "''")
    found = rows_of(ask(TAP + urllib.parse.urlencode({"query": f"select ra, dec from pscomppars where pl_name = '{name}'", "format": "csv"})))
    return (float(found[0]["ra"]), float(found[0]["dec"])) if found else None


# ---------------------------------------------------------------- one day


def fresh(read_on: str, day: dt.date) -> bool:
    return -1 <= (day - dt.date.fromisoformat(read_on)).days <= STALE


def choose(day: dt.date, told: dict[str, str], ask=fetch) -> tuple[str, dict, dict] | None:
    """(key, story, pictures) of the day, or nothing when there is nothing new to tell."""
    diary = Diary(ask)
    if not any(fresh(diary.day(c), day) for c in FILES):
        raise ValueError(f"the diary of the catalogs was last read on {max(diary.read.values())}")
    today = {key for key, when in told.items() if when == f"{day}"}  # the robot is running again: the same story, or none
    free = lambda key: key in today if today else key not in told  # noqa: E731
    changes = [c for c in diary.changes(day) if fresh(diary.day(c["catalog"]), day)]
    rows = ours()

    moved = {(c["catalog"], c["planet"], c["column"]) for c in changes}
    for r in rows:  # first of all: a list that now agrees with the paper
        if (r["catalog"], r["name_in_catalog"], r["column"]) in moved and free("fixed/" + r["key"]):
            now = diary.cell(r["catalog"], r["name_in_catalog"], r["column"])
            if state_of(r, now and now * r["unit"]) == "fixed":
                return "fixed/" + r["key"], *claim_story(r, now * r["unit"], "fixed", diary.day(r["catalog"]), sky(r["ra"], r["dec"], ask))
    for c in [c for c in new_planets(changes, diary) if free(c["key"])][:2]:  # the robot waits ten minutes, and the plates can be slow
        try:
            return c["key"], *new_story(c, ask, diary.day(NASA), len(diary.catalog(NASA)))
        except TROUBLE as error:
            print(f"{c['key']}: {type(error).__name__}: {str(error)[:120]}")
    for c in [c for c in news(changes, diary) if free(c["key"])][:3]:
        try:
            if place := place_of(c["planet"], c["catalog"], diary, ask):
                return c["key"], *changed_story(c, place, diary.day(c["catalog"]), sky(*place, ask))
        except TROUBLE as error:
            print(f"{c['key']}: {type(error).__name__}: {str(error)[:120]}")
    for r in queue(rows):
        if free(r["key"]) and fresh(diary.day(r["catalog"]), day):
            now = diary.cell(r["catalog"], r["name_in_catalog"], r["column"])
            if state_of(r, now and now * r["unit"]) == "same":
                return r["key"], *claim_story(r, now * r["unit"], "same", diary.day(r["catalog"]), sky(r["ra"], r["dec"], ask))
    return None


def write(out: Path, story: dict, pictures: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, picture in pictures.items():
        (out / f"{name}.webp").write_bytes(scenes.webp(picture))
    (out / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--day", type=dt.date.fromisoformat, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    file = args.state / "told.json"
    told = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
    try:
        answer = choose(args.day, told)
    except TROUBLE as error:
        print(f"no story: {type(error).__name__}: {str(error)[:200]}", file=sys.stderr)  # the robot reads this one last, after what uv says
        return 1
    if answer is None:
        print("nothing changed in the catalogs, and every possible error has been told")
        return 3
    key, story, pictures = answer
    write(args.out, {"day": f"{args.day}", **story}, pictures)
    args.state.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(told | {key: f"{args.day}"}, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"told: {key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
