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

    def test_a_batch_does_not_move_the_days_that_were_already_planned(self):
        """The pages keep the stories of the next days out of the deck. If the plan moved, one that was already seen would open tomorrow."""
        shelf = [f"archive/{n}" for n in range(28)]
        about = {n: f"idea-{i % 9}" for i, n in enumerate(shelf)}
        first = opens.ahead({}, shelf, day(0), about=about)
        more = shelf + [f"archive/new-{n}" for n in range(10)]
        later = opens.ahead(first, more, day(1), about=about | {n: "one-idea" for n in more[28:]})
        self.assertEqual({d: later[d] for d in first}, first)
        self.assertEqual(len(later), len(first) + 1)
        self.assertEqual(len(set(later.values())), len(later))
        # A story that left gives its place to one that is not planned for another day
        gone = first[day(5)]
        changed = opens.ahead(first, [n for n in more if n != gone], day(1), about=about)
        self.assertEqual({d for d in first if changed[d] != first[d]}, {day(5)})
        self.assertEqual(len(set(changed.values())), len(changed))

    def test_the_same_idea_does_not_come_twice_in_a_row(self):
        about = {f"archive/{n}": ("rocks", "rocks", "moons", "sea", "faces")[n % 5] if n < 20 else f"alone-{n}" for n in range(60)}
        plan = opens.ahead({}, list(about), day(0), 59, about)
        self.assertEqual(len(set(plan.values())), 60)
        told = [about[n] for n in plan.values()]
        for i, idea in enumerate(told):
            self.assertNotIn(idea, told[i + 1 : i + 1 + opens.APART], i)

    def test_stories_that_look_alike_open_far_from_each_other(self):
        """Eight of the same idea in 60 days is one a week. Before, they came every four days, and the small ideas waited for the end."""
        sizes = {"rings": 8, "storms": 8, "dots": 8, "faces": 8, "nursery": 8, "far": 7, "wrong": 5, "crossing": 4, "sky": 3, "crash": 1}
        about = {f"archive/{idea}-{n}": idea for idea, many in sizes.items() for n in range(many)}
        told = [about[n] for n in opens.ahead({}, list(about), day(0), 59, about).values()]
        self.assertEqual(len(told), 60)
        for i, idea in enumerate(told):
            self.assertNotIn(idea, told[i + 1 : i + 5], i)
        self.assertGreaterEqual(len(set(told[:14])), 8)

    def test_today_never_changes(self):
        first = opens.ahead({}, [f"archive/{n}" for n in range(30)], day(0))
        later = opens.ahead(first, [f"archive/{n}" for n in range(90)], day(0))
        self.assertEqual(first[day(0)], later[day(0)])

    def test_the_deck_has_everything_once(self):
        names = [f"archive/{n}" for n in range(45)]
        about = {n: ("rocks", "moons", "sea")[i % 3] for i, n in enumerate(names[:24])}
        deck = opens.spread(names, about)
        self.assertEqual(sorted(deck), sorted(names))
        self.assertEqual([opens.held([""] * n) for n in (0, 6, 24, 60, 200)], [1, 3, 12, 14, 14])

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

    def test_the_day_turns_in_brasilia(self):
        at = lambda text: opens.today(dt.datetime.fromisoformat(text))  # noqa: E731
        self.assertEqual([at("2027-01-05T02:59+00:00"), at("2027-01-05T03:00+00:00")], ["2027-01-04", "2027-01-05"])

    def test_the_calendar_of_the_robot(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(opens, "ROOT", Path(tmp)):
            state = Path(tmp) / "state"
            files = {f"modules/stars/daily/archive/{n}/story.json": {} for n in ("horse", "sun", "cocoon")}
            files |= {f"site/src/scenes/{p}/content.json": {"examples": ["mira"] if p == "stars" else []} for p in opens.PROJECTS}
            files |= {"state/stories/2027-01-04/stars.json": {"kind": "new"}, "state/stories/2027-01-05/stars.json": {"kind": "archive", "name": "sun"}}
            for name, body in files.items():
                (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / name).write_text(json.dumps(body), encoding="utf-8")
            (state / "stories/2027-01-03").mkdir()
            (state / "stories/2027-01-03/stars.json").write_text("{ broken", encoding="utf-8")
            self.assertEqual(opens.ready("stars"), ["archive/cocoon", "archive/horse", "archive/sun", "example/mira"])
            first = opens.calendar(state, "2027-01-05")
            self.assertEqual(first["stars"]["2027-01-05"], "archive/sun")  # the page "Today" told it, so it opens that day and rests
            self.assertEqual(sorted(first["stars"].values()), ["archive/cocoon", "archive/horse", "archive/sun", "example/mira"])
            self.assertEqual(first["worlds"], {})
            self.assertEqual(opens.low(state, "2027-01-05"), {p: 3 if p == "stars" else 0 for p in opens.PROJECTS})
            with mock.patch.object(opens, "LOW", 1):
                self.assertNotIn("stars", opens.low(state, "2027-01-05"))
            (state / "opens.json").write_text(json.dumps(first), encoding="utf-8")
            self.assertEqual(opens.calendar(state, "2027-01-05"), first)
            self.assertEqual(opens.calendar(state, "2027-01-06"), first)
            self.assertEqual(opens.never_seen(first["stars"], opens.ready("stars"), "2027-01-05"), sorted(set(first["stars"].values()) - {"archive/sun"}))


if __name__ == "__main__":
    unittest.main()
