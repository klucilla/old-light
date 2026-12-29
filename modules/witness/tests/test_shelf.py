"""The photos of the stories: the pieces are inside the photos, and what we save fits the rule of the site."""

import collections
import io
import json
from pathlib import Path

import pytest
from PIL import Image

from witness import shelf

IDEAS = Path(__file__).resolve().parents[3] / "site/src/scenes/witness/examples"


def test_every_story_has_its_recipe_and_its_three_photos():
    recipes = json.loads(shelf.RECIPES.read_text(encoding="utf-8"))
    assert set(recipes) == {f.parent.name for f in shelf.SHELF.glob("*/story.json")}
    for name, photos in recipes.items():
        assert list(photos) == ["before", "after", "now"]
        for when in photos:
            assert (shelf.SHELF / name / f"{when}.webp").stat().st_size <= shelf.LIGHT


def test_no_idea_has_more_than_eight():
    files = [*shelf.SHELF.glob("*/story.json"), *IDEAS.glob("*.json")]
    ideas = collections.Counter(json.loads(f.read_text(encoding="utf-8"))["idea"] for f in files)
    assert len(files) >= 11 and max(ideas.values()) <= 8


def test_a_piece_outside_the_photo_is_refused():
    with pytest.raises(ValueError):
        shelf.cut(Image.new("RGB", (600, 600)), {"box": [0, 0, 700, 600]})


def test_a_small_piece_grows_and_the_ring_goes_around_its_point():
    out = shelf.cut(Image.new("RGB", (600, 600)), {"box": [100, 100, 340, 340], "ring": [220, 220, 40]})
    assert out.size == (480, 480)
    assert out.getpixel((240, 240)) == (0, 0, 0)  # the point stays clean
    assert out.getpixel((240 + 79, 240)) != (0, 0, 0)  # 40 pixels of the original are 80 of ours


def test_a_photo_may_have_more_than_one_ring():
    out = shelf.cut(Image.new("RGB", (600, 600)), {"rings": [[150, 150, 40], [400, 450, 40]]})
    assert out.getpixel((150 + 39, 150)) == out.getpixel((400 + 39, 450)) == (255, 196, 92)
    assert out.getpixel((150, 150)) == out.getpixel((400, 450)) == (0, 0, 0)


def test_a_photo_full_of_detail_gets_smaller_until_it_fits():
    body = shelf.webp(Image.effect_noise((1000, 1000), 90).convert("RGB"))
    with Image.open(io.BytesIO(body)) as photo:
        assert len(body) <= shelf.LIGHT and 400 <= photo.width < 1000


def test_a_turned_piece_keeps_the_ring_on_its_point():
    photo = Image.new("RGB", (900, 900))
    photo.paste((255, 255, 255), (598, 448, 603, 453))  # 150 to the right of the middle of the piece
    out = shelf.cut(photo, {"box": [210, 210, 690, 690], "turn": 90, "ring": [600, 450, 20]})
    assert out.getpixel((240, 90)) == (255, 255, 255)  # a quarter of a turn against the clock: it is now above the middle
    assert out.getpixel((260, 90)) == (255, 196, 92)
    with pytest.raises(ValueError):
        shelf.cut(photo, {"box": [0, 0, 480, 480], "turn": 45})


def test_two_sites_with_one_file_name(tmp_path, monkeypatch):
    """ESO and Hubble both have a potw2227a.jpg, and they are different photos."""
    monkeypatch.setattr(shelf, "RAW", tmp_path)
    urls = ["https://cdn.eso.org/images/large/potw2227a.jpg", "https://cdn.esahubble.org/archives/images/large/potw2227a.jpg"]
    for url in urls:
        site = tmp_path / url.split("/")[2]
        site.mkdir()
        (site / "potw2227a.jpg").write_bytes(site.name.encode())
    assert [shelf.original(url).read_bytes() for url in urls] == [b"cdn.eso.org", b"cdn.esahubble.org"]
