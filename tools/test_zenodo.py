"""What Zenodo shows about a release: python -m unittest discover -b -s tools -p "test_zenodo.py" """
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import release  # noqa: E402
import zenodo  # noqa: E402

DISK = zenodo.on_disk()
NAMES = {"SN 2024jz", "SN 1986G", "Apache 2.0", "CC BY 4.0"}  # digits that are not a count


def with_files(new: dict[str, str | None]) -> zenodo.Files:
    """The repository of today, with some files changed. None takes a file away."""
    names = [n for n in DISK.names if new.get(n, "") is not None] + [n for n in new if n not in DISK.names and new[n] is not None]
    return zenodo.Files(names, lambda n: new[n].encode() if n in new else DISK.read(n))


def fresh(new: dict[str, str | None]) -> zenodo.Files:
    """The same, after zenodo.py wrote its two files again."""
    body, citation = zenodo.make(with_files(new))
    return with_files(new | {zenodo.JSON: body, zenodo.CFF: citation})


class Zenodo(unittest.TestCase):
    def setUp(self):
        self.good = fresh({})
        self.body = json.loads(self.good.text(zenodo.JSON))

    def test_the_file_of_the_repository_is_valid(self):
        self.assertEqual(zenodo.invalid(DISK.text(zenodo.JSON)), [])
        self.assertEqual(zenodo.problems(self.good), [])

    def test_nobody_types_a_number(self):
        for name in zenodo.WORDS:
            text = re.sub(r"<[^>]*>", " ", DISK.text(name))
            for n in NAMES:
                text = text.replace(n, "")
            self.assertEqual(re.findall(r"\S*\d\S*", re.sub(r"\{\w+\}", "", text)), [])

    def test_the_title_and_the_abstract_are_the_same_in_both(self):
        c = zenodo.cff(self.good.text(zenodo.CFF))
        self.assertEqual(c["title"], self.body["title"])
        self.assertEqual(c["abstract"], zenodo.plain(self.body["description"]))
        self.assertNotIn("<", c["abstract"])
        self.assertEqual([p["orcid"] for p in self.body["creators"]], ["0009-0002-4519-5457"])
        other = with_files({zenodo.JSON: self.good.text(zenodo.JSON), zenodo.CFF: self.good.text(zenodo.CFF).replace("Five searches", "Six searches")})
        self.assertIn("the abstract", zenodo.problems(other)[0])

    def test_an_old_number_is_refused(self):
        for a, b in (("8,626 planets", "8,200 planets"), ("29 of them", "28 of them"), ("3.998 km²", "3.997 km²")):
            self.assertIn(a, self.body["description"])
            old = json.dumps(self.body | {"description": self.body["description"].replace(a, b)}, ensure_ascii=False)
            found = zenodo.problems(with_files({zenodo.JSON: old, zenodo.CFF: self.good.text(zenodo.CFF)}))
            self.assertIn("description is old", found[0])
            self.assertEqual(found[-1], "run: python tools/zenodo.py")

    def test_a_new_finding_makes_the_file_old(self):
        now = {zenodo.JSON: self.good.text(zenodo.JSON), zenodo.CFF: self.good.text(zenodo.CFF)}
        one = {"claims/planets-new.yaml": "id: planets-new\nmodule: planets\nstatus: possible-error\n"}
        self.assertIn("29 of them", zenodo.problems(with_files(now | one))[0])
        again = fresh(one)
        self.assertEqual(zenodo.problems(again), [])
        self.assertIn("30 of them", again.text(zenodo.JSON))
        gone = {"claims/planets-new.yaml": one["claims/planets-new.yaml"].replace("possible-error", "withdrawn")}
        self.assertEqual(zenodo.problems(with_files(now | gone)), [])  # it does not stand any more, so it does not count

    def test_a_sentence_that_is_not_true_any_more_stops_everything(self):
        moon = {"claims/worlds-new.yaml": "id: worlds-new\nmodule: worlds\nstatus: candidate\n"}
        with self.assertRaisesRegex(zenodo.Wrong, "Worlds none"):
            zenodo.make(with_files(moon))
        self.assertIn("not so any more", zenodo.problems(with_files(moon | {zenodo.JSON: self.good.text(zenodo.JSON)}))[0])
        star = DISK.text("claims/stars-1986g.yaml") + "\nconfirmed_by:\n  - who: Somebody\n    url: https://example.org\n    date: 2027-01-01\n"
        with self.assertRaisesRegex(zenodo.Wrong, "no photo that we call a candidate"):
            zenodo.make(with_files({"claims/stars-1986g.yaml": star}))
        page = "site/src/scenes/worlds/content.json"
        board = json.loads(DISK.text(page))
        board["hunt"]["searched"] += 1
        with self.assertRaisesRegex(zenodo.Wrong, "scoreboard of Worlds"):
            zenodo.make(with_files({page: json.dumps(board)}))
        with self.assertRaisesRegex(zenodo.Wrong, "no such number"):
            zenodo.make(with_files({zenodo.WORDS[1]: "<p>{nothing_like_this}</p>"}))

    def test_what_is_not_valid(self):
        def why(**change):
            return " ".join(zenodo.invalid(json.dumps({k: v for k, v in (self.body | change).items() if v is not None})))
        self.assertEqual(why(), "")
        for change, word in (({"title": None}, "no title"), ({"notes": ""}, "no notes"), ({"doi": "10.5281/x"}, "should not be there"), ({"description": "<p>open"}, "not closed"),
                             ({"description": "<script>x</script>"}, "not simple"), ({"description": '<a href="http://x.org">x</a>'}, "something else"), ({"description": "<p>{planets}</p>"}, "has no number"),
                             ({"creators": [{"name": "Lucilla, Klauber Johanes", "orcid": "0009-0002-4519-5458"}]}, "ORCID"), ({"creators": [{"name": "Klauber", "orcid": "0009-0002-4519-5457"}]}, "Family, Given"),
                             ({"license": "MIT"}, "license"), ({"keywords": "astronomy"}, "keywords"), ({"keywords": ["Moon", "Moon"]}, "keywords"), ({"title": ["x"]}, "not a text")):
            self.assertIn(word, why(**change))
        self.assertIn("does not open", zenodo.invalid("{")[0])
        self.assertIn("not an object", zenodo.invalid("[]")[0])

    def test_the_release_needs_the_file(self):
        self.assertIn("missing: .zenodo.json", release.problems([n for n in DISK.names if n != ".zenodo.json"], DISK.names, 1))
        self.assertEqual(zenodo.problems(with_files({".zenodo.json": None})), ["missing: .zenodo.json"])


if __name__ == "__main__":
    unittest.main()
