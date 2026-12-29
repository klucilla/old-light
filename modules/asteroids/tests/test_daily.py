"""The daily collector, with answers made here. Nothing goes to the internet."""

import csv
import datetime as dt
import io
import json
import re
from pathlib import Path

import numpy as np
import pytest
from asteroids import adopt, album, daily, drawings, shelf
from PIL import Image

DAY = dt.date(2026, 12, 28)
ANSWERS = Path(__file__).parent / "answers"
FIELDS = "pdes,H,first_obs,condition_code,class,neo,moid,e,a,i,om,w,per_y,n_obs_used".split(",")


def row(name="2026 ME4", first_obs="2007-01-24", kind="MBA", **more):
    return dict(zip(FIELDS, [name, "20.3", first_obs, "0", kind, "N", None, "0.1", "2.5", "8.5", "50", "120", "4", "60"])) | more


# ---------------------------------------------------------------- the two groups


def test_nobody_of_the_queue_can_be_in_a_story():
    queue = daily.queue_names()
    assert len(queue) > 2000
    with (daily.QUEUE / "adopt-queue.csv").open(encoding="utf8") as lines:
        rows = list(csv.DictReader(lines))
    assert not [r["pdes"] for r in rows if daily.ours(r["pdes"], r["first_obs"], queue)]
    assert not [r["pdes"] for r in rows if daily.ours(r["pdes"], r["first_obs"], set())], "the date alone has to be enough"


def test_nobody_who_could_enter_the_queue_one_day_can_be_in_a_story():
    assert daily.QUEUE_BEGINS == adopt.FIRST_SEEN
    assert adopt.ORBIT_CODES == "".join(map(str, range(daily.CODE + 1)))
    for good in ("2018-08-31", "2017-??-??", "1893-10-29"):
        assert daily.ours("x", good, set()), good
    for bad in ("2018-09-01", "2018-??-??", "2018-08-??", "2026-06-09", "2026-??-??", "", None, "????-??-??"):
        assert not daily.ours("x", bad, set()), bad
    assert not daily.ours("x", "1990-01-01", {"x"})


def test_each_story_of_the_archive_has_one_maker_and_none_is_of_the_queue():
    queue = daily.queue_names()
    folders = sorted(p.name for p in shelf.ARCHIVE.iterdir())
    assert folders == sorted([*shelf.STORIES, *album.plans()]) and len(folders) >= 26
    assert not {s["sbdb"] for s in shelf.STORIES.values()} & queue
    assert all(s["seen"] < daily.QUEUE_BEGINS for s in shelf.STORIES.values())


def test_the_archive_says_what_its_makers_say():
    for name, s in shelf.STORIES.items():
        assert json.loads((shelf.ARCHIVE / name / "story.json").read_text("utf8"))["idea"] == s["idea"], name
    raws = []
    for name in album.plans():
        plan = json.loads((album.PLANS / f"{name}.json").read_text("utf8"))
        assert json.loads((album.ARCHIVE / name / "story.json").read_text("utf8")) == album.story(plan), f"build {name} again"
        assert len({(p["raw"], *p["box"]) for p in plan["photos"]}) == 3, f"{name} shows the same view twice"
        raws += {p["raw"] for p in plan["photos"]}  # one montage may give two views to the same story
    assert len(raws) == len(set(raws)), "a photo is in two stories"


def test_the_album_cuts_the_piece_it_was_asked_for():
    photo = Image.new("RGB", (1000, 800), "black")
    photo.paste("white", (500, 0, 1000, 800))
    right = album.cut(photo, [0.5, 0, 1, 0.5])
    assert right.size == (600, 480) and right.getextrema() == ((255, 255),) * 3
    assert album.cut(photo, [0, 0, 1, 1]).size == (960, 768)
    for bad in ([0, 0, 1.1, 1], [0.5, 0, 0.5, 1], [0, 0.6, 1, 0.4]):
        with pytest.raises(ValueError):
            album.cut(photo, bad)


# ---------------------------------------------------------------- a whole day


def fits(pixels, day="1953-09-17"):
    cards = ["SIMPLE  =                    T /FITS: Compliance", "BITPIX  =                   16 /FITS: I*2 Data", f"NAXIS1  = {pixels.shape[1]:20d} /FITS: X",
             f"NAXIS2  = {pixels.shape[0]:20d} /FITS: Y", f"DATE-OBS= '{day}T09:41:00'  /UT date", "END"]  # fmt: skip
    head = "".join(c.ljust(80) for c in cards)
    return head.ljust(-(-len(head) // 2880) * 2880).encode() + pixels.astype(">i2").tobytes()


class Sites:
    """What the four sites would answer. The rock goes around the Sun in a circle, in the plane of the Earth."""

    def __init__(self, rows, edge=False):
        self.rows, self.edge, self.asked = rows, edge, []

    def __call__(self, url, params, **_):
        self.asked.append(url)
        if url == daily.LIST:
            return json.dumps({"fields": FIELDS, "data": [[r[k] for k in FIELDS] for r in self.rows]}).encode()
        if url == daily.HORIZONS:
            if "TLIST" in params:
                days = [float(x) for x in re.findall(r"[\d.]+", params["TLIST"])]
            else:
                begin, end = (daily.julian(dt.date.fromisoformat(params[k].strip("'"))) - 0.5 for k in ("START_TIME", "STOP_TIME"))
                days = np.arange(begin, end + 0.01, daily.STEPS[-1] / 24)
            return ("$$SOE\n" + "\n".join(map(self.line, days)) + "\n$$EOE").encode()
        if url == daily.PLATES:
            photo = np.random.default_rng(1).normal(5000, 200, (353, 565))
            if self.edge:
                photo[:, :60] = 0
            return fits(photo)
        if url == daily.SKY:
            out = io.BytesIO()
            Image.fromarray(np.random.default_rng(2).integers(0, 90, (600, 960, 3), "uint8")).save(out, "JPEG")
            return out.getvalue()
        raise AssertionError(url)

    @staticmethod
    def line(jd):
        rock = 2.5 * np.array([np.cos(jd / 230), np.sin(jd / 230), 0])
        lon = np.degrees(np.arctan2(rock[1], rock[0])) % 360
        us = np.linalg.norm(rock - daily.earth(dt.date.fromordinal(int(jd - 1721425.0))))
        return f"{jd:.6f}, , , {jd / 4 % 360:.6f}, 10.5, {lon:.6f}, 0.0, 2.5, 11.1, {us:.8f}, -7.7, 30.0, 40.0,"


def begin(tmp_path, before=()):
    state, out = tmp_path / "state", tmp_path / "out"
    state.mkdir(), out.mkdir()
    assert daily.run(DAY - dt.timedelta(1), state, out, Sites([row("2026 ZZ1"), *before])) == 3
    return state, out


def test_the_first_day_tells_nothing_and_remembers_everybody(tmp_path):
    state, out = begin(tmp_path, [row()])
    assert not list(out.iterdir())
    assert daily.remembered(state)["2026 ME4"]["since"] == ""
    assert daily.run(DAY, state, out, Sites([row()])) == 3, "who already fitted is not news"


def test_a_new_good_orbit_is_the_news(tmp_path):
    state, out = begin(tmp_path)
    assert daily.run(DAY, state, out, Sites([row()])) == 0
    story = json.loads((out / "story.json").read_text("utf8"))
    assert story["day"] == "2026-12-28" and story["label"] == "story"
    assert [p["date"] for p in story["photos"]] == ["1953-09", "2026-06", "2026-12-28"]
    assert [p.get("drawn", False) for p in story["photos"]] == [False, True, True]
    for p in story["photos"]:
        assert max(map(len, p["phrase"].values())) <= 90
        assert Image.open(out / p["file"]).size == (960, 600) and (out / p["file"]).stat().st_size <= 120_000
    assert daily.remembered(state)["2026 ME4"]["told"] == "2026-12-28"
    first = (out / "story.json").read_bytes()
    assert daily.run(DAY, state, out, Sites([row()])) == 0 and (out / "story.json").read_bytes() == first, "the same day, the same story"
    assert daily.run(DAY + dt.timedelta(1), state, out, Sites([row()])) == 3, "never twice"


def test_the_distance_in_the_words_is_the_one_in_the_drawing(tmp_path):
    state, out = begin(tmp_path)
    daily.run(DAY, state, out, Sites([row()]))
    au = float(Sites.line(daily.julian(DAY)).split(",")[9])
    assert daily.far(au)[1] in json.loads((out / "story.json").read_text("utf8"))["photos"][2]["phrase"]["pt"]
    wrong = daily.horizons("x", daily.moments(daily.julian(DAY)), Sites([]))[0]
    wrong[6] += 0.1
    with pytest.raises(ValueError, match="do not agree"):
        daily.solar_system(row(), wrong, DAY)


def test_an_asteroid_of_the_visitors_is_never_asked_about(tmp_path):
    state, out = begin(tmp_path)
    sites = Sites([row("2026 MX9", "2026-06-20"), row("2026 MX8", "2019-??-??")])
    assert daily.run(DAY, state, out, sites) == 3
    assert sites.asked == [daily.LIST] and not list(out.iterdir())
    assert "2026 MX" not in (state / "good-orbits.csv").read_text("utf8")


def test_a_plate_that_ends_inside_the_picture_is_not_shown(tmp_path):
    state, out = begin(tmp_path)
    assert daily.run(DAY, state, out, Sites([row()], edge=True)) == 3
    assert daily.remembered(state)["2026 ME4"]["no_picture"] == "2026-12-28"


def test_a_site_off_the_air_is_a_failure_and_not_a_quiet_day(tmp_path):
    state, out = begin(tmp_path)
    before = (state / "good-orbits.csv").read_bytes()
    sites = Sites([row()])

    def broken(url, params, **k):
        if url == daily.PLATES:
            raise OSError("off the air")
        return sites(url, params, **k)

    with pytest.raises(OSError, match="off the air"):
        daily.run(DAY, state, out, broken)
    assert (state / "good-orbits.csv").read_bytes() == before


# ---------------------------------------------------------------- small things


def test_the_half_of_the_month_is_in_the_name():
    halves = daily.halves(DAY)
    assert halves["2026 Q"] == (dt.date(2026, 8, 16), dt.date(2026, 8, 31))
    assert halves["2026 Y"] == (dt.date(2026, 12, 16), dt.date(2026, 12, 31))
    assert "2026 I" not in halves and "2026 L" not in halves
    assert "2026 Y" in daily.halves(dt.date(2027, 1, 5)) and "2027 A" in daily.halves(dt.date(2027, 1, 5))


def test_a_half_month_that_is_not_over_waits():
    memory = {"2026 YA1": {"class": "MBA", "since": "2026-12-28", "told": "", "no_picture": ""}}
    assert not daily.order([row("2026 YA1")], memory, DAY)
    assert daily.order([row("2026 YA1")], memory, dt.date(2027, 1, 1))


def test_what_the_numbers_say():
    assert daily.far(0.5) == ("75 million km", "75 milhões de km")
    assert daily.far(31.0) == ("4.6 billion km", "4,6 bilhões de km")
    assert daily.size(17.75)[0] == "1 km"
    assert abs(np.linalg.norm(daily.earth(dt.date(2026, 1, 3))) - 0.9833) < 1e-3  # the day the Earth is closest to the Sun
    assert daily.apart(10, 0, 100, 0) == pytest.approx(90)


def test_the_drawn_orbit_has_the_sun_in_its_place():
    r = np.linalg.norm(drawings.ellipse(2.5, 0.4, 30, 80, 200), axis=1)
    assert r.min() == pytest.approx(1.5, abs=1e-3) and r.max() == pytest.approx(3.5, abs=1e-3)


def test_a_wide_screen_does_not_cut_what_matters():
    rows = daily.horizons("x", {"START_TIME": "'2026-06-16'", "STOP_TIME": "'2026-07-01'"}, Sites([]))
    w = daily.walk(rows)
    assert np.ptp(w["x"]) * drawings.W / w["wide"] <= drawings.MIDDLE and abs(w["x"].max() + w["x"].min()) < 1e-9
    subject = Image.new("RGB", (900, 300))
    subject.paste((255, 255, 255), (600, 100, 800, 160))
    seen = np.asarray(drawings.portrait(subject, (600, 100, 800, 160)).convert("L")) > 128
    columns = np.flatnonzero(seen.any(axis=0))
    assert abs(columns.mean() - drawings.W / 2) < 2 and len(columns) <= drawings.MIDDLE + 2


# ---------------------------------------------------------------- small real answers, kept on 28 December 2026 in tests/answers


def kept(name):
    return lambda *_, **__: (ANSWERS / name).read_bytes()


def test_the_real_answer_of_horizons():
    then, now = daily.horizons("DES=2026 ME4;", {}, kept("horizons-with-error.txt"))
    assert then[1:3] == pytest.approx([211.550308, -9.595774]) and then[7] == pytest.approx(np.hypot(0.399, 0.155))
    assert now[3:7] == pytest.approx([79.825822, -2.195602, 1.471401657, 0.600094521])
    daily.solar_system(row(), now, DAY)  # it stops if the drawing and the distance do not agree
    then, now = daily.horizons("DES=2026 MP4;", {}, kept("horizons-without-error.txt"))
    assert np.isnan(then[7]) and now[6] == pytest.approx(1.947548199)


def test_the_real_list_of_jpl():
    rows = daily.good_orbits(DAY, kept("sbdb.json"))
    assert len(rows) == 5 and {r["first_obs"] for r in rows} >= {"2007-01-24", "2010-??-??"}


def test_the_real_header_of_a_plate():
    head = (ANSWERS / "plate-header.txt").read_bytes()
    pixels = np.arange(847 * 530).reshape(530, 847) % 30000
    photo, cards = daily.opened(head + pixels.astype(">i2").tobytes())
    assert (photo == pixels).all() and cards["DATE-OBS"] == "1950-06-18T09:92:00"  # not a real hour, so only the day is read
