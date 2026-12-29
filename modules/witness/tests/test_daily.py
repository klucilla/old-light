"""The daily story, without the internet: the photos here are made up, in the form the real ones have."""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from witness import daily, hunt

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "daily"))
import robot  # noqa: E402

DAY, NIGHT = "2026-12-29", dt.date(2026, 10, 30)
START = daily.mjd_of(NIGHT)
AFTER = dt.datetime(2026, 12, 29, 15, tzinfo=dt.UTC)


def shot(pid="1", band="zr", hour=0.3, ra="10.0", dec="20.0", start=START):
    return {"pid": pid, "expid": pid, "obsjd": f"{start + 2400000.5 + hour}", "exptime": "30", "filefracday": f"2026103{pid.zfill(7)}", "field": "600", "filtercode": band,
            "ccdid": "5", "imgtypecode": "o", "qid": "2", "seeing": "2.0", "ra": ra, "dec": dec}


def star(name="SN2026abc", days=4.0, z=0.03, kind="SN Ia", photos=None):
    return {"name": name, "oid": "ZTF" + name[2:], "ra": 10.05, "dec": 20.05, "type": kind, "peak": 17.0, "z": z, "photos": photos or [shot("1", "zg"), shot("2", "zr", 0.32)], "first": START + days, "days": days}


def light(oid="ZTF2026abc", steps=((5, 18.5), (20, 17.0), (55, 18.0))):
    return [{"mjd": START + d + 0.3 + (b == "r") / 100, "band": b, "mag": m, "photo": f"{d}{b}", "oid": oid, "zp": 26.2} for d, m in steps for b in "gr"]


def sky(brightness=0.0, seed=1):
    j, i = np.mgrid[:63, :63]
    rng = np.random.default_rng(seed)
    return 200 + 3 * rng.normal(size=(63, 63)) + 60 * np.exp(-((i - 45) ** 2 + (j - 40) ** 2) / 60) + brightness * np.exp(-((i - 31) ** 2 + (j - 31) ** 2) / 3)


def measure(snr, away=0.2, window="hunt", pid="1", **more):
    return {"name": "SN2026abc", "window": window, "pid": pid, "exposure": f"2026103{pid.zfill(7)}", "mjd": START + 0.3, "band": "zr", "field": "600", "ccd": "5", "q": "2",
            "status": "ok", "flux": snr * 10.0, "noise": 10.0, "away": away, "sum": "aa"} | more


@pytest.fixture
def world(monkeypatch):
    """One supernova, photographed on the night that opened and noticed four days later. `signal` is what the photos of the night say."""
    w = {"signal": {"1": 0.4, "2": 1.1}, "before": [0.0] * 12, "public": [], "rocks": [], "stars": [star()], "curve": light(), "rubin": [], "asked": []}

    def one(name, window, p, ra, dec, t0, get):
        w["asked"].append((name, window, p["pid"]))
        snr = w["signal"][p["pid"]] if window == "hunt" else w["before"][int(p["pid"]) - 100]
        return measure(snr, window=window, pid=p["pid"], band=p["filtercode"], name=name, exposure=p["filefracday"])

    def alert(camera, what, **of):
        if what == "public":
            return w["public"]
        if what == "curve":
            return w["curve"] if camera == "ztf" else w["rubin"]
        if camera == "rubin":
            return sky(300, 9)[16:46, 16:46]
        return sky(400 if of["photo"].startswith("20") else 150, 3)

    monkeypatch.setattr(daily, "get", lambda *a, **k: pytest.fail("a test asked the internet"))
    monkeypatch.setattr(hunt, "ask", lambda *a, **k: pytest.fail("a test asked the internet"))
    monkeypatch.setattr(hunt, "one", one)
    monkeypatch.setattr(hunt, "asteroids", lambda *a: w["rocks"])
    monkeypatch.setattr(daily, "hunt_list", lambda s, start: [shot(str(100 + k), "zgzr"[k % 2 * 2:][:2], start=start - 380 + k) for k in range(len(w["before"]))])
    monkeypatch.setattr(daily, "alert", alert)
    monkeypatch.setattr(daily, "tonight", lambda s, p: (sky(0, int(p["pid"])), 26.2))
    monkeypatch.setattr(daily, "pieces", lambda night: [shot("1", "zg"), shot("2", "zr", 0.32)])
    monkeypatch.setattr(daily, "supernovas", lambda night: [])
    monkeypatch.setattr(daily, "awake", lambda places: True)
    monkeypatch.setattr(daily, "later", lambda known, shot: w["stars"])
    return w


def told(tmp_path, name="out"):
    return json.loads((tmp_path / name / "story.json").read_text("utf-8"))


def test_the_night_that_is_whole():
    assert daily.newest(dt.date(2026, 12, 29), AFTER) == NIGHT
    assert daily.newest(dt.date(2026, 12, 29), AFTER.replace(hour=13)) == dt.date(2026, 10, 29)
    assert daily.day_of(START + 0.3) == NIGHT


def test_a_place_in_the_gap_between_two_pieces_was_not_photographed():
    p = shot()
    assert daily.inside(p, 10.2, 20.3) and daily.inside(p, 10.0, 20.42)
    assert not daily.inside(p, 10.0, 20.45) and not daily.inside(p, 190.0, 20.0)
    assert daily.inside(shot(ra="0.1", dec="0"), 359.9, 0.1)


def test_only_supernovas_that_ztf_noticed_after_the_night(monkeypatch):
    first = {"ZTFa": START + 3.2, "ZTFb": START - 5, "ZTFc": START + 1.2, "ZTFk": START + 2}
    monkeypatch.setattr(daily, "get", lambda url, params: json.dumps({"items": [{"oid": o, "firstmjd": t, "meanra": 10.0, "meandec": 20.0} for o, t in first.items() if ("oid", o) in params]}).encode())
    known = [{"name": n, "oid": o, "ra": ra, "dec": 20.1} for n, o, ra in (("SNa", "ZTFa", 10.1), ("SNb", "ZTFb", 10.1), ("SNc", "ZTFc", 10.1), ("SNd", "ZTFd", 40.0), ("SN2024jz", "ZTFk", 10.1))]
    assert [s["name"] for s in daily.later(known, [shot()])] == ["SNc", "SNa"]  # not SNb, already known. Not SNd, elsewhere. Not SN 2024jz, by decision of the owner


def test_the_rule_of_the_two_steps():
    assert daily.passes([5.0, 5.1]) and daily.passes([10.0]) and not daily.passes([9.9, 4.9]) and not daily.passes([])
    quiet = [measure(0.1 * (-1) ** k, window="A", pid=str(100 + k)) for k in range(12)]
    assert daily.judge([measure(12)], quiet)[0]
    assert not daily.judge([measure(12)], quiet[:2])[0]  # not enough of the year before: no answer, so no lead
    assert not daily.judge([measure(12)], [*quiet[:11], measure(13, window="A", pid="111")])[0]  # the place alone does as much
    assert not daily.judge([measure(12, away=2.0)], quiet)[0]
    assert not daily.judge([measure(12, band="zg")], quiet)[0]  # no zero level in its own filter


def test_a_star_that_is_already_there_is_a_lead_and_nothing_more(world, tmp_path):
    world["signal"] = {"1": 12.0, "2": 15.5}
    assert "lead" in daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    story = told(tmp_path)
    assert story["label"] == "lead" and story["question"] == daily.WAS_IT and "claim" not in story
    assert "not checked" in story["how"][0]["en"] and "ainda não conferida" in story["how"][0]["pt"] and "15,5 vezes" in story["how"][0]["pt"]
    robot.check(tmp_path / "out")
    kept = json.loads((tmp_path / "state" / "leads.json").read_text("utf-8"))
    assert [h["snr"] for h in kept[0]["hits"]] == [12.0, 15.5]


@pytest.mark.parametrize("change, why", [
    ({"before": [12.0] * 12}, "year before"), ({"before": [0.1] * 2}, "year before"), ({"signal": {"1": 0.0, "2": 6.0}}, "between 3"),
    ({"signal": {"1": 0.0, "2": 15.0}, "rocks": ["Ceres"]}, "asteroid"), ({"public": [{"mjd": START + 0.3, "snr": 6.0}]}, "already public")])
def test_what_is_not_a_lead_is_not_a_story_either(world, change, why):
    world["signal"] = {"1": 12.0, "2": 15.5}
    world.update(change)
    line = daily.answer(star(), NIGHT)
    assert line["answer"] == "unclear" and why in line["why"]


def test_a_number_that_does_not_repeat_does_not_count(world, monkeypatch):
    world["signal"] = {"1": 12.0, "2": 15.5}
    once, calls = hunt.one, []

    def shaky(name, window, p, *rest):
        calls.append((window, p["pid"]))
        return once(name, window, p, *rest) | ({"sum": "bb"} if calls.count((window, p["pid"])) > 1 else {})
    monkeypatch.setattr(hunt, "one", shaky)
    assert "not the same" in daily.answer(star(), NIGHT)["why"]


def test_the_story_of_a_star_that_was_not_there(world, tmp_path):
    daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    story = told(tmp_path)
    robot.check(tmp_path / "out")
    assert story["label"] == "story" and [p["date"] for p in story["photos"]] == ["2026-10-30", "2026-11-19", "2026-12-24"]
    assert "20 days later" in story["photos"][1]["phrase"]["en"] and "se apagando" in story["photos"][2]["phrase"]["pt"]
    assert "1.1 times the noise" in " ".join(p["en"] for p in story["how"])
    assert "17.0 in the filter g and 17.0 in the filter r on 19 November 2026, then 18.0 in the filter g and 18.0 in the filter r on 24 December 2026" in story["how"][0]["en"]
    assert "no filtro r em 19 de novembro de 2026, e depois 18,0" in story["how"][0]["pt"] and "naquela noite no" not in story["how"][0]["pt"]
    daily.run(DAY, tmp_path / "state", tmp_path / "again", AFTER)  # the same day and state: the same story, to the last byte
    for f in ("story.json", "before.webp", "after.webp", "now.webp"):
        assert (tmp_path / "out" / f).read_bytes() == (tmp_path / "again" / f).read_bytes()


def test_the_best_to_look_at_is_told_and_not_the_first(world, monkeypatch, tmp_path):
    world["stars"] = [star("SN2026aaa"), star("SN2026bbb")]
    alert = daily.alert
    monkeypatch.setattr(daily, "alert", lambda camera, what, **of: sky(60, 3) if what == "photo" and of["oid"] == "ZTF2026aaa" else light(of["oid"]) if what == "curve" else alert(camera, what, **of))
    assert daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER).startswith("SN2026bbb")


def test_a_first_photo_that_is_only_noise_is_not_shown(world, monkeypatch, tmp_path):
    world["stars"] = [star("SN2026aaa"), star("SN2026bbb")]
    rough = lambda s, p: (200 + 12 * (sky(0, int(p["pid"])) - 200) if s["name"] == "SN2026aaa" else sky(0, int(p["pid"])), 26.2)  # noqa: E731
    monkeypatch.setattr(daily, "tonight", rough)
    assert daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER).startswith("SN2026bbb")
    choice = {"star": star("SN2026aaa"), "line": {"answer": "not there"}, "bands": "r", "before": {"r": shot("2")}, **dict(zip(("after", "now"), daily.moments(light(), "r", START)))}
    with pytest.raises(ValueError, match="mostly noise"):
        daily.drawn(choice)


def test_a_light_that_was_already_there_is_not_called_nothing(world, monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "tonight", lambda s, p: (sky(0, int(p["pid"])) + 250 * np.exp(-((np.arange(63) - 33) ** 2 + (np.arange(63)[:, None] - 32) ** 2) / 3), 26.2))
    choice = {"star": star(), "line": {"answer": "lead", "usable": 2, "signals": [0.1], "hits": []}, "bands": "r", "before": {"r": shot("2")}, **dict(zip(("after", "now"), daily.moments(light(), "r", START)))}
    daily.drawn(choice)
    assert choice["lit"]
    for day in (DAY, "2027-01-02"):
        phrase = daily.words(choice | {"line": {"answer": "not there", "usable": 2, "signals": [0.1]}, "ask": 2}, day)["photos"][0]["phrase"]
        assert "not the new star" in phrase["en"] and "não é a estrela nova" in phrase["pt"] and all(len(t) <= 90 for t in phrase.values())
    monkeypatch.setattr(daily, "tonight", lambda s, p: (sky(0, int(p["pid"])), 26.2))
    daily.drawn(choice)
    assert not choice["lit"]


def test_a_photo_that_opened_days_ago_did_not_just_open(world, monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "pieces", lambda night: [shot("1", "zg"), shot("2", "zr", 0.32)] if night == NIGHT else [])
    monkeypatch.setattr(daily, "worked", lambda night: False)
    daily.run("2027-01-02", tmp_path / "state", tmp_path / "out", AFTER + dt.timedelta(days=4))
    phrase = told(tmp_path)["photos"][0]["phrase"]
    assert "a few days ago" in phrase["en"] and "há poucos dias" in phrase["pt"] and all(len(t) <= 90 for t in phrase.values())
    robot.check(tmp_path / "out")


def test_a_night_is_searched_once_and_a_star_is_told_once(world, monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "pieces", lambda night: [shot("1", "zg"), shot("2", "zr", 0.32)] if night >= NIGHT else [])
    monkeypatch.setattr(daily, "worked", lambda night: False)
    daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    with pytest.raises(daily.Nothing, match="already searched"):
        daily.run("2026-12-30", tmp_path / "state", tmp_path / "b", AFTER + dt.timedelta(hours=19))  # before 14:00 UTC of the next day
    with pytest.raises(daily.Nothing, match="good photos"):
        daily.run("2026-12-30", tmp_path / "state", tmp_path / "b", AFTER + dt.timedelta(days=1))
    assert len(json.loads((tmp_path / "state" / "nights.json").read_text("utf-8"))) == daily.BACK + 1


def test_the_next_star_gets_another_question():
    done = [{"ask": daily.asks(star(), [])}]
    assert daily.asks(star(), done) != done[0]["ask"]
    for kind, need in (("SN II", "Ia"), ("SN Ia-91T", "big"), ("SN Ibn", "Ia")):
        history = []
        for _ in range(20):
            history.append({"ask": daily.asks(star(kind=kind), history)})
        assert need not in {daily.ASKS[t["ask"]][0] for t in history}


def test_the_numbers_inside_the_answers():
    assert daily.far(0.0077)["en"] == "110 million" and daily.far(0.09)["pt"] == "1,2 bilhão" and daily.far(0.3) is None and daily.far(None) is None
    assert daily.ASKS[daily.asks(star(z=0.0077), [])][0] == "dino" and daily.ASKS[daily.asks(star(z=0.03), [])][0] != "dino"
    curve = daily.moments(light(), "gr", START)
    for n, (need, _, _) in enumerate(daily.ASKS):
        how = daily.words({"star": star(z=0.0077), "bands": "gr", "before": {b: shot(band="z" + b) for b in "gr"}, "after": curve[0], "now": curve[1], "ask": n,
                           "line": {"answer": "not there", "usable": 2, "signals": [0.1, 0.2]}}, DAY)["how"]
        assert not any("{" in t for p in how for t in p.values()) and all(len(t) <= 700 for p in how for t in p.values())


def test_a_closed_dome_is_said(world, monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "pieces", lambda night: [])
    monkeypatch.setattr(daily, "worked", lambda night: True)
    with pytest.raises(OSError, match="does not give the photos"):  # ZTF sent alerts that night, so there are photos somewhere
        daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    assert not (tmp_path / "state").exists()
    monkeypatch.setattr(daily, "worked", lambda night: False)
    with pytest.raises(daily.Nothing, match="dome"):
        daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["search.json"] and searched(tmp_path)["looked"] == 0
    assert len(json.loads((tmp_path / "state" / "nights.json").read_text("utf-8"))) == daily.BACK
    with pytest.raises(daily.Nothing, match="2026-10-30.*dome"):
        daily.run(DAY, tmp_path / "state", tmp_path / "again", AFTER)
    assert searched(tmp_path, "again") == searched(tmp_path)


def test_after_a_shut_night_comes_the_newest_one_still_to_be_searched(world, monkeypatch, tmp_path):
    asked = []
    monkeypatch.setattr(daily, "pieces", lambda night: asked.append(f"{night}") or ([shot("1", "zg")] if night.day == 28 else []))
    monkeypatch.setattr(daily, "worked", lambda night: night.day == 29)
    daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    assert asked == ["2026-10-30", "2026-10-29", "2026-10-28"] and searched(tmp_path)["data"] == "2026-10-28"
    assert [n["night"] for n in json.loads((tmp_path / "state" / "nights.json").read_text("utf-8"))] == ["2026-10-30", "2026-10-28"]  # the late one stays
    daily.run(DAY, tmp_path / "state", tmp_path / "again", AFTER)
    assert searched(tmp_path, "again") == searched(tmp_path)


def test_rubin_is_asked_when_ztf_stops(world, tmp_path):
    world["curve"] = light(steps=((5, 18.5), (15, 17.0), (30, 17.5)))
    assert daily.chosen(star(), {"answer": "not there"}, dt.date(2026, 12, 29)) is None
    world["rubin"] = [{"mjd": START + 58.2, "band": "r", "mag": 19.0, "photo": "7", "oid": "9", "zp": None}]
    daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    robot.check(tmp_path / "out")
    now = told(tmp_path)["photos"][2]
    assert now["date"] == "2026-12-27" and "Rubin" in now["source"]["name"] and "ZTF is supported" in now["source"]["credit"]


def test_an_archive_that_does_not_answer_is_not_a_night_without_a_star(world, monkeypatch, tmp_path):
    once = hunt.one

    def silent(name, *rest):
        if name in broken:
            raise hunt.NoAnswer("IRSA did not give a photo")
        return once(name, *rest)
    monkeypatch.setattr(hunt, "one", silent)
    world["stars"], broken = [star("SN2026aaa"), star("SN2026abc")], {"SN2026aaa"}
    daily.run(DAY, tmp_path / "one", tmp_path / "out", AFTER)
    assert json.loads((tmp_path / "one" / "nights.json").read_text("utf-8"))[0]["no answer"] == 1
    broken.add("SN2026abc")
    with pytest.raises(OSError):
        daily.run(DAY, tmp_path / "two", tmp_path / "b", AFTER)
    world["stars"] = [star(f"SN2026ab{x}") for x in "abcdef"]
    broken |= {s["name"] for s in world["stars"]}
    with pytest.raises(hunt.NoAnswer):
        daily.run(DAY, tmp_path / "two", tmp_path / "b", AFTER)
    assert not (tmp_path / "two").exists()  # so the next run searches this night again


def test_a_night_whose_disk_is_out_stays_and_the_one_before_is_searched(world, monkeypatch, tmp_path):
    answers = [False, True]
    monkeypatch.setattr(daily, "awake", lambda places: answers.pop(0))
    daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    assert searched(tmp_path)["data"] == "2026-10-29" and [n["night"] for n in json.loads((tmp_path / "state" / "nights.json").read_text("utf-8"))] == ["2026-10-29"]


def test_a_day_without_a_story_and_with_a_silent_night_repeats_its_answer(world, monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "pieces", lambda night: [shot("1", "zg"), shot("2", "zr", 0.32)] if night.day in (28, 29, 30) else [])
    monkeypatch.setattr(daily, "worked", lambda night: False)
    monkeypatch.setattr(daily, "chosen", lambda *a: None)
    answers = [False, True]
    monkeypatch.setattr(daily, "awake", lambda places: answers.pop(0))  # a third question would fail
    for out in ("out", "again"):
        with pytest.raises(daily.Nothing, match="three good photos"):
            daily.run(DAY, tmp_path / "state", tmp_path / out, AFTER)
    assert searched(tmp_path) == searched(tmp_path, "again") and searched(tmp_path)["data"] == "2026-10-29"


def test_three_tiny_pieces_say_if_a_night_can_be_read(monkeypatch):
    asked = []

    def get(url, **k):
        asked.append(url)
        if len(asked) < 3:
            raise TimeoutError
        return b"x"
    monkeypatch.setattr(daily, "get", get)
    assert daily.awake([star()] * 5) and len(asked) == 3 and daily.awake([])
    asked[:] = []
    monkeypatch.setattr(daily, "get", lambda url, **k: asked.append(url) or (_ for _ in ()).throw(TimeoutError()))
    assert not daily.awake([star()] * 5) and len(asked) == 3


def searched(tmp_path, name="out"):
    robot.check_search(tmp_path / name / "search.json", "witness")  # the robot has to accept every one of them
    return json.loads((tmp_path / name / "search.json").read_text("utf-8"))


def test_what_was_searched_is_said_and_only_what_answered_counts(world, monkeypatch, tmp_path):
    once = hunt.one

    def one(name, *rest):
        if name == "SN2026aaa":
            raise hunt.NoAnswer("IRSA did not give a photo")
        return once(name, *rest) | ({"status": "clouds"} if name == "SN2026bbb" else {})
    monkeypatch.setattr(hunt, "one", one)
    world["stars"] = [star(n) for n in ("SN2026aaa", "SN2026bbb", "SN2026abc")] + [star("SN2026ccc", days=40)]
    daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    s = searched(tmp_path)
    assert s["looked"] == 1 and s["data"] == "2026-10-30" and s["leads"] == [] and [x["n"] for x in s["left_out"]] == [1, 1, 1]
    assert all(len(t) <= 40 for t in s["of"].values()) and (Path(__file__).parents[3] / s["rule"]).is_file()


def test_a_lead_is_said_once_and_the_same_day_says_the_same(world, tmp_path):
    world["signal"] = {"1": 12.0, "2": 15.5}
    for out in ("out", "again"):
        daily.run(DAY, tmp_path / "state", tmp_path / out, AFTER)
    assert (tmp_path / "out" / "search.json").read_bytes() == (tmp_path / "again" / "search.json").read_bytes()
    lead, = searched(tmp_path)["leads"]
    assert lead["id"] == "2026-10-30-sn2026abc" and lead["numbers"] == {"signal": 15.5, "magnitude": pytest.approx(lead["numbers"]["magnitude"]), "photos": 2, "days_before_first_alert": 4.0}
    assert not any(w in f"{lead['what']}".lower() for w in ("candidat", "discover", "descob", "erro"))
    with pytest.raises(daily.Nothing):  # the next night shows the same star
        daily.run("2026-12-30", tmp_path / "state", tmp_path / "next", AFTER + dt.timedelta(days=1))
    assert searched(tmp_path, "next")["looked"] == 1 and searched(tmp_path, "next")["leads"] == []


def test_a_day_without_a_story_says_the_same_when_repeated(world, monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "chosen", lambda *a: None)
    for out in ("out", "again"):
        with pytest.raises(daily.Nothing, match="three good photos"):
            daily.run(DAY, tmp_path / "state", tmp_path / out, AFTER)
    assert searched(tmp_path) == searched(tmp_path, "again") and searched(tmp_path)["looked"] == 1


def test_too_many_leads_stop_the_search(world, tmp_path):
    world["signal"], world["stars"] = {"1": 12.0, "2": 15.5}, [star(f"SN2026ab{x}") for x in "abcdef"]
    with pytest.raises(ValueError, match="broke"):
        daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    assert not (tmp_path / "state").exists()


def test_a_lead_is_measured_again_from_zero(world, monkeypatch, tmp_path):
    world["signal"] = {"1": 12.0, "2": 15.5}
    daily.run(DAY, tmp_path / "state", tmp_path / "out", AFTER)
    lead, before = searched(tmp_path)["leads"][0], len(world["asked"])
    monkeypatch.setattr(sys, "argv", ["daily", "--again", lead["id"], "--out", str(tmp_path / "b")])
    assert daily.main() == 0 and len(world["asked"]) > before
    again = json.loads((tmp_path / "b" / "again.json").read_text("utf-8"))
    assert again["passes"] and again["numbers"] == lead["numbers"] and again["id"] == lead["id"] and again["about"] == ["SN 2026abc", "2026abc", "ZTF2026abc"]
    said = {x["name"]: x["value"] for x in again["data"]}
    assert said["photo 2 of the night, filter r: light at the place of the star, minus an older photo of it"] == 15.5 and said["usable photos of the same place, from 395 to 365 days before the night"] == 12
    assert all(set(x) == {"name", "value", "unit", "source"} and isinstance(x["value"], int | float) for x in again["data"])
    assert "data" not in (tmp_path / "out" / "search.json").read_text("utf-8").split('"leads"')[1]
    world["before"] = [12.0] * 12
    assert daily.main() == 0
    again = json.loads((tmp_path / "b" / "again.json").read_text("utf-8"))
    assert not again["passes"] and set(again["numbers"]) == set(lead["numbers"]) and "year before" in again["why"]
    monkeypatch.setattr(daily, "later", lambda known, shot: known)
    monkeypatch.setattr(sys, "argv", ["daily", "--again", "2026-10-30-sn2026xyz", "--out", str(tmp_path / "c")])
    assert daily.main() == 1


def test_the_robot_measures_again_without_the_state(world, monkeypatch, tmp_path):
    """The command of docs/daily-search.md, on another machine: the state says nothing of this lead, and is left as it was."""
    world["signal"], sent = {"1": 12.0, "2": 15.5}, []
    monkeypatch.setattr(daily, "supernovas", lambda night: [star("SN2026aaa"), star("SN2026abc"), star("SN2026zzz")])
    monkeypatch.setattr(daily, "later", lambda known, shot: sent.extend(s["name"] for s in known) or known)
    (tmp_path / "state").mkdir()
    monkeypatch.setattr(sys, "argv", ["daily", "--day", DAY, "--state", str(tmp_path / "state"), "--out", str(tmp_path / "out"), "--again", "2026-10-30-sn2026abc"])
    assert daily.main() == 0 and sent == ["SN2026abc"]
    assert [f.name for f in (tmp_path / "out").iterdir()] == ["again.json"] and not any((tmp_path / "state").iterdir())
    assert json.loads((tmp_path / "out" / "again.json").read_text("utf-8"))["passes"]

    def silent(*a):
        raise hunt.NoAnswer("IRSA did not give a photo")
    monkeypatch.setattr(hunt, "one", silent)
    monkeypatch.setattr(sys, "argv", [*sys.argv[:-3], str(tmp_path / "b"), *sys.argv[-2:]])
    assert daily.main() == 1 and not (tmp_path / "b").exists()  # no answer is not a lead that fell


def test_the_day_has_a_limit(world):
    many = [star(f"SN2026{k:03d}", photos=[shot(str(1 + n % 2)) for n in range(9)]) for k in range(12)] + [star("SN2026zzz", days=31)]
    lines = daily.search(many, NIGHT, daily.Clock(999))
    assert len(world["asked"]) == daily.ALL and sum(x["answer"] == "not searched" for x in lines) == 2 and len(lines) == 12


def test_every_text_fits_and_says_nothing_forbidden():
    for _, ask, reply in daily.ASKS:
        for lang in ("en", "pt"):
            assert len(ask[lang]) <= 90 and ask[lang].endswith("?") and "—" not in reply[lang]
    used = {json.loads(p.read_text("utf-8"))["question"]["en"] for p in (Path(__file__).parents[1] / "daily" / "archive").glob("*/story.json")}
    assert not used & {a["en"] for _, a, _ in daily.ASKS}
