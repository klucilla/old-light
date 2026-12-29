"""The second run of the answer key, with an archive made here. Nothing goes to the internet."""

import datetime as dt

import pytest

from asteroids import disk, proof, search

EVENING = dt.datetime(2026, 12, 29, 22, 0, tzinfo=dt.UTC)
NAMES = [x["filefracday"] for x in search.wanted(proof.NAME, proof.LIST)]


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(proof, "KEPT", tmp_path / "kept")
    monkeypatch.setattr(proof, "TABLE", tmp_path / "table.csv")
    monkeypatch.setattr(disk, "SUMS", {})  # each test is another run of the program
    return tmp_path


GONE = "20180818367419"  # in the list, and the archive does not have it


def archive(asked, silent=()):
    def get(url):
        name = next(n for n in NAMES if n in url)
        asked.append(name)
        if name == GONE:
            return b"", proof.NONE
        return (b"", proof.SILENT) if name[:8] in silent else (f"photo {name}".encode(), proof.CAME)

    return get


def go(asked, silent=(), days=0):
    return proof.ask(now=lambda: EVENING + dt.timedelta(days=days), get=archive(asked, silent), clock=lambda: 0.0)


def test_the_list_is_the_one_of_the_page():
    assert len(NAMES) == 36 and len(set(NAMES)) == 36
    assert {f"{n[:4]}-{n[4:6]}-{n[6:8]}" for n in NAMES} >= {d[:10] for d in search.queue()["example"]["days"]}


def test_the_fast_nights_come_first_and_each_photo_is_asked_for_once(folder):
    asked = []
    assert go(asked) == 0 and sorted(asked) == sorted(NAMES)
    kinds = [proof.slow(n[:8]) for n in asked]
    assert kinds == sorted(kinds) and [kinds.count(k) for k in range(3)] == [21, 7, 8]
    assert go(asked) == 0 and len(asked) == 36  # nothing is missing, so nothing is asked for


def test_the_next_day_asks_only_for_what_is_missing(folder):
    asked, later = [], []
    assert go(asked, {"20180829", "20180901"}) == 3
    assert len(asked) == 33 and len(proof.here(proof.table())) == 30  # the two of 15 August came, then three in a row did not
    assert go(asked, {"20180829", "20180901"}) == 3 and len(asked) == 33  # the same day: it is over
    assert go(later, days=1) == 0
    assert sorted(later) == sorted(n for n in NAMES if n[:8] in {"20180829", "20180901"}) and later[:3] == sorted(set(NAMES) - set(asked))  # first the ones that nobody asked for yet


def test_a_run_that_was_stopped_goes_on_from_where_it_was(folder):
    class Stop(Exception):
        pass

    asked = []
    good = archive(asked)

    def breaks(url):
        if len(asked) == 10:
            raise Stop
        return good(url)

    with pytest.raises(Stop):
        proof.ask(now=lambda: EVENING, get=breaks, clock=lambda: 0.0)
    assert go(asked) == 0 and len(asked) == 36


def test_a_photo_that_changed_on_the_disk_or_came_before_the_rule_is_not_here(folder):
    asked, more = [], []
    go(asked)
    disk.SUMS.clear()  # another run of the program
    (proof.KEPT / f"{NAMES[5]}.fits").write_bytes(b"other bytes")
    text = proof.TABLE.read_text("utf8").splitlines()
    k = next(i for i, line in enumerate(text) if line.startswith(NAMES[9]))
    text[k] = text[k].replace("2026-12-29T22:00:00Z", "2026-12-29T19:12:00Z")
    proof.TABLE.write_text("\n".join(text) + "\n", "utf8")
    assert set(NAMES) - set(proof.here(proof.table())) == {NAMES[5], NAMES[9]}
    assert proof.measure() == 3
    disk.SUMS.clear()
    assert go(more, days=1) == 0 and sorted(more) == sorted([NAMES[5], NAMES[9]])


def test_a_photo_that_the_archive_does_not_have_is_an_answer_and_not_a_silence(folder, monkeypatch, capsys):
    asked, seen = [], {}
    assert go(asked) == 0
    assert "35 photos are here, and 1 that the archive does not have, of 36" in capsys.readouterr().out
    assert not (proof.KEPT / f"{GONE}.fits").exists()

    def packed(line, listed, q, get):
        seen.update({x["filefracday"]: get(proof.adopt.address(x, x["ra"], x["dec"])) for x in listed})
        return line["days"], search.piece(line, q)

    monkeypatch.setattr(search, "packed", packed)
    assert proof.measure() == 0
    assert seen.pop(GONE) == b"" and all(data == f"photo {name}".encode() for name, data in seen.items()) and len(seen) == 35
    monkeypatch.setattr(search, "packed", lambda *a: (packed(*a)[0][1:], packed(*a)[1]))
    assert proof.measure() == 4  # not the same photos


def test_after_the_last_day_nobody_asks(folder):
    asked = []
    assert go(asked, days=14) == 3 and asked == []
