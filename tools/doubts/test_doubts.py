import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import doubts  # noqa: E402

CARD = {"question": {"en": "Is it there?", "pt": "Está ali?"}, "claims": ["stars-x"]}
KNOWN = {"a": CARD, "b": CARD}


class Doubts(unittest.TestCase):
    def test_a_new_one_opens_an_issue_and_the_same_numbers_stay_quiet(self):
        said = {"findings/a": {"flaw": 2, "published": 1, "links": ["https://doi.org/1"]}, "stars/a": {"liked": 9}, "findings/gone": {"flaw": 1}}
        [one] = doubts.plan(said, [], KNOWN)
        self.assertEqual((one["name"], one["number"]), ("a", None))
        self.assertIn("| It's a flaw in the photo | 2 | 2 |", one["body"])
        self.assertNotIn("something else", one["body"])
        issue = {"number": 7, "body": one["body"]}
        self.assertEqual(doubts.plan(said, [issue], KNOWN), [])
        said["findings/a"]["flaw"] = 3
        [more] = doubts.plan(said, [issue], KNOWN)
        self.assertEqual(more["number"], 7)
        self.assertIn("| It's a flaw in the photo | 3 | 1 |", more["body"])
        self.assertIn("| Somebody had already published it | 1 |  |", more["body"])

    def test_a_number_in_a_list_has_its_own_reason(self):
        [one] = doubts.plan({"findings/a": {"other": 1}}, [], {"a": {**CARD, "drawn": True}})
        self.assertIn("| The number in the list is right | 1 | 1 |", one["body"])
        self.assertNotIn("in that place", one["body"])

    def test_a_link_cannot_write_in_the_issue(self):
        said = {"findings/a": {"published": 3, "links": ["https://doi.org/`x", "https://doi.org/a b", "https://doi.org/<!--"], "other links": 2}}
        [one] = doubts.plan(said, [], KNOWN)
        self.assertNotIn("doi.org", one["body"])
        self.assertIn("2 more to places that we do not know", one["body"])

    def test_every_finding_of_the_page_can_be_doubted(self):
        real = doubts.cards()
        self.assertTrue(real)
        self.assertEqual(len(doubts.plan({f"findings/{n}": {"other": 1} for n in real}, [], real)), len(real))


if __name__ == "__main__":
    unittest.main()
