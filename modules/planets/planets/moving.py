"""Builds the stories that wait in daily/archive/: stars with planets that moved across the sky in 70 years. Run on the PC, by hand.

    uv run --with astropy python -X utf8 -m planets.moving            every star that has no story yet
    uv run --with astropy python -X utf8 -m planets.moving gj-1214    one of them again

Three real photos of the same piece of sky, with north up: a plate of the 1950s and one of the 1990s, both from Palomar, and the newest
public photo of the Zwicky Transient Facility from a night that is not in the queue of "Adopt an asteroid". Only the rings are ours.
The archive answers when a day has no new story.
"""

import csv
import datetime as dt
import io
import re
import sys
import urllib.parse
from pathlib import Path

import numpy as np
from PIL import Image

from planets import scenes
from planets.archive import ROOT
from planets.daily import CREDIT, DSS, NASA, PLATES, TAP, both, fetch, pick, rows_of, say, write

OUT = ROOT / "daily" / "archive"
CACHE = ROOT / "cache" / "moving"
ESO = "https://archive.eso.org/dss/dss/image?"
ZTF = "https://irsa.ipac.caltech.edu/ibe/"
ZTF_CREDIT = (
    "Based on observations obtained with the Samuel Oschin Telescope 48-inch and the 60-inch Telescope at the Palomar Observatory as part of "
    "the Zwicky Transient Facility project. ZTF is supported by the National Science Foundation under Grants No. AST-1440341 and AST-2034437 "
    "and a collaboration including current partners Caltech, IPAC, the Oskar Klein Center at Stockholm University, the University of Maryland, "
    "University of California, Berkeley , the University of Wisconsin at Milwaukee, University of Warwick, Ruhr University, Cornell University, "
    "Northwestern University and Drexel University. Operations are conducted by COO, IPAC, and UW."
)
RUST = (196, 60, 30)
R = 46  # pixels: the ring

# Far from the path of the Sun, where the asteroids of "Adopt an asteroid" are rare. `clear_of_the_queue` looks at the nights as well.
STARS = {
    "gj-1214": ("GJ 1214", pick("If the stars move, will the sky always look the same?", "Se as estrelas andam, o céu vai ser sempre igual?")),
    "gj-1151": ("GJ 1151", pick("How far will this star go in your lifetime?", "Até onde esta estrela vai durante a sua vida?")),
    "gj-687": ("GJ 687", pick("Can you find the only star that left its place?", "Você acha a única estrela que saiu do lugar?")),
    "gj-3512": ("GJ 3512", pick("Why does only one star here move?", "Por que só uma estrela aqui se mexe?")),
    "gl-725-a": ("Gl 725 A", pick("Can two stars travel together?", "Duas estrelas podem viajar juntas?")),
    "ross-508": ("Ross 508", pick("Do the planets travel along with the star?", "Os planetas viajam junto com a estrela?")),
    "gj-436": ("GJ 436", pick("Where was this star when your grandparents were born?", "Onde estava esta estrela quando seus avós nasceram?")),
    "gl-686": ("Gl 686", pick("Who noticed first that the stars are not fixed?", "Quem notou primeiro que as estrelas não são fixas?")),
    "gj-3779": ("GJ 3779", pick("Is anybody on that planet watching our Sun move?", "Alguém naquele planeta vê o nosso Sol andar?")),
    "gj-1289": ("GJ 1289", pick("Where will it be in another 70 years?", "Onde ela vai estar daqui a mais 70 anos?")),
    "gj-3378": ("GJ 3378", pick("How do we know it is the same star?", "Como sabemos que é a mesma estrela?")),
    "g-192-15": ("G 192-15", pick("Is it the star that moves, or are we the ones moving?", "É a estrela que anda ou somos nós?")),
    "lhs-1478": ("LHS 1478", pick("What else changed in the sky while nobody was looking?", "O que mais mudou no céu enquanto ninguém olhava?")),
    "lhs-3154": ("LHS 3154", pick("Could a star ever come close to us?", "Uma estrela pode chegar perto de nós um dia?")),
    "g-261-6": ("G 261-6", pick("How many stars here have planets we have not found?", "Quantas estrelas aqui têm planetas que não achamos?")),
    "gj-3988": ("GJ 3988", pick("Would the shapes of the constellations last forever?", "O desenho das constelações dura para sempre?")),
}  # fmt: skip

BRIGHT = {"gj-687", "gl-725-a", "gl-686"}  # they fill the pixels of the camera, and the light runs along the column


def kept(name: str, url: str) -> bytes:
    file = CACHE / name
    if not file.is_file():
        CACHE.mkdir(parents=True, exist_ok=True)
        file.write_bytes(fetch(url, timeout=180))
    return file.read_bytes()


def open_fits(body: bytes):
    """(pixels, header, the way from the sky to the pixels)."""
    from astropy.io import fits
    from astropy.wcs import WCS

    with fits.open(io.BytesIO(body)) as f:
        hdu = next(h for h in f if h.data is not None)
        return np.asarray(hdu.data, dtype=float), hdu.header, WCS(hdu.header)


def on_the_grid(body: bytes, ra: float, dec: float, wide: float) -> np.ndarray:
    """The photo turned so that north is up and east is left, `wide` arcminutes from side to side. Rows go from north to south."""
    from astropy.wcs import WCS

    pixels, _, way = open_fits(body)
    grid = WCS(naxis=2)
    grid.wcs.ctype, grid.wcs.crval, grid.wcs.crpix = ["RA---TAN", "DEC--TAN"], [ra, dec], [scenes.W / 2 + 0.5, scenes.H / 2 + 0.5]
    grid.wcs.cdelt = [-wide / 60 / scenes.W, -wide / 60 / scenes.W]
    y, x = np.mgrid[0 : scenes.H, 0 : scenes.W]
    px, py = way.all_world2pix(*grid.all_pix2world(x, y, 0), 0, quiet=True)
    h, w = pixels.shape
    x0, y0 = np.floor(px).astype(int), np.floor(py).astype(int)
    fx, fy = px - x0, py - y0
    inside = (x0 >= 0) & (y0 >= 0) & (x0 < w - 1) & (y0 < h - 1)
    if inside.mean() < 0.995:
        raise ValueError(f"the photo covers only {inside.mean():.0%} of the piece of sky")
    x0, y0 = x0.clip(0, w - 2), y0.clip(0, h - 2)
    return sum(pixels[y0 + j, x0 + i] * np.abs(1 - i - fx) * np.abs(1 - j - fy) for i in (0, 1) for j in (0, 1))


def dark_sky(pixels: np.ndarray) -> Image.Image:
    """A photo of today's sky: light stars on a dark sky."""
    good = np.isfinite(pixels)
    sky = np.median(pixels[good])
    noise = 1.48 * np.median(np.abs(pixels[good] - sky))
    light = np.where(good, (pixels - sky) / noise, 0)
    tone = (np.arcsinh(np.clip(light - 1, 0, None) / 6) / np.arcsinh(400 / 6)).clip(0, 1)[..., None]
    return Image.fromarray((np.array([6, 9, 20]) + tone * np.array([249, 241, 226])).clip(0, 255).astype("uint8"))


def clear_of_the_queue(night: str) -> bool:
    """No asteroid of the closed queue of "Adopt an asteroid" has photos around this night. Only the list is read, never a photo."""
    with (ROOT.parent / "asteroids" / "hunts" / "adopt-queue.csv").open(encoding="utf-8", newline="") as f:
        return not any(r["since"] <= night <= r["until"] for r in csv.DictReader(f) if r["fits"] == "yes" and r["since"])


def newest(name: str, ra: float, dec: float, wide: float) -> tuple[bytes, str]:
    """The newest good public photo in red light, and its day."""
    columns = "field,ccdid,qid,filtercode,imgtypecode,filefracday,obsdate,obsjd,seeing,maglimit,ipac_pub_date"
    since = 2459945.5  # 1 January 2023
    ask = {"POS": f"{ra},{dec}", "ct": "csv", "WHERE": f"obsjd>{since}", "COLUMNS": columns}
    rows = rows_of(kept(f"{name}.csv", ZTF + "search/ztf/products/sci?" + urllib.parse.urlencode(ask)))
    public = [r for r in rows if r["filtercode"] == "zr" and float(r["seeing"]) < 2.6 and float(r["maglimit"]) > 19.8]
    public = [r for r in public if r["ipac_pub_date"][:10] < f"{dt.date.today()}" and clear_of_the_queue(r["filefracday"][:8])]
    cut_off = set()  # the pieces of the camera whose edge crosses this field
    for r in sorted(public, key=lambda r: r["filefracday"], reverse=True):
        piece = r["field"], r["ccdid"], r["qid"]
        if piece in cut_off:
            continue
        day = r["filefracday"]
        file = f"ztf_{day}_{int(r['field']):06d}_{r['filtercode']}_c{int(r['ccdid']):02d}_{r['imgtypecode']}_q{r['qid']}_sciimg.fits"
        cut = urllib.parse.urlencode({"center": f"{ra},{dec}", "size": f"{wide * 60 * 1.25:.0f}arcsec", "gzip": "false"})
        try:
            body = kept(f"{name}-{day}.fits", f"{ZTF}data/ztf/products/sci/{day[:4]}/{day[4:8]}/{day[8:]}/{file}?{cut}")
            on_the_grid(body, ra, dec, wide)
        except ValueError as error:
            print(f"  {day}: {error}")
            cut_off.add(piece)
            continue
        return body, f"{day[:4]}-{day[4:6]}-{day[6:8]}"
    raise ValueError(f"no photo covers the piece of sky ({len(rows)} rows, {len(public)} good and public)")


def plate(slug: str, survey: str, ra: float, dec: float, wide: float) -> tuple[bytes, str]:
    """The plate and its day. STScI made these scans, and ESO has a copy of them that answers when STScI does not."""
    ask = {"v": survey, "r": f"{ra:.5f}", "d": f"{dec:.5f}", "e": "J2000", "h": f"{wide:.1f}", "w": f"{wide * 1.3:.1f}", "f": "fits", "c": "none"}
    copy = {"ra": f"{ra:.5f}", "dec": f"{dec:.5f}", "equinox": "J2000", "x": f"{wide * 1.3:.1f}", "y": f"{wide:.1f}", "mime-type": "image/x-fits"}
    copy["Sky-Survey"] = "DSS1" if survey == "poss1_red" else "DSS2-red"
    file = CACHE / f"{slug}-{survey}.fits"
    if not file.is_file():
        try:
            body = fetch(PLATES + urllib.parse.urlencode(ask), tries=1, timeout=60)
        except OSError:
            body = fetch(ESO + urllib.parse.urlencode(copy), tries=2)
        file.write_bytes(body)
    body = file.read_bytes()
    head = open_fits(body)[1]
    if not head["REGION"].startswith("XE" if survey == "poss1_red" else "XP"):
        raise ValueError(f"{head['REGION']} is not a red plate from Palomar")
    day = re.split("[T ]", head["DATE-OBS"].strip())[0]
    if re.fullmatch(r"\d\d/\d\d/\d\d", day):  # the old way: day, month, year
        day = f"19{day[6:]}-{day[3:5]}-{day[:2]}"
    return body, day.replace("/", "-")


def years_of(day: str) -> float:
    d = dt.date.fromisoformat(day)
    return d.year + (d.timetuple().tm_yday - 1) / 365.25


def build(slug: str) -> None:
    host, question = STARS[slug]
    want = "hostname, pl_name, ra, dec, sy_pmra, sy_pmdec, sy_pm, sy_dist, sy_pnum, disc_year, pl_orbper"
    query = f"select {want} from pscomppars where hostname = '{host.replace(chr(39), chr(39) * 2)}'"
    planets = rows_of(kept(f"{slug}-nasa.csv", TAP + urllib.parse.urlencode({"query": query, "format": "csv"})))
    first = min(planets, key=lambda r: (int(r["disc_year"]), r["pl_name"]))
    ra, dec, east, north, speed = (float(first[c]) for c in ("ra", "dec", "sy_pmra", "sy_pmdec", "sy_pm"))

    def place(year: float) -> tuple[float, float]:  # almost every place in the list is for the middle of 2015. Look at the rings
        t = (year - 2015.5) / 3_600_000
        return ra + east * t / np.cos(np.radians(dec)), dec + north * t

    middle = place(1988)
    wide = max(4.2, 75 * speed / 60_000 * 1.9)
    pictures, days, sky = {}, {}, {}
    for when, survey in (("before", "poss1_red"), ("after", "poss2ukstu_red")):
        body, days[when] = plate(slug, survey, *middle, wide)
        sky[when] = on_the_grid(body, *middle, wide)
        pictures[when] = scenes.plate(sky[when][::-1])
    body, days["now"] = newest(slug, *middle, wide)
    sky["now"] = on_the_grid(body, *middle, wide)
    pictures["now"] = dark_sky(sky["now"])

    def dot(year: float) -> tuple[float, float]:
        a, d = place(year)
        scale = scenes.W / (wide / 60)
        return scenes.W / 2 - (a - middle[0]) * np.cos(np.radians(middle[1])) * scale, scenes.H / 2 - (d - middle[1]) * scale

    where = {w: dot(years_of(days[w])) for w in days}
    pictures["before"] = scenes.ring(pictures["before"], *where["before"], R, RUST)
    pictures["after"] = scenes.ring(scenes.ring(pictures["after"], *where["before"], R, (120, 110, 100), 9, 3), *where["after"], R, RUST)
    pictures["now"] = scenes.ring(scenes.ring(pictures["now"], *where["before"], R, scenes.GOLD, 9, 3), *where["now"], R, scenes.WHITE)

    apart = years_of(days["now"]) - years_of(days["before"])
    moved, first_gap = speed * apart / 1000, round(years_of(days["after"]) - years_of(days["before"]))
    light = float(first["sy_dist"]) * 3.26156
    bar = pick(" The white bar across the star is made by the camera, because the star is very bright.",
               " A barra branca que atravessa a estrela é da câmera, porque a estrela é muito brilhante.") if slug in BRIGHT else pick("", "")  # fmt: skip
    count, lap = int(first["sy_pnum"]), float(first["pl_orbper"])
    found = int(first["disc_year"])
    phrases = {
        "before": pick("Nobody knew that this star had a planet.", "Ninguém sabia que esta estrela tinha um planeta."),
        "after": pick(f"{first_gap} years later, the star is no longer in its place.", f"{first_gap} anos depois, a estrela já saiu do lugar."),
        "now": pick("The same sky, without the plate. The dashed ring is where it was.", "O mesmo céu, sem a chapa. O anel tracejado é onde ela estava."),
    }
    alts = {
        "before": pick("Black stars on a light glass plate, with a ring around one of them.", "Estrelas pretas em uma chapa de vidro clara, com um anel em volta de uma delas."),
        "after": pick("The same stars on a later plate. Only the one in the ring has moved. A dashed ring marks where it was.",
                      "As mesmas estrelas em uma chapa mais nova. Só a do anel andou. Um anel tracejado marca onde ela estava."),
        "now": pick("The same piece of sky in a recent photo, with light stars on a dark sky. The star in the ring moved even further.",
                    "O mesmo pedaço de céu em uma foto recente, com estrelas claras no céu escuro. A estrela do anel andou ainda mais."),
    }  # fmt: skip
    plates = {"name": "Digitized Sky Survey", "url": "https://archive.stsci.edu/dss/", "credit": DSS}
    ztf = {"name": "Zwicky Transient Facility, IRSA", "url": "https://irsa.ipac.caltech.edu/Missions/ztf.html", "credit": f"{ZTF_CREDIT} {CREDIT[NASA]}"}
    minutes = both(lambda x: say(moved / 60, x) if moved >= 90 else say(moved, x))
    unit = pick("arcminutes", "minutos de arco") if moved >= 90 else pick("arcseconds", "segundos de arco")
    moons = both(lambda x: say(1865 / moved, x))
    planets_en = "One planet is known there" if count == 1 else f"{count} planets are known there"
    planets_pt = "Conhecemos um planeta ali" if count == 1 else f"Conhecemos {count} planetas ali"
    seen = "found" if count == 1 else "the first one found"
    story = {
        "label": "story",
        "photos": [{"when": w, "file": f"{w}.webp", "date": days[w] if w == "now" else days[w][:7], "phrase": phrases[w], "alt": alts[w], "source": ztf if w == "now" else plates} for w in days],
        "question": question,
        "how": [
            pick(f"The star is {host}, {say(light, 'en')} light years from us. {planets_en}, {seen} in {found}. {first['pl_name']} goes around the star in {say(lap, 'en')} days.",
                 f"A estrela é {host}, a {say(light, 'pt')} anos-luz de nós. {planets_pt}, {'achado' if count == 1 else 'o primeiro achado'} em {found}. {first['pl_name']} dá uma volta na estrela em {say(lap, 'pt')} dias."),
            pick(f"In the {apart:.0f} years between the first photo and the last, it moved {minutes['en']} {unit['en']} on the sky. The full Moon is {moons['en']} times as wide as that. The other stars move too, but they are much farther away and we do not notice it.",
                 f"Nos {apart:.0f} anos entre a primeira foto e a última, ela andou {minutes['pt']} {unit['pt']} no céu. A Lua cheia tem {moons['pt']} vezes essa largura. As outras estrelas também andam, mas estão muito mais longe e a gente não nota."),
            pick("The three photos are real and show the same piece of sky, with north up. The first two are glass plates, where the stars are black. We added the rings, at the place that the catalog of NASA gives for each date." + bar["en"],
                 "As três fotos são reais e mostram o mesmo pedaço de céu, com o norte para cima. As duas primeiras são chapas de vidro, em que as estrelas são pretas. Os anéis são nossos, no lugar que o catálogo da NASA dá para cada data." + bar["pt"]),
            pick("The planets cannot be seen in any of them. They were found by what they do to the light of the star. That this star moves has been known for a long time: this is not a find of ours.",
                 "Os planetas não aparecem em nenhuma delas. Foram achados pelo que fazem com a luz da estrela. Que esta estrela anda já se sabe há muito tempo: não é um achado nosso."),
        ],
    }  # fmt: skip
    write(OUT / slug, story, pictures)
    print(f"{slug}: {days['before']}, {days['after']}, {days['now']}; {moved:.0f} arcseconds, {wide:.1f} arcminutes wide")


def main() -> None:
    names = sys.argv[1:] or [s for s in STARS if not (OUT / s / "story.json").is_file()]
    for slug in names:
        try:
            build(slug)
        except (OSError, ValueError, KeyError, StopIteration) as error:
            print(f"{slug}: {type(error).__name__}: {re.sub(chr(10), ' ', str(error))[:200]}")


if __name__ == "__main__":
    main()
