"""The answer key of "What sky is this?". The rule and the whole of the runs are in the README: here is what is quick enough for GitHub.

The program is the one of the page, in TypeScript, run by Node. Python only opens the photos.
"""
import io
import json
import math
import os
import re
import shutil
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from PIL import Image

from sky.look import gray, job, look
from sky.never import SEED, chance, dark

HERE = Path(__file__).parent
PHOTOS = HERE / "photos"
DATA = HERE.parents[2] / "site" / "public" / "data" / "sky"
BOOK = json.loads((HERE / "photos.json").read_text("utf8"))
SKIES = sorted(p.stem for p in PHOTOS.glob("sky-*.webp"))
OTHERS = sorted(p.stem for p in PHOTOS.glob("*.webp") if p.stem not in SKIES)


def node_is_new() -> bool:
    exe = shutil.which("node")
    if not exe:
        return False
    v = re.match(r"v(\d+)\.(\d+)", subprocess.run([exe, "--version"], capture_output=True, text=True).stdout)
    return bool(v) and (int(v[1]), int(v[2])) >= (22, 18)  # from here on Node reads TypeScript by itself


# on GitHub a missing Node is a failure: a key that is skipped says nothing
needs_node = pytest.mark.skipif(not node_is_new() and not os.environ.get("CI"), reason="needs Node 22.18 or newer")

# the photos do not go in the release file, only their authors and links
needs_photos = pytest.mark.skipif(not SKIES and not os.environ.get("CI"), reason="the photos are on GitHub, and not in the release")


def photo(name: str) -> Image.Image:
    return gray((PHOTOS / f"{name}.webp").read_bytes())


def apart(a: tuple[float, float], b: tuple[float, float]) -> float:
    (r1, d1), (r2, d2) = ([math.radians(x) for x in p] for p in (a, b))
    return math.degrees(math.acos(min(1, math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(r1 - r2))))


def test_the_list_of_stars():
    raw = (DATA / "stars.bin").read_bytes()
    n = int.from_bytes(raw[:4], "little")
    assert n > 38_000 and len(raw) == 4 + 7 * n
    light = raw[4 + 6 * n:]
    assert list(light) == sorted(light)
    names = {name: i for i, name in json.loads((DATA / "names.json").read_text("utf8"))}

    def place(i: int) -> tuple[float, float]:
        three = lambda o: int.from_bytes(raw[o:o + 3], "little") / 2**24
        return three(4 + 3 * i) * 360, three(4 + 3 * n + 3 * i) * 180 - 90

    for name, where in {"Sirius": (101.287, -16.716), "Antares": (247.352, -26.432), "Polaris": (37.955, 89.264), "Acrux": (186.650, -63.099), "Vega": (279.235, 38.784)}.items():
        assert apart(place(names[name]), where) < 0.02, name


def test_every_photo_has_an_author_and_a_free_licence():
    for name in SKIES + OTHERS:
        x = BOOK[name]
        assert x["author"] and x["page"].startswith("https://commons.wikimedia.org/")
        assert re.match(r"(CC0|Public domain|CC BY \d)", x["licence"]), name
        file = PHOTOS / f"{name}.webp"
        assert file.stat().st_size <= 500_000
        im = Image.open(file)
        assert not im.getexif() and not {"exif", "xmp", "icc_profile"} & set(im.info), name


@needs_node
@pytest.mark.parametrize("name", SKIES)
def test_a_free_photo_of_the_sky(name):
    im = photo(name)
    marks = [m for m in BOOK[name].get("expect", [])]
    a = look([job(name, im, marks=marks)])[0]
    assert a["place"], a["why"]
    assert not a["place"]["mirrored"]
    for want, got in zip(marks, a["marks"]):
        assert got["at"], want["what"]
        if want["at"]:
            off = math.hypot((got["at"][0] - want["at"][0]) * im.width, (got["at"][1] - want["at"][1]) * im.height) / max(im.size)
            assert off < 0.01, (want["what"], off)
        else:
            assert 0 < got["at"][0] < 1 and 0 < got["at"][1] < 1, want["what"]


@needs_node
@needs_photos
@pytest.mark.parametrize("name", ["sky-01", "sky-03", "sky-07"])
def test_a_mirrored_photo_says_so(name):
    im = photo(name)
    a = look([job(name, im), job(name, im, mirror=True)])
    assert [x["place"] and x["place"]["mirrored"] for x in a] == [False, True]
    assert apart(*((x["place"]["ra"], x["place"]["dec"]) for x in a)) < 0.5


@needs_node
@needs_photos
def test_what_is_not_a_sky_gets_no_place():
    jobs = {name: job(name, photo(name)) for name in OTHERS}
    jobs |= {f"dark {i}": job("dark", dark(i)) for i in range(2)}
    jobs |= {f"points {i}": job("points", **chance(i)) for i in range(4)}
    jobs |= {f"scrambled {k}": job(k, photo(k), scramble=[SEED]) for k in ("sky-01", "sky-08")}
    with ThreadPoolExecutor(4) as pool:
        got = dict(zip(jobs, pool.map(lambda j: look([j])[0]["place"], jobs.values())))
    assert not [k for k, place in got.items() if place]


@needs_node
@pytest.mark.skipif(not os.environ.get("SKY_KEY"), reason="the private photos are not here")
def test_the_private_photos():
    """SKY_KEY is the path of a zip, and SKY_KEY_ANSWERS a JSON with the five centers. Only the number in the list may show in a failure."""
    centers = [tuple(c) for c in json.loads(os.environ["SKY_KEY_ANSWERS"])]
    bad, found = [], []
    with zipfile.ZipFile(os.environ["SKY_KEY"]) as z:
        names = sorted(n for n in z.namelist() if n.lower().endswith((".jpg", ".jpeg")))
        for i, name in enumerate(names, 1):
            raw = z.read(name)
            full = max(Image.open(io.BytesIO(raw)).size)
            im = gray(raw)
            a = look([job(str(i), im)])[0]
            p, m = a["place"], a.get("measure")
            if not p or p["mirrored"]:
                bad.append(f"photo {i}: no place, or mirrored")
                continue
            found.append((p["ra"], p["dec"], p["turn"]))
            if m["seen"] <= 700:
                bad.append(f"photo {i}: {m['seen']} stars")
            if p["after"] * full / max(im.size) > 1.0:
                bad.append(f"photo {i}: median over 1 pixel")
    for i, c in enumerate(centers, 1):
        if not any(apart(c, f[:2]) < 0.5 for f in found):
            bad.append(f"center {i}: not found")
    pairs = [(a, b) for i, a in enumerate(found) for b in found[:i] if apart(a[:2], b[:2]) < 0.5 and abs((a[2] - b[2] + 180) % 360 - 180) > 30]
    if not pairs:
        bad.append("no two photos of the same place with another turn")
    if bad:
        pytest.fail("; ".join(bad), pytrace=False)
