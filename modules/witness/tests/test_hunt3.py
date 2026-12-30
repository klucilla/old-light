"""Hunt 3: who is searched, what is measured twice, who sets the cut, and what happens when the computer stops."""
import csv
import io

import pytest

from witness import hunt, hunt3
from witness.disk import disk, through


def photo(name: str, window: str, pid: str, flux: float, **more: str) -> dict:
    return {"name": name, "window": window, "pid": pid, "exposure": pid, "days": "-1", "mjd": "59000", "exptime": "30", "band": "zg", "field": "1", "ccd": "1", "q": "1", "seeing": "2", "status": "ok",
            "zp": "26", "flux": str(flux), "noise": "1", "away": "0.2", "spots": "[]", "fakes": "{}", "sum": "aa"} | more


def quiet(name: str, window: str) -> list[dict]:
    return [photo(name, window, f"{name}{window}{n}", f) for n, f in enumerate((0, 0.5, -0.5, 1, -1))]


def test_only_a_first_record_from_another_telescope_is_searched():
    atlas, ztf = ("2021-05-01 10:00:00", "report by ATLAS"), ("2021-05-01 10:00:40", "photometry, P48_ZTF-Cam, g-ZTF, 18.1")
    later = ("2021-05-02 10:00:00", "photometry, P48_ZTF-Cam, g-ZTF, 17.9")
    assert hunt3.group([atlas, later], "2021-05-01 10:00:00") == "searched"
    assert hunt3.group([atlas, ztf], "2021-05-01 10:00:00") == "ZTF was first"  # within the same minute
    assert hunt3.group([ztf], "2021-05-01 10:00:40") == "ZTF was first"
    assert hunt3.group([atlas], "2019-05-31 10:00:00") == "outside the dates"


def test_a_first_record_from_long_before_the_discovery_is_not_searched():
    old, new = ("2021-05-22 09:34:05", "report by ATLAS"), ("2022-07-11 04:33:36", "report by ZTF")  # SN 2022oqm
    assert hunt3.group([old, new], "2022-07-11 04:33:36") == "first record long before the discovery"
    near = ("2021-10-02 13:01:52", "report by Pan-STARRS")  # SN 2021aess, 43 days
    assert hunt3.group([near], "2021-11-14 06:33:54") == "searched"


def test_two_measurements_that_differ_are_both_thrown_away():
    first = [photo("x", "C", "1", 9)]
    wrong, right = photo("x", "C", "1", 0.1, sum="bb"), photo("x", "C", "1", 0.1, sum="bb")
    assert hunt3.settle(first, []) == (first, {})
    assert hunt3.settle(first, [first[0] | {"turn": "2"}]) == (first, {})
    assert hunt3.settle(first, [wrong | {"turn": "2"}]) == ([], {("x", "C", "1"): 3})
    three = [wrong | {"turn": "2"}, right | {"turn": "3"}]
    assert hunt3.settle(first, three) == ([], {("x", "C", "1"): 4})
    good, needs = hunt3.settle(first, [*three, right | {"turn": "4"}])
    assert good == [right] and not needs
    four = [*three, photo("x", "C", "1", 5, sum="cc") | {"turn": "4"}]
    assert hunt3.settle(first, four) == ([], {}) and hunt3.hopeless(first, four) == {"x"}  # no answer: "not checked"
    assert not hunt3.hopeless(first, three) and not hunt3.hopeless(first, [])


def test_what_decides_is_measured_twice():
    calm = [*quiet("calm", "A"), photo("calm", "C", "4.5", 4.5), photo("calm", "C", "2", 2)]
    assert hunt3.doubts(calm) == {("calm", "C", "4.5")}
    star = [*quiet("star", "A"), *quiet("star", "B"), photo("star", "hunt", "faint", 1), photo("star", "hunt", "bright", 30)]
    assert hunt3.doubts(star) == {*(("star", "A", f"starA{n}") for n in range(5)), ("star", "hunt", "faint"), ("star", "hunt", "bright")}


def test_b_throws_out_restless_spots_and_c_sets_the_cut():
    rows = []
    for n in ("bright-core", "one", "two"):
        rows += [*quiet(n, "A"), *quiet(n, "B"), *quiet(n, "C")]
    rows += [photo("bright-core", "B", "b", 80), photo("bright-core", "C", "c", 90), photo("two", "C", "false", 8.2)]
    size = {"bright-core": 50, "one": 10, "two": 12}
    answer = hunt3.alarms(hunt.signals(rows), list(size), size)
    assert answer["restless_spots"] == ["bright-core"]  # and its 90 does not push the cut up
    assert answer["photos_to_search"] == 22 and answer["photos_in_c"] == 11
    assert answer["hits_in_c_at_5"] == 1 and answer["hits_in_c"] == 0 and 5 < answer["cut"] <= 8.5  # one hit in C promises two in the hunt


@pytest.mark.parametrize("damage", [b"x,A,3,20", b"\0\0\0\0\0\0", b"x,A,3\0\0\0"])
def test_it_goes_on_after_a_power_cut(tmp_path, monkeypatch, damage):
    asked = []
    monkeypatch.setattr(hunt, "position", lambda name, ra, dec: (ra, dec))
    monkeypatch.setattr(hunt, "photos", lambda name, ra, dec, t0, window: [{"pid": str(n)} for n in range(5)])
    monkeypatch.setattr(hunt, "one", lambda name, window, p, *_: asked.append(p["pid"]) or photo(name, window, p["pid"], 1))
    table, target = tmp_path / "photos.csv", [{"name": "x", "ra": 1.0, "dec": 1.0, "mjd0": 59000.0}]
    hunt.run(["A"], target, table, fields=hunt3.FIELDS)
    lines = table.read_bytes().splitlines(keepends=True)
    table.write_bytes(b"".join(lines[:3]) + damage)  # the head, two whole photos, and a third one cut in the middle
    before = [line.split(b",")[2].decode() for line in lines[1:3]]
    asked.clear()
    hunt.run(["A"], target, table, fields=hunt3.FIELDS)
    assert sorted(asked) == sorted(set("01234") - set(before))
    with table.open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    assert sorted(r["pid"] for r in rows) == list("01234") and all(r["sum"] == "aa" for r in rows)


def test_the_hunt_window_stays_closed_without_a_committed_cut(tmp_path, monkeypatch):
    monkeypatch.setattr(hunt3, "HUNTS", tmp_path)
    with pytest.raises(SystemExit):
        hunt3.committed(tmp_path / "nearby-supernovas-2-cut.json")


def test_the_cut_cannot_be_chosen_after_the_hunt_is_open(tmp_path, monkeypatch):
    table = tmp_path / "photos.csv"
    with table.open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f, hunt3.FIELDS)
        out.writeheader()
        out.writerow(photo("x", "hunt", "1", 1))
    monkeypatch.setattr(hunt3, "PHOTOS", table)
    with pytest.raises(SystemExit, match="already open"):
        hunt3.choose_cut()


def test_the_loose_ends_are_the_two_of_hunt_2():
    assert {s["name"] for s in hunt3.loose_ends()} == {"2021wlw", "2020cyj"}


def test_what_the_photos_say_about_the_film_of_2021wlw():
    def shot(utc: str, hit: bool, could_see: float) -> dict:
        return {"utc": utc, "hit": hit, "could_see": could_see}

    early, late = "2021-08-18 13:44", "2021-08-19 06:00"
    assert hunt3.film_verdict([shot(late, True, 19.0)]) == "the light in the film is real"
    assert hunt3.film_verdict([shot(late, False, 20.1)]) == "the light in the film is not the supernova"
    assert hunt3.film_verdict([shot(late, False, 20.0)]) == "not settled"
    assert hunt3.film_verdict([shot(early, True, 21.0)]) == "not settled"  # outside the hours of the film's light
    assert hunt3.film_verdict([]) == "not settled"


def test_the_list_follows_the_rule():
    with hunt3.LIST.open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    names = {r["name"] for r in rows}
    assert len(rows) == len(names) == 250 and not names & hunt3.OUT
    with (hunt3.HUNTS / "nearby-supernovas-list.csv").open(encoding="utf8") as f:
        assert not names & {r["name"] for r in csv.DictReader(f)}  # none of hunt 1
    assert rows == sorted(rows, key=lambda r: (float(r["redshift"]), r["name"]))
    searched = hunt3.supernovas()
    assert len(searched) == 123 and not any("ZTF" in s["t0_from"] for s in searched)
    assert {"2021aess", "2023fyq"} <= {s["name"] for s in searched}
    early = {r["name"] for r in rows if r["group"] == "first record long before the discovery"}
    assert early == {"2019wqq", "2022oqm", "2020avf", "2022ngb", "2021do", "2023ldh", "2020aaxs", "2021krf", "2021dsz"}


@pytest.mark.parametrize("size", [0, 1, 300, 4095, 4096, 4097, 250_000])
def test_a_file_comes_back_from_the_disk_whole(tmp_path, size):
    data = bytes(n * 7 % 251 for n in range(size))
    assert through(data, tmp_path / "raw") == data
    assert not list((tmp_path / "raw").iterdir())  # and it leaves nothing behind
    path = tmp_path / "x"
    path.write_bytes(data)
    with path.open("ab"):  # a table that is open for writing can still be read
        assert disk(path) == data


def test_each_turn_is_a_run_of_its_own(tmp_path, monkeypatch):
    calls = []

    def one(name, window, p, *_, get):
        calls.append(get)
        return photo(name, window, p["pid"], 9)

    monkeypatch.setattr(hunt, "position", lambda name, ra, dec: (ra, dec))
    monkeypatch.setattr(hunt, "photos", lambda *_: [{"pid": "1"}])
    monkeypatch.setattr(hunt, "one", one)
    monkeypatch.setattr(hunt3, "PHOTOS", tmp_path / "photos.csv")
    monkeypatch.setattr(hunt3, "AGAIN", tmp_path / "again.csv")
    hunt3.write(hunt3.PHOTOS, [photo("x", "C", "1", 8, sum="bad", run="first")])
    target = [{"name": "x", "ra": 1.0, "dec": 1.0, "mjd0": 59000.0}]
    for turn in (2, 3, 4):
        monkeypatch.setattr(hunt3, "RUN", f"run {turn}")
        assert hunt3.second_look(target)  # one turn, and it stops there
        assert [r["turn"] for r in hunt.read(hunt3.AGAIN)] == [str(n) for n in range(2, turn + 1)]
    assert not hunt3.second_look(target) and calls == [hunt3.from_the_disk] * 3
    first, again = hunt.read(hunt3.PHOTOS), hunt.read(hunt3.AGAIN)
    hunt3.separate(first, again)
    with pytest.raises(SystemExit, match="same run"):
        hunt3.separate(first, [again[0] | {"run": "first"}])


def test_two_runs_that_disagree_give_no_answer(tmp_path, monkeypatch):
    path, answers = tmp_path / "cut.json", iter(["5", "5", "5", "6"])
    monkeypatch.setattr(hunt3, "another_run", lambda *_: path.write_text(next(answers)) and 0)
    hunt3.twice("cut", path)
    with pytest.raises(SystemExit, match="different"):
        hunt3.twice("cut", path)


@pytest.fixture
def asking(tmp_path, monkeypatch):
    fresh = hunt.Asking()
    fresh.stop, fresh.hands = tmp_path / "stop", 1
    monkeypatch.setattr(hunt, "ASKING", fresh)
    return fresh


def test_it_stops_asking_when_the_archive_is_down_or_by_hand(tmp_path, monkeypatch, asking):
    asked = []

    def down(name, window, p, *_):
        asked.append(p["pid"])
        raise hunt.NoAnswer("502")

    monkeypatch.setattr(hunt, "position", lambda name, ra, dec: (ra, dec))
    monkeypatch.setattr(hunt, "photos", lambda *_: [{"pid": str(n)} for n in range(20)])
    monkeypatch.setattr(hunt, "one", down)
    target = [{"name": "x", "ra": 1.0, "dec": 1.0, "mjd0": 59000.0}]
    assert hunt.run(["A"], target, tmp_path / "t.csv", fields=hunt3.FIELDS) == 20 and len(asked) == 3
    assert hunt.read(tmp_path / "t.csv") == []  # no photo is written down as a bad one
    asking.failed = 0
    asking.stop.touch()
    assert hunt.run(["A"], target, tmp_path / "t.csv", fields=hunt3.FIELDS) and len(asked) == 3
    with pytest.raises(SystemExit, match="by hand"):
        hunt3.wait_for_the_archive()


def test_the_pauses_grow(monkeypatch, asking):
    slept, answers = [], iter([OSError()] * 8 + [io.BytesIO(b"here")])

    def answer(*_, **__):
        if isinstance(a := next(answers), OSError):
            raise a
        return a

    monkeypatch.setattr(hunt3.urllib.request, "urlopen", answer)
    monkeypatch.setattr(hunt3.time, "sleep", slept.append)
    asking.failed = 3
    hunt3.wait_for_the_archive()
    assert sum(slept) / 60 == 1 + 2 + 5 + 10 + 20 + 30 + 60 + 60 and not asking.paused()


def test_a_file_that_is_there_after_all_leaves_the_table(tmp_path, monkeypatch):
    monkeypatch.setattr(hunt3, "PHOTOS", tmp_path / "photos.csv")
    monkeypatch.setattr(hunt3, "supernovas", lambda: [{"name": "x", "ra": 1.0, "dec": 1.0, "mjd0": 59000.0}])
    monkeypatch.setattr(hunt, "position", lambda name, ra, dec: (ra, dec))
    monkeypatch.setattr(hunt, "photos", lambda *_: [{"pid": n} for n in "123"])
    monkeypatch.setattr(hunt, "difference", lambda p, *_: p["pid"] == "2")
    monkeypatch.setattr(hunt, "address", lambda p: p["pid"])
    monkeypatch.setattr(hunt, "ask", lambda url: b"psf")
    gone = {"status": "no difference image", "run": "r"}
    hunt3.write(hunt3.PHOTOS, [photo("x", "A", "1", 1, run="r"), photo("x", "A", "2", 0, **gone), photo("x", "A", "3", 0, **gone)])
    hunt3.absent()
    assert [r["pid"] for r in hunt.read(hunt3.PHOTOS)] == ["1", "3"]


def test_every_photo_of_the_power_cut_is_measured_again():
    rows = [photo("x", "C", "1", 0, run=min(hunt3.POWER_CUTS)), photo("x", "C", "2", 0, run="other"), photo("x", "C", "3", 0, run=min(hunt3.POWER_CUTS), status="no difference image")]
    assert hunt3.owed(rows, rows, []) == {("x", "C", "1"), ("x", "C", "3")}
    same = [r | {"turn": "2", "run": "later"} for r in rows if r["run"] in hunt3.POWER_CUTS]
    assert hunt3.owed(rows, rows, same) == set() and hunt3.settle(rows, same) == (rows, {})
