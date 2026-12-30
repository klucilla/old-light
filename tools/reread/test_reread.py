"""python -m unittest discover tools/reread   The answers here are planted. Nothing goes to the internet."""
import datetime as dt
import json
import re
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import reread

DAY = dt.date(2027, 1, 4)
CLAIM = reread.standing()["witness-sn-2020xqj"]  # our photo is of 17 October 2020 at 12:28, and the first detection of the claim, of 18 October at 16:35:02


def html(first="2020-10-18 16:35:02", kind="SN II", notes=()) -> str:
    cell = lambda k, v: f'<td class="cell-{k}">{v}</td>'  # noqa: E731
    row = "<tr>" + cell("obsdate", first) + cell("flux", "17.13") + cell("limflux", "") + cell("tel_inst", "Gaia") + cell("filter_name", "G") + cell("remarks", "") + "</tr>"
    return f'<div class="field field-type"><div class="value"><b>{kind}</b></div></div><table>{row}</table>' + "".join(f'<a href="/astronotes/astronote/{n}">' for n in notes)


def page(*a, **k) -> dict:
    return reread.of_page(html(*a, **k))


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
            reread.of_page("<html>Are you a robot?</html>")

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
            out = reread.ask(DAY, file=Path("nowhere"), sleep=lambda s: None)
            self.assertFalse([c for c in get.call_args_list if "wis-tns" in c.args[0]])  # the robot never asks the TNS
            self.assertEqual({x["answer"] for x in out}, {"no"})
            self.assertEqual(len([x for x in out if x["source"] == "TNS"]), 8)
            get.reset_mock()
            with redirect_stderr(StringIO()):
                self.assertEqual(reread.pages(sleep=lambda s: None), {})
            self.assertEqual(get.call_count, 2)  # after two pages without an answer it leaves the site in peace

    def test_the_marker_is_never_said(self):
        secret = 'tns_marker{"tns_id": 1, "type": "user", "name": "somebody"}'
        with mock.patch.dict("os.environ", {"TNS_MARKER": ""}), mock.patch.object(reread, "get") as get:
            self.assertIn("nothing was asked", reread.marker())
            get.assert_not_called()
        with mock.patch.dict("os.environ", {"TNS_MARKER": secret}):
            for answer, said in ((html().encode(), "yes, the page opened"), (b"<html></html>", "no: a page without the table"), (reread.NoAnswer("HTTP 403"), "no: HTTP 403")):
                with mock.patch.object(reread, "get", side_effect=[answer]) as get:
                    self.assertEqual(reread.marker(), said)
                self.assertEqual(get.call_args.kwargs["agent"], secret)

    def test_the_pages_count_for_eight_days(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(reread, "get", side_effect=lambda url, t=0: html("2020-10-16 20:00:00").encode()), mock.patch.object(reread, "stream", side_effect=OSError):
            file = Path(tmp) / "tns.json"
            file.write_text(json.dumps({"day": f"{DAY}", "pages": reread.pages(sleep=lambda s: None)}), "utf8")
            of = lambda day: next(x for x in reread.ask(day, file=file, sleep=lambda s: None) if x["claim"] == "witness-sn-2020xqj")  # noqa: E731
            self.assertEqual([c["id"] for c in of(DAY + dt.timedelta(days=8))["changes"]], ["again-witness-sn-2020xqj-first-2020-10-16-20-00-00"])  # the name that a session decides
            self.assertEqual(of(DAY + dt.timedelta(days=9))["why"], f"not read since {DAY}")

    def test_when_the_network_failed_it_asks_once_more(self):
        row = json.dumps({"VSXObject": {"Name": "SN 1986G", "Discoverer": "Evans", "Epoch": "2446553.5", "VariabilityType": "SN Ia"}}).encode()
        for first, times in ((reread.NetworkFailed("URLError"), 2), (reread.NoAnswer("HTTP 403"), 1)):
            with mock.patch.object(reread, "get", side_effect=[first, row]) as get, mock.patch.object(reread, "standing", return_value={"stars-1986g": ""}):
                out = reread.ask(DAY, sleep=lambda s: None)
            self.assertEqual((out[0]["answer"], get.call_count), ("yes" if times == 2 else "no", times))
        self.assertIsInstance(reread.failed(urllib.error.URLError("no route")), reread.NetworkFailed)
        self.assertNotIsInstance(reread.failed(urllib.error.HTTPError("u", 403, "", {}, None)), reread.NetworkFailed)


if __name__ == "__main__":
    unittest.main()
