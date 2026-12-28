"""The robot against planted collectors: a good one, a dead source, a forbidden word, a heavy photo, a flat photo."""
import datetime as dt
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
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
        for patch in (mock.patch.object(robot, "ROOT", self.root), mock.patch.object(robot, "command", self.command)):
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
        (self.root / "modules" / project / project / "daily.py").write_text(code, encoding="utf-8")

    def command(self, project, day, state, out):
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
        self.slot(NOON.replace(hour=15))
        self.assertEqual((self.state / "state" / "worlds" / "n.txt").read_text(), "1")
        self.assertEqual(robot.plan(self.state, NOON.replace(hour=3)), {"projects": [], "publish": False})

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
        self.assertEqual(names, [("archive", "a"), ("archive", "b"), ("archive", "a")])

    def test_the_site_gets_what_opens(self):
        self.slot(NOON)
        self.slot(NOON + dt.timedelta(days=1), seed=2)
        gone = json.loads(robot.kept(self.state, DAY, "worlds").read_text(encoding="utf-8"))["photos"][2]["file"]
        (self.photos / gone).unlink()
        (self.state / "stories" / DAY / "stars.json").write_text("{ broken")
        out = self.root / "site"
        self.assertEqual(robot.for_site(self.state, self.photos, out), 2)
        index = json.loads((out / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["days"], ["2026-12-30", DAY])
        day = json.loads((out / f"{DAY}.json").read_text(encoding="utf-8"))
        self.assertEqual([p.get("gone", False) for p in day["stories"][0]["photos"]], [False, False, True])
        self.assertEqual(robot.for_site(self.root / "nowhere", self.photos, out), 0)
        self.assertFalse(out.exists())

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


if __name__ == "__main__":
    unittest.main()
