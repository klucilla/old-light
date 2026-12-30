"""The robot against planted collectors: a good one, a dead source, a forbidden word, a heavy photo, a flat photo."""
import contextlib
import datetime as dt
import io
import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import night  # noqa: E402
import opens  # noqa: E402
import robot  # noqa: E402

DAY = "2026-12-29"
NOON = dt.datetime(2026, 12, 29, 12, 5, tzinfo=dt.UTC)
NIGHT = NOON.replace(hour=21)
TWO = lambda en, pt: {"en": en, "pt": pt}  # noqa: E731


def photo(path: Path, seed: int, size=(600, 400), flat=False, quality=60):
    dice = random.Random(seed)
    im = Image.new("RGB", (12, 8), (90, 90, 90))
    if not flat:
        im.putdata([tuple(dice.randrange(256) for _ in range(3)) for _ in range(96)])
    if quality == 100:
        im = Image.frombytes("RGB", size, dice.randbytes(size[0] * size[1] * 3))
    im.resize(size).save(path, "WEBP", quality=quality)


def story(folder: Path, seed=1, day: str | None = DAY, **change) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    dates = ("2009-11", "2021-02-18", "2026-12-28")
    for i, when in enumerate(("before", "after", "now")):
        photo(folder / f"{when}.webp", seed * 10 + i if when == "now" else i)
    s = {
        "day": day, "label": "story",
        "photos": [{"when": w, "file": f"{w}.webp", "date": d, "phrase": TWO("Nobody was here.", "Ninguém estava aqui."), "alt": TWO("A crater", "Uma cratera"),
                    "source": {"name": "NASA", "url": "https://mars.nasa.gov/", "credit": "NASA/JPL-Caltech"}} for w, d in zip(("before", "after", "now"), dates)],
        "question": TWO("What is behind that hill?", "O que tem atrás daquele morro?"), "how": [TWO("The robot takes photos every day.", "O robô tira fotos todo dia.")],
    }
    for path, value in change.items():
        at, keys = s, path.split("__")
        for k in keys[:-1]:
            at = at[int(k) if k.isdigit() else k]
        at[keys[-1]] = value
    (folder / "story.json").write_text(json.dumps(s), encoding="utf-8")
    return folder


class OneStory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "s"
        self.addCleanup(self.tmp.cleanup)

    def refused(self, why: str, **change):
        with self.assertRaisesRegex(robot.Refused, why):
            robot.check(story(self.dir, **change), DAY)

    def test_a_good_one_passes(self):
        s = robot.check(story(self.dir), DAY)
        self.assertRegex(s["photos"][0]["file"], r"^[0-9a-f]{16}\.webp$")
        self.assertEqual((s["photos"][0]["w"], s["photos"][0]["h"]), (600, 400))

    def test_words_the_robot_may_not_write(self):
        self.refused("may not write", question=TWO("Is this candidate real?", "Este é real?"))
        self.refused("may not write", how=[TWO("ok", "Um possível erro nosso.")])
        self.refused("may not write", photos__2__alt=TWO("ok", "Uma foto \u2014 de hoje"))

    def test_a_finding_needs_an_open_file_in_claims(self):
        self.refused("there is no claims", claim="planets-nothing-here")
        self.refused("is not a file", claim="../README")
        name = next(f.stem for f in (robot.ROOT / "claims").glob("planets-*.yaml") if "status: possible-error" in f.read_text(encoding="utf-8"))
        self.assertEqual(robot.check(story(self.dir, claim=name, how=[TWO("A possible error.", "Um possível erro.")]), DAY)["seal"], "possible-error")

    def test_corrected_needs_a_catalog_that_corrected_rows(self):
        files = {"open": "status: possible-error\n", "note": "status: possible-error\nconfirmed_by:\n  - who: A\n    url: b\ncould_be_wrong:\n  - 'rows: 3'\n",
                 "fixed": "status: possible-error\nconfirmed_by:\n  - who: A\n    url: b\n  - who: A\n    rows: 4\n    of: 7\n"}
        (self.dir / "claims").mkdir(parents=True)
        for name, text in files.items():
            (self.dir / "claims" / f"{name}.yaml").write_text(text, encoding="utf-8")
        with mock.patch.object(robot, "ROOT", self.dir):
            self.assertEqual([robot.claim_status(n) for n in files], ["possible-error"] * 3)
            self.assertEqual(robot.corrected("fixed"), "corrected")
            for name in ("open", "note"):
                with self.assertRaisesRegex(robot.Refused, "names no catalog"):
                    robot.corrected(name)

    def test_dates(self):
        self.refused("go back", photos__1__date="2008")
        self.refused("does not exist", photos__0__date="2009-13")
        self.refused("days old", photos__2__date="2026-10-01")
        self.refused("exact day", photos__2__date="2026-12")
        self.refused("today is", day="2026-12-28")

    def test_photos(self):
        story(self.dir)
        for size, look, why in (((600, 400), {"flat": True}, "flat"), ((1000, 900), {"quality": 100}, "limit"), ((200, 300), {}, "by 300")):
            photo(self.dir / "now.webp", 5, size, **look)
            with self.assertRaisesRegex(robot.Refused, why):
                robot.check(self.dir, DAY)
        Image.new("RGB", (600, 400)).save(self.dir / "now.webp", "PNG")
        with self.assertRaisesRegex(robot.Refused, "WebP"):
            robot.check(self.dir, DAY)
        (self.dir / "now.webp").unlink()
        with self.assertRaisesRegex(robot.Refused, "missing"):
            robot.check(self.dir, DAY)

    def test_the_rest(self):
        self.refused("two languages", question={"en": "What?"})
        self.refused("does not ask", question=TWO("Look.", "Olhe."))
        self.refused("letters", photos__0__phrase=TWO("a" * 91, "b"))
        self.refused("credit", photos__0__source={"name": "NASA", "url": "https://nasa.gov"})
        self.refused("file name", photos__0__file="../../secret.webp")
        self.refused("three", photos=[])
        self.refused("cover", cover="best")


class TheShelves(unittest.TestCase):
    """The real ones, in `modules/<project>/daily/archive/`: nobody may meet the same photo or the same question twice."""

    def test_nothing_is_there_twice(self):
        for project, found in robot.stock().items():
            self.assertEqual(found["again"], [], project)

    def test_a_repeat_is_seen(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(robot, "ROOT", Path(tmp)):
            at = lambda name: Path(tmp) / "modules" / "stars" / "daily" / "archive" / name  # noqa: E731
            for i, name in enumerate(("a", "b", "c", "d")):
                story(at(name), seed=1, day=None, question=TWO(f"What is this, {i}?", f"O que é isto, {i}?"))
                for n, when in enumerate(("before", "after", "now")):
                    photo(at(name) / f"{when}.webp", i * 10 + n)
            photo(at("b") / "now.webp", 1, quality=40)  # the photo of the middle of "a", saved again
            told = json.loads((at("c") / "story.json").read_text(encoding="utf-8"))
            told["question"]["pt"] = "O que é isto, 0?"
            (at("c") / "story.json").write_text(json.dumps(told), encoding="utf-8")
            found = robot.stock()["stars"]
            self.assertEqual(found["ready"], ["a", "d"])
            self.assertIn("stars/b, now looks like stars/a, after", found["again"][0])
            self.assertIn("stars/c asks the same as stars/a", found["again"][1])


    def test_two_skies_that_go_from_dark_to_light_are_two_photos(self):
        with tempfile.TemporaryDirectory() as tmp:
            looks = []
            for name, colour in (("saturn", (90, 90, 90)), ("mars", (230, 170, 90))):
                sky = Image.new("RGB", (900, 600))
                sky.putdata([tuple(v * x // 900 for v in colour) for _ in range(600) for x in range(900)])
                sky.save(Path(tmp) / f"{name}.webp", quality=80)
                sky.save(Path(tmp) / f"{name}-again.webp", quality=30)
                looks += [robot.look(Path(tmp) / f"{name}.webp"), robot.look(Path(tmp) / f"{name}-again.webp")]
            self.assertTrue(robot.alike(looks[0], looks[1]) and robot.alike(looks[2], looks[3]))
            self.assertFalse(robot.alike(looks[0], looks[2]))


class OneDay(unittest.TestCase):
    """A whole day with five planted projects, in a folder that stands for the repository."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state, self.photos = self.root / "state", self.root / "photos"
        self.state.mkdir()
        for p in robot.PROJECTS:
            (self.root / "modules" / p / p).mkdir(parents=True)
        (self.root / "claims").mkdir()
        self.collector("worlds", "counter = state / 'n.txt'; n = int(counter.read_text()) + 1 if counter.exists() else 1; counter.write_text(str(n)); ready()")
        self.collector("planets", "(state / 'half.txt').write_text('x'); sys.exit('The archive answered 503')")
        self.collector("stars", "(state / 'seen.csv').write_text('a'); sys.exit(3)")
        self.collector("witness", "ready(); s = json.loads((out / 'story.json').read_text()); s['question']['en'] = 'A new candidate?'; (out / 'story.json').write_text(json.dumps(s))")
        self.night = {"night": f"{night.newest(NOON)}", "camera": "ZTF", "photos": 2, "windows": [[[0, 0], [0.1, 0], [0.1, 0.1], [0, 0.1]]], "shots": [[120, 0], [180, 0]],
                      "later": [{"name": "SN2026abc", "type": "SN Ia", "at": [0.05, 0.05], "days": 6}, {"name": "AT2026aowe", "type": "SN II", "at": [0.02, 0.05], "days": 9}]}
        self.collector("night", f"(out / 'night.json').write_text({json.dumps(json.dumps(self.night))})")
        for p in robot.PROJECTS:
            scenes = self.root / "site/src/scenes" / p
            (scenes / "examples").mkdir(parents=True)
            (scenes / "content.json").write_text(json.dumps({"examples": ["mira"] if p == "stars" else []}), encoding="utf-8")
        (self.root / "site/src/scenes/stars/examples/mira.json").write_text(json.dumps({"phrase": TWO("Who is out?", "Quem saiu?"), "idea": "star-that-fades"}), encoding="utf-8")
        for patch in (mock.patch.object(robot, "ROOT", self.root), mock.patch.object(opens, "ROOT", self.root), mock.patch.object(robot, "command", self.command)):
            patch.start()
            self.addCleanup(patch.stop)

    def collector(self, project: str, body: str):
        code = f"""import json, shutil, sys
from pathlib import Path
day, state, out = sys.argv[2], Path(sys.argv[4]), Path(sys.argv[6])
def ready():
    shutil.copytree({str(self.root / 'ready')!r}, out, dirs_exist_ok=True)
    s = json.loads((out / 'story.json').read_text()); s['day'] = day; (out / 'story.json').write_text(json.dumps(s))
{body}
"""
        file = self.root / "modules" / project / project / "daily.py"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(code, encoding="utf-8")

    def command(self, project, day, state, out, beside=None):
        return [sys.executable, str(self.root / "modules" / project / project / "daily.py"), "--day", day, "--state", str(state), "--out", str(out)]

    def slot(self, now: dt.datetime, seed=1) -> dict:
        story(self.root / "ready", seed=seed, photos__2__date=f"{now:%Y-%m-%d}")
        results = Path(tempfile.mkdtemp(dir=self.root))
        for p in robot.plan(self.state, now)["projects"]:
            robot.collect(p, self.state, results / p, now)
        return robot.publish(self.state, results, self.photos, now)

    def kinds(self, day=DAY) -> dict:
        return {f.stem: json.loads(f.read_text(encoding="utf-8"))["kind"] for f in self.state.glob(f"stories/{day}/*.json")}

    def test_one_dead_source_does_not_stop_the_others(self):
        report = self.slot(NOON)
        self.assertEqual(self.kinds(), {"worlds": "new"})
        self.assertIn("503", report["planets"])
        self.assertIn("may not write", report["witness"])
        self.assertEqual(report["stars"], "nothing new yet")
        self.assertEqual(len(list(self.photos.glob("*.webp"))), 3)

    def test_what_a_failed_try_leaves_behind(self):
        self.slot(NOON)
        self.assertFalse((self.state / "state" / "planets").exists())  # it broke in the middle
        self.assertTrue((self.state / "state" / "stars" / "seen.csv").exists())  # it worked, with nothing new
        index = json.loads((self.state / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["last"], "2026-12-29T12:05Z")
        self.assertIsNone(index["projects"]["planets"]["read"])

    def test_the_second_try_only_asks_who_owes(self):
        self.slot(NOON)
        self.assertEqual(robot.plan(self.state, NOON)["projects"], ["planets", "witness", "stars"])
        self.assertEqual(robot.plan(self.state, NOON.replace(hour=14))["projects"], ["planets", "witness", "stars", "night"])  # one more night has opened
        self.slot(NOON.replace(hour=15))
        self.assertEqual((self.state / "state" / "worlds" / "n.txt").read_text(), "1")
        self.assertEqual(robot.plan(self.state, NOON.replace(hour=3)), {"projects": [], "searches": [], "alone": [], "publish": False})

    def test_a_project_that_told_is_asked_again_after_some_hours(self):
        self.slot(NOON)
        first = robot.kept(self.state, DAY, "worlds").read_text(encoding="utf-8")
        self.assertNotIn("worlds", robot.plan(self.state, NOON.replace(hour=16))["projects"])
        report = self.slot(NOON.replace(hour=18))
        self.assertEqual(report["worlds"], "nothing new yet")
        index = json.loads((self.state / "index.json").read_text(encoding="utf-8"))
        self.assertEqual((index["last"], index["projects"]["worlds"]["problem"]), ("2026-12-29T18:05Z", None))
        self.assertEqual(self.slot(NOON.replace(hour=23), seed=2)["worlds"], "one more, for tomorrow")
        self.assertEqual(robot.kept(self.state, DAY, "worlds").read_text(encoding="utf-8"), first)
        self.assertEqual((self.state / "state" / "worlds" / "n.txt").read_text(), "1")  # tomorrow it is still new
        self.assertEqual(self.slot(NOON + dt.timedelta(days=1), seed=2)["worlds"], "new")

    def test_news_take_the_place_of_the_archive(self):
        story(self.root / "modules" / "asteroids" / "daily" / "archive" / "a", day=None, seed=9)
        self.slot(NIGHT.replace(hour=17))
        self.slot(NIGHT.replace(hour=20))
        self.assertEqual(self.kinds()["asteroids"], "archive")
        self.collector("asteroids", "ready()")
        self.slot(NIGHT.replace(hour=23), seed=7)
        self.assertEqual(self.kinds()["asteroids"], "new")

    def test_the_archive_tells_what_opens_the_page(self):
        for name in ("a", "b", "c"):
            story(self.root / "modules" / "stars" / "daily" / "archive" / name, day=None, seed=ord(name))
        (self.state / "opens.json").write_text(json.dumps({"stars": {f"{NIGHT:%Y-%m-%d}": "archive/c"}}))
        self.slot(NIGHT)
        self.assertEqual(json.loads(robot.kept(self.state, f"{NIGHT:%Y-%m-%d}", "stars").read_text(encoding="utf-8"))["name"], "c")

    def test_the_same_photo_is_not_news_twice(self):
        self.slot(NOON)
        tomorrow = NOON + dt.timedelta(days=1)
        self.assertIn("already shown", self.slot(tomorrow)["worlds"])
        self.assertEqual(self.slot(tomorrow, seed=2)["worlds"], "new")
        self.assertEqual((self.state / "state" / "worlds" / "n.txt").read_text(), "2")  # the refused try did not count

    def test_the_archive_only_fills_the_end_of_the_day(self):
        for name in ("a", "b"):
            story(self.root / "modules" / "stars" / "daily" / "archive" / name, day=None, seed=ord(name))
        self.slot(NOON)
        self.assertNotIn("stars", self.kinds())
        names = []
        for i in range(3):
            now = NIGHT + dt.timedelta(days=i)
            self.slot(now, seed=i + 5)
            s = json.loads(robot.kept(self.state, f"{now:%Y-%m-%d}", "stars").read_text(encoding="utf-8"))
            names.append((s["kind"], s["name"]))
        self.assertEqual({kind for kind, _ in names}, {"archive"})
        self.assertEqual({name for _, name in names[:2]}, {"a", "b"})  # both, and then it starts again

    def test_the_site_gets_what_opens(self):
        self.slot(NOON)
        self.slot(NOON + dt.timedelta(days=1), seed=2)
        gone = json.loads(robot.kept(self.state, DAY, "worlds").read_text(encoding="utf-8"))["photos"][2]["file"]
        (self.photos / gone).unlink()
        (self.state / "stories" / DAY / "stars.json").write_text("{ broken")
        out = self.root / "public"
        self.assertEqual(robot.for_site(self.state, self.photos, out, NOON + dt.timedelta(days=1)), 2)
        index = json.loads((out / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["days"], ["2026-12-30", DAY])
        self.assertEqual(index["news"], {"worlds": "2026-12-30"})
        day = json.loads((out / f"{DAY}.json").read_text(encoding="utf-8"))
        self.assertEqual([p.get("gone", False) for p in day["stories"][0]["photos"]], [False, False, True])
        self.assertEqual(robot.for_site(self.root / "nowhere", self.photos, out, NOON), 0)
        self.assertFalse((out / "index.json").exists())

    def test_the_deck_of_a_project(self):
        for name in ("a", "b"):
            story(self.root / "modules" / "stars" / "daily" / "archive" / name, day=None, seed=ord(name), question=TWO(f"What is {name}?", f"O que é {name}?"))
        self.slot(NOON)
        later = NOON + dt.timedelta(days=1)
        self.slot(later, seed=2)
        out = self.root / "public"
        robot.for_site(self.state, self.photos, out, later)
        stars, worlds = (json.loads((out / "deck" / f"{p}.json").read_text(encoding="utf-8")) for p in ("stars", "worlds"))
        self.assertEqual(sorted(stars["order"]), ["archive/a", "archive/b", "example/mira"])
        self.assertEqual(stars["opens"], load_opens := {d: n for d, n in robot.load(self.state / "opens.json", {})["stars"].items() if d >= DAY})
        self.assertEqual(sorted(load_opens), [DAY, "2026-12-30", "2026-12-31"])
        self.assertEqual(list(stars["stories"]["example/mira"]), ["key", "share"])
        self.assertIsNone(stars["stories"]["example/mira"]["share"])  # nobody has taken its picture: its link shows the one of the site
        for lang in ("en", "pt") if robot.share.FONTS.is_dir() else ():  # the robot of the day has no fonts, and draws no picture
            with Image.open(out / "share" / f"{stars['stories']['archive/a']['share']}.{lang}.jpg") as im:
                self.assertEqual((im.size, im.format), ((1200, 630), "JPEG"))
        for p in stars["stories"]["archive/a"]["photos"]:
            self.assertTrue((out / "photos" / p["file"]).is_file())
        self.assertEqual(worlds["order"], ["day/2026-12-30"])  # the same question on two days is one story, the newest
        self.assertEqual(worlds["opens"], {})  # what the robot finds is told on its day, and does not open the page again
        month = robot.deck(self.state, self.photos, out, "worlds", "2027-02-05", robot.share.Pictures(out / "share"))
        self.assertEqual(month["order"], [])

    def test_the_calendar_turns_the_day_even_with_nothing_to_collect(self):
        story(self.root / "modules" / "stars" / "daily" / "archive" / "a", day=None, seed=3)
        self.slot(NOON)
        early = (NOON + dt.timedelta(days=1)).replace(hour=2)  # still the same day in Brasília
        self.assertEqual(robot.plan(self.state, early), {"projects": [], "searches": [], "alone": [], "publish": False})
        story(self.root / "modules" / "stars" / "daily" / "archive" / "b", day=None, seed=4)
        self.assertEqual(robot.plan(self.state, early), {"projects": [], "searches": [], "alone": [], "publish": True})
        with mock.patch.object(opens, "calendar", side_effect=ValueError):
            self.assertEqual(robot.plan(self.state, early), {"projects": [], "searches": [], "alone": [], "publish": False})

    def test_the_night(self):
        self.assertEqual(self.slot(NIGHT - dt.timedelta(days=1))["night"], "new")
        self.slot(NOON, seed=2)
        out = self.root / "public"
        robot.for_site(self.state, self.photos, out, NOON)
        self.assertIsNone(json.loads((out / f"{DAY}.json").read_text(encoding="utf-8"))["night"])  # at noon the night of the 30th is not whole yet
        shown = json.loads((out / "2026-12-28.json").read_text(encoding="utf-8"))["night"]  # a night is on the day it opened
        self.assertEqual((shown["night"], shown["opened"]), ("2026-10-29", "2026-12-28"))
        folder = self.root / "bad"
        folder.mkdir()
        for change, why in (({"night": "2026-10-31"}, "not open yet"), ({"shots": [[180, 0], [120, 0]]}, "order"), ({"shots": [[120, 0], [180, 1]]}, "order"),
                            ({"windows": [[[0, 0], [9, 0], [0, 0], [0, 0]]]}, "four places"), ({"later": [{"name": "SN2026abc<script>", "type": "SN Ia", "at": [0, 0], "days": 2}]}, "the name"),
                            ({"extra": 1}, "other fields")):
            (folder / "night.json").write_text(json.dumps(self.night | change), encoding="utf-8")
            with self.assertRaisesRegex(robot.Refused, why):
                robot.check_night(folder, NOON)

    def test_a_collector_may_search_too_and_a_bad_search_does_not_hold_the_story(self):
        (self.root / "modules/worlds/hunts").mkdir()
        (self.root / "modules/worlds/hunts/daily-x.md").write_text("The rule", encoding="utf-8")
        found = {"looked": 4, "of": TWO("pairs", "pares"), "rule": "modules/worlds/hunts/daily-x.md", "leads": []}
        self.collector("worlds", f"ready(); (state / 'n.txt').write_text('1'); (out / 'search.json').write_text({json.dumps(json.dumps(found))})")
        self.collector("stars", f"(out / 'search.json').write_text({json.dumps(json.dumps({**found, 'rule': 'none'}))}); (state / 'n.txt').write_text('1'); sys.exit(3)")
        report = self.slot(NOON)
        self.assertEqual(report["worlds"], "new; looked at 4 pairs, 0 leads")
        self.assertIn("there is no rule", report["stars"])
        self.assertTrue((self.state / "state/worlds/n.txt").is_file())
        self.assertTrue((self.state / "state/stars/n.txt").is_file())  # or its story would be told again

    def test_a_result_that_comes_alone_has_no_folder(self):
        story(self.root / "ready", photos__2__date=DAY)
        alone = self.root / "alone"
        robot.collect("worlds", self.state, alone, NOON)
        self.assertEqual(robot.publish(self.state, alone, self.photos, NOON), {"worlds": "new"})

    def test_the_photos_are_one_commit_and_the_oldest_leave_first(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.root / "repo"), *a], check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
        (self.root / "repo").mkdir()
        git("init", "-q")
        git("config", "user.name", "t")
        git("config", "user.email", "t@t")
        self.slot(NOON)
        first = robot.rewrite_photos(self.state, self.photos, self.root / "repo", None)
        for f in self.photos.glob("*"):
            f.unlink()
        self.slot(NOON + dt.timedelta(days=1), seed=2)
        second = robot.rewrite_photos(self.state, self.photos, self.root / "repo", first)
        self.assertEqual(len(git("ls-tree", second).splitlines()), 4)  # before and after are the same photos: kept once
        self.assertEqual(git("rev-list", "--count", second), "1")
        last_day = sum(p["bytes"] for p in json.loads(robot.kept(self.state, "2026-12-30", "worlds").read_text(encoding="utf-8"))["photos"])
        with mock.patch.object(robot, "SHELF", last_day):
            third = robot.rewrite_photos(self.state, self.photos, self.root / "repo", second)
        self.assertEqual(len(git("ls-tree", third).splitlines()), 3)


class TheSearch(unittest.TestCase):
    """The search of each day, in a folder that stands for the repository."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = self.root / "state"
        self.state.mkdir()
        for p in ("planets", "stars"):
            (self.root / "modules" / p / "hunts").mkdir(parents=True)
            (self.root / "modules" / p / "hunts" / "daily-x.md").write_text("The rule", encoding="utf-8")
        for patch in (mock.patch.object(robot, "ROOT", self.root), mock.patch.object(opens, "ROOT", self.root)):
            patch.start()
            self.addCleanup(patch.stop)

    def found(self, project="planets", looked=200, leads=("a-1",), **change) -> dict:
        lead = lambda name: {"id": name, "what": TWO("A number that does not fit.", "Um número que não combina."), "numbers": {"listed": 1.5, "paper": 0.15}, "links": ["https://arxiv.org/abs/2409.01239"]}  # noqa: E731
        return {"looked": looked, "of": TWO("rows", "linhas"), "rule": f"modules/{project}/hunts/daily-x.md", "leads": [lead(n) for n in leads], **change}

    def result(self, found, project="planets", code=0, said="", name=None) -> Path:
        results = Path(tempfile.mkdtemp(dir=self.root))
        folder = results / "one"
        (folder / "out").mkdir(parents=True)
        (folder / "state").mkdir()
        (folder / "state" / "seen.csv").write_text("a", encoding="utf-8")
        if found is not None:
            (folder / "out" / "search.json").write_text(json.dumps(found), encoding="utf-8")
        robot.save(folder / "result.json", {"project": name or project + robot.SEARCH, "day": DAY, "code": code, "said": said, "at": f"{NOON:%Y-%m-%dT%H:%MZ}"})
        return results

    def refused(self, why: str, found: dict):
        file = self.root / "s.json"
        file.write_text(json.dumps(found), encoding="utf-8")
        with self.assertRaisesRegex(robot.Refused, why):
            robot.check_search(file, "planets")

    def test_a_search_is_kept_with_its_tables_and_told_once(self):
        self.assertEqual(robot.keep(self.state, self.result(self.found()), NOON), {"planets-search": "looked at 200 rows, 1 leads"})
        self.assertTrue((self.state / "state" / "planets-search" / "seen.csv").is_file())
        notice = robot.leads(self.state)
        self.assertIn("not checked yet", notice)
        self.assertIn("| listed | 1.5 |", notice)
        self.assertEqual(robot.leads(self.state, told=True), notice)  # if the notice does not go out, it is tried again
        self.assertEqual(robot.leads(self.state), "")

    def test_the_same_lead_does_not_come_back(self):
        robot.save(robot.search_file(self.state, "2026-12-20", "planets"), {**self.found(), "project": "planets", "day": "2026-12-20"})
        robot.keep(self.state, self.result(self.found(leads=("a-1", "b-2"))), NOON)
        self.assertEqual([x["id"] for x in robot.load(robot.search_file(self.state, DAY, "planets"), {})["leads"]], ["b-2"])

    def test_two_searches_of_one_day_add_up(self):
        robot.keep(self.state, self.result(self.found(looked=5, leads=())), NOON)
        robot.keep(self.state, self.result(self.found(looked=7)), NOON)
        day = robot.load(robot.search_file(self.state, DAY, "planets"), {})
        self.assertEqual((day["looked"], len(day["leads"])), (12, 1))

    def test_the_same_data_do_not_count_twice(self):
        robot.keep(self.state, self.result(self.found(data="2026-10-30")), NOON)
        self.assertIn("already searched", robot.keep(self.state, self.result(self.found(data="2026-10-30")), NOON)["planets-search"])
        robot.keep(self.state, self.result(self.found(looked=3, leads=(), data="2026-10-31")), NOON)
        self.assertEqual(robot.load(robot.search_file(self.state, DAY, "planets"), {})["looked"], 203)

    def again(self, answer: dict, run=None, **result) -> dict[str, dict]:
        """`robot.py again` with a program that leaves these second measures, by the name of the lead. A text is what it says when it fails."""
        def program(command, **k):
            lead, out = command[command.index("--again") + 1], Path(command[command.index("--out") + 1])
            self.ran.append((command[command.index("-m") + 1], lead, (Path(command[command.index("--state") + 1]) / "seen.csv").is_file()))
            said = answer.get(lead)
            if isinstance(said, dict):
                (out / "again.json").write_text(json.dumps({"id": lead, **said}), encoding="utf-8")
                return subprocess.CompletedProcess(command, 0, "fine", "")
            if said is None:
                raise subprocess.TimeoutExpired(command, k["timeout"])
            return subprocess.CompletedProcess(command, 1, said, "")

        self.ran = []
        with mock.patch.object(robot.subprocess, "run", program):
            return robot.second(result.pop("name", "planets-search"), self.state, result.pop("folder"), NOON)

    def test_each_lead_is_measured_again_on_the_same_day(self):
        (self.root / "modules/planets/planets").mkdir()
        (self.root / "modules/planets/planets/search.py").write_text("", encoding="utf-8")
        results = self.result(self.found(leads=("good-1", "gone-2", "down-3", "slow-4")))
        fine = {"numbers": {"listed": 1.5}, "data": [{"name": "mass", "value": 1.5, "unit": "", "source": "x"}], "about": ["Star 1 b"]}
        done = self.again({"good-1": {"passes": True, **fine}, "gone-2": {"passes": False, **fine}, "down-3": "did not answer: Exoplanet.eu"}, folder=results / "one")
        self.assertEqual(self.ran, [("planets.search", n, True) for n in ("good-1", "gone-2", "down-3", "slow-4")])  # with the tables that the search has just left
        self.assertEqual(done["down-3"]["failed"], "did not answer: Exoplanet.eu")
        self.assertIn("stopped after 8 minutes", done["slow-4"]["failed"])
        said = robot.keep(self.state, results, NOON)["planets-search"]
        for words in ("4 leads", "good-1: still there", "gone-2: gone", "down-3: not measured again"):
            self.assertIn(words, said)
        kept = lambda: {x["id"]: x["again"] for x in robot.load(robot.search_file(self.state, DAY, "planets"), {})["leads"]}  # noqa: E731
        self.assertEqual({k: v.get("passes") for k, v in kept().items()}, {"good-1": True, "gone-2": False, "down-3": None, "slow-4": None})
        # the next day only the two that failed are tried again, also when the search has nothing new
        tomorrow = self.result(None, code=3, said="nothing new")
        self.again({"down-3": {"passes": True, **fine}, "slow-4": "again nothing"}, folder=tomorrow / "one")
        self.assertEqual([r[1] for r in self.ran], ["down-3", "slow-4"])
        self.assertIn("down-3: still there", robot.keep(self.state, tomorrow, NOON)["planets-search"])
        self.assertTrue(kept()["down-3"]["passes"])

    def test_a_second_measure_that_breaks_the_form_is_not_a_measure(self):
        results = self.result(self.found(leads=("a-1", "b-2", "c-3")))
        for name, body in {"a-1": {"id": "a-1", "passes": "yes", "numbers": {"x": 1}}, "b-2": {"id": "b-2", "passes": True, "numbers": {"x": float("nan")}}}.items():
            robot.save(results / "one" / "again" / f"{name}.json", body)
        (results / "one" / "again" / "c-3.json").write_text("{", encoding="utf-8")
        robot.keep(self.state, results, NOON)
        self.assertEqual(["failed" in x["again"] for x in robot.load(robot.search_file(self.state, DAY, "planets"), {})["leads"]], [True] * 3)

    def test_the_collector_of_witness_measures_again_and_the_one_of_planets_does_not(self):
        for p, program in (("planets", "search"), ("witness", "daily")):
            (self.root / "modules" / p / p).mkdir(parents=True)
            (self.root / "modules" / p / p / f"{program}.py").write_text("", encoding="utf-8")
        for name, ran in (("witness", [("witness.daily", "a-1", True)]), ("planets", []), ("stars", []), ("night", [])):
            self.again({"a-1": "no"}, name=name, folder=self.result(self.found()) / "one")
            self.assertEqual(self.ran, ran if name != "stars" else [("stars.daily", "a-1", True)], name)

    def test_what_loses_its_worth_in_days_may_be_told_alone(self):
        found = self.found(leads=("a-1", "moving-2"))
        found["leads"][1]["soon"] = True
        robot.keep(self.state, self.result(found), NOON)
        self.assertIn("moving-2", notice := robot.leads(self.state, told=True, soon=True))
        self.assertNotIn("a-1", notice)
        self.assertEqual(robot.leads(self.state, soon=True), "")
        self.assertIn("a-1", robot.leads(self.state))
        found["leads"][1]["soon"] = "yes"
        self.refused("soon", found)

    def test_what_is_known_is_counted_apart_and_told_once_a_week(self):
        (self.root / "modules/asteroids/hunts").mkdir(parents=True)
        (self.root / "modules/asteroids/hunts/daily-x.md").write_text("The rule", encoding="utf-8")
        monday = dt.datetime(2026, 11, 2, 13, tzinfo=dt.UTC)
        many = [f"adopted-{i}" for i in range(9)]  # no limit of 5: they are not leads
        for days, names in ((1, many[:4]), (3, many[3:]), (7, ["adopted-10"])):
            known = self.found("asteroids", leads=names)["leads"]
            day = monday + dt.timedelta(days=days)
            results = self.result(self.found("asteroids", looked=3, leads=(), known=known), "asteroids")
            robot.save(results / "one/result.json", {**robot.load(results / "one/result.json", {}), "day": f"{day:%Y-%m-%d}"})
            self.assertRegex(robot.keep(self.state, results, day)["asteroids-search"], r"0 leads, \d known$")
        self.assertEqual(robot.leads(self.state), "")  # never in the notice of the leads
        self.assertEqual(robot.known(self.state, monday + dt.timedelta(days=6)), "")
        week = robot.known(self.state, monday + dt.timedelta(days=7), told=True)
        self.assertEqual(week.count("### "), 9)  # all together, each one once, and the one of this Monday waits
        self.assertIn("not new asteroids", week)
        self.assertEqual(robot.known(self.state, monday + dt.timedelta(days=8)), "")
        self.assertEqual(robot.known(self.state, monday + dt.timedelta(days=15)).count("### "), 1)
        self.refused("only Asteroids", self.found(known=self.found()["leads"]))

    def test_the_commands_of_the_two_notices_work(self):
        """say-leads.sh runs them in this order. A command that breaks would leave the owner without the notice."""
        monday = dt.datetime(2026, 11, 2, 8, tzinfo=dt.UTC)
        (self.root / "modules/asteroids/hunts").mkdir(parents=True)
        (self.root / "modules/asteroids/hunts/daily-x.md").write_text("The rule", encoding="utf-8")
        results = self.result(self.found("asteroids", looked=3, leads=("a",), known=self.found("asteroids", leads=("b",))["leads"]), "asteroids")
        robot.save(results / "one/result.json", {**robot.load(results / "one/result.json", {}), "day": f"{monday:%Y-%m-%d}"})
        self.assertRegex(robot.keep(self.state, results, monday)["asteroids-search"], "1 leads?, 1 known$")

        def say(step: str, days: int) -> str:
            with mock.patch("sys.argv", ["robot.py", step, "--state", str(self.state), "--now", (monday + dt.timedelta(days=days)).isoformat()]), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(robot.main(), 0)
            return out.getvalue()
        for step, done in (("leads", "told"), ("known", "known-told")):
            self.assertIn("### ", say(step, 8))
            say(done, 8)
            self.assertNotIn("### ", say(step, 9))

    def test_nothing_to_search_is_not_a_problem_and_a_broken_one_leaves_no_trace(self):
        self.assertEqual(robot.keep(self.state, self.result(None, code=3, said="no new rows"), NOON), {"planets-search": "no new rows"})
        self.assertEqual(list(self.state.glob("searches/*/*.json")), [])
        for result, why in ((self.result(self.found(), "stars", code=1, said="503"), "503"), (self.result(None, "stars"), "left no search.json"), (self.result(self.found(), "stars"), "there is no rule")):
            self.assertIn(why, robot.keep(self.state, result, NOON)["stars-search"])
        self.assertFalse((self.state / "state" / "stars-search").exists())

    def test_a_day_without_a_table_says_why(self):
        file = robot.search_file(self.state, DAY, "planets").with_suffix(".md")
        robot.keep(self.state, self.result(None, code=3, said="no star\nchanged"), NOON)
        text = file.read_text(encoding="utf-8")
        self.assertIn("The program ended well and says", text)  # the robot repeats the program, and does not swear for it: on 30 December 2026 the program was wrong
        self.assertIn("O programa terminou bem e diz", text)
        self.assertIn("\n`no star changed`\n", text)
        (self.root / "modules/planets/planets").mkdir()
        (self.root / "modules/planets/planets/search.py").write_text("", encoding="utf-8")
        self.assertEqual(robot.plan(self.state, NOON)["searches"], ["planets-search"])  # it is asked again on the same day
        robot.keep(self.state, self.result(None, code=3, said="no star changed"), NOON + dt.timedelta(hours=2))
        self.assertEqual(file.read_text(encoding="utf-8"), text)  # the same reason writes nothing
        robot.keep(self.state, self.result(None, code=1, said="HTTP 503 [here](https://x.y) `a`"), NOON)
        self.assertIn("`HTTP 503 [here](https://x.y) 'a'`", file.read_text(encoding="utf-8"))
        self.assertIn("did not work", file.read_text(encoding="utf-8"))
        robot.keep(self.state, self.result(self.found()), NOON)
        self.assertFalse(file.exists())  # the table came
        robot.keep(self.state, self.result(None, code=3, said="nothing more"), NOON)
        self.assertFalse(file.exists())
        robot.keep(self.state, self.result(None, "asteroids", code=1, said="HTTP 500 for 2019 XX"), NOON)
        self.assertNotIn("2019 XX", robot.search_file(self.state, DAY, "asteroids").with_suffix(".md").read_text(encoding="utf-8"))

    def test_what_may_not_go_in(self):
        self.refused("something broke", self.found(leads=[f"a-{i}" for i in range(6)]))
        self.refused("nothing looked at", self.found(looked=0))
        self.refused("whole number", self.found(looked=2.5))
        self.refused("no rule", self.found(rule="modules/planets/hunts/../../../README.md"))
        self.refused("the name", self.found(leads=("Not/Good",)))
        self.refused("other fields", self.found(extra=1))
        bad = self.found()
        for field, value, why in (("what", TWO("A new candidate", "Um novo"), "may not write"), ("links", ["http://a.b/c"], "simple https"), ("links", ["https://a.b/c d"], "simple https"), ("numbers", {"n": "7"}, "its numbers")):
            self.refused(why, {**bad, "leads": [{**bad["leads"][0], field: value}]})

    def test_each_one_searches_once_a_day_and_nobody_without_a_program(self):
        (self.root / "modules/planets/planets").mkdir()
        self.assertEqual(robot.plan(self.state, NOON)["searches"], [])
        (self.root / "modules/planets/planets/search.py").write_text("", encoding="utf-8")
        self.assertEqual(robot.plan(self.state, NOON)["searches"], ["planets-search"])
        self.assertEqual(robot.plan(self.state, NOON.replace(hour=3))["searches"], [])
        robot.keep(self.state, self.result(self.found(leads=())), NOON)
        self.assertEqual(robot.plan(self.state, NOON)["searches"], [])
        self.assertEqual(robot.plan(self.state, NOON)["alone"], [])
        self.assertEqual(robot.command("planets-search", DAY, Path("s"), Path("o"))[6:8], ["-m", "planets.search"])
        self.assertEqual(robot.command("planets", DAY, Path("s"), Path("o"))[6:8], ["-m", "planets.daily"])

    def test_the_slow_search_goes_alone_and_nobody_asks_the_same_archive_meanwhile(self):
        for p, program in (("asteroids", "search"), ("witness", "daily"), ("planets", "daily")):
            (self.root / "modules" / p / p).mkdir(parents=True)
            (self.root / "modules" / p / p / f"{program}.py").write_text("", encoding="utf-8")
        run = lambda status, hours: {"status": status, "createdAt": f"{NOON - dt.timedelta(hours=hours):%Y-%m-%dT%H:%M:%SZ}"}  # noqa: E731
        free = robot.plan(self.state, NOON, [run("completed", 1)])
        self.assertEqual((free["searches"], free["alone"]), ([], ["asteroids-search"]))
        self.assertEqual(set(free["projects"]), {"witness", "planets", robot.NIGHT})
        for status in ("queued", "in_progress"):
            busy = robot.plan(self.state, NOON, [run(status, 1), run("completed", 5)])
            self.assertEqual((busy["projects"], busy["searches"], busy["alone"]), (["planets"], [], []))
        self.assertEqual(robot.plan(self.state, NOON, [run("in_progress", 4)])["projects"], ["planets"])  # two of them, one after the other, take more than four hours
        self.assertEqual(robot.plan(self.state, NOON, [run("in_progress", 6)]), free)  # GitHub left it there for good
        robot.save(robot.search_file(self.state, DAY, "asteroids"), {})
        self.assertEqual(robot.plan(self.state, NOON)["alone"], [])  # once a day

    def test_the_other_search_of_witness_goes_after_the_one_of_its_collector(self):
        """Both write in searches/<day>/witness.json. The second one takes what stayed behind, so the file of the first may not send it home."""
        folder = self.root / "modules/witness"
        (folder / "witness").mkdir(parents=True)
        (folder / "hunts").mkdir()
        (folder / "hunts/daily-x.md").write_text("The rule", encoding="utf-8")
        for program in ("daily", "search"):
            (folder / "witness" / f"{program}.py").write_text("", encoding="utf-8")
        robot.keep_search(self.state, "witness", DAY, self.found("witness", looked=9, leads=("a-1",), data="2026-10-28", left_out=[{"n": 34, "why": "no room"}]), "now")
        self.assertEqual(robot.plan(self.state, NOON)["alone"], ["witness-search"])
        robot.keep(self.state, self.result(None, "witness", code=3, said="the queue is empty"), NOON)
        self.assertEqual(robot.plan(self.state, NOON)["alone"], ["witness-search"])  # the night of today may still leave something behind
        robot.keep(self.state, self.result(self.found("witness", looked=5, leads=("b-2", "c-3", "d-4", "e-5", "f-6", "g-7")), "witness"), NOON)
        self.assertEqual(robot.plan(self.state, NOON)["alone"], ["witness-search"])  # it was refused
        said = robot.keep(self.state, self.result(self.found("witness", looked=30, leads=("a-1", "b-2")), "witness"), NOON)["witness-search"]
        self.assertIn("looked at 30 rows, 1 leads", said)
        day = robot.load(robot.search_file(self.state, DAY, "witness"), {})
        self.assertEqual((day["looked"], [x["id"] for x in day["leads"]], day["read"], day["left_out"]), (39, ["a-1", "b-2"], ["2026-10-28"], [{"n": 34, "why": "no room"}]))
        self.assertEqual(robot.plan(self.state, NOON)["alone"], [])
        self.assertEqual(robot.plan(self.state, NOON + dt.timedelta(days=1))["alone"], ["witness-search"])
        self.assertTrue((self.state / "state/witness-search/seen.csv").is_file())
        for name in ("witness", "witness-search"):  # each one measures its leads again, with its own program
            self.again({"b-2": "no"}, name=name, folder=self.result(self.found("witness", leads=("b-2",)), "witness") / "one")
            self.assertIn(("witness.search" if name.endswith("search") else "witness.daily", "b-2", True), self.ran)

    def test_the_other_search_of_witness_reads_the_tables_of_its_collector(self):
        ran = []
        with mock.patch.object(robot.subprocess, "run", side_effect=lambda a, **k: ran.append(a) or subprocess.CompletedProcess(a, 3, "nothing new", "")):
            for name in ("witness-search", "witness", "planets-search"):
                robot.collect(name, self.state, Path(tempfile.mkdtemp(dir=self.root)) / "r", NOON)
        self.assertEqual([a[a.index("--beside") + 1] if "--beside" in a else None for a in ran], [str((self.state / "state/witness").resolve()), None, None])

    def test_what_is_kept_is_the_sentence_of_the_program_and_an_error_when_there_was_one(self):
        for code, kept in ((3, "no new piece"), (0, "no new piece"), (1, "Error: broken")):
            ran = subprocess.CompletedProcess([], code, "no new piece\n", "Installed 13 packages in 25ms\n" + ("Error: broken\n" if code == 1 else ""))
            with mock.patch.object(robot.subprocess, "run", return_value=ran):
                self.assertEqual(robot.collect("asteroids-search", self.state, Path(tempfile.mkdtemp(dir=self.root)) / "r", NOON)["said"], kept)

    def test_the_slow_search_has_its_two_hours_and_the_others_their_minutes(self):
        waited = []
        with mock.patch.object(robot.subprocess, "run", side_effect=lambda *a, timeout, **k: waited.append(timeout) or subprocess.CompletedProcess(a, 3, "nothing new", "")):
            for name in ("asteroids-search", "planets-search", "planets"):
                robot.collect(name, self.state, Path(tempfile.mkdtemp(dir=self.root)) / "r", NOON)
        self.assertEqual(waited, [125 * 60, 20 * 60, 12 * 60])

    def test_the_site_gets_the_numbers_and_the_zero(self):
        robot.keep(self.state, self.result(self.found(leads=())), NOON)
        out = self.root / "site-out"
        robot.for_site(self.state, self.root / "photos", out, NOON)
        self.assertEqual(json.loads((out / "searches.json").read_text(encoding="utf-8")), [{"day": DAY, "by": [{"project": "planets", "looked": 200, "of": TWO("rows", "linhas"), "leads": 0}]}])


class TheWorkflow(unittest.TestCase):
    def test_the_upload_has_a_path_it_accepts(self):
        """The first real run collected everything and lost it here: upload-artifact refuses a path with '..'."""
        folder = Path(__file__).parents[2] / ".github/workflows"
        steps = [s for name in ("daily.yml", "slow-search.yml") for s in (folder / name).read_text(encoding="utf-8").split("\n      - ") if s.startswith("uses: actions/upload-artifact")]
        paths = [line.split("path:")[1].split("#")[0] for s in steps for line in s.splitlines() if "path:" in line]
        self.assertEqual(len(paths), 3)
        self.assertFalse([p for p in paths if ".." in p])

    def test_the_slow_search_is_woken_by_the_daily_robot_and_keeps_no_photo(self):
        folder = Path(__file__).parents[2] / ".github/workflows"
        daily, slow = ((folder / name).read_text(encoding="utf-8") for name in ("daily.yml", "slow-search.yml"))
        self.assertIn("gh workflow run slow-search.yml --ref main", daily)
        self.assertNotIn("actions/cache", slow)  # in a public repository anybody can read a cache
        self.assertGreater(int(re.search(r"timeout-minutes: (1\d\d)", slow)[1]) * 60, max(robot.ALONE.values()))
        self.assertGreater(robot.STUCK.total_seconds(), sum(robot.ALONE.values()) + robot.SECONDS)
        self.assertIn("max-parallel: 1", slow)

    def test_the_robot_never_asks_irsa_for_two_things_at_a_time(self):
        """The owner, on 30 December 2026: at most two connections there, and one of them is of the hunt on his computer."""
        daily = (Path(__file__).parents[2] / ".github/workflows/daily.yml").read_text(encoding="utf-8")
        self.assertIn(f"contains(fromJSON('{json.dumps(list(robot.SKY))}'), matrix.project) && format('irsa-", daily)

    def test_the_clock_leaves_the_next_one_before_it_wakes_the_robots(self):
        folder = Path(__file__).parents[2] / ".github/workflows"
        started = re.findall(r"gh workflow run (\S+) --ref main(.*)", (folder / "clock.yml").read_text(encoding="utf-8"))
        self.assertEqual(started, [("clock.yml", ""), ("daily.yml", " -f by=clock"), ("catalog-diary.yml", " -f by=clock"), ("week.yml", " -f kind=real -f by=clock"), ("draft.yml", " -f by=clock")])
        for name in ("daily.yml", "catalog-diary.yml"):
            self.assertIn("\n      by:\n", (folder / name).read_text(encoding="utf-8"), name)


class TheSky(unittest.TestCase):
    def test_the_map_of_the_site(self):
        self.assertEqual(night.on_map(123, 90), (0, 0))
        self.assertEqual(night.on_map(0, 90 - night.EDGE), (0, -1))  # up
        self.assertEqual(night.on_map(90, 90 - night.EDGE), (1, 0))  # to the right

    def test_there_and_back(self):
        for ra, dec in ((359.9, 1), (120, 88), (45, -28), (200, 60)):
            r, d = night.curved(*night.flat(ra, dec, ra + 2, dec - 1.5), ra + 2, dec - 1.5)
            self.assertAlmostEqual(r % 360, ra, 8)
            self.assertAlmostEqual(d, dec, 8)

    def test_a_night(self):
        day = dt.date(2026, 10, 28)
        start = (dt.datetime(2026, 10, 28, tzinfo=dt.UTC) - night.EPOCH).days
        grid = [(359.6 + i * 0.86, 10 + j * 0.86) for i in range(3) for j in range(3)]
        pieces = [{"photo": p, "field": "7", "at": start + 0.1 * p, "ra": ra % 360, "dec": dec} for p in (2, 1) for ra, dec in grid]
        known = [{"name": n, "ztf": n, "ra": ra, "dec": dec, "type": "SN Ia"} for n, ra, dec in (("later", 0.3, 10.8), ("before", 0.3, 10.8), ("away", 50, 10.8), ("no alert", 0.3, 10.8))]
        n = night.tell(day, pieces, known, {"later": start + 4.05, "before": start - 3, "away": start + 4})
        self.assertEqual((n["photos"], len(n["windows"]), n["shots"]), (2, 1, [[144, 0], [288, 0]]))
        self.assertEqual([(s["name"], s["days"]) for s in n["later"]], [("later", 4)])
        self.assertEqual(night.newest(dt.datetime(2026, 12, 28, 13, 59, tzinfo=dt.UTC)), dt.date(2026, 10, 28))
        self.assertEqual(night.newest(dt.datetime(2026, 12, 28, 14, 0, tzinfo=dt.UTC)), dt.date(2026, 10, 29))


if __name__ == "__main__":
    unittest.main()
