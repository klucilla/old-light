"""python -m unittest discover tools/coverage"""
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import coverage


class Coverage(unittest.TestCase):
    def test_the_page_is_the_one_of_the_tables(self):
        self.assertEqual(coverage.PAGE.read_text("utf8"), coverage.page(), "docs/coverage.md is old: run python tools/coverage/coverage.py")

    def test_every_project_says_what_it_does_not_look_at_and_why(self):
        for project, of in coverage.OF.items():
            x = of(coverage.ROOT)
            self.assertTrue(x["looks"] and x["done"] and x["left"], project)
            for what, why, much in x["not"]:
                self.assertTrue(what and why and much and "|" not in what + why + much, (project, what))

    def test_the_sources(self):
        for project in coverage.OF:
            self.assertTrue([r for r in coverage.sources(project) if r["state"] == "used"], project)
        new = {"source": "APPLAUSE", "state": "used", "since": "2027-01-05", "why": "x"}
        with mock.patch.object(coverage, "sources", lambda p, root: [new] if p == "stars" else []):
            self.assertEqual(coverage.turned_on("2027-01-04"), "Fontes que ligaram nesta semana: APPLAUSE, em Estrelas.")
            self.assertEqual(coverage.turned_on("2027-01-11"), "Fontes que ligaram nesta semana: nenhuma.")

    def test_a_source_that_was_tried(self):
        old = {"source": "APPLAUSE", "state": "tried", "since": "", "why": "O banco deles não respondeu"}
        with mock.patch.object(coverage, "sources", lambda p, root: [old] if p == "stars" else []):
            self.assertIn("| APPLAUSE (tentada): o banco deles não respondeu. |", coverage.page())
            self.assertIn("nenhuma", coverage.turned_on("2027-01-04"))

    def test_no_word_that_the_owner_does_not_use(self):
        for word in ("candidat", "descobert", "\u2014", "luz-"):
            self.assertNotIn(word, coverage.page().lower())

    def queue(self, places=(), nights=()) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name) / "state/witness-search"
        folder.mkdir(parents=True)
        for name, rows in (("places", places), ("nights", nights)):
            (folder / f"{name}.json").write_text(json.dumps([{"night": n, "answer": a} for n, a in rows]), "utf8")
        return Path(tmp.name)

    def test_the_queue_of_witness(self):
        self.assertEqual(coverage.waiting(self.queue([("2026-10-28", "not there")])), "A fila está vazia")
        self.assertEqual(coverage.waiting(self.queue([("2026-10-28", "waiting"), ("2026-10-30", "waiting")])), "Na fila: 2 lugares, desde a noite de 28/10/2026")
        self.assertEqual(coverage.waiting(self.queue([("2026-10-30", "waiting")], [("2026-10-24", "waiting")])), "Na fila: 1 lugar e 1 noite inteira, desde a noite de 24/10/2026")
        self.assertIn("Na fila: 1 lugar, desde a noite de 28/10/2026. Falta: ", coverage.line("witness", self.queue([("2026-10-28", "waiting")])))

    def test_a_table_that_does_not_open_never_stops_the_notice(self):
        said = StringIO()
        with redirect_stderr(said):
            self.assertEqual([coverage.line(p, Path("nowhere"), Path("nowhere")) for p in coverage.OF], [""] * 5)
        self.assertIn("the coverage of planets", said.getvalue())


if __name__ == "__main__":
    unittest.main()
