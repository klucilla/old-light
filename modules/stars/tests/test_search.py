"""The daily search, without the internet: every answer here is small and made up in the form the real ones have."""
import datetime as dt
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
            "i:magnr": usual, "i:distnr": 0.3, "i:ndethist": 40, "i:drb": 0.99} | more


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
    assert not search.sure(star, [alert()])
    assert not search.sure(star, [alert(), alert(jd=2461390.8)])  # too old
    assert not search.sure(star, [alert(), alert(jd=2461400.8, up=False)])  # the other side
    assert search.sure(star, [alert(), alert(jd=2461400.8)])
    assert search.sure(star, [alert(), alert(band=2)])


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


def test_a_list_with_almost_nobody_is_not_believed(monkeypatch):
    monkeypatch.setattr(search, "post", lambda url, body: answer(body.count(b" +")))
    stars = [{"oid": str(i), "ra": 1.0, "dec": 1.0} for i in range(120)]
    with pytest.raises(LookupError):
        search.listed(stars)
    assert list(search.listed(stars[:5])) == ["1"]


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
    search.again(lead["id"], tmp_path / "s", tmp_path / "d")
    more = json.loads((tmp_path / "d" / "again.json").read_text())
    assert more["rings"] and more["numbers"].keys() == lead["numbers"].keys()


def test_no_answer_from_harvard_is_not_a_star_looked_at(monkeypatch, tmp_path):
    ready(monkeypatch, False)
    monkeypatch.setattr(search, "judge", lambda e: (_ for _ in ()).throw(OSError("closed")))
    with pytest.raises(OSError):
        search.run(DAY, tmp_path / "s", tmp_path / "a")
    assert not (tmp_path / "s" / "search.json").exists()


def test_an_empty_night_is_nothing_new(monkeypatch, tmp_path):
    ready(monkeypatch, False)
    monkeypatch.setattr(search, "night", lambda day: [])
    with pytest.raises(search.Nothing):
        search.run(DAY, tmp_path / "s", tmp_path / "a")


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
