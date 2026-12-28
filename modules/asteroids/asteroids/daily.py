"""The daily story of an asteroid: noticed in the last six months, and with an orbit that has just become good.

    uv run --locked python -X utf8 -m asteroids.daily --day 2026-12-29 --state <folder> --out <empty folder>

The contract with the robot is docs/daily.md. It reads lists and orbits, and never looks for an asteroid in a photo: this tells a story,
it does not search for anything. Ends with 0 (a story in --out), 3 (nothing new) or 1 (the last line says why).

TWO GROUPS THAT NEVER MIX. The first look at an asteroid of "Adopt an asteroid" belongs to the visitor, so no asteroid that is in that queue,
or that could enter it one day, may appear here. The queue only takes asteroids first reported from September 2018 on (hunts/adopt-10.md).
So the stories only take asteroids with an observation from BEFORE September 2018 in their orbit. `ours` is that line, and every
asteroid passes through it, the ones of the archive too. JPL's list is enough to draw the line. No photo is needed.
"""

import argparse
import csv
import datetime as dt
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
QUEUE = HERE / "hunts"
AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
LIST, HORIZONS = "https://ssd-api.jpl.nasa.gov/sbdb_query.api", "https://ssd.jpl.nasa.gov/api/horizons.api"
PLATES, SKY = "https://archive.stsci.edu/cgi-bin/dss_search", "https://alasky.cds.unistra.fr/hips-image-services/hips2fits"
TIME = 480  # seconds for everything. The contract gives 10 minutes

QUEUE_BEGINS = "2018-09"  # FIRST_SEEN of asteroids/adopt.py. A test keeps the two the same
CODE = 4  # the orbit code of the same rule: 0 is the best orbit and 9 the worst
NEAR = 0.05  # astronomical units. The orbit of everything in a risk list comes closer to ours than this. We leave those to the people whose job they are
MONTHS = 183  # days
FRESH = 20  # days that a new good orbit is still news
TRIES = 3  # asteroids that may fail before we give the day up
DOTS, STEPS = 7, (48, 24, 12, 6, 3)  # the path on the sky: how many dots, and hours from one to the next
WIDEST, TIGHTEST = 1.0, 0.4  # degrees across the picture
SHARE = 0.46  # of the width of the picture, for the whole path: the page cuts the sides on a wide screen
HALVES = "ABCDEFGHJKLMNOPQRSTUVWXY"  # the letter of a name is the half of the month in which the asteroid was noticed
ALBEDO = 0.14  # a common share of light given back. With it the brightness turns into a size
MKM = 149.597870700  # million kilometres in one astronomical unit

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
EN = "January February March April May June July August September October November December".split()
PT = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
TROUBLE = (OSError, ValueError, KeyError, IndexError)  # a site off the air, or an answer that is not the usual one


class Nothing(Exception):
    """This asteroid gives no good picture. The next one may."""


# ---------------------------------------------------------------- the two groups


def queue_names() -> set[str]:
    """Every asteroid that was ever counted or packed for the queue, also the ones that did not fit."""
    out = set()
    for file, column in (("adopt-queue.csv", "pdes"), ("adopt-packed.csv", "asteroid")):
        with (QUEUE / file).open(encoding="utf8", newline="") as lines:
            out |= {row[column] for row in csv.DictReader(lines)}
    return out


def ours(name: str, first_obs: str | None, queue: set[str]) -> bool:
    """True if the asteroid can never be in the queue: it was already observed before the queue begins.

    JPL often gives only the year, as in 2010-??-??. That is enough up to the year before. A year equal to the one of the line stays out."""
    if name in queue or not re.fullmatch(r"\d{4}-(\d\d-\d\d|\?\?-\?\?)", first_obs or ""):
        return False
    return first_obs[:4] < QUEUE_BEGINS[:4] or ("?" not in first_obs and first_obs < f"{QUEUE_BEGINS}-01")


# ---------------------------------------------------------------- asking


def get(url: str, params: dict, timeout: float = 90, tries: int = 2) -> bytes:
    """One question at a time, and a pause after each."""
    ask = urllib.request.Request(f"{url}?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}", headers={"User-Agent": AGENT})
    for turn in range(tries):
        try:
            with urllib.request.urlopen(ask, timeout=timeout) as answer:
                body = answer.read()
            time.sleep(1)
            return body
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or turn == tries - 1:
                raise
        except OSError:
            if turn == tries - 1:
                raise
        time.sleep(8)
    raise AssertionError


def halves(day: dt.date) -> dict[str, tuple[dt.date, dt.date]]:
    """The half months of the last six months, by the beginning of the name: '2026 Q' is the second half of August 2026."""
    out, d = {}, day - dt.timedelta(MONTHS)
    while d <= day:
        second = d.day > 15
        begin = d.replace(day=16 if second else 1)
        after = (begin.replace(day=1) + dt.timedelta(32)).replace(day=1) if second else begin.replace(day=16)
        out[f"{d.year} {HALVES[2 * (d.month - 1) + second]}"] = (begin, after - dt.timedelta(1))
        d = after
    return out


def good_orbits(day: dt.date, ask=get) -> list[dict]:
    """The asteroids noticed in the last six months that fit today: a good orbit, and in our group."""
    fields = "pdes,H,first_obs,condition_code,class,neo,moid,e,a,i,om,w,per_y,n_obs_used"
    years: dict[str, str] = {}
    for half in halves(day):
        years[half[:4]] = years.get(half[:4], "") + half[5]
    names = {"OR": [f"pdes|RE|^{year} [{letters}]" for year, letters in years.items()]}
    d = json.loads(ask(LIST, {"fields": fields, "sb-kind": "a", "sb-cdata": json.dumps({"AND": [f"condition_code|LE|{CODE}", names]})}))
    rows = [dict(zip(d["fields"], row)) for row in d.get("data") or []]
    if not rows:
        raise ValueError("JPL gave an empty list of new asteroids")
    queue = queue_names()
    rows = [r for r in rows if ours(r["pdes"], r["first_obs"], queue) and all(r[k] is not None for k in ("H", "e", "a", "i", "om", "w", "per_y"))]
    return [r for r in rows if r["neo"] != "Y" or float(r["moid"] or 0) >= NEAR]


def horizons(body: str, when: dict, ask=get) -> np.ndarray:
    """From the centre of the Earth: JD, RA, Dec, longitude and latitude and distance from the Sun, distance from us, and the error of the place in arcseconds (3 sigma, or nan)."""
    text = ask(HORIZONS, {"format": "text", "COMMAND": f"'{body}'", "OBJ_DATA": "'NO'", "MAKE_EPHEM": "'YES'", "EPHEM_TYPE": "'OBSERVER'", "CENTER": "'500@399'",
                          "QUANTITIES": "'1,18,19,20,36'", "ANG_FORMAT": "'DEG'", "CSV_FORMAT": "'YES'", "CAL_FORMAT": "'JD'", "EXTRA_PREC": "'YES'", **when}).decode()  # fmt: skip
    if "$$SOE" not in text:
        raise ValueError(f"Horizons does not know where {body} was")
    rows = []
    for line in text[text.find("$$SOE") + 5 : text.find("$$EOE")].strip().splitlines():
        c = [x.strip() for x in line.split(",")]
        # day, two marks, RA, Dec, longitude, latitude, distance to the Sun and its speed, distance to us and its speed, error in RA and in Dec
        number = [float(x) if re.fullmatch(r"-?[\d.]+(E[+-]?\d+)?", x) else math.nan for x in c[:13]]
        rows.append([number[k] for k in (0, 3, 4, 5, 6, 7, 9)] + [math.hypot(number[11], number[12])])
    return np.array(rows)


def moments(*jd: float) -> dict:
    return {"TLIST": " ".join(f"'{t:.5f}'" for t in jd)}


def julian(day: dt.date) -> float:
    return day.toordinal() + 1721425.0  # noon, UTC


def old_plate(ra: float, dec: float, wide: float, ask=get) -> tuple[np.ndarray, dt.date]:
    """The piece of a glass plate, and the day it was taken. If the oldest plate ends inside the picture, the one after it."""
    for survey in ("poss1_red", "poss2ukstu_red") if dec > -28 else ("poss2ukstu_red", "poss2ukstu_blue"):
        body = ask(PLATES, {"v": survey, "r": f"{ra:.5f}", "d": f"{dec:.5f}", "e": "J2000",
                            "h": f"{wide * 37.5:.2f}", "w": f"{wide * 60:.2f}", "f": "fits", "c": "none"}, timeout=120)  # fmt: skip
        pixels, head = opened(body)
        if whole(pixels):
            return pixels, dt.date.fromisoformat(head["DATE-OBS"][:10])
    raise Nothing("the plates end inside the picture")


def opened(body: bytes) -> tuple[np.ndarray, dict]:
    """The photo and the header of a FITS file of the plates."""
    head, at = {}, 0
    while (card := body[at : at + 80].decode("latin-1")) and not card.startswith("END"):
        at += 80
        if card[8:10] == "= ":
            head[card[:8].strip()] = card[10:].split(" /")[0].strip().strip("'").strip()
    if not body.startswith(b"SIMPLE") or head.get("BITPIX") != "16":
        raise ValueError("the archive of the plates did not send a photo")
    at = ((at + 80 - 1) // 2880 + 1) * 2880
    w, h = int(head["NAXIS1"]), int(head["NAXIS2"])
    return np.frombuffer(body, ">i2", w * h, at).reshape(h, w).astype(float), head


def whole(pixels: np.ndarray) -> bool:
    """False if the plate ends inside the picture: beyond the end, and on the border, every point is the same."""
    h, w = pixels.shape
    grain = np.concatenate([pixels.std(axis=0), pixels.std(axis=1)])
    return abs(w / h - 1.6) < 0.08 and grain.min() > 0.2 * np.median(grain)


# ---------------------------------------------------------------- the path on the sky


def flat(ra, dec, ra0: float, dec0: float) -> tuple[np.ndarray, np.ndarray]:
    """Degrees east and north of a point."""
    a, d, d0 = np.radians(np.asarray(ra) - ra0), np.radians(dec), math.radians(dec0)
    c = np.sin(d0) * np.sin(d) + np.cos(d0) * np.cos(d) * np.cos(a)
    return np.degrees(np.cos(d) * np.sin(a) / c), np.degrees((np.cos(d0) * np.sin(d) - np.sin(d0) * np.cos(d) * np.cos(a)) / c)


def apart(ra: float, dec: float, ra0: float, dec0: float) -> float:
    """Degrees between two places of the sky."""
    a, d, d0 = math.radians(ra - ra0), math.radians(dec), math.radians(dec0)
    return math.degrees(math.acos(max(-1.0, min(1.0, math.sin(d) * math.sin(d0) + math.cos(d) * math.cos(d0) * math.cos(a)))))


def walk(rows: np.ndarray, every: int = STEPS[-1]) -> dict:
    """Seven places around the middle of the half month, as far apart as the picture allows. `rows` has one place every three hours."""
    mid = len(rows) // 2
    for step in STEPS:
        k = mid + (np.arange(DOTS) - DOTS // 2) * (step // every)
        if k[0] < 0 or k[-1] >= len(rows):
            continue
        ra0, dec0 = rows[mid, 1], rows[mid, 2]
        x, y = flat(rows[k, 1], rows[k, 2], ra0, dec0)
        x0, y0 = (x.max() + x.min()) / 2, (y.max() + y.min()) / 2
        span = max(np.ptp(x), np.ptp(y))
        if span <= SHARE * WIDEST:
            wide = float(np.clip(span / SHARE, TIGHTEST, WIDEST))
            dec1 = dec0 + y0
            return {"ra": float((ra0 + x0 / math.cos(math.radians(dec1))) % 360), "dec": float(dec1), "wide": wide, "step": step, "x": x - x0, "y": y - y0}
    raise Nothing("it moves too fast for one picture")


# ---------------------------------------------------------------- words


def comma(x: str) -> str:
    return x.replace(".", ",")


def size(h: float) -> tuple[str, str]:
    """The width that this brightness means, with one figure."""
    m = 1329e3 / math.sqrt(ALBEDO) * 10 ** (-h / 5)
    m = float(f"{m:.1g}")
    if m >= 1000:
        return f"{m / 1000:.0f} km", f"{m / 1000:.0f} km"
    return f"{m:.0f} metres", f"{m:.0f} metros"


def far(au: float) -> tuple[str, str]:
    """A distance in words. Two figures are enough."""
    km = float(f"{au * MKM:.2g}")
    if km >= 1000:
        n = f"{km / 1000:.1f}"
        return f"{n} billion km", f"{comma(n)} {'bilhão' if km < 2000 else 'bilhões'} de km"
    n = f"{km:.1f}" if km < 10 else f"{km:.0f}"
    return f"{n} million km", f"{comma(n)} {'milhão' if km < 2 else 'milhões'} de km"


def long_day(d: dt.date) -> tuple[str, str]:
    return f"{d.day} {EN[d.month - 1]} {d.year}", f"{d.day}{'º' if d.day == 1 else ''} de {PT[d.month - 1]} de {d.year}"


def month(d: dt.date) -> tuple[str, str]:
    """For the plates: two archives give days that differ by one."""
    return f"{EN[d.month - 1]} {d.year}", f"{PT[d.month - 1]} de {d.year}"


def two(en: str, pt: str) -> dict:
    return {"en": en, "pt": pt}


def years(per: float) -> tuple[str, str] | None:
    n = round(per)
    return (f"{n} years", f"{n} anos") if n >= 2 else None


def question(name: str, first: int, named: int, per: float) -> dict:
    """Three ways to end. The name decides, so the same asteroid always asks the same."""
    ways = [two(f"It was already in a photo of {first}. How many more hide in old photos?", f"Ela já estava numa foto de {first}. Quantas mais se escondem em fotos antigas?"),
            two(f"A telescope saw it in {first}. Its name is from {named}. What else went by?", f"Um telescópio a viu em {first}. O nome dela é de {named}. O que mais passou?")]  # fmt: skip
    if (turn := years(per)) and per < 100:
        ways.append(two(f"One turn around the Sun takes it {turn[0]}. Where will it be on your birthday?", f"Ela leva {turn[1]} para dar uma volta no Sol. Onde vai estar no seu aniversário?"))
    return ways[zlib.crc32(name.encode()) % len(ways)]


def jpl(day: dt.date, tool: str) -> str:
    """The sentence of https://ssd.jpl.nasa.gov/about/, with the date and the title filled in."""
    return f"NASA/JPL Solar System Dynamics. Data retrieved on {day.year}, {EN[day.month - 1]}, {day.day:02d}. {tool}. https://ssd.jpl.nasa.gov"


def words(r: dict, half: tuple[dt.date, dt.date], since: str, day: dt.date, plate_day: dt.date, away: float | None, w: dict, now: np.ndarray) -> dict:
    """The whole story.json."""
    year, name, first = plate_day.year, r["pdes"], int(r["first_obs"][:4])
    wide, close, sun = size(float(r["H"])), far(now[6]), far(now[5])
    when = (f"{EN[half[0].month - 1]} {half[0].year}", f"{PT[half[0].month - 1]} de {half[0].year}")
    part = ("first", "primeira") if half[0].day == 1 else ("second", "segunda")
    then = (f"{first}",) * 2 if "?" in r["first_obs"] else long_day(dt.date.fromisoformat(r["first_obs"]))
    old, seen = month(plate_day), long_day(dt.date.fromisoformat(since))
    gap = half[0].year - first
    if away is not None:
        before = two(f"This piece of sky in {year}. The rock was elsewhere, and nobody knew of it.", f"Este pedaço do céu em {year}. A pedra estava longe dali, e ninguém sabia dela.")
        place = two(f"By JPL's orbit, the rock was about {away:.0f} degrees away from there when it was taken, so it is not in this photo.",
                    f"Pela órbita da JPL, a pedra estava a uns {away:.0f} graus dali quando ela foi feita, então ela não está nesta foto.")  # fmt: skip
    else:
        before = two(f"This piece of sky in {year}. Nobody knew yet that a rock would pass here.", f"Este pedaço do céu em {year}. Ninguém sabia que uma pedra ia passar aqui.")
        place = two("The orbit does not say well enough where the rock was when it was taken, and we do not say that it is in this photo.",
                    "A órbita não diz bem onde a pedra estava quando ela foi feita, e nós não dizemos que ela está nesta foto.")  # fmt: skip
    step = two("1 hour" if w["step"] == 1 else f"{w['step']} hours", f"{w['step']} horas") if w["step"] < 24 else two(*(("1 day", "1 dia") if w["step"] == 24 else ("2 days", "2 dias")))
    photos = [
        {"when": "before", "file": "before.webp", "date": f"{plate_day:%Y-%m}", "phrase": before,
         "alt": two("An old glass plate, with the stars in black on white.", "Uma chapa de vidro antiga, com as estrelas em preto sobre branco."),
         "source": {"name": "Digitized Sky Survey", "url": "https://archive.stsci.edu/dss/", "credit": DSS}},
        {"when": "after", "file": "after.webp", "date": f"{half[0]:%Y-%m}", "drawn": True,
         "phrase": two(f"{when[0]}: a dot walks through here. It is a rock about {wide[0]} wide.", f"{when[1].capitalize()}: um ponto anda por aqui. É uma pedra de uns {wide[1]}."),
         "alt": two("The same piece of sky in colour. A line of orange dots crosses it, and the last one shines.", "O mesmo pedaço do céu em cores. Uma fila de pontos laranja o atravessa, e o último brilha."),
         "source": {"name": "NASA/JPL Horizons, over the Digitized Sky Survey", "url": "https://ssd.jpl.nasa.gov/horizons/", "credit": f"{jpl(day, 'Horizons System')} {DSS} {HIPS}"}},
        {"when": "now", "file": "now.webp", "date": f"{day}", "drawn": True,
         "phrase": two(f"Today the rock, in orange, is {close[0]} from us, the blue dot.", f"Hoje a pedra, em laranja, está a {close[1]} de nós, o ponto azul."),
         "alt": two("The Sun in the middle, with the paths of the planets around it. A blue dot is the Earth, and an orange dot is the rock, each on its own path.",
                    "O Sol no meio, com os caminhos dos planetas em volta. Um ponto azul é a Terra, e um ponto laranja é a pedra, cada um no seu caminho."),
         "source": {"name": "NASA/JPL Horizons", "url": "https://ssd.jpl.nasa.gov/horizons/", "credit": jpl(day, "Horizons System")}},
    ]  # fmt: skip
    how = [
        two(f"The rock is the asteroid {name}. The name says that it was noticed in the {part[0]} half of {when[0]}. But the oldest observation in its orbit, at NASA/JPL, is of {then[0]}, about {gap} years before: "
            f"somebody measured it in a photo of that time. The width of {wide[0]} comes from its brightness. If the rock is darker or lighter than most, it can be half or almost twice that.",
            f"A pedra é o asteroide {name}. O nome diz que ela foi notada na {part[1]} metade de {when[1]}. Mas a observação mais antiga na órbita dela, na NASA/JPL, é de {then[1]}, uns {gap} anos antes: "
            f"alguém a mediu numa foto daquela época. O tamanho de {wide[1]} vem do brilho. Se a pedra for mais escura ou mais clara que a maioria, ele pode ser metade ou quase o dobro disso."),
        two(f"The first photo is a glass plate of {old[0]}. {place['en']} The second is the same place, over an older photo in colour, made of plates too. The orange dots are drawn: "
            f"they are where the orbit puts the rock in the middle of that half month, with {step['en']} from one to the next.",
            f"A primeira foto é uma chapa de vidro de {old[1]}. {place['pt']} A segunda é o mesmo lugar, sobre uma foto mais antiga em cores, também feita com chapas. Os pontos laranja são desenho: "
            f"são os lugares onde a órbita põe a pedra no meio daquela quinzena, com {step['pt']} de um para o outro."),
        two(f"The last picture is a drawing of the Solar System on {long_day(day)[0]}, seen from above and a little from the side. The paths are to scale, and the Sun, the Earth and the rock are not. "
            f"On that day the rock was {close[0]} from the Earth and {sun[0]} from the Sun, by NASA/JPL Horizons.",
            f"A última imagem é um desenho do Sistema Solar em {long_day(day)[1]}, visto de cima e um pouco de lado. Os caminhos estão em escala, e o Sol, a Terra e a pedra não. "
            f"Nesse dia a pedra estava a {close[1]} da Terra e a {sun[1]} do Sol, pelo Horizons, da NASA/JPL."),
        two(f"Every day our robot reads the list of the asteroids noticed in the last six months. This one enters because its orbit became good: code {r['condition_code']}, on a scale where 0 is the best and 9 the worst. "
            f"The robot saw that for the first time on {seen[0]}. It did not look for the rock in any photo. The asteroids that visitors can adopt on this site never appear here: the first look is theirs.",
            f"Todo dia o nosso robô lê a lista dos asteroides notados nos últimos seis meses. Este entra porque a órbita dele ficou boa: código {r['condition_code']}, numa escala em que 0 é a melhor e 9 a pior. "
            f"O robô viu isso pela primeira vez em {seen[1]}. Ele não procurou a pedra em foto nenhuma. Os asteroides que o visitante pode adotar neste site nunca aparecem aqui: o primeiro olhar é dele."),
    ]  # fmt: skip
    return {"day": f"{day}", "label": "story", "photos": photos, "question": question(name, first, half[0].year, float(r["per_y"])), "how": how}


# ---------------------------------------------------------------- one story


def earth(day: dt.date) -> np.ndarray:
    """Where the Earth is around the Sun, in astronomical units. Good to a hundredth of a degree, and it is for a drawing."""
    n = julian(day) - 2451545.0
    g = math.radians(357.529 + 0.98560028 * n)
    sun = math.radians(280.459 + 0.98564736 * n + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    r = 1.00014 - 0.01671 * math.cos(g) - 0.00014 * math.cos(2 * g)
    return np.array([-r * math.cos(sun), -r * math.sin(sun), 0.0])


def around(now: np.ndarray) -> np.ndarray:
    lon, lat, r = math.radians(now[3]), math.radians(now[4]), now[5]
    return r * np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])


def solar_system(r: dict, now: np.ndarray, day: dt.date):
    from . import drawings

    if abs(np.linalg.norm(around(now) - earth(day)) - now[6]) > 0.01:
        raise ValueError("the drawing and the distance that JPL gives do not agree")
    orbit = drawings.ellipse(*(float(r[k]) for k in ("a", "e", "i", "om", "w")))
    return drawings.today(r["pdes"], orbit, around(now), earth(day))


def tell(r: dict, since: str, day: dt.date, out: Path, ask=get) -> None:
    import io

    from PIL import Image

    from . import drawings

    body, half = f"DES={r['pdes']};", halves(day)[r["pdes"][:6]]
    rows = horizons(body, {"START_TIME": f"'{half[0]}'", "STOP_TIME": f"'{half[1] + dt.timedelta(1)}'", "STEP_SIZE": f"'{STEPS[-1]}h'"}, ask)
    w = walk(rows)
    pixels, plate_day = old_plate(w["ra"], w["dec"], w["wide"], ask)
    then, now = horizons(body, moments(julian(plate_day), julian(day)), ask)
    away = apart(then[1], then[2], w["ra"], w["dec"])
    sure = math.isfinite(then[7]) and away - then[7] / 3600 > max(2, w["wide"])  # far outside the picture, whatever the error
    sky = ask(SKY, {"hips": "CDS/P/DSS2/color", "ra": f"{w['ra']:.5f}", "dec": f"{w['dec']:.5f}", "fov": f"{w['wide']:.4f}", "width": drawings.W, "height": drawings.H, "projection": "TAN", "format": "jpg"})
    unit = drawings.W / w["wide"]
    dots = np.stack([drawings.W / 2 - w["x"] * unit, drawings.H / 2 - w["y"] * unit], 1)
    pictures = {
        "before": drawings.plate(pixels),
        "after": drawings.path(Image.open(io.BytesIO(sky)), dots),
        "now": solar_system(r, now, day),
    }
    story = words(r, half, since, day, plate_day, away if sure else None, w, now)
    for name, picture in pictures.items():
        (out / f"{name}.webp").write_bytes(drawings.webp(picture))
    (out / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")


# ---------------------------------------------------------------- the memory: who already had a good orbit


COLUMNS = ["asteroid", "class", "since", "told", "no_picture"]


def remembered(state: Path) -> dict[str, dict] | None:
    """asteroid: since when it fits, and when it was told. None on the first day of all."""
    file = state / "good-orbits.csv"
    if not file.is_file():
        return None
    with file.open(encoding="utf8", newline="") as lines:
        return {row["asteroid"]: row for row in csv.DictReader(lines)}


def remember(state: Path, memory: dict[str, dict], day: dt.date) -> None:
    alive = halves(day)
    with (state / "good-orbits.csv").open("w", encoding="utf8", newline="") as out:
        table = csv.DictWriter(out, COLUMNS, lineterminator="\n")
        table.writeheader()
        table.writerows(memory[name] for name in sorted(memory) if name[:6] in alive or memory[name]["told"])


def order(rows: list[dict], memory: dict[str, dict], day: dt.date) -> list[dict]:
    """The news of these days, not told yet: first the kinds not told lately, then the rare ones, then the one seen longest ago."""
    told = sorted((m["told"], m["class"]) for m in memory.values() if m["told"] and m["told"] < f"{day}")
    lately = [kind for _, kind in told[-3:]]
    limit = f"{day - dt.timedelta(FRESH)}"
    over = {name for name, (_, end) in halves(day).items() if end < day}  # the picture shows the middle of the half month
    news = [r for r in rows if not (m := memory[r["pdes"]])["told"] and not m["no_picture"] and m["since"] > limit and r["pdes"][:6] in over]
    return sorted(news, key=lambda r: (lately.count(r["class"]), r["class"] in ("MBA", "IMB", "OMB"), r["first_obs"], r["pdes"]))


def run(day: dt.date, state: Path, out: Path, ask=get) -> int:
    end = time.monotonic() + TIME
    rows = good_orbits(day, ask)
    memory = remembered(state)
    since = f"{day}" if memory is not None else ""  # on the first day nobody knows since when they fit, so none of them is news
    memory = memory or {}
    for r in rows:
        memory.setdefault(r["pdes"], {"asteroid": r["pdes"], "class": r["class"], "since": since, "told": "", "no_picture": ""})
    for m in memory.values():
        if m["told"] == f"{day}":  # the same day again: the same story
            m["told"] = ""
    news = order(rows, memory, day)
    print(f"{len(rows)} asteroids of the last six months have a good orbit and are not for the queue. {len(news)} of them are news", flush=True)
    trouble = []
    for r in news:
        if time.monotonic() > end or len(trouble) == TRIES:
            break
        m = memory[r["pdes"]]
        try:
            tell(r, m["since"], day, out, ask)
        except Nothing as e:
            m["no_picture"] = f"{day}"
            print(f"{r['pdes']}: {e}", flush=True)
            continue
        except TROUBLE as e:
            trouble.append(f"{r['pdes']}: {type(e).__name__}: {e}")
            print(trouble[-1], flush=True)
            continue
        m["told"] = f"{day}"
        remember(state, memory, day)
        print(f"told: {r['pdes']}, good since {m['since']}")
        return 0
    if trouble:
        raise OSError(f"no story could be finished: {trouble[-1]}")
    remember(state, memory, day)
    print("no new asteroid with a good orbit today")
    return 3


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--day", type=dt.date.fromisoformat, required=True)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.state.mkdir(parents=True, exist_ok=True)
    a.out.mkdir(parents=True, exist_ok=True)
    try:
        return run(a.day, a.state, a.out)
    except TROUBLE as e:
        print(f"{type(e).__name__}: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
