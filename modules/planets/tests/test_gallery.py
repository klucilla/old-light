"""The photos of the archive that come from other people: where each one is from, and what we did to it."""

import json

from PIL import Image

from planets import gallery

RECIPES = json.loads(gallery.RECIPES.read_text(encoding="utf-8"))


def test_every_recipe_has_its_story_and_its_words():
    for name, recipe in RECIPES.items():
        story = json.loads((gallery.SHELF / name / "story.json").read_text(encoding="utf-8"))
        assert list(recipe) == [p["when"] for p in story["photos"]] == ["before", "after", "now"], name
        for language in ("en", "pt"):
            said = " ".join(paragraph[language] for paragraph in story["how"])
            if any("eso.org" in p["source"]["url"] or "esahubble" in p["source"]["url"] or "esawebb" in p["source"]["url"] for p in story["photos"]):
                assert "CC BY 4.0" in said, f"{name}: the license"
            if any("clear" in r for r in recipe.values()):
                assert any(word in said for word in ("covered", "erased", "cobrimos", "apagamos")), f"{name}: we covered letters and did not say so"


def test_a_cut_covers_the_letters_and_keeps_the_place():
    photo = Image.new("RGB", (200, 100), (0, 0, 40))
    photo.paste((255, 255, 255), (20, 20, 40, 30))  # letters
    photo.paste((255, 0, 0), (140, 40, 160, 60))  # the subject
    out = gallery.cut(photo, {"of": 100, "box": [50, -10, 100, 40], "clear": [[9, 9, 21, 16, 2, 2]]})
    assert out.size == (gallery.SIDE, gallery.SIDE)
    assert out.getpixel((500, 700))[0] > 250 and out.getpixel((500, 50)) == (0, 0, 0)
    whole = gallery.cut(photo, {"of": 100, "clear": [[9, 9, 21, 16, 2, 2]]})
    assert max(whole.crop((0, 0, 500, 500)).getextrema()[0]) < 5
