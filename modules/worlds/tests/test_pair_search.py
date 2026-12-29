"""The search of every day, without the internet: which pair, what is a lead, and what the robot gets."""

import csv
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest

from worlds import pair_search as search

HUNTS = Path(__file__).resolve().parents[1] / "hunts"
TOOLS = Path(__file__).resolve().parents[3] / "tools/daily"
DAY = "2026-12-30"


def rows(name: str) -> list[dict]:
    with (HUNTS / f"{name}.csv").open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def event(score=20.0, halo=12.0, light=-0.05, **more) -> dict:
    return {"score": score, "halo": halo, "light": light, "column": 2710, "line": 10234, "piece": 1, "lat": -10.65, "lon": 355.83} | more


@pytest.fixture
def archive(monkeypatch):
    """A quiet archive: no new photos, and strips of 50.4 km2 with the leads we plant."""
    here = SimpleNamespace(leads=[], refused=0, broken={}, asked=[], newest=search.NEWEST)

    def compare(before, after):
        here.asked.append(f"{before}-{after}")
        trouble = here.broken.get(f"{before}-{after}")
        if isinstance(trouble, Exception):
            raise trouble
        return {"pair": f"{before}-{after}", "dates": ["2014-02-16", "2023-08-03"], "km2": 0 if trouble == "blind" else 50.4, "refused": here.refused, "events": here.leads, "leads": here.leads}

    monkeypatch.setattr(search, "compare", compare)
    monkeypatch.setattr(search, "count_from", lambda date: int(date <= here.newest))
    return here


def searched(out: Path) -> dict:
    """What the robot accepts, by its own check."""
    sys.path.insert(0, str(TOOLS))
    spec = importlib.util.spec_from_file_location("robot", TOOLS / "robot.py")
    robot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(robot)
    return robot.check_search(out / "search.json", "worlds")


def names(k: int) -> str:
    row = rows("daily-pairs")[k]
    return f"{row['before_img']}-{row['after_img']}"


def test_the_cut_on_everything_that_people_already_looked_at():
    kept = []
    for hunt in ("hunt", "hunt2"):
        words = {r["event"]: r["word"] for r in rows(f"{hunt}-seen")}
        kept += [words[r["event"]] for r in rows(f"{hunt}-events") if search.is_lead({k: float(r[k]) for k in ("score", "halo", "light")})]
    assert kept == ["mark"] * 11


def test_a_lead_is_always_an_event_of_the_hunts():
    assert search.is_lead(event()) and search.is_lead(event(halo=5.0, light=0.05, score=11.0))
    assert not search.is_lead(event(halo=4.9, light=0.4)) and not search.is_lead(event(score=9.9)) and not search.is_lead(event(halo=8.9))


def test_the_list_has_no_ground_twice():
    both = rows("daily-practice") + rows("daily-pairs")
    assert len({(r["before_img"], r["after_img"]) for r in both + rows("daily-quiet") + rows("hunt") + rows("hunt2")}) == len(both) + len(rows("daily-quiet")) + 60
    assert all(30 <= float(r["km2"]) <= 100 and float(r["m_per_pixel"]) <= 1 for r in both)


def test_one_pair_a_day_and_the_same_day_gives_the_same(archive, tmp_path):
    archive.leads, archive.refused = [event()], 2
    for day, k in ((DAY, 0), (DAY, 0), ("2027-01-04", 1), ("2027-01-05", 2), (DAY, 0)):
        out = tmp_path / "out"
        search.run(day, tmp_path / "state", out)
        assert archive.asked[-1] == names(k)
    found = searched(out)
    assert found["looked"] == 50 and found["left_out"][0]["n"] == 2
    assert found["leads"][0]["id"] == f"{names(0)}-1-2710-10234".lower()
    assert set(json.loads((tmp_path / "state/searched.json").read_text())["pairs"]) == {DAY}


def test_a_pair_that_cannot_be_compared_gives_its_place(archive, tmp_path):
    archive.broken = {names(0): LookupError("gone"), names(1): "blind"}
    search.run(DAY, tmp_path / "state", tmp_path / "out")
    assert archive.asked == [names(0), names(1), names(2)] and searched(tmp_path / "out")["left_out"][0]["n"] == 2
    search.run("2026-12-31", tmp_path / "state", tmp_path / "out")
    assert archive.asked[-1] == names(3)


def test_an_archive_that_is_out_counts_nothing(archive, tmp_path):
    archive.broken = {names(0): HTTPError("", 503, "out", {}, None)}
    with pytest.raises(HTTPError):
        search.run(DAY, tmp_path / "state", tmp_path / "out")
    assert not (tmp_path / "state").exists() and not (tmp_path / "out").exists() and len(archive.asked) == 1


def test_too_many_leads_is_an_error(archive, tmp_path):
    archive.leads = [event(column=k * 1000) for k in range(6)]
    with pytest.raises(RuntimeError, match="something broke"):
        search.run(DAY, tmp_path / "state", tmp_path / "out")
    assert not (tmp_path / "state").exists()


def test_new_photos_go_first_for_30_days(archive, tmp_path, monkeypatch):
    new = SimpleNamespace(before=SimpleNamespace(name="M1L"), after=SimpleNamespace(name="M2R"))
    since = []
    monkeypatch.setattr(search, "newest_pair", lambda state, day, used: since.append(state["release"]) or (None if "M1L-M2R" in used else new))
    archive.newest = "2026-12-15"
    for day in ("2027-03-16", "2027-03-17", "2027-04-14", "2027-04-15"):
        search.run(day, tmp_path / "state", tmp_path / "out")
    assert archive.asked == ["M1L-M2R", names(0), names(1), names(2)]
    assert since == [{"since": search.NEWEST, "day": "2027-03-16"}] * 3  # on day 30 it goes back to the list
    assert json.loads((tmp_path / "state/searched.json").read_text())["newest"] == "2026-12-15"


def test_the_end_of_the_list(archive, tmp_path, monkeypatch):
    monkeypatch.setattr(search, "listed", lambda used: None)
    with pytest.raises(search.Nothing):
        search.run(DAY, tmp_path / "state", tmp_path / "out")


def test_measures_again_the_same_place(archive, tmp_path, monkeypatch):
    monkeypatch.setattr(search, "lookup", lambda name: SimpleNamespace(across=0.8, down=0.8))
    archive.leads = [event(column=2720, score=19.0), event(column=4000)]
    first = search.numbers(event())
    search.again("m1147175161l-m1445680307l-1-2710-10234", tmp_path)
    told = json.loads((tmp_path / "again.json").read_text())["numbers"]
    assert told["strength"] == 19.0 and set(told) == set(first)
    archive.leads = [event(column=4000)]
    search.again("m1147175161l-m1445680307l-1-2710-10234", tmp_path)
    assert json.loads((tmp_path / "again.json").read_text())["numbers"]["strength"] == 0
    with pytest.raises(ValueError):
        search.again("../../x", tmp_path)
