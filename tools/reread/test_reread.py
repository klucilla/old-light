"""python -m unittest discover tools/reread   The answers here are planted. Nothing goes to the internet."""
import json
import re
import unittest
from unittest import mock

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import reread

CLAIM = reread.standing()["witness-sn-2020xqj"]  # our photo is of 17 October 2020 at 12:28, and the first detection of the claim, of 18 October at 16:35:02


def page(first="2020-10-18 16:35:02", kind="SN II", notes=()) -> str:
    cell = lambda k, v: f'<td class="cell-{k}">{v}</td>'  # noqa: E731
    row = "<tr>" + cell("obsdate", first) + cell("flux", "17.13") + cell("limflux", "") + cell("tel_inst", "Gaia") + cell("filter_name", "G") + cell("remarks", "") + "</tr>"
    return f'<div class="field field-type"><div class="value"><b>{kind}</b></div></div><table>{row}</table>' + "".join(f'<a href="/astronotes/astronote/{n}">' for n in notes)


def jpl(ra="06:20:42.96", dec="+22 19'15.6\"", east="-2.800E+01", north="1.0") -> dict:
    return {"fields_second": ["Object name", "Astrometric RA (hh:mm:ss)", "Astrometric Dec (dd mm'ss\")", "Dist. from center Norm (\")", "RA rate (\"/h)", "Dec rate (\"/h)"], "data_second_pass": [["(2026 ZZ9)", ra, dec, "0.", east, north]]}


def report(clock: float, ra: str, dec: str) -> str:
    line = f"{'':5}{'P11xyz':<9} {'':0}2020 01 {14 + clock / 24:08.5f} {ra} {dec}"
    return f"{line:<65}22.4 V      I41\n"


class Reread(unittest.TestCase):
    def test_the_same_page_says_nothing(self):
        self.assertEqual(reread.supernova(CLAIM, page(notes=["2020-1"]), {"2020-1"}), [])

    def test_an_older_record_says_if_it_is_older_than_our_photo(self):
        (key, text), = reread.supernova(CLAIM, page("2020-10-17 20:00:00"), set())
        self.assertEqual((key, "mais antiga" in text), ("first-2020-10-17 20:00:00", False))
        (_, text), = reread.supernova(CLAIM, page("2020-10-16 20:00:00"), set())
        self.assertIn("É mais antiga que a nossa foto.", text)

    def test_a_new_type_and_a_note_that_nobody_read(self):
        self.assertEqual([k for k, _ in reread.supernova(CLAIM, page(kind="CV", notes=["2020-1", "2027-5"]), {"2020-1"})], ["type-CV", "note-2027-5"])

    def test_a_page_that_asks_if_we_are_a_person_is_no_answer(self):
        with self.assertRaises(reread.NoAnswer):
            reread.supernova(CLAIM, "<html>Are you a robot?</html>", set())

    def test_every_claim_can_be_read(self):
        """The first detection and our photo have to be in the words of each claim, or the program could not compare."""
        for claim, text in reread.standing().items():
            if claim.startswith("witness-"):
                first = re.search(r"First detection on (\S+ \S+)", text)[1]
                self.assertEqual(reread.supernova(text, page(first), set()), [], claim)

    def test_the_row_of_vsx(self):
        row = {"Name": "SN 1986G", "Discoverer": "Evans", "Epoch": "2446553.5", "VariabilityType": "SN Ia"}
        rows = reread.read()["stars-1986g", "vsx"]
        self.assertEqual(reread.variable({"VSXObject": row}, rows), [])
        self.assertEqual(len(reread.variable({"VSXObject": row | {"Epoch": "2446552.0"}}, rows)), 1)
        with self.assertRaises(reread.NoAnswer):
            reread.variable({"VSXObject": []}, rows)

    def test_an_asteroid_in_the_place_of_the_dot(self):
        self.assertEqual(len(reread.known(jpl())), 1)
        self.assertEqual(reread.known(jpl(ra="06:20:37.84", dec="+22 19'38.3\"", east="-2.822E+01", north="2.956")), [])  # 468213, which was there and is another one
        self.assertEqual(reread.known(jpl(north="2.0E+01")), [])
        with self.assertRaises(reread.NoAnswer):
            reread.known({"message": "busy"})

    def test_a_loose_report_of_that_night(self):
        other = [report(7, "06 20 00.00", "+22 00 00.0")] * 1000
        self.assertEqual(reread.loose(other), [])
        self.assertEqual(reread.loose([*other, report(7, "06 20 42.96", "+22 19 15.6")]), [("mpc-P11xyz", "O MPC agora tem um relato solto dessa noite nesse lugar, do observatório I41.")])
        self.assertEqual(len(reread.loose([*other, report(9, "06 20 38.93", "+22 19 17.6")])), 1)  # two hours later, 56 arcseconds to the west
        with self.assertRaises(reread.NoAnswer):
            reread.loose([])

    def test_a_site_that_is_down_is_never_the_same(self):
        with mock.patch.object(reread, "get", side_effect=reread.NoAnswer("HTTP 403")) as get, mock.patch.object(reread, "stream", side_effect=OSError):
            out = reread.ask(sleep=lambda s: None)
        self.assertEqual({x["answer"] for x in out}, {"no"})
        self.assertEqual(len([x for x in out if x["source"] == "TNS"]), 8)
        self.assertEqual(sum("wis-tns" in c.args[0] for c in get.call_args_list), 2)  # after two pages without an answer it leaves the site in peace

    def test_what_changed_has_a_name_that_a_session_can_decide(self):
        with mock.patch.object(reread, "get", return_value=page("2020-10-16 20:00:00").encode()):
            out = reread.ask(only=["witness-sn-2020xqj"], sleep=lambda s: None)
        self.assertEqual([c["id"] for c in out[0]["changes"]], ["again-witness-sn-2020xqj-first-2020-10-16-20-00-00"])
        json.dumps(out)


if __name__ == "__main__":
    unittest.main()
