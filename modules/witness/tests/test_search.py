"""The queue of the daily search, without the internet: the world is the one of test_daily.py."""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest
from test_daily import robot, shot, star, world  # noqa: F401

from witness import daily, hunt, search

DAYS = [f"{dt.date(2026, 12, 30) + dt.timedelta(days=k)}" for k in range(60)]
NIGHTS = [f"{search.FIRST + dt.timedelta(days=k)}" for k in range(120)]
ONE, TWO = "2026-10-28", "2026-10-29"


def row(name, answer="not searched"):
    return {"name": name, "oid": "ZTF" + name[2:], "days": 4.0, "photos": 0, "usable": 0, "signals": [], "why": "no room today", "answer": answer}


class Left:
    """What the collector left behind. `stars` is what the lists say of each night, and `silent` the stars whose photos do not come."""

    def __init__(self, folder: Path):
        self.folder, self.stars, self.silent, self.asked, self.shut = folder, {}, set(), [], True

    def tables(self, rows: dict[str, list], open_nights=(), leads=()):
        """Every other night is already closed, except `open_nights`."""
        (self.folder / "beside").mkdir(exist_ok=True)
        daily.remember(self.folder / "beside" / "nights.json", [{"day": "2026-12-29", "night": n, "rows": rows.get(n, [])} for n in NIGHTS if n not in open_nights])
        daily.remember(self.folder / "beside" / "leads.json", list(leads))

    def run(self, day=DAYS[0], out="", seconds=999.0):
        out = self.folder / (out or day)
        said = search.run(search.Queue(self.folder / "state", out, self.folder / "beside", day), daily.Clock(seconds))
        robot.check_search(out / "search.json", "witness")  # the robot has to accept every one of them
        return said, json.loads((out / "search.json").read_text("utf-8"))

    def places(self):
        return {x["name"]: x for x in daily.read(self.folder / "state" / "places.json")}


@pytest.fixture
def left(world, monkeypatch, tmp_path):  # noqa: F811
    x, once = Left(tmp_path), hunt.one

    def one(name, window, p, *rest):
        if window == "hunt" and x.asked[-1:] != [name]:
            x.asked.append(name)
        if name in x.silent:
            raise hunt.NoAnswer("IRSA did not give a photo (TimeoutError)")
        return once(name, window, p, *rest)
    monkeypatch.setattr(hunt, "one", one)
    monkeypatch.setattr(daily, "supernovas", lambda night: x.stars.get(f"{night}", []))
    monkeypatch.setattr(daily, "later", lambda known, shot: known)
    monkeypatch.setattr(daily, "pieces", lambda night: [shot()] if f"{night}" in x.stars else [])
    monkeypatch.setattr(daily, "worked", lambda night: not x.shut)
    x.stars = {ONE: [star(f"SN2026ab{c}") for c in "abcdef"]}
    x.tables({ONE: [row("SN2026aba"), row("SN2026abb", "no answer"), row("SN2026abc"), row("SN2026abd", "not there"), row("SN2026abe", "no usable photo"), row("SN2026abf", "unclear")]})
    return x


def test_only_what_was_not_looked_at_comes_back_and_the_one_without_an_answer_is_the_last(left):
    said, s = left.run()
    assert left.asked == ["SN2026aba", "SN2026abc", "SN2026abb"] and s["looked"] == 3 and s["left_out"] == [] and "0 still in it" in said
    assert "data" not in s and s["of"] == daily.OF and s["rule"] == daily.RULE
    with pytest.raises(daily.Nothing, match="empty"):
        left.run(DAYS[1])
    assert len(left.asked) == 3 and not (left.folder / DAYS[1]).exists()


def test_the_same_day_again_says_the_same_and_asks_for_nothing(left):
    left.silent = {"SN2026abb"}
    first, asked = left.run(), [*left.asked]
    left.tables({ONE: [row("SN2026aba"), row("SN2026zzz")]})  # not even what came after
    assert left.run(out="again") == first and left.asked == asked
    assert (left.folder / "again" / "search.json").read_bytes() == (left.folder / DAYS[0] / "search.json").read_bytes()


def test_no_answer_never_closes_a_place_and_after_ten_days_it_is_asked_once_a_week(left):
    left.tables({ONE: [row("SN2026abb", "no answer")]})
    left.silent, asked = {"SN2026abb"}, []
    for k, day in enumerate(DAYS[:30]):
        try:
            _, s = left.run(day)
        except daily.Nothing as e:
            assert "1 wait for another day" in f"{e}"
            continue
        asked.append(k)
        assert s["looked"] == 0 and s["left_out"] == [{"n": 1, "why": "a site did not answer, and they stay in the queue"}]
    assert asked == [*range(9), 15, 22, 29]  # the day of the collector was the first of the ten
    x = left.places()["SN2026abb"]
    assert x["answer"] == "waiting" and x["why"].startswith("no answer on 13 days, since 2026-12-29")
    left.silent = set()
    assert left.run(DAYS[36])[1]["looked"] == 1


def test_a_night_whose_photos_do_not_come_is_left_and_the_next_one_goes_on(left):
    left.stars = {ONE: [star(f"SN2026ab{c}") for c in "abcde"], TWO: [star("SN2026xyz")]}
    left.tables({n: [row(s["name"]) for s in stars] for n, stars in left.stars.items()})
    left.silent = {s["name"] for s in left.stars[ONE]}
    _, s = left.run()
    assert left.asked == ["SN2026aba", "SN2026abb", "SN2026abc", "SN2026xyz"] and s["looked"] == 1 and s["left_out"][0]["n"] == 5
    assert all(len(x["silent"]) == 1 for n, x in left.places().items() if n != "SN2026xyz")


def test_three_nights_like_that_end_the_day_and_the_rest_is_not_blamed(left, monkeypatch):
    nights = NIGHTS[:5]
    left.stars = {n: [star(f"SN2026a{k}{c}".replace("0", "x").replace("1", "y").replace("2", "z").replace("3", "v").replace("4", "w")) for c in "ab"] for k, n in enumerate(nights)}
    left.tables({n: [row(s["name"]) for s in stars] for n, stars in left.stars.items()})
    monkeypatch.setattr(daily, "supernovas", lambda night: (_ for _ in ()).throw(ValueError("the list came broken")))
    said, s = left.run()
    assert s["looked"] == 0 and [x["n"] for x in s["left_out"]] == [6, 4] and "site is down" in said
    assert [len(x["silent"]) for x in left.places().values()] == [1] * 6 + [0] * 4


def test_a_night_that_left_the_window_of_the_collector_comes_whole(left):
    left.stars = {NIGHTS[0]: [star("SN2026aba"), star("SN2026abb", days=31)]}
    left.tables({}, open_nights=NIGHTS[:2])
    with pytest.raises(daily.Nothing):  # the collector can still take it, early in the day
        left.run(DAYS[0])
    _, s = left.run(DAYS[1])
    assert s["looked"] == 1 and s["left_out"] == [{"n": 1, "why": "noticed more than 30 days after that night"}]
    left.shut = False
    assert left.run(DAYS[2])[1]["left_out"][0]["n"] == 1  # alerts, and no photo: they are late
    left.shut = True
    assert left.run(DAYS[3])[1]["looked"] == 0  # no photo and no alert: shut
    assert [n["answer"] for n in daily.read(left.folder / "state" / "nights.json")] == ["opened", "shut"]


def test_the_collector_and_the_queue_never_take_the_same_night():
    for day in map(dt.date.fromisoformat, DAYS):
        for hour in (0, 13, 14, 23):
            last = daily.newest(day, dt.datetime.combine(day, dt.time(hour), dt.UTC))
            assert last - dt.timedelta(days=daily.BACK - 1) >= day - dt.timedelta(days=daily.WAIT + daily.BACK)


def test_a_name_that_left_the_lists_is_closed_only_on_the_second_day(left):
    left.stars[ONE] = [s for s in left.stars[ONE] if s["name"] != "SN2026aba"]
    assert left.run()[1]["looked"] == 2 and left.places()["SN2026aba"]["answer"] == "waiting"
    _, s = left.run(DAYS[1])
    assert left.places()["SN2026aba"]["answer"] == "gone" and s["left_out"] == [{"n": 1, "why": search.GONE}]
    with pytest.raises(daily.Nothing):
        left.run(DAYS[2])


def test_the_day_ends_at_the_fifth_lead_and_the_others_are_not_lost(left, world):  # noqa: F811
    world["signal"], left.stars = {"1": 12.0, "2": 15.5}, {ONE: [star(f"SN2026ab{c}") for c in "abcdefg"]}
    left.tables({ONE: [row(s["name"]) for s in left.stars[ONE]]})
    said, s = left.run()
    assert len(s["leads"]) == 5 and s["left_out"][0]["n"] == 2 and "somebody should look" in said
    _, s = left.run(DAYS[1])
    assert [x["id"] for x in s["leads"]] == [f"{ONE}-sn2026abf", f"{ONE}-sn2026abg"] and s["left_out"] == []


def test_the_same_star_is_not_a_lead_twice(left, world):  # noqa: F811
    world["signal"] = {"1": 12.0, "2": 15.5}
    left.stars = {ONE: [star("SN2026aba"), star("SN2026abb")], TWO: [star("SN2026abb")]}
    left.tables({n: [row(s["name"]) for s in stars] for n, stars in left.stars.items()}, leads=[{"name": "SN2026aba", "night": "2026-10-30"}])
    _, s = left.run()
    assert [x["id"] for x in s["leads"]] == [f"{ONE}-sn2026abb"] and s["looked"] == 3
    rows = daily.read(left.folder / "state" / "places.json")
    assert [x["why"] for x in rows] == ["the same star was already a lead, of the night of 2026-10-30", "", f"the same star was already a lead, of the night of {ONE}"]


def test_the_limits_of_the_day(left, monkeypatch):
    monkeypatch.setattr(search, "A_DAY", 2)
    said, s = left.run()
    assert s["looked"] == 2 and "limit of 2 places" in said and s["left_out"][0]["n"] == 1
    assert left.run(DAYS[1])[1]["looked"] == 1
    left.tables({TWO: [row("SN2026xyz")]})
    left.stars[TWO] = [star("SN2026xyz")]
    said, s = left.run(DAYS[2], seconds=0)
    assert s["looked"] == 0 and "time of one day" in said and left.places()["SN2026xyz"]["silent"] == []


def test_a_photo_that_hangs_at_the_end_of_the_time_does_not_lose_the_day(left, tmp_path):
    """The robot throws away a day that it had to stop, so the program stops by itself, with what it already measured."""
    code = f"""
import sys, time
sys.path[:0] = [{str(Path(__file__).parent)!r}]
from test_search import ONE, row, star
from witness import daily, search
from pathlib import Path
search.STOP, seen = 3, []
def answer(s, night, seen_=None):
    seen.append(s)
    if len(seen) == 2:
        time.sleep(60)
    return dict(night=str(night), name=s["name"], oid=s["oid"], days=4.0, photos=1, usable=1, signals=[0.1], why="", answer="not there")
daily.answer, daily.pieces, daily.later = answer, lambda night: [1], lambda known, shot: known
daily.supernovas = lambda night: [star("SN2026aba"), star("SN2026abb"), star("SN2026abc")]
sys.argv = ["search", "--day", {DAYS[0]!r}, "--state", {str(tmp_path / "state")!r}, "--out", {str(tmp_path / "out")!r}, "--beside", {str(tmp_path / "beside")!r}]
sys.exit(search.main())
"""
    done = subprocess.run([sys.executable, "-X", "utf8", "-c", code], capture_output=True, text=True, timeout=50)
    assert done.returncode == 0 and "Stopped at the end" in done.stdout.splitlines()[-1], done.stderr
    assert robot.check_search(tmp_path / "out" / "search.json", "witness")["looked"] == 1
    assert [x["answer"] for x in left.places().values()] == ["not there", "waiting", "waiting"]


def test_the_command_of_the_robot(left, world, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setattr(daily, "PATIENCE", daily.PATIENCE)  # main changes it, and this puts it back
    world["signal"] = {"1": 12.0, "2": 15.5}
    command = robot.command("witness-search", DAYS[0], tmp_path / "state", tmp_path / "out", tmp_path / "beside")
    assert "witness.search" in command
    monkeypatch.setattr(sys, "argv", ["search", *command[command.index("--day"):]])
    assert search.main() == 0
    lead = robot.check_search(tmp_path / "out" / "search.json", "witness")["leads"][0]
    monkeypatch.setattr(sys, "argv", ["search", "--day", DAYS[0], "--state", str(tmp_path / "state"), "--out", str(tmp_path / "b"), "--again", lead["id"]])
    assert search.main() == 0
    again = robot.check_again(tmp_path / "b" / "again.json")
    assert again["passes"] and again["numbers"] == lead["numbers"] and [f.name for f in (tmp_path / "b").iterdir()] == ["again.json"]
    monkeypatch.setattr(sys, "argv", ["search", *robot.command("witness-search", DAYS[1], tmp_path / "state", tmp_path / "c", tmp_path / "beside")[command.index("--day"):]])
    assert search.main() == 3 and not (tmp_path / "c").exists()
    (tmp_path / "beside" / "nights.json").unlink()
    monkeypatch.setattr(sys, "argv", [*sys.argv[:2], DAYS[2], *sys.argv[3:]])
    assert search.main() == 1  # without the tables of the collector, every night would look as if nobody had searched it
