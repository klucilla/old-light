"""The answer key, with a pretend API: nothing is spent, and nobody is called."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check  # noqa: E402
import key  # noqa: E402
from test_check import Client  # noqa: E402

RULES = {"planets": "modules/planets/hunts/daily-rows.md", "witness": "modules/witness/hunts/daily-night.md"}


def case(project: str, truth: str, n: int, **again) -> dict:
    return {
        "lead": {"id": f"{project}-{n}", "what": {"en": "A number is far from the others.", "pt": "Um número está longe dos outros."}, "numbers": {"listed": 100 + n}, "links": []},
        "again": {"passes": True, "numbers": {"listed": 100 + n}, "data": [{"name": "listed", "value": 100 + n, "unit": "d", "source": "a list"}], "about": [f"Star-{900 + n} b"]} | again,
        "rule": RULES[project], "truth": truth, "who": "outside", "today": n % 2 == 0, "proof": "SECRET-PROOF", "url": "https://example.org/SECRET-URL", "project": project,
    }


def twenty() -> list[dict]:
    out, n = [], 0
    for project, want in key.HOW_MANY.items():
        for truth, many in want.items():
            for _ in range(many):
                n += 1
                out.append(case(project, truth, n))
    return out


def answer(verdict: str) -> tuple:
    reasons = [{"en": "The list explains it.", "pt": "A lista explica.", "quote": '"unit": "d"', "from": "second measure"}] if verdict == "falls" else []
    return "end_turn", json.dumps({"verdict": verdict, "reasons": reasons, "missing": None}), None


class Key(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "key"

    def test_the_cases_are_checked_before_anything_is_spent(self):
        self.assertEqual(key.problems(twenty()), [])
        self.assertTrue(any("the rule wants" in p for p in key.problems(twenty()[1:])))
        for change, why in (({"note": "a possible error of the catalogue"}, "tells the answer"), ({"about": ["TOI-2374"]}, None), ({"about": []}, "no name")):
            bad = key.problems([case("planets", "real", 1, **change), *twenty()[1:]])
            self.assertEqual(any(why in p for p in bad) if why else bad, True if why else [])

    def test_the_answer_of_a_case_never_goes_to_the_models(self):
        client = Client(*[answer("stands")] * 40)
        key.run(client, twenty(), 20, self.out)
        self.assertEqual(len(client.asked), 40)
        for asked in client.asked:
            sent = json.dumps(asked, default=str)
            for secret in ("SECRET", "not real", '"truth"', '"proof"', "outside", '"today"', '\\"today\\"'):
                self.assertNotIn(secret, sent)
        self.assertEqual([k["model"] for k in client.asked[:2]], list(check.MODELS))
        self.assertEqual(client.asked[0]["messages"], client.asked[1]["messages"])  # the second does not see what the first said

    def test_the_count(self):
        cases = twenty()
        both = [answer(v) for c in cases for v in (("falls", "falls") if c["truth"] == "not real" else ("stands", "falls"))]
        results, stopped = key.run(Client(*both), cases, 20, self.out)
        s = key.score(results)
        self.assertEqual(stopped, "")
        self.assertEqual(s["road"], {"real": {"session": 0, "owner": 10, "falls": 0}, "not real": {"session": 0, "owner": 0, "falls": 10}})
        self.assertEqual(s["models"][check.OPUS]["true ones kept"], [10, 10])
        self.assertEqual(s["models"][check.SONNET]["true ones kept"], [0, 10])
        self.assertTrue(s["the bar"]["reached"])
        self.assertAlmostEqual(s["dollars"], 20 * (0.14 + 0.07))
        page = key.table(results, s)
        self.assertIn("kept 10 of 10 true ones", page)
        self.assertIn('would mark:** {"real": {"session": 0, "owner": 5, "falls": 0}, "not real": {"session": 0, "owner": 0, "falls": 5}}', page)
        self.assertFalse(key.score(results[:19])["the bar"]["reached"])

    def test_the_limit_stops_and_keeps_what_was_paid(self):
        results, stopped = key.run(Client(*[answer("stands")] * 40), twenty(), 1.5, self.out)
        self.assertIn("the limit is US$ 1.50", stopped)
        kept = json.loads((self.out / "results.json").read_text("utf8"))
        self.assertEqual(len(kept["results"]), len(results))
        self.assertLessEqual(kept["spent"], 1.5)
        self.assertGreater(len(results), 0)

    def test_a_broken_connection_stops_without_showing_more_than_its_kind(self):
        client = Client()
        client.stream = lambda **k: (_ for _ in ()).throw(ConnectionError("a secret in the text of the error"))
        results, stopped = key.run(client, twenty()[:1], 5, self.out)
        self.assertEqual((results, stopped), ([], "ConnectionError"))
        self.assertNotIn("secret", (self.out / "results.json").read_text("utf8"))

    @unittest.skipUnless(all((check.ROOT / f).exists() for f in key.FILES), "the cases are not here yet")
    def test_the_real_cases(self):
        self.assertEqual(key.problems(key.cases()), [])


if __name__ == "__main__":
    unittest.main()
