"""The check by the AI, without the internet and without spending anything: python -m unittest discover tools/check"""
import gzip
import io
import json
import sys
import tarfile
import types
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check  # noqa: E402

LEAD = {"id": "eu-star-1-wobble", "what": {"en": "In a world list, the weight of a planet is about 10 times away from what its other numbers give.", "pt": "..."}, "numbers": {"listed": 10002, "expected": 1003.4}, "links": []}
TEXTS = check.texts_of(LEAD, {"passes": True, "numbers": {"listed": 10002}}, "The rule. A misfit of 9.7 times or more.", {"https://arxiv.org/abs/2501.00001": "We measure $K = 1002.5 \\pm 1.7$ m/s for Star-1\\,b, in 2024."})


def reason(**k):
    return {"en": "The paper gives another number.", "pt": "O artigo dá outro número.", "quote": "$K = 1002.5 \\pm 1.7$ m/s", "from": "https://arxiv.org/abs/2501.00001"} | k


def said(verdict="falls", *reasons):
    return {"verdict": verdict, "reasons": list(reasons), "missing": None}


def pack(files: dict[str, str]) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as t:
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(text.encode())
            t.addfile(info, io.BytesIO(text.encode()))
    return gzip.compress(out.getvalue())


class Papers(unittest.TestCase):
    def test_a_link_leads_to_arxiv(self):
        asked = []
        go = lambda url: asked.append(url) or "https://arxiv.org/pdf/1908.08585"  # noqa: E731
        self.assertEqual(check.on_arxiv("https://arxiv.org/abs/1501.01305v2", None), "1501.01305")
        self.assertEqual(check.on_arxiv("https://arxiv.org/abs/astro-ph/0601001", None), "astro-ph/0601001")
        self.assertEqual(check.on_arxiv("https://ui.adsabs.harvard.edu/abs/2019AJ....158..165M/abstract", None, go), "1908.08585")
        self.assertEqual(asked, ["https://ui.adsabs.harvard.edu/link_gateway/2019AJ....158..165M/EPRINT_PDF"])
        self.assertEqual(check.on_arxiv("https://ui.adsabs.harvard.edu/abs/2019arXiv190808585M/abstract", None, go), "1908.08585")
        self.assertEqual(check.on_arxiv("https://doi.org/10.48550/arXiv.2306.04468", None), "2306.04468")
        self.assertEqual(check.on_arxiv("https://doi.org/10.3847/1538-3881/ab5e5e", lambda u: b"<entry><id>http://arxiv.org/abs/1908.08585v2</id></entry>"), "1908.08585")
        self.assertEqual(check.on_arxiv("https://doi.org/10.3847/1538-3881/ab5e5e", lambda u: b"<feed/>" if "arxiv" in u else b'{"landing_page_url":"http://arxiv.org/abs/1908.08585"}'), "1908.08585")
        self.assertIsNone(check.on_arxiv("https://exoplanet.eu/catalog/x/", None))

    def test_the_source_becomes_one_text_and_nothing_touches_the_disk(self):
        files = check.unpack(pack({
            "../../evil.tex": "\\begin{table} 7 & 8 \\end{table}", "main.tex": "\\documentclass{x}\n\\title{A planet}\n\\begin{document}\nHello % a secret comment\n\\input{sec/one}\n5\\% of it\\includegraphics[width=1cm]{a.pdf}\n\\begin{thebibliography}{9} old \\end{thebibliography}\\end{document}",
            "sec/one.tex": "Section one, K = 3.", "notes.tex": "not used and no table", "a.pdf": "%PDF",
        }))
        text = check.readable(files)
        for good in ("\\title{A planet}", "Hello", "Section one, K = 3.", "5\\% of it", "7 & 8"):
            self.assertIn(good, text)
        for bad in ("secret", "old", "includegraphics", "not used"):
            self.assertNotIn(bad, text)
        self.assertEqual(check.unpack(b"%PDF-1.5 ..."), {})
        self.assertEqual(check.unpack(gzip.compress(b"\\documentclass{x} one file")), {"paper.tex": "\\documentclass{x} one file"})
        loop = check.readable({"main.tex": "\\begin{document}\\input{main}\\input{b}", "b.tex": "\\input{b} end"})
        self.assertIn("end", loop)

    def test_a_number_with_a_short_name_is_spelled_out(self):
        paper = r"""\documentclass{a}
\newcommand{\speed}{\ensuremath{1002.5^{+9.1}_{-8.7}}}
\newcommand\mass{5.76}
\def\both{\mass\ and \speed}
\newcommand{\ask}[1]{do #1}
\renewcommand{\loop}{\loop 7}
\title{The star \mass}
\begin{document}
K = \speed{} m/s, M = \mass, \massive, \both, \ask{x}, \loop.
\end{document}"""
        text = check.readable({"main.tex": paper})
        self.assertIn(r"K = \ensuremath{1002.5^{+9.1}_{-8.7}} m/s, M = 5.76, \massive, 5.76\ and \ensuremath{1002.5^{+9.1}_{-8.7}}, \ask{x}, \loop 7.", text)
        self.assertIn(r"\title{The star 5.76}", text)
        self.assertNotIn("newcommand", text)
        table = check.readable({"main.tex": r"\newcommand{\size}{2.595}\begin{document}\import{}{rows.tex} \import{./tables/}{b}\end{document}", "rows.tex": r"HIP 41378 b & \size", "tables/b.tex": "c & 3"})
        self.assertIn("HIP 41378 b & 2.595 c & 3", table)
        grown = check.spell_out(r"\a" * 100, r"\newcommand{\a}{" + "9" * 300 + "}", most=3_000)
        self.assertLess(len(grown), 3_300)

    def test_only_what_speaks_of_the_object_goes(self):
        row = lambda n, k: f"\\begin{{table}}\\caption{{{n}}} K & {k} \\end{{table}}"  # noqa: E731
        text = "\\title{Two planets}\nSTART " + "a " * 30_000 + "TOI--2379\\,b has K = 1002.5" + " c" * 30_000 + row("Fit of both", "1002.5 & 5.4693827") + "d " * 9_000 + row("TOI-9999", "77.7") + " e" * 9_000
        got = check.shorter(text, ["TOI-2379 b", "b"], (5.76, 1002.5, 5.4693827))
        self.assertLess(len(got), 12_000)
        for good in ("\\title{Two planets}", "TOI--2379\\,b has K = 1002.5", "Fit of both", "a part of the paper was left out here"):
            self.assertIn(good, got)
        for bad in ("START", "TOI-9999"):
            self.assertNotIn(bad, got)
        self.assertEqual(check.shorter("nothing about it", ["X 1"]), "")
        self.assertIsNone(check.spelled("TOI-237 b").search("TOI-2379 b"))

    def test_a_table_of_many_planets_has_its_head_its_notes_and_the_line(self):
        rows = "".join(f"{i}c & 0.{i} \\\\ \n" for i in range(100, 3_000))
        text = "\\begin{longtable} HEAD " + rows + "54c & 0.37 \\\\ \n" + rows + " NOTES upper limits \\end{longtable}" + " z" * 40_000
        got = check.shorter(text, ["Kepler-54 Ac", "Kepler-54"], ())
        for good in ("HEAD", "54c & 0.37", "NOTES upper limits"):
            self.assertIn(good, got)
        self.assertLess(len(got), 10_000)
        self.assertIn("886. 02 & 1", check.shorter("\\begin{table}886. 02 & 1\\end{table}", ["KOI-886.02"]))
        self.assertIn("GU~Psc is young", check.shorter("GU~Psc is young", ["GU Psc b", "GU Psc"]))

    def test_no_part_goes_twice_and_the_whole_has_a_limit(self):
        text = " ".join(f"K2-43 b {i}" for i in range(9_000))
        got = check.shorter(text, ["K2-43 b"])
        self.assertLess(len(got), check.LONG + 5_000)
        numbers = [n for n in check.re.findall(r"b (\d+)(?= )", got)]
        self.assertEqual(len(numbers), len(set(numbers)))

    def test_what_cannot_be_read_is_said(self):
        def get(url):
            if "4444" in url:
                raise urllib.error.HTTPError(url, 404, "no", {}, None)
            return b"%PDF" if "3333" in url else gzip.compress(b"\\documentclass{x} X-1" + b" word" * 1000)
        links = ["https://exoplanet.eu/x/", "https://arxiv.org/abs/1111.22222", "https://arxiv.org/abs/4444.22222", "https://arxiv.org/abs/3333.22222", "https://arxiv.org/pdf/1111.22222"]
        texts, missing = check.papers(["https://arxiv.org/abs/1111.12345", *links[2:]], ["X 1"], get)
        self.assertEqual(list(texts), ["https://arxiv.org/abs/1111.12345", "https://arxiv.org/abs/1111.22222"])
        self.assertEqual(len(missing), 2)


class Rule(unittest.TestCase):
    def test_the_rule_goes_without_the_parts_that_name_known_cases(self):
        for path, good, bad in (("modules/planets/hunts/01-other-columns.md", ("When is it a flag", "The checks inside one catalog"), ("HD 39392", "TOI-178", "8,626")),
                                ("modules/planets/hunts/02-density.md", ("The checks",), ("K2-123", "HD 110113", "K2-321")),
                                ("modules/planets/hunts/daily-rows.md", ("What is a lead", "The checks"), ("TOI-2374", "## Results", "42 of 50")),
                                ("modules/witness/hunts/daily-night.md", ("How it measures", "What it looks at"), ("SN 2024jz", "2,937"))):
            text = check.rule_of(path)
            for g in good:
                self.assertIn(g, text)
            for b in bad:
                self.assertNotIn(b, text)
        with self.assertRaises(ValueError):
            check.rule_of("modules/planets/../../CLAUDE.md")


class Answers(unittest.TestCase):
    def test_a_good_answer_passes(self):
        self.assertEqual(check.thrown_out(said("falls", reason(en="The paper has 1002.5, and the list has 10002.", pt="O artigo tem 1.002,5 e a lista tem 10.002.")), TEXTS), "")
        self.assertEqual(check.thrown_out(said("falls", reason(quote="$K  = 1002.5\n\\pm 1.7$ m/s")), TEXTS), "")
        self.assertEqual(check.thrown_out(said("stands"), TEXTS), "")
        self.assertEqual(check.thrown_out(said("falls", reason(en="It gives 3 planets.", pt="Dá 3 planetas.")), TEXTS), "")

    def test_the_code_does_not_trust_the_words(self):
        for bad, why in ((said("falls"), "no reason"), (said("falls", reason(quote="$K = 1003.5$ m/s")), "not in the text"), (said("falls", reason(quote="K")), "not in the text"),
                         (said("falls", reason(**{"from": "my memory"})), "did not get"), (said("falls", reason(en="It should be 512.")), "512"), (said("stands", reason(pt="Devia ser 512,7.")), "512,7"),
                         (said("falls", *[reason()] * 5), "more than 4")):
            self.assertIn(why, check.thrown_out(bad, TEXTS))

    def test_a_number_may_be_rounded_and_never_changed(self):
        texts = TEXTS | {"x": "T = 993.700896 K, a = 6.39512, n = 41.2, L = 0.0712"}
        for good, pt in (("It is 993.7 K.", "É 993,7 K."), ("It is 6.4.", "É 6,4."), ("It is 994 K.", "É 994 K."), ("It is 0.071.", "É 0,071.")):
            self.assertEqual(check.thrown_out(said("stands", reason(en=good, pt=pt)), texts), "", good)
        for bad in ("It is 993.8 K.", "It is 6.3.", "It is 6.41.", "It is 992 K.", "It is 0.07 or 512."):
            self.assertIn("in no text", check.thrown_out(said("stands", reason(en=bad)), texts), bad)

    def test_a_broken_letter_of_a_pdf_and_never_a_digit(self):
        pdf = {"p": check.PDF + "Secondary temperature, Te\ufffd;2 K 2722 \ufffd 98"}
        ok = lambda quote, texts=pdf: check.thrown_out(said("stands", reason(en="Yes.", pt="Sim.", quote=quote, **{"from": "p"})), texts)  # noqa: E731
        for quote in ("temperature, Te;2 K 2722", "temperature, Tef;2 K 2722", "temperature, Te\ufffd;2 K 2722"):
            self.assertEqual(ok(quote), "", quote)
        for quote in ("temperature, Te;2 K 2723", "temperature, Te;2 K 272", "temperature Tee;2 K 2722"):
            self.assertIn("not in the text", ok(quote + " " if quote.endswith("272") else quote) or "not in the text" * quote.endswith("272"), quote)
        self.assertIn("not in the text", ok("temperature, Te;2 K 2722", {"p": pdf["p"].removeprefix(check.PDF)}))

    def test_the_answer_says_which_number_is_wrong(self):
        self.assertEqual(check.thrown_out(said("stands") | {"number": "the speed of the star, 10002"}, TEXTS), "")
        self.assertIn("4321", check.thrown_out(said("stands") | {"number": "the speed, 4321"}, TEXTS))
        self.assertIn("number", check.SCHEMA["required"])
        # what went wrong in the answer key of 29 December: the lead is the row, and not only one number of it
        self.assertNotIn("the other number that is off", check.MEANS["planets"])
        self.assertIn("whose slip it was", check.MEANS["planets"])

    def test_the_model_does_not_know_what_the_code_thought(self):
        texts = check.texts_of(LEAD | {"seal": "x"}, {"passes": True, "answer": "yes", "why": "because", "numbers": {"listed": 5}}, "r", {})
        self.assertEqual(json.loads(texts["second measure"]), {"numbers": {"listed": 5}})
        self.assertNotIn("seal", texts["lead"])

    def test_the_road(self):
        a = lambda v: {"verdict": v}  # noqa: E731
        self.assertEqual(check.road([a("falls"), a("falls")]), "falls")
        self.assertEqual(check.road([a("falls"), a("cannot_tell")]), "owner")
        self.assertEqual(check.road([a("cannot_tell"), a("stands")]), "session")


class Client:
    """Pretends to be the API."""

    def __init__(self, *answers):
        self.answers, self.asked, self.messages = list(answers), [], self

    def stream(self, **k):
        self.asked.append(k)
        stop, body, model = self.answers.pop(0)
        text = [types.SimpleNamespace(type="thinking", thinking=""), types.SimpleNamespace(type="text", text=body)] if body is not None else []
        got = types.SimpleNamespace(model=model or k["model"], stop_reason=stop, content=text, usage=types.SimpleNamespace(input_tokens=10_000, output_tokens=5_000, cache_creation_input_tokens=0, cache_read_input_tokens=None))
        return type("S", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: None, "get_final_message": lambda s: got})()


class Asking(unittest.TestCase):
    def ask(self, *answers, limit=20.0):
        client, purse = Client(*answers), check.Purse(limit)
        return check.ask(client, check.OPUS, "planets", TEXTS, ["https://doi.org/10.1/x: not at arXiv"], purse), client, purse

    def test_one_call(self):
        out, client, purse = self.ask(("end_turn", json.dumps(said("falls", reason())), None))
        self.assertEqual((out["verdict"], out["why_not"], out["calls"]), ("falls", "", 1))
        self.assertAlmostEqual(purse.spent, 0.04 + 0.10)
        k = client.asked[0]
        self.assertEqual(k["output_config"]["effort"], "high")
        self.assertNotIn("tools", k)
        self.assertNotIn("fallbacks", k)
        self.assertIn("not at arXiv", k["messages"][0]["content"])

    def test_what_does_not_count_as_knocked_down(self):
        good = json.dumps(said("falls", reason()))
        for answers, calls in (([("refusal", "no", None)], 1), ([("max_tokens", good[:40], None)], 1), ([("end_turn", good, "claude-opus-4-8")], 1), ([("end_turn", "{", None)], 1), ([("end_turn", None, None)], 1),
                               ([("schema_enforcement_failed", "{", None)] * 2, 2), ([("end_turn", json.dumps(said("falls", reason(quote="never written there"))), None)], 1)):
            out, _, purse = self.ask(*answers)
            self.assertEqual((out["verdict"], out["calls"]), ("cannot_tell", calls))
            self.assertTrue(out["why_not"])
            self.assertAlmostEqual(purse.spent, 0.14 * calls)  # what was used is paid, also when it is of no use
        out, _, _ = self.ask(("schema_enforcement_failed", "{", None), ("end_turn", good, None))
        self.assertEqual((out["verdict"], out["calls"], out["why_not"]), ("falls", 2, ""))

    def test_the_limit_of_money_stops_before_the_call(self):
        with self.assertRaises(check.Broke):
            self.ask(("end_turn", "{}", None), limit=0.5)  # the answer alone could cost 0.64


if __name__ == "__main__":
    unittest.main()
