"""Hunt 4: which supernovas, in what order, and what happens when a site or the computer stops."""
import csv
import json
import urllib.error

import pytest

from witness import bright, hunt, hunt3, tns


@pytest.fixture(autouse=True)
def hunt3_comes_back():
    """`take_over` changes hunt3, and the tests of hunt 3 run in the same process."""
    before = dict(vars(hunt3))
    asking = dict(vars(hunt.ASKING))
    yield
    vars(hunt3).update(before)
    vars(hunt.ASKING).update(asking)


def bts(*rows: tuple) -> bytes:
    fields = ["ZTFID", "IAUID", "RA", "Dec", "peakt", "peakmag", "type", "redshift"]
    good = dict(zip(fields, ("ZTF1", "SN2021a", "10:00:00", "+10:00:00", "1500", "16.5", "SN Ia", "0.02")))
    return "\n".join([",".join(fields), *(",".join((good | r).values()) for r in rows)]).encode()


def test_only_the_columns_decide_and_the_brightest_comes_first():
    out = [{"IAUID": "AT2021x"}, {"type": "SLSN-I"}, {"type": "SN impostor"}, {"redshift": "0.0"}, {"redshift": "-"}, {"Dec": "-28:00:01"}, {"peakt": "600"}, {"peakt": "2900"}]
    assert not bright.passing(bts(*out))
    rows = bright.passing(bts({}, {"IAUID": "SN2021b", "peakmag": "15"}, {"IAUID": "SN2020z", "peakmag": "15"}))
    assert [r["name"] for r in rows] == ["2020z", "2021b", "2021a"]


def test_a_name_with_two_rows_counts_once_with_the_brighter_one():
    for pair in (("17.56", "16.71"), ("16.71", "17.56")):
        assert [r["peak_mag"] for r in bright.passing(bts(*({"peakmag": m} for m in pair)))] == [16.71]


def test_the_fixed_list_is_the_one_that_the_numbers_tell():
    with bright.NAMES.open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    numbers = json.loads(bright.NUMBERS.read_text("utf8"))
    peaks = [float(r["peak_mag"]) for r in rows]
    assert numbers["this_hunt"] == len({r["name"] for r in rows}) == len(rows) and peaks == sorted(peaks) and peaks[-1] < bright.BRIGHT
    assert numbers["bts_sha256"].startswith(hunt3.BTS_SUM)
    assert numbers["never_looked"] == numbers["pass_the_columns"] - numbers["searched_before"] - numbers["photos_opened_for_other_reasons"] - numbers["left_at_the_tns_step"]
    before = bright.names_in("nearby-supernovas-list.csv") | bright.names_in("nearby-supernovas-2-list.csv") | hunt3.OUT | {"2021wlw", "2020cyj"}
    assert not before & {r["name"] for r in rows}


def test_no_file_of_hunt_3_is_written(monkeypatch):
    old = [hunt3.RULE, hunt3.LIST, hunt3.PHOTOS, hunt3.AGAIN, hunt3.CUT, hunt3.RESULTS, hunt3.LOOSE_ENDS]
    bright.take_over()
    new = [hunt3.RULE, hunt3.LIST, hunt3.PHOTOS, hunt3.AGAIN, hunt3.CUT, hunt3.RESULTS, hunt3.LOOSE_ENDS]
    assert not set(old) & set(new) and hunt3.PROGRAM == "witness.bright" and hunt3.loose_ends() == []


def test_one_connection(monkeypatch, tmp_path):
    monkeypatch.setattr(bright, "take_over", lambda: None)
    monkeypatch.setattr(bright, "cut_short", set)
    monkeypatch.setattr(hunt3, "progress", lambda: None)
    bright.main(["progress"])
    assert hunt.ASKING.hands == 1


REPORT = '<tr><td class="cell-discovery_date">2021-05-01 10:00:00</td><td class="cell-time_received">2021-05-02</td></tr>'


def test_the_tns_step_waits_and_never_keeps_a_page_without_a_report(monkeypatch, tmp_path):
    monkeypatch.setattr(tns, "CACHE", tmp_path)
    waits, answers = [], [TimeoutError(), "<html>try later</html>", REPORT]
    monkeypatch.setattr(bright.time, "sleep", waits.append)

    def page(name: str, url: str) -> str:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        (tmp_path / f"{name}.html").write_text(answer)
        return answer

    monkeypatch.setattr(tns, "page", page)
    assert bright.whole_page("2021a") == REPORT and waits == [60, 120]
    assert (tmp_path / "2021a.html").read_text() == REPORT

    def refused(name: str, url: str) -> str:
        raise urllib.error.HTTPError(url, 403, "no", {}, None)

    monkeypatch.setattr(tns, "page", refused)
    with pytest.raises(urllib.error.HTTPError):
        bright.whole_page("2021b")
    assert len(waits) == 2  # it does not insist


def test_a_run_that_the_power_cut_ended_is_measured_again(monkeypatch, tmp_path):
    monkeypatch.setattr(hunt3, "PHOTOS", tmp_path / "photos.csv")
    monkeypatch.setattr(bright, "ENDED", tmp_path / "runs.csv")
    hunt3.PHOTOS.write_text("name,run\nx,one\ny,two\n")
    assert bright.cut_short() == {"one", "two"}
    monkeypatch.setattr(hunt3, "RUN", "one")
    bright.say_ended()
    assert bright.cut_short() == {"two"}
    monkeypatch.setattr(hunt3, "RUN", "two")
    bright.say_ended()
    assert not bright.cut_short()


def test_the_pieces_cover_everybody_and_a_stuck_one_does_not_stop_the_others(monkeypatch):
    seen, done = [], []
    monkeypatch.setattr(hunt3, "targets_of", lambda step: [{"name": str(n)} for n in range(2 * bright.PIECE + 1)])
    monkeypatch.setattr(hunt3, "wait_for_the_archive", lambda: None)
    monkeypatch.setattr(hunt3, "lines", lambda: 0)
    monkeypatch.setattr(hunt3, "repeat", done.append)
    monkeypatch.setattr(hunt3, "another_run", lambda *a: seen.append(a[2]) or (hunt3.MORE if a[2] == "1" else 0))
    with pytest.raises(SystemExit, match=r"pieces \[2\]"):
        bright.measure("control")
    assert seen == ["0", *"11111", "2"] and not done
    monkeypatch.setattr(hunt3, "another_run", lambda *a: 0)
    bright.measure("control")
    assert done == ["control"]
    names = []
    monkeypatch.setattr(hunt, "run", lambda windows, targets, *a, **k: names.extend(t["name"] for t in targets) or 0)
    monkeypatch.setattr(bright, "say_ended", lambda: None)
    for n in range(3):
        bright.piece("control", n)
    assert names == [str(n) for n in range(2 * bright.PIECE + 1)]
