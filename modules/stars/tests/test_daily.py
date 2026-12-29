"""The daily story, without the internet: every answer here is small and made up in the form the real ones have."""
import datetime as dt
import io
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits
from PIL import Image

from stars import api, before, curve, daily, shelf

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "daily"))
import robot  # noqa: E402

DAY = "2026-12-28"
NOW = 61402  # the same day, as the alerts count it

VSX = "\n".join([
    "#RESOURCE=yCat_2360",
    "OID\tName\tRAJ2000\tDEJ2000\tType\tmax\tn_max\tf_min\tmin\tn_min\tPeriod",
    "\t\tdeg\tdeg\t\tmag\t\t\tmag\t\td",
    "---\t---\t---\t---\t---\t---\t---\t---\t---\t---\t---",
    "1\tW Aur\t81.72737\t36.90311\tM\t 8.0\tV\t\t15.3\tV\t273.6",
    "2\tSmall One\t81.80000\t36.90311\tM\t12.0\tV\t\t14.2\tV\t200",  # changes too little
    "3\tOld Nova\t100.94684\t-2.02052\tNA+EA\t 4.2\tp\t\t16.4\tV\t0.33",
    "4\tLike Nova\t100.00000\t-2.00000\tNL\t10.0\tV\t\t16.4\tV\t",  # nova-like, another thing
    "5\tDepth\t100.10000\t-2.00000\tUGSS\t10.0\tV\t(\t 4.4\tV\t",  # the second number is an amplitude
])


def star(name="W Aur"):
    return next(s for s in daily.known(VSX) if s["name"] == name) | {"oid": "ZTF17aabvufp"}


def point(mjd, mag, band="g", photo="1", err=0.02):
    return {"mjd": mjd, "band": band, "mag": mag, "err": err, "photo": photo}


def row(number, jd, mag="", limit="16.0", series="mc", rms="0.1", aflags="0"):
    return {"series": series, "plate_number": str(number), "solution_number": "0", "date_jd": str(jd), "limiting_mag_local": limit, "magcal_magdep": str(mag),
            "magcal_local_rms": rms, "aflags": aflags, "fwhm_deg": "0.005"}


ROWS = [row(1, 2425000.5, 9.5), row(2, 2425300.5), row(3, 2425310.5, limit="11.0"), row(4, 2425320.5, series="ac"), row(5, 2425330.5, 15.0)]


def test_only_large_known_changes_count():
    assert [(s["name"], s["family"]) for s in daily.known(VSX)] == [("W Aur", "mira"), ("Old Nova", "nova")]
    with pytest.raises(LookupError):
        daily.known("#INFO an error page")


def test_an_alert_is_matched_by_place():
    seen = [{"oid": "a", "ra": 81.7274, "dec": 36.9031}, {"oid": "b", "ra": 81.7274, "dec": 36.9131}, {"oid": "c", "ra": 81.7274, "dec": 36.9031}]
    assert [(s["name"], s["oid"]) for s in daily.matched(seen, daily.known(VSX))] == [("W Aur", "a")]


def test_what_changed_this_week_means():
    assert daily.changed([point(NOW - 8, 14.3), point(NOW - 1, 13.8)], NOW)["step"] == pytest.approx(-0.5)
    assert daily.changed([point(NOW - 8, 14.3), point(NOW - 1, 14.25)], NOW) is None  # too little
    assert daily.changed([point(NOW - 8, 14.3, err=0.2), point(NOW - 1, 13.9)], NOW) is None  # not sure
    assert daily.changed([point(NOW - 8, 14.3, "r"), point(NOW - 1, 13.8)], NOW) is None  # another colour of light
    assert daily.changed([point(NOW - 40, 14.3), point(NOW - 1, 13.8)], NOW) is None  # nothing a week before
    assert daily.changed([point(NOW - 20, 14.3), point(NOW - 12, 13.8)], NOW) is None  # an old alert
    assert daily.changed([point(NOW - 8, 14.3), point(NOW - 1, 13.8, photo=None)], NOW) is None  # no photo
    many = [point(NOW - 8, 14.3), point(NOW - 1, 14.0), point(NOW - 7, 13.9, "r"), point(NOW - 1, 13.0, "r"), point(NOW - 0.5, 9.0, "i", err=100.0)]
    assert daily.changed(many, NOW)["step"] == pytest.approx(-0.9)  # the clearest colour, and never a measure with no error
    late = [point(NOW - 8, 14.3), point(NOW - 1, 13.8), point(NOW + 0.2, 12.0)]
    assert daily.changed(late, NOW)["last"]["mag"] == 13.8  # what arrives during the day does not change the story of the day


def test_a_star_is_told_once_and_the_kinds_take_turns(tmp_path, monkeypatch):
    monkeypatch.setattr(daily, "ARCHIVE", tmp_path)
    stars = [star(), star("Old Nova"), star() | {"name": "Z Aur", "vsx": 9}]
    assert [s["name"] for s in daily.queue(stars, [])][0] == "Old Nova"
    assert [s["name"] for s in daily.queue(stars, [{"star": star()}])] == ["Old Nova", "Z Aur"]
    (tmp_path / "old-nova").mkdir()
    assert "Old Nova" not in [s["name"] for s in daily.queue(stars, [])]


def test_the_numbers_are_never_of_a_neighbour(monkeypatch):
    mine, other = {"ra_deg": "81.7274", "dec_deg": "36.9031", "num_matches": "3"}, {"ra_deg": "81.7274", "dec_deg": "36.9042", "num_matches": "900"}
    monkeypatch.setattr(api, "catalog", lambda ra, dec: [other, mine])
    assert daily.entry(star()) is mine
    monkeypatch.setattr(api, "catalog", lambda ra, dec: [other])
    with pytest.raises(LookupError):
        daily.entry(star())


def test_two_plates_of_the_same_camera_with_ten_times_the_light_between_them():
    found = daily.pairs(ROWS, star())
    assert [(a["plate"], b["plate"]) for a, b in found] == [("mc00001", "mc00002")]  # not the shallow one, and not the other camera
    assert daily.pairs([row(1, 2425000.5, 9.5, aflags=str(curve.SUSPECTED_DEFECT)), row(2, 2425300.5)], star()) == []
    assert daily.pairs([row(1, 2425000.5, 5.0), row(2, 2425300.5)], star()) == []  # brighter than the star has ever been


def sky(at=(417, 417), light=60.0, wide=(5, 5)):
    yy, xx = np.mgrid[: before.BOX, : before.BOX]
    a = np.random.default_rng(1895).normal(100, 4, (before.BOX, before.BOX))
    return a + light * np.exp(-(((xx - at[0]) / wide[0]) ** 2 + ((yy - at[1]) / wide[1]) ** 2) / 2)


def test_the_look_at_one_plate():
    good = daily.look(sky(), 417, 417)
    assert good["strong"] > daily.CLEAR and good["round"] > 0.9
    assert daily.look(sky(wide=(3, 9)), 417, 417)["round"] < daily.ROUND  # a smeared star
    assert daily.look(sky(at=(430, 417)), 417, 417)["near"] > daily.CLEAR  # another star in the circle
    assert daily.look(sky(light=0), 417, 417)["strong"] < daily.CLEAR / daily.RATIO * 2


def choice(kind="mira", up=True, lit_first=True, photos=True, days=300, ask=0):
    lit = {"plate": "mc00001", "solution": 0, "jd": 2425000.5 + (0 if lit_first else days), "limit": 16.0, "mag": 9.5, "scan": {"a": sky(), "x": 417.0, "y": 417.0}}
    dim = {"plate": "mc00002", "solution": 0, "jd": 2425000.5 + (days if lit_first else 0), "limit": 16.0, "mag": None, "scan": {"a": sky(light=0), "x": 417.0, "y": 417.0}}
    c = {"star": star() | {"family": kind, "name": "ASASSN-V J060535.05+135854.2"}, "lit": lit, "dim": dim, "pool": 1137, "none": 11, "ask": daily.ASKS[kind][ask][0]["en"],
         "change": daily.changed([point(NOW - 8, 14.3), point(NOW - 1, 13.8 if up else 16.9)], NOW)}
    if photos:
        first, second = (lit, dim) if lit_first else (dim, lit)
        field = Image.fromarray(np.uint8(np.random.default_rng(1).integers(0, 80, (daily.TALL, daily.WIDE, 3))))
        c["photos"] = {"before": daily.glass(first["scan"]), "after": daily.glass(second["scan"]), "now": daily.tonight(sky()[386:449, 386:449], field)}
    return c


def test_every_wording_passes_the_robot(tmp_path):
    daily.write(choice(), tmp_path, DAY)
    assert robot.check(tmp_path, DAY)["photos"][0]["plate"]  # and the page knows that it is a glass plate
    for kind in daily.WHAT:
        for up in (True, False):
            for lit_first in (True, False):
                for archive, ask in itertools.product((True, False), range(len(daily.ASKS[kind]))):
                    for days in (2, 300, 20000):
                        story = daily.words(choice(kind, up, lit_first, False, days, ask), archive)
                        assert story["question"] == daily.ASKS[kind][ask][0]
                        (tmp_path / "story.json").write_text(json.dumps(story | ({} if archive else {"day": DAY})), "utf-8")
                        robot.check(tmp_path, None if archive else DAY)


def test_a_question_is_asked_once(tmp_path, monkeypatch):
    every = [ask[k] for asks in daily.ASKS.values() for ask, _ in asks for k in ("en", "pt")]
    old = [json.loads((f / "story.json").read_text(encoding="utf-8"))["question"][k] for f in SHELF for k in ("en", "pt")]
    assert len(set(every + old)) == len(every) + len(old)  # none of the robot is in the archive
    said = [ask["en"] for ask, _ in daily.ASKS["mira"]]
    assert [daily.unasked("mira", [{"ask": a} for a in said[:n]]) for n in range(len(said) + 1)] == [*range(len(said)), None]
    monkeypatch.setattr(daily, "ARCHIVE", tmp_path)
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "story.json").write_text(json.dumps({"question": {"en": said[0]}}), "utf-8")
    assert daily.unasked("mira", []) == 1
    monkeypatch.setattr(daily, "alert", lambda *a, **k: pytest.fail("opened a star with nothing to ask"))
    with pytest.raises(daily.Nothing):
        daily.choose([star()], [{"ask": a, "star": star("Old Nova")} for a in said], NOW, daily.Clock(100), [])


def test_a_photo_with_holes_is_not_shown():
    a = sky()[386:449, 386:449]
    a[40:] = np.nan
    with pytest.raises(ValueError):
        daily.tonight(a, Image.new("RGB", (daily.WIDE, daily.TALL)))


def test_an_eclipse_is_told():
    said = lambda kind: daily.words(choice("nova", photos=False) | {"star": star("Old Nova") | {"type": kind}})["how"][0]
    assert "every 7.9 hours" in said("NA+EA")["en"] and "a cada 7,9 horas" in said("NA+EA")["pt"]
    assert "eclipse" not in said("NA")["en"]


def test_the_gap_between_the_plates_in_words():
    assert daily.later(1) == {"en": "1 day later", "pt": "1 dia depois"}
    assert daily.later(300) == {"en": "10 months later", "pt": "10 meses depois"}
    assert daily.later(4000) == {"en": "11 years later", "pt": "11 anos depois"}


def web(change=0.5, quiet=False):
    """The four sites, as they answer."""
    def get(url, params=None, timeout=0, tries=0):
        if "vizier" in url:
            return VSX.encode()
        if url.endswith("/objects"):
            rows = [{"oid": "ZTF1", "meanra": 81.72737, "meandec": 36.90311, "lastmjd": NOW - 30 if quiet else NOW - 0.6}]
            return json.dumps({"items": rows if params["class"] == "LPV" and params["page"] == 1 else []}).encode()
        if url.endswith("/detections"):
            one = {"fid": 1, "sigmapsf_corr": 0.02, "has_stamp": True, "corrected": True, "dubious": False}
            return json.dumps([one | {"mjd": NOW - 7.6, "magpsf_corr": 14.3, "candid": "10"}, one | {"mjd": NOW - 0.6, "magpsf_corr": 14.3 - change, "candid": "11"}]).encode()
        body = io.BytesIO()
        if "get_stamp" in url:
            assert params["candid"] == "11"
            fits.PrimaryHDU(sky()[386:449, 386:449]).writeto(body)
        else:
            Image.fromarray(np.uint8(np.random.default_rng(1).integers(3, 80, (daily.TALL, daily.WIDE, 3)))).save(body, "JPEG")
        return body.getvalue()
    return get


@pytest.fixture
def quiet_net(monkeypatch, tmp_path):
    for name in ("AGENT", "TRIES", "WAIT", "PAUSE"):
        monkeypatch.setattr(api, name, getattr(api, name))  # run() changes them, and the test puts them back
    monkeypatch.setattr(daily, "ARCHIVE", tmp_path / "none")
    monkeypatch.setattr(daily, "get", web())
    monkeypatch.setattr(api, "catalog", lambda ra, dec: [{"ra_deg": "81.72737", "dec_deg": "36.90311", "num_matches": "9"}])
    monkeypatch.setattr(api, "lightcurve", lambda entry: ROWS)
    monkeypatch.setattr(before, "cutout", lambda plate, ra, dec: sky(light=60 if plate["plate"] == "mc00001" else 0))
    monkeypatch.setattr(before, "anchor", lambda a, plate, ra, dec: (np.zeros(2), 20, 1.0))


def test_a_whole_day_and_the_same_day_again(quiet_net, tmp_path):
    one, two, three = tmp_path / "one", tmp_path / "two", tmp_path / "three"
    assert "W Aur" in daily.run(DAY, tmp_path / "state", one)
    robot.check(one, DAY)
    assert json.loads((tmp_path / "state" / "told.json").read_text("utf-8"))[0]["ask"] == json.loads((one / "story.json").read_text("utf-8"))["question"]["en"]
    daily.run(DAY, tmp_path / "state", two)
    assert all((one / f.name).read_bytes() == f.read_bytes() for f in two.iterdir()) and len(list(two.iterdir())) == 4
    with pytest.raises(daily.Nothing):  # the next day it is not told again, and there is no other
        daily.run("2026-12-29", tmp_path / "state", three)
    rows = json.loads((tmp_path / "state" / "told.json").read_text("utf-8"))
    del rows[0]["ask"]
    (tmp_path / "state" / "told.json").write_text(json.dumps(rows), "utf-8")
    with pytest.raises(daily.Nothing, match="not kept"):  # a day of before the questions were kept
        daily.run(DAY, tmp_path / "state", three)
    assert not three.exists()


def test_a_star_without_plates_is_not_opened_again(quiet_net, tmp_path, monkeypatch):
    monkeypatch.setattr(api, "lightcurve", lambda entry: ROWS[2:])
    for _ in range(2):
        with pytest.raises(daily.Nothing):
            daily.run(DAY, tmp_path / "state", tmp_path / "out")
        monkeypatch.setattr(api, "lightcurve", lambda entry: pytest.fail("asked again"))
    assert json.loads((tmp_path / "state" / "poor.json").read_text("utf-8")) == ["W Aur"]


def ends(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "argv", ["daily", "--day", DAY, "--state", str(tmp_path / "s"), "--out", str(tmp_path / "o")])
    return daily.main()


def test_how_it_ends(quiet_net, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(daily, "get", web(quiet=True))  # ZTF stopped
    assert ends(monkeypatch, tmp_path) == 3
    monkeypatch.setattr(daily, "get", web(change=0.05))
    assert ends(monkeypatch, tmp_path) == 3

    def down(*a, **k):
        raise TimeoutError("no answer")
    monkeypatch.setattr(daily, "get", down)
    assert ends(monkeypatch, tmp_path) == 1
    assert capsys.readouterr().out.strip().splitlines()[-1] == "It did not work: TimeoutError, no answer"
    monkeypatch.setattr(daily, "get", lambda url, *a, **k: VSX.encode() if "vizier" in url else down())  # only the alerts are down: not "nothing new"
    assert ends(monkeypatch, tmp_path) == 1
    assert not (tmp_path / "s" / "told.json").exists()


SHELF = sorted(f for f in daily.ARCHIVE.glob("*") if f.is_dir())


def test_there_are_enough_old_stories():
    assert len(SHELF) >= 54
    assert all(json.loads((f / "story.json").read_text(encoding="utf-8")).get("idea") for f in SHELF)


@pytest.mark.parametrize("folder", SHELF, ids=lambda f: f.name)
def test_an_old_story_passes_the_robot(folder, monkeypatch):
    files = {"story.json", "before.webp", "after.webp", "now.webp"}
    if not any(daily.ARCHIVE.glob("*/*.webp")):  # the file of a release has the texts and none of the photos: see DATA.md
        monkeypatch.setattr(robot, "picture", lambda path, where: {})
        files = {"story.json"}
    story = robot.check(folder)
    assert {f.name for f in folder.iterdir()} == files
    if folder.name in shelf.STORIES:  # photos of the big telescopes, with no circle
        return
    assert dt.date.fromisoformat(story["photos"][2]["date"])
    assert any("times larger" in p["en"] and "vezes maior" in p["pt"] for p in story["how"])


def test_no_question_of_the_archive_comes_back():
    asked = [json.loads((f / "story.json").read_text(encoding="utf-8"))["question"][lang] for f in SHELF for lang in ("en", "pt")]
    assert len(set(asked)) == len(asked)
    assert set(shelf.STORIES) <= {f.name for f in SHELF}
