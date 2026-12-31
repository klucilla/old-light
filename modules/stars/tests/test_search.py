"""The daily search, without the internet: every answer here is small and made up in the form the real ones have."""
import datetime as dt
import http.client
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

from stars import api, daily, hunt, search, search_measure

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "daily"))
import robot  # noqa: E402

DAY = dt.date(2026, 12, 30)


def alert(oid="ZTF18aaa", step_mag=14.0, usual=14.5, up=True, jd=2461403.8, band=1, **more):
    return {"i:objectId": oid, "i:ra": 100.0, "i:dec": 20.0, "i:jd": jd, "i:fid": band, "i:magpsf": step_mag, "i:isdiffpos": "t" if up else "f",
            "i:magnr": usual, "i:distnr": 0.3, "i:ndethist": 40, "i:drb": 0.99, "kind": "Unknown"} | more


@pytest.fixture(autouse=True)
def no_internet(monkeypatch):
    """A test that needs an answer brings its own."""
    monkeypatch.setattr(daily.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("no internet here")))


def test_brighter_is_below_zero_and_fainter_above():
    assert search.away(alert(usual=14.0, step_mag=14.0)) == pytest.approx(-0.753, abs=0.01)
    assert search.away(alert(usual=14.0, step_mag=15.0, up=False)) == pytest.approx(0.55, abs=0.01)
    assert search.away(alert(usual=14.0, step_mag=13.0, up=False)) == 9.0  # nothing left
    assert search.away(alert(**{"i:distnr": 4.0})) is None


def test_only_real_changes_within_reach():
    good = alert()
    out = [alert("b", usual=17.0, step_mag=17.0), alert("c", step_mag=17.5), alert("d", **{"i:drb": 0.3}), alert("e", **{"i:ndethist": 2})]
    assert [s["oid"] for s in search.moved([good, *out])] == ["ZTF18aaa"]


def test_one_alert_alone_is_an_accident():
    star = search.moved([alert()])[0]
    assert not search.second(star, [alert()])
    assert not search.second(star, [alert(), alert(jd=2461390.8)])  # too old
    assert not search.second(star, [alert(), alert(jd=2461400.8, up=False)])  # the other side
    assert search.second(star, [alert(), alert(jd=2461400.8)])
    assert search.second(star, [alert(), alert(band=2)])


BLOCK = "#INFO\t-c=1\n#Table\tB_vsx_vsx:B_vsx_vsx\n#Name: B/vsx/vsx\n#Title:\n"
FOUND = "_q\tOID\tName\tType\tmax\tf_min\tmin\n \t \t \t \tmag\t \tmag\n---\t---\t---\t---\t---\t---\t---\n     2\t   77\tW Aur\tM\t 8.0\t \t15.3\n\n"


def answer(places):
    """The second place is in the list."""
    return "#Name: B/vsx\n\n" + "".join(BLOCK + FOUND * (i == 1) for i in range(places))


def test_a_list_cut_short_is_not_an_answer():
    assert search.vsx(answer(2), 2) == search.vsx(answer(3), 3) == [(2, {"name": "W Aur", "type": "M", "max": "8.0", "min": "15.3"})]
    assert search.vsx(answer(1), 1) == []
    for text, asked in ((answer(2), 3), (answer(2)[:-9], 2), ("<html>try later</html>", 1)):
        with pytest.raises(LookupError):
            search.vsx(text, asked)


def down(*a, **k):
    raise OSError("down")


def test_a_list_with_almost_nobody_is_not_believed(monkeypatch):
    monkeypatch.setattr(daily, "nasa_edition", down)
    monkeypatch.setattr(search, "post", lambda url, body: answer(body.count(b" +")))
    stars = [{"oid": str(i), "ra": 1.0, "dec": 1.0} for i in range(120)]
    with pytest.raises(LookupError):
        search.listed(stars)
    assert list(search.listed(stars[:5])) == ["1"]


def dated(text, day="2026-10-18"):
    """Only the first place says which edition it is, as in the real answers."""
    return text.replace("#Title:\n", f"#Title: Variable Star indeX, Version {day}\n", 1)


def test_one_place_with_nothing_there_is_an_answer():
    columns = "#Column\tmax\t(F7.3)\tbrightest\n#Column\tmin\t(F7.3)\tfaintest\n"
    assert search.vsx(dated(answer(1)) + columns, 1) == []
    for text, asked in ((dated(answer(1)) + columns[:-3], 1), (dated(answer(1)) + columns, 2), (dated(answer(1)), 1)):
        with pytest.raises(LookupError):
            search.vsx(text, asked)


def nasa_text(*rows, said=None):
    """An answer of NASA, in the form of the real ones."""
    heads = list(daily.COLUMNS.values())
    lines = [" |".join(heads), *("|".join(r) for r in rows)]
    return "\n".join(lines) + f"\n\nNumber of rows:    {len(rows) if said is None else said}\nNumber of columns: {len(heads)}\n\n\n"


TCRB = ("        10602", "T CrB", "239.87567", "25.92017", "NR+ELL", "    2.0", "V", "null", "   10.8", "V", "227.6")
MIRA = ("            7", "X Mir", "359.99990", "1.00000", "M", "    8.0", "V", "null", "   15.0", "V", "300")
DOUBT = ("            9", "Z Dou", "3.00000", "1.00000", "N!ZAND", "    8.0", "V", "null", "   15.0", "V", "null")
SMALL = ("            8", "Y Sma", "2.00000", "1.00000", "EA", "   12.0", "V", "(", "    0.5", "V", "null")
PAGE = b"<p>The AAVSOVSX database table was last updated on <b>18 October\n 2026</b>."


@pytest.fixture
def from_nasa(monkeypatch):
    """The two copies of VizieR are down. What NASA sends is in the box, and so is what was asked."""
    box = {"text": nasa_text(TCRB, MIRA, SMALL), "page": PAGE, "asked": []}

    def post(url, body):
        box["asked"].append(url)
        if url in daily.VIZIER or "spare" not in box:
            raise OSError("down")
        return box["spare"]

    def urlopen(request, timeout):
        box["asked"].append(request.full_url)
        return io.BytesIO(box["text"].encode() if request.data else box["page"])

    monkeypatch.setattr(search, "post", post)
    monkeypatch.setattr(daily.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(daily.time, "sleep", lambda s: None)
    return box


def test_nasa_answers_when_the_two_are_down(from_nasa):
    stars = [{"oid": "a", "ra": 0.0001, "dec": 1.0}, {"oid": "b", "ra": 2.0, "dec": 1.0}, {"oid": "c", "ra": 2.0, "dec": 1.0015}, *({"oid": str(i), "ra": 0.0001, "dec": 1.0} for i in range(400))]
    found = search.listed(stars)
    assert found["a"] == {"name": "X Mir", "type": "M", "max": "8.0", "min": "15.0"}  # on the other side of 0 h
    assert found["b"]["min"] == "" and "c" not in found and len(found) == 402  # an amplitude is not a minimum. 5.4 arcseconds are too many
    assert {s["third_copy"] for s in stars} == {20261018} and {s["copy"] for s in stars} == {daily.NASA}
    assert [from_nasa["asked"].count(u) for u in (*daily.VIZIER, daily.NASA_PAGE, daily.NASA)] == [1, 1, 1, 2]  # one that failed is not asked again


@pytest.mark.parametrize("text", ["", nasa_text(), nasa_text(MIRA, SMALL), nasa_text(TCRB, MIRA, said=3), nasa_text(TCRB, MIRA)[:200], nasa_text(TCRB, MIRA[:5]),
                                  "\n---- Messages ----\nFailure: Query Error\n", nasa_text(TCRB, MIRA).replace("min_mag_type", "min_mag_kind")])
def test_a_short_cut_or_empty_answer_of_nasa_is_a_failure(from_nasa, text):
    from_nasa["text"] = text
    with pytest.raises((OSError, LookupError)):
        search.listed([{"oid": "a", "ra": 50.0, "dec": 1.0}])
    from_nasa["spare"] = dated(answer(5))  # then South Africa is asked, the last
    stars = [{"oid": str(i), "ra": 1.0, "dec": 1.0} for i in range(5)]
    assert list(search.listed(stars)) == ["1"] and {s["copy"] for s in stars} == {daily.SPARE}


@pytest.mark.parametrize("page", [b"", PAGE.replace(b"October", b"September"), PAGE.replace(b"2026", b"2025"), PAGE.replace(b"October", b"Oct."), b"last updated on Tuesday"])
def test_an_old_table_of_nasa_or_one_without_a_day_is_refused(from_nasa, page):
    from_nasa["page"] = page
    with pytest.raises((OSError, LookupError)):
        search.listed([{"oid": "a", "ra": 0.0, "dec": 1.0}])
    assert daily.NASA not in from_nasa["asked"]


def test_a_connection_cut_in_the_middle_goes_to_the_next_copy(from_nasa, monkeypatch):
    def cut(url, body):
        if url == daily.SPARE:
            return dated(answer(5))
        raise http.client.IncompleteRead(b"x")

    monkeypatch.setattr(search, "post", cut)
    stars = [{"oid": str(i), "ra": 2.0, "dec": 1.0} for i in range(5)]
    assert len(search.listed(stars)) == 5 and {s["copy"] for s in stars} == {daily.NASA}

    class Cut(io.BytesIO):
        def read(self, *_):
            raise http.client.IncompleteRead(b"x")

    monkeypatch.setattr(daily.urllib.request, "urlopen", lambda request, timeout: Cut() if request.data else io.BytesIO(PAGE))
    assert list(search.listed(stars)) == ["1"] and {s["copy"] for s in stars} == {daily.SPARE}


def test_a_doubt_between_two_kinds_reads_as_in_vsx(from_nasa):
    from_nasa["text"] = nasa_text(TCRB, DOUBT)
    assert search.listed([{"oid": "a", "ra": 3.0, "dec": 1.0}])["a"]["type"] == "N|ZAND"
    assert ("Z Dou", "nova") in [(s["name"], s["family"]) for s in daily.variables()]


def test_the_known_variables_can_come_from_nasa(from_nasa):
    stars = daily.variables()
    assert [(s["vsx"], s["name"], s["family"], s["max"], s["min"], s["period"]) for s in stars if s["family"] == "mira"] == [(7, "X Mir", "mira", 8.0, 15.0, 300.0)]


def test_the_third_copy_answers_when_the_two_are_down(monkeypatch):
    stars, asked = [{"oid": str(i), "ra": 1.0, "dec": 1.0} for i in range(5)], []

    def post(url, body):
        asked.append(url)
        if url in daily.VIZIER:
            raise OSError("down")
        return dated(answer(5))

    monkeypatch.setattr(search, "post", post)
    monkeypatch.setattr(daily, "nasa_edition", down)
    assert list(search.listed(stars)) == ["1"]
    assert {s["third_copy"] for s in stars} == {20261018}
    assert asked[-1] == daily.SPARE and asked.count(daily.SPARE) == 1 and set(asked[:-1]) == set(daily.VIZIER)
    asked.clear()
    monkeypatch.setattr(search, "post", lambda url, body: asked.append(url) or answer(5))
    fresh = [{"oid": "0", "ra": 1.0, "dec": 1.0}, {"oid": "1", "ra": 1.0, "dec": 1.0}, *({"oid": str(i), "ra": 1.0, "dec": 1.0} for i in (2, 3, 4))]
    assert list(search.listed(fresh)) == ["1"] and daily.SPARE not in asked  # nobody asks it while another one answers
    assert not any("third_copy" in s for s in fresh)


def test_a_lead_says_that_only_the_third_copy_was_asked():
    star = {"oid": "ZTF18aaa", "step": -1.0, "ra": 1.0, "dec": 1.0, "usual": 14.0, "band": 1, "jd": alert()["i:jd"]}
    seen = {"usual": 14.0, "kind": "fade", "size": 2.0, "nights": 2, "start": 2430000.0, "plates": ["a", "b"], "opened": 6, "grew": 4.0}
    mark = "vsx_only_third_copy_edition"
    assert mark not in search.numbers(star, seen) and search.numbers(star | {"third_copy": 20261018}, seen)[mark] == 20261018
    assert robot.good_numbers(search.numbers(star | {"third_copy": 20261018}, seen))
    said = lambda s: [d for d in search.facts(s, [alert()], None, [], None) if "spare copy" in d["name"]]  # noqa: E731
    assert not said(star) and [d["value"] for d in said(star | {"third_copy": 20261018})] == [20261018]
    assert said(star | {"third_copy": 20261018, "copy": daily.NASA})[0]["source"] == daily.NASA


@pytest.mark.parametrize("third", [None, dated(answer(5), "2025-12-14"), answer(5), "<html>try later</html>"])
def test_with_the_three_down_or_old_the_search_stops(monkeypatch, tmp_path, third):
    def post(url, body):
        if url in daily.VIZIER or third is None:
            raise OSError("down")
        return third

    changed = [alert(), alert(jd=2461402.8)]
    monkeypatch.setattr(search, "post", post)
    monkeypatch.setattr(daily, "nasa_edition", down)
    monkeypatch.setattr(search, "night", lambda day: changed)
    monkeypatch.setattr(search, "place", lambda *a: pytest.fail("a star that nobody checked went on"))
    with pytest.raises((OSError, LookupError)):
        search.run(DAY, tmp_path / "state", tmp_path / "out")
    assert not list(tmp_path.rglob("*.json"))  # no lead, and nothing marked as looked at


def entry(ra=100.0, dec=20.0, mag=14.8, seen=300, ref=1):
    return {"ref_text": "x", "ref_number": str(ref), "gsc_bin_index": "9", "ra_deg": str(ra), "dec_deg": str(dec), "stdmag": str(mag), "num_matches": str(seen)}


def test_who_can_be_looked_at_on_the_plates():
    star = search.moved([alert()])[0]
    assert search.place(star, [entry()])[0]
    assert search.place(star, [])[1] == "not in the catalogue of the plates"
    assert search.place(star, [entry(seen=12)])[1] == "too few plates show it"
    assert search.place(star, [entry(mag=11)])[1] == "the plates have a brighter star there"
    assert search.place(star, [entry(), entry(dec=20.01, ref=2)])[1] == "touches another star on the plates"


def field(star_light=1000.0, seed=1, drop=False):
    """Images of a plate: x, y, light, size, strength. The first is the star."""
    r = np.random.default_rng(seed)
    x, y = r.uniform(-500, 500, (2, 30))
    light = np.geomspace(300, 9000, 30)
    rows = np.column_stack([x, y, light, np.full(30, 12.0), np.full(30, 30.0)])
    return rows if drop else np.vstack([[0.5, 0.5, star_light, 12, 30], rows])


def test_only_the_star_that_changed_alone_passes():
    seen = search.beside(field(5000), field(1000))
    assert not seen["answer"] and seen["grew"] == 5 and seen["next"] == 1
    assert search.beside(field(1100), field(1000))["grew"] < 2
    other = field(1000)
    other[8, 2] /= 9  # a neighbour changed more
    seen = search.beside(field(5000), other)
    assert seen["next"] > seen["grew"]
    assert search.beside(field(), field(seed=2))["answer"] == "the field does not fit"
    assert search.beside(field(drop=True), field())["answer"] == "not on the star"


def test_a_missing_star_needs_a_plate_that_goes_that_deep():
    assert search.beside(field(1000), field(drop=True))["grew"] == 99
    shallow = field(drop=True)
    assert search.beside(field(400), shallow[shallow[:, 2] > 700])["answer"] in ("the plate does not go that deep", "the field does not fit")


HEAD = "date_jd,series,plate_number,solution_number,limiting_mag_local,magcal_magdep,magcal_local_rms,aflags".split(",")


def curve_rows(flash=()):
    out = []
    for i in range(80):
        jd = 2420000.5 + 40 * i
        out.append(dict(zip(HEAD, [str(jd), "ab"[i % 2], str(i), "0", "15.5", "13.0" if i not in flash else "11.0", "0.1", "0"])))
    return out


@pytest.mark.parametrize("flash,passes,want", [((), True, None), ((40, 41), True, "flash"), ((40,), True, None), ((40, 41), False, None)])
def test_a_lead_needs_two_plates_of_two_nights(monkeypatch, flash, passes, want):
    monkeypatch.setattr(api, "lightcurve", lambda e: curve_rows(flash))
    monkeypatch.setattr(search, "ordinary", lambda e: [])
    monkeypatch.setattr(search.flash, "field", lambda e, row: field((5000 if passes else 1100) if row["magcal_magdep"] == "11.0" else 1000))
    seen = search.judge(entry())
    assert (seen["lead"] or {}).get("kind") == want


def ready(monkeypatch, lead):
    calls = []
    monkeypatch.setattr(search, "night", lambda day: calls.append(day) or [alert(), alert("ZTF18bbb"), alert("ZTF18ccc")])
    monkeypatch.setattr(search, "listed", lambda stars: {"ZTF18bbb": {}} if stars else {})
    monkeypatch.setattr(search, "history", lambda oid: [alert(oid, band=2)] if oid != "ZTF18ccc" else [])
    monkeypatch.setattr(api, "catalog", lambda ra, dec, radius=20: [entry()])
    seen = {"kind": "flash", "start": 2430000.5, "end": 2430040.5, "nights": 2, "size": 2.0, "usual": 13.0, "plates": ["a00040", "b00041"], "opened": 2, "grew": 5.0}
    monkeypatch.setattr(search, "judge", lambda e: {"good": 80, "events": 1, "opened": 2, "lead": seen if lead else None})
    return calls


def test_a_day_a_repeated_day_and_the_next(monkeypatch, tmp_path):
    calls = ready(monkeypatch, True)
    search.run(DAY, tmp_path / "s", tmp_path / "a")
    first = json.loads((tmp_path / "a" / "search.json").read_text(encoding="utf8"))
    assert first["looked"] == 1 and first["data"] == "2026-12-29" and calls == [dt.date(2026, 12, 29)]
    assert first["left_out"] == [{"n": 1, "why": "no second alert this week"}]
    lead = first["leads"][0]
    robot.check_search(tmp_path / "a" / "search.json", "stars")  # the robot reads it before it shows it
    assert re.fullmatch(r"[a-z0-9-]+", lead["id"]) and all(len(first["of"][k]) <= 40 for k in ("en", "pt"))
    assert not re.search("candidat|discover|descobert|possible error|possível erro", json.dumps(lead, ensure_ascii=False))
    search.run(DAY, tmp_path / "s", tmp_path / "b")
    assert (tmp_path / "b" / "search.json").read_text() == (tmp_path / "a" / "search.json").read_text() and len(calls) == 1
    search.run(DAY + dt.timedelta(1), tmp_path / "s", tmp_path / "c")  # the star was looked at: it never comes back
    after = json.loads((tmp_path / "c" / "search.json").read_text(encoding="utf8"))
    assert after["looked"] == 0 and after["leads"] == []


def once_more(monkeypatch, tmp_path, passes=True, known=()):
    """A lead of the state measured again, with the curve and the fields of a plate made up."""
    monkeypatch.setattr(api, "catalog", lambda ra, dec, radius=20: [entry(), entry(dec=20.02, mag=17.5, ref=2)])
    monkeypatch.setattr(api, "lightcurve", lambda e: curve_rows((40, 41)))
    monkeypatch.setattr(search, "ordinary", lambda e: [])
    monkeypatch.setattr(search.flash, "field", lambda e, row: field((5000 if passes else 1100) if row["magcal_magdep"] == "11.0" else 1000))
    monkeypatch.setattr(search, "history", lambda oid: [alert(), alert(jd=2461400.8), alert(jd=2461410.8, step_mag=12.0)])  # the last came after the lead
    monkeypatch.setattr(search, "listed", lambda stars: {s["oid"]: {} for s in stars if s["oid"] in known})
    star = search.moved([alert()])[0] | {"entry": entry()}
    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "search.json").write_text(json.dumps({"known": [], "waiting": [], "leads": {"ztf18aaa": star}, "last": {}}))
    said = search.again("ztf18aaa", tmp_path / "s", tmp_path / "d")
    return json.loads((tmp_path / "d" / "again.json").read_text(encoding="utf8")), said, star


def test_a_lead_measured_again_has_what_the_check_reads(monkeypatch, tmp_path):
    more, said, star = once_more(monkeypatch, tmp_path)
    seen = search.judge(entry())["lead"]
    assert more["passes"] is True and "why" not in more and said == "ztf18aaa: the same clue"
    assert more["numbers"] == search.lead(star, seen)["numbers"]
    assert more["about"] == ["ZTF18aaa", "x"]
    names = [d["name"] for d in more["data"]]
    assert len(set(names)) == len(names) and all(d.keys() == {"name", "value", "unit", "source"} and isinstance(d["value"], float) and d["unit"] and d["source"] for d in more["data"])
    values = dict(zip(names, (d["value"] for d in more["data"])))
    assert values["photo 1: times that the star changed more than the typical star of the field"] == 5
    assert values["from the star to the nearest other star of the catalogue, looking up to 120 arcseconds away"] == 72
    assert values["second alert of the week: time from the first"] == -3 and values["photo 1: stars that are on it and on the normal photo"] == 30
    assert values["photo 1: from the place of the star to its image, on the one of the two where it is brighter"] == 0.7
    assert [p.name for p in (tmp_path / "d").iterdir()] == ["again.json"]


@pytest.mark.parametrize("passes,known,why", [(False, (), "the plates do not show it again"), (True, ("ZTF18aaa",), "it is in VSX now")])
def test_a_lead_that_does_not_come_back(monkeypatch, tmp_path, passes, known, why):
    more, _, _ = once_more(monkeypatch, tmp_path, passes, known)
    assert more["passes"] is False and more["why"] == why and more["data"] and more["numbers"]["change_this_week"]


def test_a_service_that_is_down_does_not_knock_a_lead_down(monkeypatch, tmp_path):
    once_more(monkeypatch, tmp_path)
    monkeypatch.setattr(search, "history", lambda oid: [])
    with pytest.raises(LookupError):
        search.again("ztf18aaa", tmp_path / "s", tmp_path / "e")
    with pytest.raises(LookupError):
        search.again("other", tmp_path / "s", tmp_path / "e")
    assert not (tmp_path / "e" / "again.json").exists()


def test_the_name_as_a_paper_writes_it():
    assert search.about({"oid": "ZTF1a"}, {"ref_text": "APASS_J052859.6-033352"}) == ["ZTF1a", "APASS J052859.6-033352", "J052859.6-033352"]


def test_no_answer_from_harvard_is_not_a_star_looked_at(monkeypatch, tmp_path):
    ready(monkeypatch, False)
    monkeypatch.setattr(search, "judge", lambda e: (_ for _ in ()).throw(OSError("closed")))
    with pytest.raises(OSError):
        search.run(DAY, tmp_path / "s", tmp_path / "a")
    assert not (tmp_path / "s" / "search.json").exists()


def fink(monkeypatch, answers, alerts=3):
    """The service that counts the photos and the alerts, with an answer or an error for each day."""
    asked = []

    def get(url, params=None, timeout=45, tries=2):
        assert url == search.FINK + "statistics"
        asked.append(params["date"])
        got = answers.get(params["date"], [])
        if isinstance(got, Exception):
            raise got
        return got if isinstance(got, bytes) else json.dumps([{"basic:exposures": str(got)} | ({} if alerts is None else {"class:Unknown": str(alerts)})] if got != [] else []).encode()

    monkeypatch.setattr(daily, "get", get)
    return asked


def nothing(monkeypatch, tmp_path, capsys):
    """What the robot reads when the search ends with 3."""
    monkeypatch.setattr(sys, "argv", ["search", "--day", str(DAY), "--state", str(tmp_path / "s"), "--out", str(tmp_path / "a")])
    assert search.main() == 3
    said = capsys.readouterr().out.strip()
    assert "\n" not in said and len(said) <= 300 and said.startswith("Nothing new: ")
    return said.removeprefix("Nothing new: ")


def test_a_night_that_has_not_come_is_asked_again(monkeypatch, tmp_path, capsys):
    ready(monkeypatch, False)
    come = search.night
    monkeypatch.setattr(search, "night", lambda day: [])
    asked = fink(monkeypatch, {"20261228": 355})
    assert nothing(monkeypatch, tmp_path, capsys) == "Fink, which brings the photos of ZTF, has nothing from 29 December yet. ZTF may have taken none, or they may come later"
    assert set(asked) == {"20261229"}
    monkeypatch.setattr(search, "night", come)  # later on the same day the night is there
    search.run(DAY, tmp_path / "s", tmp_path / "b")
    assert json.loads((tmp_path / "b" / "search.json").read_text(encoding="utf8"))["looked"] == 1


NOBODY = ". Fink did not say how many alerts it has, so we could not check that all came"
STARS = "none of the 3 stars that changed was new: 2 we had met before, and 1 in VSX, the list of known variable stars"


@pytest.mark.parametrize("answers,want", [
    ({"20261229": 16, "20261228": 355}, f"ZTF took 16 photos on 29 December (355 the night before), and {STARS}"),
    ({"20261229": 1}, f"ZTF took 1 photo on 29 December, and {STARS}"),
    ({"20261229": 16, "20261228": OSError("closed")}, f"ZTF took 16 photos on 29 December, and {STARS}"),
    ({"20261229": TimeoutError()}, STARS + NOBODY), ({"20261229": b"<html>"}, STARS + NOBODY), ({"20261229": b'[{"key:key": "x"}]'}, STARS + NOBODY), ({}, STARS + NOBODY)])
def test_a_day_with_nothing_new_says_why(monkeypatch, tmp_path, capsys, answers, want):
    calls = ready(monkeypatch, False)
    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "search.json").write_text(json.dumps({"known": ["ZTF18aaa", "ZTF18ccc"], "waiting": [], "leads": {}, "last": {}}))
    fink(monkeypatch, answers)
    assert nothing(monkeypatch, tmp_path, capsys) == want
    assert nothing(monkeypatch, tmp_path, capsys) == want and len(calls) == 1  # the same day again does not ask for the night


def test_a_day_that_the_older_program_closed_is_asked_again(monkeypatch, tmp_path):
    calls = ready(monkeypatch, False)
    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "search.json").write_text(json.dumps({"known": [], "waiting": [], "leads": {}, "last": {"day": str(DAY), "answer": None}}))
    search.run(DAY, tmp_path / "s", tmp_path / "a")
    assert len(calls) == 1 and (tmp_path / "a" / "search.json").exists()


def test_a_night_is_asked_from_one_second_after_midnight(monkeypatch):
    asked = []
    monkeypatch.setattr(daily, "get", lambda url, params, timeout, tries: asked.append((params["startdate"], params["stopdate"])) or b"[]")
    assert search.night(dt.date(2026, 12, 29)) == [] and set(asked) == {("2026-12-29 00:00:01", "2026-12-30 00:00:00")}
    assert [str(search.after(dt.datetime(2026, 12, 29, h, m, s)))[11:] for h, m, s in ((12, 0, 0), (2, 24, 0), (3, 59, 0), (0, 3, 36))] == ["12:00:01", "02:24:01", "03:59:00", "00:03:37"]


def like_fink(monkeypatch, rows, full):
    """A service with the three faults of the real one: from a round fraction of a day it leaves out one tenth of a day, a question that ends a second
    after a photo comes without it, and an answer that is full may have a hole in the middle."""
    monkeypatch.setattr(search, "SLICE", full)
    asked = []

    def get(url, params, timeout, tries):
        first, last = ((dt.datetime.fromisoformat(params[k]) - dt.datetime(1858, 11, 17)) / dt.timedelta(1) + 2400000.5 for k in ("startdate", "stopdate"))
        first += 0.1 * (abs(first * 100 - round(first * 100)) < 1e-6)
        asked.append(params["startdate"])
        found = sorted((r for r in rows if first <= r["i:jd"] < last - 5 / 86400 and params["class"] == "Unknown"), key=lambda r: -r["i:jd"])
        return json.dumps(found if len(found) < full else found[:full // 2] + found[-(full - full // 2):]).encode()

    monkeypatch.setattr(daily, "get", get)
    return asked


@pytest.mark.parametrize("since", [0.01, 0.35, 0.499, 0.6])
def test_a_full_answer_is_not_believed(monkeypatch, since):
    rows = [{"i:objectId": f"ZTF{n:03}", "i:jd": 2461403.5 + since + (n // 4) * 45 / 86400} for n in range(400)]
    asked = like_fink(monkeypatch, rows, 100)
    assert len(search.night(dt.date(2026, 12, 29))) == 400 and len(asked) < 40


def test_more_alerts_in_a_minute_than_an_answer_brings(monkeypatch):
    like_fink(monkeypatch, [{"i:objectId": f"ZTF{n:03}", "i:jd": 2461403.8} for n in range(400)], 100)
    with pytest.raises(search.Short):
        search.night(dt.date(2026, 12, 29))


@pytest.mark.parametrize("had,want", [
    ({"alerts": 0, "changed": 0, "seen": 0}, "ZTF took 16 photos on 29 December, and no alert of that night has come to us yet. The next run of the day asks again"),
    ({"alerts": 9, "changed": 0, "seen": 0}, "ZTF took 16 photos on 29 December, and no star that the plates can show changed")])
def test_photos_without_alerts_are_not_a_quiet_night(monkeypatch, had, want):
    fink(monkeypatch, {"20261229": 16})
    assert search.reason(dt.date(2026, 12, 29), had) == want


def test_the_longest_reason_fits(monkeypatch):
    fink(monkeypatch, {"20260930": 99999, "20260929": 99999})
    had = {"alerts": 1, "changed": 99999, "seen": 49999, "whole": False}
    assert search.unchecked(had) == NOBODY and len("Nothing new: " + search.reason(dt.date(2026, 9, 30), had) + NOBODY) <= 300


def broken(monkeypatch, tmp_path, capsys):
    """What the robot keeps when the search ends with 1: the last line, where the errors go."""
    monkeypatch.setattr(sys, "argv", ["search", "--day", str(DAY), "--state", str(tmp_path / "s"), "--out", str(tmp_path / "a")])
    assert search.main() == 1
    said = capsys.readouterr().err.strip()
    assert "\n" not in said and len(said) <= 300
    return said


def test_the_night_of_29_december_as_it_came_before(monkeypatch, tmp_path, capsys):
    """16 photos, 1,891 alerts in the count of Fink, and none here. It said "nothing new", and that was wrong."""
    ready(monkeypatch, False)
    come = search.night
    monkeypatch.setattr(search, "night", lambda day: [])
    fink(monkeypatch, {"20261229": 16, "20261228": 355}, alerts=1891)
    assert broken(monkeypatch, tmp_path, capsys) == "It did not work: Fink counts 1891 alerts on 29 December, and 0 came to us. The night stays open, and the next run of the day asks again"
    assert not list(tmp_path.rglob("*.json"))
    monkeypatch.setattr(search, "night", lambda day: come(day) * 630)  # later on the same day 1,890 of them come
    search.run(DAY, tmp_path / "s", tmp_path / "b")
    assert json.loads((tmp_path / "b" / "search.json").read_text(encoding="utf8"))["looked"] == 1


def test_how_many_may_be_missing(monkeypatch):
    """Only the class that Fink counts is compared."""
    day, other = dt.date(2026, 12, 29), [alert(kind="Star")] * 50
    for count, may in ((100, search.FEW), (100000, int(search.SHORT * 100000))):
        fink(monkeypatch, {"20261229": 16}, alerts=count)
        assert search.whole(day, [alert()] * (count - may) + other) and search.whole(day, [alert()] * (count + 5))
        with pytest.raises(search.Short):
            search.whole(day, [alert()] * (count - may - 1) + other)


@pytest.mark.parametrize("answers,alerts", [({"20261229": OSError("closed")}, 9), ({"20261229": b"<html>"}, 9), ({"20261229": 16}, None), ({}, 9)])
def test_without_the_count_the_search_goes_on_and_says_so(monkeypatch, tmp_path, answers, alerts):
    ready(monkeypatch, False)
    fink(monkeypatch, answers, alerts)
    said = search.run(DAY, tmp_path / "s", tmp_path / "a")
    assert said == "1 stars looked at, 0 leads" + NOBODY and search.run(DAY, tmp_path / "s", tmp_path / "b") == said


def test_the_rule_is_where_the_answer_says():
    assert (api.CACHE.parents[3] / search.RULE).exists() or (search.Path(search.__file__).resolve().parents[3] / search.RULE).exists()
    assert search.CUT == search.Cut() and hunt.STEP[0] == 1.0 and daily.VIZIER


def test_who_is_measured_leaves_out_what_vsx_has(monkeypatch, tmp_path):
    monkeypatch.setattr(search_measure, "OUT", tmp_path)
    monkeypatch.setattr(search, "night", lambda day: [alert()])
    monkeypatch.setattr(search, "listed", lambda stars: {s["oid"]: {"name": "x", "type": "EA", "max": "9", "min": "10"} for s in stars if s["oid"] == "9-3"})
    monkeypatch.setattr(api, "catalog", lambda ra, dec, radius=20: [entry()])
    monkeypatch.setattr(search, "ordinary", lambda e: [entry(ref=2), entry(ref=3)])
    search_measure.lists(["2026-12-28"])
    assert [p["oid"] for p in json.loads((tmp_path / "lists.json").read_text())["ordinary"]] == ["9-2"]


def test_the_width_of_a_star_is_the_same_on_a_fine_and_a_coarse_picture():
    from stars.crowded import width

    noise = np.random.default_rng(1)
    for scale in (0.65, 1.44):
        n = int(120 / scale)
        y, x = np.mgrid[:n, :n]
        for wide in (8, 12, 20):
            star = 1000 * np.exp(-4 * np.log(2) * ((x - n / 2 - 0.3) ** 2 + (y - n / 2 + 0.4) ** 2) * scale**2 / wide**2)
            assert abs(width(star + noise.normal(100, 20, (n, n)), n / 2 + 1, n / 2, scale) - wide) < 0.4
