"""python -m unittest discover tools/outbox"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import outbox


def find(name="stars-x", status="candidate", by=()):
    return {"id": name, "module": name.split("-")[0], "name": "Uma estrela", "status": status, "by": list(by)}


def letter(state="checking", to="Exoplanet.eu", file="modules/stars/drafts/a.md", **more):
    base = {"to": to, "state": state, "claims": ["stars-x"], "file": file, "title": "A message"}
    return {**base, **({"missing": "outra foto", "depends": "luz-3", "waits": "{ en: 'a', pt: 'b' }"} if state == "checking" else {}), **({"sent": "2026-12-27"} if state in outbox.GONE else {}), **more}


class Outbox(unittest.TestCase):
    def test_the_real_one_has_nobody_forgotten_and_is_up_to_date(self):
        known, post = outbox.findings(), outbox.messages()
        self.assertGreater(len(known), 20)
        self.assertEqual(outbox.problems(known, post), [])
        self.assertEqual(outbox.PAGE.read_text("utf8"), outbox.page(known, post), "run python tools/outbox/outbox.py")

    def test_a_finding_that_nobody_hears_about_is_a_problem_unless_it_fell(self):
        self.assertIn("nobody is going to hear", outbox.problems([find()], [])[0])
        self.assertEqual(outbox.problems([find(status="withdrawn")], []), [])

    def test_only_one_message_for_each_place_is_ready_at_a_time(self):
        two = [letter("ready"), letter("ready", file="modules/stars/drafts/b.md")]
        self.assertIn("only one goes out at a time", outbox.problems([find()], two)[0])
        self.assertEqual(outbox.problems([find()], [letter("ready"), letter("ready", to="NASA")]), [])

    def test_a_message_says_what_is_missing_and_the_day_it_went_out(self):
        for wrong in (letter(missing=""), letter(depends=""), letter(waits=""), letter("sent", sent=""), letter(sent="2026-12-27"), letter("lost"), letter(claims=["stars-x", "stars-y"])):
            self.assertEqual(len(outbox.problems([find()], [wrong])), 1, wrong)

    def test_a_message_that_waits_ends_with_who_he_is_and_says_what_each_one_did(self):
        good = "**Text:**\n\nAn AI made this.\n\n" + "  \n".join(outbox.END) + "\n"
        ready = letter("ready", text=good, checked="as fotos")
        self.assertEqual(outbox.problems([find()], [ready]), [])
        for wrong, said in (({"text": good.replace(outbox.END[3], "")}, "four lines"), ({"text": good.replace("An AI", "We")}, "what the AI did"), ({"checked": ""}, "what the owner checked")):
            self.assertIn(said, outbox.ending({**ready, **wrong})[0])
        self.assertIn("published version", outbox.ending({**ready, "claims": []})[0])
        self.assertEqual(outbox.ending({**ready, "claims": [], "text": good + "This is not in the published version yet."}), [])
        self.assertEqual(outbox.ending(letter("checking", text=good)), [], "nobody says what he checked before he does")
        self.assertEqual(outbox.ending(letter("sent", text="the old end")), [], "the ones that went out do not change")
        self.assertEqual(outbox.ending(letter("checking", text="**On hold, and not written.**")), [])

    def test_the_line_says_where_each_place_stands(self):
        rows = {"who": "Exoplanet.eu", "rows": "4", "of": "7"}
        self.assertEqual(outbox.lines(find(by=[rows]), [letter("corrected")]), [("Exoplanet.eu", "enviado em 27/12/2026, ele já corrigiu 4 das 7 linhas do achado", "a correção do resto", "Exoplanet.eu")])
        self.assertEqual(outbox.lines(find(by=[{**rows, "rows": "7"}]), [letter("corrected")])[0][2:], ("nada", "ninguém"))
        self.assertIn("ainda são os antigos", outbox.lines(find(by=[{"who": "Exoplanet.eu"}]), [letter("corrected")])[0][2])
        self.assertEqual(outbox.lines(find(), [letter("sent"), letter()]), [("Exoplanet.eu", "enviado em 27/12/2026, o resto em conferência", "outra foto", "luz-3")])
        self.assertEqual(outbox.lines(find(by=[rows]), [letter("sent", to="NASA")])[0][1], "enviado em 27/12/2026")
        self.assertEqual(outbox.lines(find(), [letter("sent", claims=[], part=["stars-x"])])[0][1:3], ("só uma parte, enviada em 27/12/2026", "a resposta"))

    def test_the_notice_numbers_only_what_is_ready(self):
        self.assertEqual(outbox.notice([find()], [letter(), letter("sent")]), "")
        said = outbox.notice([find()], [letter("ready"), letter("ready", to="NASA"), letter("sent", to="Another")])
        self.assertIn("1. **Exoplanet.eu**", said)
        self.assertIn("2. **NASA**", said)
        self.assertNotIn("Another", said)


if __name__ == "__main__":
    unittest.main()
