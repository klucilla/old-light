"""The picture that goes with a link: the question on the glass, the photo beside it, and whose photo it is. One for each language.

    share.py <folder with the pictures> --out captures/share.png [--lang pt]   a sheet of all of them, to look at before they go on air

JPEG of less than 300 kB, because WhatsApp shows no picture for a heavy one and does not say which kinds it reads.
"""
import argparse
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / "site/node_modules"
STILLS = ROOT / "site/stills"  # one of each fixed example: site/tools/stills.mjs makes them
SIZE = (1200, 630)
PANEL = 474  # the glass. The photo takes the rest, in the same shape as on the page of a computer
EDGE = 40
GLASS, PLATE, SILVER, INK, NIGHT, WHITE, YELLOW = "#d3d5cf", "#dcddd8", "#17181b", "#26366e", "#130e16", "#fff6e6", "#ffe9b8"
VERSION = 1  # goes into the name of the file: an app that kept the old picture then asks for the new one
WHOLE = 360  # letters. A longer credit is the thanks that a survey asks for in papers: the name goes here, and the whole text is behind the link
SITE = "oldlight.refute.science"

DRAWN = {"en": "A drawing", "pt": "Desenho"}
MORE = {"en": "Full credits at the link.", "pt": "Créditos completos no link."}
SEALS = {
    "lead": {"en": "automatic lead, not checked yet", "pt": "pista automática, ainda não conferida"},
    "candidate": {"en": "candidate", "pt": "candidato"},
    "possible-error": {"en": "possible error", "pt": "possível erro"},
    "corrected": {"en": "corrected by the catalog after our notice", "pt": "corrigido pelo catálogo depois do nosso aviso"},
}


def antique(size: int):
    from PIL import ImageFont
    return ImageFont.truetype(FONTS / "@fontsource/old-standard-tt/files/old-standard-tt-latin-700-normal.woff2", size)


def modern(size: int, weight: int = 600, text: str = ""):
    """The Latin part of the font, or its extended part when a name needs it."""
    from PIL import ImageFont
    part = "latin-ext" if any(0x0100 <= ord(c) < 0x0250 and c not in "ıŒœ" for c in text) else "latin"
    font = ImageFont.truetype(FONTS / f"@fontsource-variable/schibsted-grotesk/files/schibsted-grotesk-{part}-wght-normal.woff2", size)
    font.set_variation_by_axes([weight])
    return font


def lines(font, text: str, width: int) -> list[str]:
    out = [""]
    for word in text.split():
        longer = f"{out[-1]} {word}".strip()
        if out[-1] and font.getlength(longer) > width:
            out.append(word)
        else:
            out[-1] = longer
    return out


def fit(font, text: str, width: int, height: int, sizes, leading: float):
    """The largest size whose lines fit. Never cuts a word: the smallest size is the last hope."""
    for size in sizes:
        f = font(size)
        all_lines = lines(f, text, width)
        if len(all_lines) * size * leading <= height and all(f.getlength(x) <= width for x in all_lines):
            break
    return f, all_lines, size * leading


def credit_of(sources: list[tuple[str, str]], lang: str) -> str:
    """`sources`: the name and the credit of each. The credits word for word, or the names when they are too long for a picture."""
    whole = " ".join(dict.fromkeys(" ".join(credit.split()) for _, credit in sources))
    return whole if len(whole) <= WHOLE else f"{'; '.join(dict.fromkeys(name for name, _ in sources))}. {MORE[lang]}"


def draw(photo: Path, question: str, credit: str, out: Path, *, plate=False, note="", seals=()) -> None:
    """`note` is what the page says on the picture, when part of it is drawn."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
    w, h = SIZE
    page = Image.new("RGB", SIZE, GLASS)
    with Image.open(photo) as im:
        picture = ImageOps.fit(im.convert("RGB"), (w - PANEL, h), Image.LANCZOS)
    if plate:
        picture = ImageChops.multiply(picture, Image.new("RGB", picture.size, PLATE))
    page.paste(picture, (PANEL, 0))
    # The band of light of the site, between the question and the photo
    glow = Image.new("L", SIZE, 0)
    ImageDraw.Draw(glow).rectangle((PANEL - 7, 0, PANEL + 7, h), fill=210)
    page.paste(Image.new("RGB", SIZE, "#ffeec8"), (0, 0), glow.filter(ImageFilter.GaussianBlur(9)))
    pen = ImageDraw.Draw(page)
    pen.rectangle((PANEL - 1, 0, PANEL + 2, h), fill="#fffdf4")

    wide, foot = PANEL - 2 * EDGE, h - 30
    small, said, step = fit(lambda s: modern(s, 400, credit), credit, wide, 104, (15, 14, 13, 12), 1.25)
    foot -= step * len(said)
    for i, line in enumerate(said):
        pen.text((EDGE, foot + i * step), line, font=small, fill="#3c3e42")
    foot -= 42
    pen.text((EDGE, foot), "Old Light", font=antique(30), fill=SILVER, anchor="ls")
    pen.text((EDGE + antique(30).getlength("Old Light") + 14, foot), SITE, font=modern(20), fill=INK, anchor="ls")
    top, foot = 44, foot - 46
    for tag in reversed(seals):
        f, rows, step = fit(lambda s: modern(s), tag, wide - 24, 60, (21, 19), 1.25)
        foot -= step * len(rows) + 14
        pen.rectangle((EDGE, foot, EDGE + max(f.getlength(x) for x in rows) + 24, foot + step * len(rows) + 10), fill=YELLOW)
        for i, row in enumerate(rows):
            pen.text((EDGE + 12, foot + 4 + i * step), row, font=f, fill=NIGHT)
    f, rows, step = fit(antique, question, wide, foot - top, range(66, 30, -2), 1.07)
    y = top + max(0, (foot - top - step * len(rows)) / 2)
    for i, row in enumerate(rows):
        pen.text((EDGE - 2, y + i * step), row, font=f, fill=SILVER)
    if note:
        f = modern(20)
        pen.rectangle((w - f.getlength(note) - 42, 18, w - 18, 54), fill=NIGHT)
        pen.text((w - 30, 36), note, font=f, fill=WHITE, anchor="rm")
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out, quality=82, optimize=True, progressive=True)


class Pictures:
    """Keeps the list of what to draw, and draws it at the end, several at a time."""

    def __init__(self, out: Path):
        self.out, self.jobs = out, {}

    def add(self, told: list, photo: dict[str, Path], question: dict, sources: dict[str, list], note: dict | None = None, seals=(), plate=False, name="") -> str | None:
        """Gives the name of the picture. None when the photo is no longer kept."""
        if not all(p.is_file() for p in photo.values()):
            return None
        seals = [s for s in seals if s in SEALS]
        name = name or hashlib.sha256(json.dumps([VERSION, told, question, sources, note, seals, plate], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
        for lang in ("en", "pt"):
            self.jobs[self.out / f"{name}.{lang}.jpg"] = (
                (photo[lang], question[lang], credit_of(sources[lang], lang), self.out / f"{name}.{lang}.jpg"),
                {"plate": plate, "note": (note or {}).get(lang, ""), "seals": [SEALS[s][lang] for s in seals]})
        return name

    def story(self, story: dict, photos: Path, name="", question: dict | None = None) -> str | None:
        p = next(p for p in story["photos"] if p["when"] == story.get("cover", "after"))
        source = [(p["source"]["name"], p["source"]["credit"])]
        return self.add([p["file"]], dict.fromkeys(("en", "pt"), photos / p["file"]), question or story["question"], {"en": source, "pt": source},
                        DRAWN if p.get("drawn") else None, (*(["lead"] if story["label"] == "lead" else []), story.get("seal")), bool(p.get("plate")), name)

    def example(self, project: str, short: str, example: dict, name="", question: dict | None = None) -> str | None:
        still = {lang: STILLS / project / f"{short}.{lang}.webp" for lang in ("en", "pt")}
        told = [hashlib.sha256(p.read_bytes()).hexdigest() for p in still.values() if p.is_file()]
        sources = {lang: [(s["label"][lang], s["credit"]) for s in example["sources"] if s.get("credit")] for lang in ("en", "pt")}
        return self.add(told, still, question or example["phrase"], sources, example.get("note"), [example["seal"]], name=name)

    def draw(self) -> int:
        """How many were drawn. One that fails is left out, and its link then shows the picture of the site."""
        jobs = [j for out, j in self.jobs.items() if not out.is_file()]
        if len(jobs) < 24:
            return sum(map(one, jobs))
        with ProcessPoolExecutor(4) as pool:
            return sum(pool.map(one, jobs, chunksize=8))


def one(job) -> bool:
    try:
        draw(*job[0], **job[1])
        return True
    except Exception as e:  # never stops the site
        print(f"::warning::the picture of a link, {job[0][3].name}: {type(e).__name__} {e}", file=sys.stderr)
        return False


def main() -> int:
    from PIL import Image
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lang", default="pt")
    a = parser.parse_args()
    files, across, size = sorted(a.folder.glob(f"*.{a.lang}.jpg")), 8, (360, 189)
    sheet = Image.new("RGB", (across * (size[0] + 6), ((len(files) - 1) // across + 1) * (size[1] + 6)), "white")
    for i, file in enumerate(files):
        with Image.open(file) as im:
            sheet.paste(im.resize(size, Image.LANCZOS), (i % across * (size[0] + 6), i // across * (size[1] + 6)))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out)
    print(f"{len(files)} pictures, the heaviest has {max(f.stat().st_size for f in files) // 1000} kB: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
