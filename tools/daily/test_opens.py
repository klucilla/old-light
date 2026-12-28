"""The story that opens the page: the same for everybody, and never again before 60 days."""
import collections
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import opens

START = dt.date(2027, 1, 5)


def day(i: int) -> str:
    return f"{START + dt.timedelta(days=i)}"


def live(days: int, names, opened=None) -> dict[str, str]:
    """The robot, several times a day, for many days. `names` says what is on the shelf on each day."""
    opened = opened or {}
    for i in range(days):
        for _ in range(2):  # the second time of the day changes nothing
            before, opened = opened, opens.ahead(opened, names(i), day(i))
        assert before == opened
    return {d: n for d, n in opened.items() if d < day(days)}


class Opens(unittest.TestCase):
    def rests(self, seen: dict[str, str]):
        last = {}
        for d, name in sorted(seen.items()):
            if name in last:
                self.assertGreaterEqual((dt.date.fromisoformat(d) - last[name]).days, opens.REST, name)
            last[name] = dt.date.fromisoformat(d)

    def test_sixty_stories_fill_every_day_and_rest_sixty(self):
        seen = live(200, lambda i: [f"archive/{n}" for n in range(60)])
        self.assertEqual(len(seen), 200)
        self.rests(seen)

    def test_stories_that_come_and_go_do_not_shuffle_the_others(self):
        def names(i):
            gone = {f"archive/{n}" for n in range(0, 12)} if i >= 7 else set()
            return [n for n in [f"archive/{n}" for n in range(70 + i)] if n not in gone]

        seen = live(150, names)
        self.assertEqual(len(seen), 150)
        self.rests(seen)
        for i in range(7, 150):
            self.assertIn(seen[day(i)], names(i))

    def test_the_same_idea_does_not_come_twice_in_a_row(self):
        about = {f"archive/{n}": ("rocks", "rocks", "moons", "sea", "faces")[n % 5] if n < 20 else f"alone-{n}" for n in range(60)}
        plan = opens.ahead({}, list(about), day(0), 59, about)
        self.assertEqual(len(set(plan.values())), 60)
        told = [about[n] for n in plan.values()]
        for i, idea in enumerate(told):
            self.assertNotIn(idea, told[i + 1 : i + 1 + opens.APART], i)

    def test_today_never_changes(self):
        first = opens.ahead({}, [f"archive/{n}" for n in range(30)], day(0))
        later = opens.ahead(first, [f"archive/{n}" for n in range(90)] + [f"day/{day(0)}"], day(0))
        self.assertEqual(first[day(0)], later[day(0)])

    def test_news_open_the_next_day(self):
        shelf = [f"archive/{n}" for n in range(30)]
        first = opens.ahead({}, shelf, day(0))
        later = opens.ahead(first, [*shelf, f"day/{day(0)}"], day(0))
        self.assertEqual(later[day(1)], f"day/{day(0)}")
        self.assertEqual(len(set(later.values())), 15)

    def test_a_story_that_left_does_not_open_today(self):
        shelf = [f"archive/{n}" for n in range(30)]
        first = opens.ahead({}, shelf, day(0))
        later = opens.ahead(first, [n for n in shelf if n != first[day(0)]], day(0))
        self.assertNotIn(first[day(0)], later.values())
        self.assertEqual(len(later), 15)

    def test_a_short_shelf_leaves_the_day_empty(self):
        seen = live(70, lambda i: [f"example/{n}" for n in range(6)])
        self.assertEqual(sorted(seen), [day(i) for i in [*range(6), *range(60, 66)]])
        self.rests(seen)

    def test_the_robot_stopped_for_a_week(self):
        shelf = [f"archive/{n}" for n in range(40)]
        first = opens.ahead({}, shelf, day(0))
        back = opens.ahead(first, shelf, day(7))
        self.assertEqual({d: n for d, n in back.items() if d <= day(7)}, {d: n for d, n in first.items() if d <= day(7)})

    def test_no_idea_has_more_than_eight(self):
        for project in opens.PROJECTS:
            for idea, n in collections.Counter(opens.ideas(project).values()).items():
                self.assertRegex(idea, r"^[a-z]+(-[a-z]+)*$")
                self.assertLessEqual(n, 8, f"{project}: {idea}")

    def test_what_is_on_the_shelf(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(opens, "ROOT", Path(tmp)):
            files = {"modules/stars/daily/archive/horse/story.json": {}, "site/src/scenes/stars/content.json": {"examples": ["mira"]},
                     "state/stories/2027-01-04/stars.json": {"kind": "new"}, "state/stories/2027-01-05/stars.json": {"kind": "archive"}}
            for name, body in files.items():
                (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / name).write_text(json.dumps(body), encoding="utf-8")
            self.assertEqual(opens.ready("stars", Path(tmp) / "state"), ["archive/horse", "example/mira", "day/2027-01-04"])
            self.assertEqual(opens.never_seen({"2027-01-05": "example/mira", "2027-01-06": "archive/horse"}, ["archive/horse", "example/mira"], "2027-01-05"), ["archive/horse"])


if __name__ == "__main__":
    unittest.main()
