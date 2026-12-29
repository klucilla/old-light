"""The daily story, without internet: every answer is written here. The contract is docs/daily.md."""

import datetime as dt
import importlib.util
import io
import json
import sys
import urllib.error
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pytest
from PIL import Image

from planets import daily, moving, scenes
from planets.archive import ROOT
from planets.daily import EU, NASA, OEC

DAY = dt.date(2026, 12, 28)
spec = importlib.util.spec_from_file_location("robot", ROOT.parents[1] / "tools" / "daily" / "robot.py")
robot = importlib.util.module_from_spec(spec)
sys.path.insert(0, str(ROOT.parents[1] / "tools" / "daily"))  # the robot has a neighbour, night.py
spec.loader.exec_module(robot)

NASA_ROW = {"planet": "Test b", "pl_rade": "2.5", "pl_radelim": "0", "pl_orbsmax": "0.1", "pl_eqt": "900", "pl_bmasse": "8", "pl_rade_reflink": "Somebody et al. 2026"}


def text(rows: list[dict]) -> bytes:
    columns = list(dict.fromkeys(c for r in rows for c in r))
    lines = [",".join(columns)] + [",".join(f'"{r.get(c, "")}"' for c in columns) for r in rows]
    return "\n".join(lines).encode()


def plate_file() -> bytes:
    cards = ["SIMPLE  =                    T", "BITPIX  =                   16", "NAXIS   =                    2", "NAXIS1  =                   96",
             "NAXIS2  =                   60", "DATE-OBS= '1953-05-14T06:45:00' / the night", "END"]  # fmt: skip
    head = "".join(c.ljust(80) for c in cards).ljust(2880).encode()
    pixels = np.random.default_rng(1).integers(3000, 5000, (60, 96))
    pixels[28:33, 45:51] = 15000
    return head + pixels.astype(">i2").tobytes()


class World:
    """Every site that the collector may ask, with the catalogs as they were when we looked."""

    def __init__(self, changes: list[dict] = (), cells: dict | None = None, read: str = "2026-12-28", nasa: list[dict] = ()):
        self.changes, self.read, self.asked = list(changes), read, []
        rows: dict[str, dict] = {NASA: {r["planet"]: dict(r) for r in nasa}, EU: {}, OEC: {}}
        for name in ("01-slips.csv", "01-other-quantity.csv"):
            for r in daily.table(ROOT / "hunts" / name):
                row = rows[r["catalog"]].setdefault(r["name_in_catalog"], {"planet": r["name_in_catalog"]})
                row[r["column"]] = (cells or {}).get((r["catalog"], r["name_in_catalog"], r["column"]), r["listed"])
                if r["column"].startswith("star "):
                    row["star names"] = r["name_in_catalog"]
        self.rows = {name: list(found.values()) for name, found in rows.items()}

    def __call__(self, url: str, **_) -> bytes:
        self.asked.append(url)
        if url.startswith(daily.DIARY):
            name = url.removeprefix(daily.DIARY)
            if name == "last-read.json":
                return json.dumps(dict.fromkeys(daily.FILES, self.read)).encode()
            if name.startswith("changes/"):
                found = [c for c in self.changes if c["date"].startswith(name[8:15])]
                if not found:
                    raise urllib.error.HTTPError(url, 404, "no changes in this month", {}, None)
                return text(found)
            return text(self.rows[next(c for c, f in daily.FILES.items() if f == name)])
        if url.startswith(daily.SKY):
            spots = np.random.default_rng(int(float(parse_qs(urlsplit(url).query)["ra"][0]))).integers(0, 40, (75, 120, 3)).astype("uint8")
            out = io.BytesIO()
            Image.fromarray(spots).resize((960, 600)).save(out, "JPEG")
            return out.getvalue()
        if url.startswith(daily.PLATES):
            return plate_file()
        assert url.startswith(daily.TAP), url
        star = {"ra": "150.1", "dec": "20.2", "sy_pmra": "100", "sy_pmdec": "-50", "disc_pubdate": "2026-11", "pl_orbper": "12.3"}
        return text([star | {"disc_refname": "<a refstr=X href=https://example.org/paper target=ref>Somebody et al. 2026</a>"}])


def change(what="changed", planet="Test b", column="pl_rade", before="", now="", catalog=NASA, date="2026-12-28", since="2026-12-27") -> dict:
    return {"date": date, "since": since, "catalog": catalog, "planet": planet, "what": what, "column": column, "before": before, "now": now}


def told(tmp_path, world, state=None, day=DAY):
    key, story, pictures = daily.choose(day, state or {}, world)
    daily.write(tmp_path, {"day": f"{day}", **story}, pictures)
    return key, story


def passes(folder, day=DAY):
    """The robot takes this story: it stops the test with its own reason when it does not."""
    return robot.check(folder, f"{day}")


@pytest.fixture(autouse=True)
def the_earth_of_a_release(monkeypatch):
    """The file of a release has no photos (see DATA.md), and the map of the Earth is one. A blue ball is enough for these tests."""
    if not scenes.EARTH.is_file():
        monkeypatch.setattr(scenes, "earth_map", lambda: np.full((36, 72, 3), (60.0, 110.0, 200.0)))


# ---------------------------------------------------------------- one of our possible errors


def test_with_no_change_a_possible_error_is_told(tmp_path):
    key, story = told(tmp_path, World())
    assert story["claim"] in daily.open_claims() and key.startswith(story["claim"])
    assert [p["when"] for p in story["photos"]] == ["before", "after", "now"] and all(p["drawn"] for p in story["photos"])
    assert story["photos"][2]["date"] == "2026-12-28"
    assert passes(tmp_path)["seal"] == "possible-error"


def test_the_same_day_gives_the_same_story(tmp_path):
    key, _ = told(tmp_path / "a", World())
    again, _ = told(tmp_path / "b", World(), {key: "2026-12-28"})  # the robot runs again, with the memory of the first run
    assert again == key
    for name in ("story.json", "before.webp", "after.webp", "now.webp"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_a_second_run_never_tells_another_story():
    assert daily.choose(DAY, {"new/Test b": "2026-12-28"}, World()) is None  # it was told today, and now it does not come


def test_what_was_told_does_not_come_back(monkeypatch):
    monkeypatch.setattr(daily, "draw", lambda *_: None)
    world, state, keys = World(), {}, []
    while answer := daily.choose(DAY, state, world):
        keys.append(answer[0])
        state[answer[0]] = "2026-12-27"
    assert len(keys) == len(set(keys)) == len({r["planet"] for r in daily.ours()}) > 40
    kinds = [daily.family(r["kind"]) for r in daily.queue(daily.ours())]
    assert all(a != b for a, b in zip(kinds[:30], kinds[1:30]))  # two days in a row do not look the same


@pytest.mark.parametrize("status", ["same", "fixed"])
def test_every_story_of_the_list_keeps_the_rules(monkeypatch, status):
    monkeypatch.setattr(daily, "draw", lambda *_: None)
    monkeypatch.setattr(robot, "picture", lambda *_: {})
    for r in daily.ours():
        story, _ = daily.claim_story(r, r["wrong"] if status == "same" else r["right"], status, "2026-12-28", None)
        monkeypatch.setattr(robot.Path, "read_text", lambda *_, story=story, **__: json.dumps({"day": "2026-12-28", **story}))
        monkeypatch.setattr(robot, "claim_status", lambda _: "possible-error")
        robot.check(ROOT, "2026-12-28")
        monkeypatch.undo()
        monkeypatch.setattr(daily, "draw", lambda *_: None)
        monkeypatch.setattr(robot, "picture", lambda *_: {})


def test_a_corrected_list_is_news_and_comes_first(tmp_path):
    r = next(r for r in daily.ours() if r["planet"] == "TOI-451 d")
    cell = (r["catalog"], r["name_in_catalog"], r["column"])
    fixed = f"{r['right'] / r['unit']}"
    world = World([change(planet=cell[1], column=cell[2], before=r["listed"], now=fixed, catalog=cell[0])], {cell: fixed})
    key, story = told(tmp_path, world)
    assert key == f"fixed/{r['key']}" and "has changed" in story["photos"][2]["phrase"]["en"]
    passes(tmp_path)


def test_a_number_nobody_expected_is_not_told():
    first = daily.queue(daily.ours())[0]
    cell = (first["catalog"], first["name_in_catalog"], first["column"])
    assert daily.choose(DAY, {}, World(cells={cell: "0.777"}))[0] != first["key"]
    assert daily.state_of(first, first["wrong"]) == "same" and daily.state_of(first, first["right"]) == "fixed"
    assert daily.state_of(first, None) is None and daily.state_of(first, first["wrong"] * 3) is None


def test_a_claim_that_closed_is_not_told(monkeypatch):
    first = daily.queue(daily.ours())[0]
    monkeypatch.setattr(daily, "open_claims", lambda: {r["claim"] for r in daily.table(ROOT / "hunts" / "01-slips.csv")} - {first["claim"]})
    assert first["claim"] not in {r["claim"] for r in daily.ours()}


# ---------------------------------------------------------------- what changed in a catalog


def test_a_new_size_is_news(tmp_path):
    world = World([change(before="5.0", now="2.5")], nasa=[NASA_ROW])
    key, story = told(tmp_path, world)
    assert key.startswith("changed/") and "claim" not in story
    assert [p["date"] for p in story["photos"]] == ["2026-12-27", "2026-12-28", "2026-12-28"]
    passes(tmp_path)


def test_a_new_planet_is_news_with_a_real_plate(tmp_path):
    world = World([change("new", column="")], nasa=[NASA_ROW])
    key, story = told(tmp_path, world)
    before, after, now = story["photos"]
    assert key == "new/Test b" and "drawn" not in before and after["drawn"] and now["drawn"]
    assert (before["date"], after["date"], after["source"]["url"]) == ("1953-05", "2026-11", "https://example.org/paper")
    passes(tmp_path)


def test_a_new_planet_without_its_plate_does_not_stop_the_day():
    world = World([change("new", column="")], nasa=[NASA_ROW])

    def ask(url, **options):
        if url.startswith(daily.PLATES):
            raise urllib.error.HTTPError(url, 503, "off the air", {}, None)
        return world(url, **options)

    assert daily.choose(DAY, {}, ask)[0].split("/")[0] in daily.open_claims()


@pytest.mark.parametrize(
    "changes, row",
    [
        ([change(before="2.6", now="2.5")], {}),  # too small to see
        ([change(before="5.0", now="2.5")], {"pl_radelim": "1"}),  # only a limit
        ([change(before="5.0", now="2.5")], {"pl_rade_reflink": "Calculated Value"}),  # a program made it from another number
        ([change(before="5.0", now="2.4")], {}),  # the catalog has changed again
        ([change(before="5.0", now="2.5", date="2026-12-20")], {}),  # old news
        ([change(before="", now="2.5")], {}),  # a number that was not there before
        ([change("gone", column="")], {}),
    ],
)
def test_what_is_not_news(changes, row):
    key, _, _ = daily.choose(DAY, {}, World(changes, nasa=[NASA_ROW | row]))
    assert key.split("/")[0] in daily.open_claims()


def test_an_old_diary_is_not_called_today():
    with pytest.raises(ValueError, match="2026-12-20"):
        daily.choose(DAY, {}, World(read="2026-12-20"))


# ---------------------------------------------------------------- the program and the archive


def test_the_way_out(tmp_path, monkeypatch, capsys):
    def run(**world):
        monkeypatch.setattr(daily.choose, "__defaults__", (World(**world),))
        monkeypatch.setattr(sys, "argv", ["daily", "--day", "2026-12-28", "--state", str(tmp_path / "state"), "--out", str(tmp_path / "out")])
        code, said = daily.main(), capsys.readouterr()
        return code, (said.out + "\n" + said.err).strip().splitlines()[-1]  # as the robot reads it

    assert run()[0] == 0
    state = json.loads((tmp_path / "state" / "told.json").read_text(encoding="utf-8"))
    assert list(state.values()) == ["2026-12-28"]
    code, why = run(read="2026-12-01")
    assert code == 1 and "2026-12-01" in why
    everything = {r["key"]: "2026-12-01" for r in daily.ours()}
    (tmp_path / "state" / "told.json").write_text(json.dumps(everything), encoding="utf-8")
    assert run()[0] == 3


def test_numbers_are_said_as_people_say_them():
    assert [daily.say(x, "en") for x in (4.07, 45.17, 4290.7, 0.0123, 1.0)] == ["4.1", "45", "4,290", "0.012", "1"]
    assert [daily.say(x, "pt") for x in (4.07, 4290.7)] == ["4,1", "4.290"]
    assert daily.spell(1, "pt") == "uma hora" and daily.spell(10, "en") == "10 hours"


def test_the_archive_is_ready_to_be_shown():
    shelf = [p for p in (ROOT / "daily" / "archive").iterdir() if p.is_dir()]
    assert len(shelf) >= 14
    if not any(photo for p in shelf for photo in p.glob("*.webp")):
        pytest.skip("the file of a release has no photos: see DATA.md")
    stories = [robot.check(p) for p in shelf]
    assert len({s["question"]["en"] for s in stories}) == len(stories)
    assert all(json.loads((p / "story.json").read_text(encoding="utf-8")).get("idea") for p in shelf) and not moving.LEFT & {p.name for p in shelf}
    # Only the story of a row that a catalog corrected can have drawings and a claim.
    others = [s for s in stories if s.get("seal") != "corrected"]
    assert not any(p.get("drawn") for s in others for p in s["photos"]) and not any(s.get("claim") for s in others)


def test_the_worlds_are_drawn_to_scale():
    dark = Image.new("RGB", (960, 600))
    earth, small, large = (np.count_nonzero(np.asarray(scenes.size(dark, "x", (2, 4), v)).astype(int).sum(axis=2) > 60) for v in (0.01, 2, 4))
    assert 1.8 < ((large - earth) / (small - earth)) ** 0.5 < 2.2


@pytest.mark.parametrize("kind, values", [("size", (2, 4)), ("size", (1.1, 1.5)), ("orbit", (0.01, 0.1)), ("angle", (1, 2)), ("walk", (30, 1200)), ("shape", (0.05, 0.6)), ("shadow", (0.02, 0.3))])
def test_what_matters_is_in_the_middle(kind, values):
    """On a computer the page cuts the two sides of a picture."""
    for world, ghost in (values, values[::-1]):
        picture = np.asarray(daily.draw(Image.new("RGB", (960, 600)), kind, "x", values, world, ghost)).astype(int).sum(axis=2)
        columns = np.flatnonzero((picture > 330).any(axis=0))
        assert columns.min() >= scenes.LEFT - 4 and columns.max() <= scenes.RIGHT + 4
