"""python -m unittest discover tools/diary"""

import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import diary
from diary import EU, NASA, OEC, ROOT


def as_we_saw() -> dict[str, dict]:
    """Three small catalogs in which every cell of our findings is still wrong."""
    out = {NASA: {}, EU: {}, OEC: {}}
    for w in diary.watched():
        row = out[w["catalog"]].setdefault(w["name_in_catalog"], {"names": w["name_in_catalog"], "star names": w["name_in_catalog"]})
        row[w["column"]] = w["listed"]
    for r in diary.table(diary.PLANETS / "hunts" / "02-oec-labels.csv"):
        out[OEC].setdefault(r["planet"], {"names": r["planet"]})["mass"] = r["mass"]
    return out


def looked(catalogs, known=()):
    return [(r["planet"], r["outcome"]) for r in diary.look(catalogs, list(known), "2026-12-28")]


class Findings(unittest.TestCase):
    def test_every_possible_error_is_watched_or_says_why_not(self):
        covered = {w["claim"] for w in diary.watched()} | {diary.LABELS} | diary.NOT_WATCHED.keys()
        self.assertEqual(diary.possible_errors() - covered, set(), "add its rows to a table of the hunt, or a reason to NOT_WATCHED")

    def test_a_corrected_or_confirmed_claim_is_still_watched(self):
        for claim, still in (("status: corrected\ncorrected_by:\n", True), ("status: possible-error\nconfirmed_by:\n", True), ("status: withdrawn\n", False)):
            with mock.patch.object(Path, "read_text", return_value=claim):
                self.assertEqual("planets-single-cells" in diary.possible_errors(), still, claim)

    def test_the_wrong_value_never_counts_as_the_right_one(self):
        for w in diary.watched():
            self.assertNotEqual(diary.outcome(w["listed"] + "1", w["listed"], w["right"]), "now as in the paper", w["planet"])

    def test_the_right_value_always_counts_and_a_step_away_from_it_never_does(self):
        for w in diary.watched():
            listed, right = float(w["listed"]), w["right"]
            self.assertEqual(diary.outcome(w["listed"], repr(right), right), "now as in the paper", w["planet"])
            away = repr(listed - (right - listed) / 5)
            self.assertEqual(diary.outcome(w["listed"], away, right), "changed to something else", w["planet"])

    def test_a_tiny_slip_is_fixed_only_by_the_right_number(self):
        c = as_we_saw()
        for now, what in (("4.4247173", "now as in the paper"), ("4.424703", "changed to something else"), ("4.42587", "changed to something else")):
            c[OEC]["TOI-1408 b"]["period"] = now
            found = diary.look(c, [], "2026-12-28")
            self.assertEqual([(r["planet"], r["right"], r["outcome"]) for r in found], [("TOI-1408 b", "4.4247173", what)], now)

    def test_nothing_to_say_while_nothing_changes(self):
        self.assertEqual(looked(as_we_saw()), [])

    def test_the_four_answers_stay_apart(self):
        c = as_we_saw()
        c[EU]["CoRoT-15 b"]["k"] = "7360.0"  # fixed: 7.36 km/s in m/s
        c[EU]["TOI-1444 c"]["mass_sini"] = "0.0371"  # fixed: 11.8 Earths in Jupiters
        c[EU]["TOI-677 b"]["k"] = "0.199"  # another wrong number
        c[EU]["TOI-402 Ab"]["temp_calculated"] = ""
        del c[EU]["K2-309 Ac"]
        c[EU]["BD-14 3065 Ab"]["k"] = "1.2100"  # the same number, written in another way
        c[OEC]["TOI-2445"]["star temperature"] = "3333"
        c[NASA]["TOI-6478 b"]["pl_insol"] = "0.36"
        self.assertCountEqual(looked(c), [
            ("CoRoT-15 b", "now as in the paper"), ("TOI-1444 c", "now as in the paper"), ("TOI-2445 b", "now as in the paper"),
            ("TOI-6478 b", "now as in the paper"), ("TOI-677 b", "changed to something else"), ("TOI-402 Ab", "emptied"),
            ("V1298 Tau c", "not found"),
        ])  # fmt: skip

    def test_what_is_written_down_is_not_said_again_until_it_changes(self):
        c = as_we_saw()
        c[EU]["CoRoT-15 b"]["k"] = "7360.0"
        known = diary.look(c, [], "2026-12-28")
        self.assertEqual(looked(c, known), [])
        c[EU]["CoRoT-15 b"]["k"] = "7361"
        self.assertEqual(looked(c, known), [("CoRoT-15 b", "now as in the paper")])

    def test_a_catalog_that_was_not_read_says_nothing_about_our_findings(self):
        self.assertEqual(looked({}), [])

    def test_the_lost_labels_are_one_slip(self):
        c = as_we_saw()
        ours = [r["planet"] for r in diary.table(diary.PLANETS / "hunts" / "02-oec-labels.csv")]
        for planet in ours[:20]:
            c[OEC][planet]["mass"] = "1.5"  # measured by somebody since then. Not a fix of the labels
        self.assertEqual(looked(c), [])
        for planet in ours[20:200]:
            c[OEC][planet]["mass upperlimit"] = c[OEC][planet]["mass"]
        found = diary.look(c, [], "2026-12-28")
        self.assertEqual([r["claim"] for r in found], [diary.LABELS])
        self.assertEqual(diary.look(c, found, "2026-12-29"), [])

    def test_the_pull_request_shows_the_numbers_and_never_confirms_by_itself(self):
        c = as_we_saw()
        c[EU]["CoRoT-15 b"]["k"] = "7360.0"
        text = diary.pull_request(diary.look(c, [], "2026-12-28"))
        self.assertIn("| `planets-eu-km-per-second` | CoRoT-15 b | k | 7.36 | 7360.0 | 7360 | **now as in the paper** |", text)
        self.assertIn("nobody has checked it yet", text)


class Catalogs(unittest.TestCase):
    def test_only_real_changes_go_into_the_diary(self):
        before = {"a": {"k": "0.50", "e": ""}, "b": {"k": "1"}, "c": {"k": "2", "name": "x"}}
        now = {"a": {"k": "0.5"}, "c": {"k": "2.1", "name": "x"}, "d": {"k": "9"}}
        self.assertEqual(list(diary.changes(before, now)), [("b", "gone", "", "", ""), ("c", "changed", "k", "2", "2.1"), ("d", "new", "", "", "")])

    def test_a_broken_download_is_never_a_change(self):
        rows = {str(i): row for row in [{w["column"]: "1" for w in diary.watched()}] for i in range(9000)}
        self.assertEqual(diary.whole(EU, rows, rows), "")
        self.assertTrue(diary.whole(EU, dict(list(rows.items())[:8400]), rows))  # lost 7% in a day
        self.assertTrue(diary.whole(EU, {}, {}))
        self.assertTrue(diary.whole(EU, {n: {"name": n} for n in rows}, rows))  # another table, without our columns
        page = b"<html><body>Down for maintenance</body></html>"
        for catalog, (_, parse) in diary.SOURCES.items():
            try:
                rows = parse(page)
            except (ValueError, KeyError, TypeError, diary.ET.ParseError):
                continue
            self.assertTrue(diary.whole(catalog, rows, {}), catalog)

    def test_reads_the_open_exoplanet_catalogue(self):
        rows = diary.read_oec(b"""<systems><system><name>X</name><distance>10</distance><star><name>X</name><name>TOI-1</name>
            <temperature errorplus="5">3000</temperature><planet><name>X b</name><name>TOI-1 b</name><list>Confirmed planets</list>
            <mass upperlimit="2"/><radius>0.3</radius><description>words</description><lastupdate>26/12/01</lastupdate></planet></star></system></systems>""")
        self.assertEqual(rows["X b"], {
            "names": "X b|TOI-1 b", "lists": "Confirmed planets", "star names": "X|TOI-1", "mass": "", "mass upperlimit": "2", "radius": "0.3",
            "star temperature": "3000", "star temperature errorplus": "5", "distance": "10",
        })  # fmt: skip
        self.assertEqual(diary.cell(rows, "TOI-1 b", "radius"), "0.3")
        self.assertEqual(diary.cell(rows, "TOI-1", "star temperature"), "3000")
        self.assertIsNone(diary.cell(rows, "TOI-2 b", "radius"))

    def test_the_copy_comes_back_the_same(self):
        rows = {"b, \"x\"": {"k": "1", "e": ""}, "a": {"k": "2", "é": "ã"}}
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            diary.save(Path(folder) / "x.csv", rows)
            self.assertEqual(list(diary.changes(rows, diary.load(Path(folder) / "x.csv"))), [])

    def test_the_workflow_may_only_write_where_it_must(self):
        text = (ROOT / ".github/workflows/catalog-diary.yml").read_text(encoding="utf-8")
        pushes = re.findall(r"push .*", text)
        self.assertEqual(len(pushes), 2)
        self.assertFalse([p for p in pushes if "main" in p])


if __name__ == "__main__":
    unittest.main()
