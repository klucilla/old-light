"""The search of the day, on the known example and on dots made here. Nothing goes to the internet, and no photo of the queue is opened."""

import datetime as dt
import io
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits
from astropy.wcs import WCS

from asteroids import search
from asteroids.stack import Photos

sys.path.insert(0, str(Path(__file__).parents[3] / "tools" / "daily"))
import robot

EXAMPLE = "2018-rm2"
QUEUE = json.loads((search.SITE / "queue.json").read_text("utf8"))
DAY = dt.date(2026, 12, 30)


def answers(*ids, first="2018-09-06", listed="2018-09-06"):
    """The server of Adopt, NASA/JPL and the Minor Planet Center, all made here."""

    def answer(url, body=None):
        if "jpl" in url:
            return json.dumps({"orbit": {"first_obs": first}}).encode()
        if "minorplanetcenter" in url:
            days = ["2020-01-02", listed, "2019-03-04"] if listed else []
            return json.dumps([{"OBS80": "".join(f"     K18R02M* C{d.replace('-', ' ')}.39775 22 47 53.30 +01 40 16.5          20.6 GV~2kThG96\n" for d in days)}]).encode()
        return json.dumps({"done": list(ids), "looks": {i: 5 for i in ids}}).encode()

    return answer


def noise(line, scale, seed, height=0.0):
    n, side = len(line["days"]), QUEUE["side"]
    v = np.random.default_rng(seed).normal(0, 1, (n, side, side))
    v[:, side // 2, side // 2] += height
    return np.clip(np.round(v * scale + 128), 1, 255).astype(np.uint8)


@pytest.fixture
def site(tmp_path, monkeypatch):
    """A queue made here: the known example and seven empty pieces under made-up names."""
    folder = tmp_path / "site"
    folder.mkdir()
    shutil.copy(search.SITE / f"{EXAMPLE}.bin", folder)
    example = QUEUE["example"]
    pieces = [example] + [{**example, "id": f"empty-{k}", "name": f"Empty {k}"} for k in range(7)]
    for k, line in enumerate(pieces[1:]):
        (folder / f"{line['id']}.bin").write_bytes(noise(line, QUEUE["scale"], k).tobytes())
    (folder / "queue.json").write_text(json.dumps({**QUEUE, "pieces": pieces[:5], "later": pieces[5:]}), "utf8")
    monkeypatch.setattr(search, "SITE", folder)
    return tmp_path


@pytest.fixture(autouse=True)
def archive(monkeypatch):
    """The second measure takes the squares of the site as if the archive had sent them. `asked` has the pieces, and `change` can make one of them different."""
    asked, change = [], {}

    def same(i, get=None):
        asked.append(i)
        line, p = search.lines(search.queue())[i], search.piece(search.lines(search.queue())[i], QUEUE)
        return change[i](line, p) if i in change else (line["days"], p)

    monkeypatch.setattr(search, "from_the_start", same)
    return asked, change


def found(folder):
    """What the search left. Every file goes through the check of the robot."""
    return robot.check_search(folder / "search.json", "asteroids")


def go(day, state, out, ask, **more):
    return search.run(day, state, out, ask, wait=lambda s: None, **more)


ALL = EXAMPLE, *(f"empty-{k}" for k in range(7))


def test_the_known_example_comes_back_and_the_empty_ones_do_not(site, archive, capsys):
    state, out = site / "state", site / "out"
    assert go(DAY, state, out, answers(EXAMPLE, "empty-0", "empty-3")) == 0
    got = found(out)
    assert got["looked"] == 3 and got["leads"] == [] and got["left_out"] == []
    assert [x["id"] for x in got["known"]] == ["2026-12-30-adopt-1"] and got["known"][0]["numbers"] == {"signal": 26, "signal again": 26}
    assert set(got["known"][0]) == {"id", "what", "numbers", "links"}
    assert len(archive[0]) == 3  # also the ones that did not pass the first time
    said = json.dumps(got) + capsys.readouterr().out + (state / "measured.json").read_text("utf8")  # the memory goes to a public branch
    assert not any(word in said.lower() for word in (EXAMPLE, "2018 rm2", "empty", "candidat", "discover", "descobert", "lead ", "pista"))


def test_a_day_with_no_new_piece_ends_with_3_and_leaves_nothing(site, capsys):
    state, out = site / "state", site / "out"
    assert go(DAY, state, out, answers()) == 3
    assert go(DAY, state, out, answers("somebody-else")) == 3
    assert not out.exists() and not state.exists()
    assert [line.endswith("none got there yet.") for line in capsys.readouterr().out.splitlines()] == [True, True]


def test_the_same_day_again_says_the_same_and_a_measured_piece_does_not_come_back(site, archive, capsys):
    state = site / "state"
    go(DAY, state, site / "a", answers(EXAMPLE))
    go(DAY, state, site / "b", answers(EXAMPLE, "empty-1"))  # one more came in the meantime
    assert found(site / "a") == found(site / "b") and archive[0] == [EXAMPLE]
    assert go(DAY + dt.timedelta(1), state, site / "c", answers(EXAMPLE, "empty-1")) == 0
    assert found(site / "c")["looked"] == 1 and found(site / "c")["known"] == []
    capsys.readouterr()
    assert go(DAY + dt.timedelta(2), state, site / "d", answers(EXAMPLE, "empty-1")) == 3
    said = capsys.readouterr().out.strip()  # the robot keeps this line in public: one line, up to 300 letters, only a number
    assert "\n" not in said and len(said) <= 300 and said.endswith("Already searched: 2.")
    assert not any(word in said.lower() for word in (EXAMPLE, "2018 rm2", "empty"))


def test_five_pieces_a_day_at_most_and_the_others_wait(site):
    go(DAY, site / "state", site / "a", answers(*ALL))
    assert found(site / "a")["looked"] == 5 and found(site / "a")["left_out"][0]["n"] == 3
    go(DAY, site / "state", site / "again", answers(*ALL))
    assert found(site / "again") == found(site / "a")
    go(DAY + dt.timedelta(1), site / "state", site / "b", answers(*ALL))
    assert found(site / "b")["looked"] == 3


def test_no_answer_from_the_server_is_not_a_day_with_nothing_new(site):
    def silent(url):
        raise TimeoutError

    with pytest.raises(search.Trouble):
        go(DAY, site / "state", site / "out", silent)


@pytest.mark.parametrize("change, why", [
    (lambda line, p: (line["days"], Photos(p.signal * 0.9, p.weight, p.hours, p.dx, p.dy)), "the signal is not the same"),
    (lambda line, p: (line["days"], Photos(np.roll(p.signal, 2, 2), np.roll(p.weight, 2, 2), p.hours, p.dx, p.dy)), "the place is not the same"),
    (lambda line, p: (line["days"], Photos(-p.signal, p.weight, p.hours, p.dx, p.dy)), "only one of the two passes"),
    (lambda line, p: (line["days"][1:], p.part(slice(1, None))), "not the same photos"),
    (lambda line, p: (line["days"][:3], None), "not the same photos"),
])  # fmt: skip
def test_two_measures_that_do_not_match_are_kept_apart(site, archive, change, why):
    archive[1][EXAMPLE] = change
    go(DAY, site / "state", site / "a", answers(EXAMPLE, "empty-0"))
    got, kept = found(site / "a"), json.loads((site / "state" / "measured.json").read_text("utf8"))["days"][DAY.isoformat()]
    assert got["known"] == [] and got["looked"] == 1 and got["left_out"] == [{"n": 1, "why": "the two measures did not match"}]
    assert [x["why"] for x in kept["apart"]] == [why] and kept["apart"][0]["numbers"]["signal"] == 26
    assert EXAMPLE not in json.dumps(kept["apart"])
    assert go(DAY + dt.timedelta(1), site / "state", site / "b", answers(EXAMPLE, "empty-0")) == 3


LAST = QUEUE["example"]["days"][-1]


@pytest.mark.parametrize("dates", [{"first": LAST}, {"listed": LAST}])
def test_a_report_as_old_as_our_photos_leaves_the_piece_out_before_anything_is_measured(site, archive, dates):
    go(DAY, site / "state", site / "a", answers(EXAMPLE, **dates))
    got = found(site / "a")
    assert got["looked"] == 0 and got["known"] == [] and archive[0] == [] and "reported it before" in got["left_out"][0]["why"]
    assert go(DAY + dt.timedelta(1), site / "state", site / "b", answers(EXAMPLE)) == 3


@pytest.mark.parametrize("dates", [{"first": None}, {"listed": None}])
def test_without_one_of_the_two_dates_the_piece_waits(site, archive, dates):
    go(DAY, site / "state", site / "a", answers(EXAMPLE, **dates))
    assert found(site / "a")["looked"] == 0 and archive[0] == [] and "did not say" in found(site / "a")["left_out"][0]["why"]
    go(DAY + dt.timedelta(1), site / "state", site / "b", answers(EXAMPLE))
    assert len(found(site / "b")["known"]) == 1


def test_a_silent_archive_ends_the_day_and_that_piece_goes_to_the_end_of_the_line(site, archive):
    def silent(line, p):
        raise search.Silent("the archive of the photos did not answer")

    archive[1][EXAMPLE] = silent
    go(DAY, site / "state", site / "a", answers(EXAMPLE, "empty-0"))
    assert found(site / "a")["looked"] == 0 and archive[0] == [EXAMPLE]
    assert [x["n"] for x in found(site / "a")["left_out"]] == [1, 1]
    archive[1].clear()
    go(DAY + dt.timedelta(1), site / "state", site / "b", answers(EXAMPLE, "empty-0"))
    assert archive[0] == [EXAMPLE, "empty-0", EXAMPLE] and len(found(site / "b")["known"]) == 1


def test_a_piece_that_does_not_fit_in_the_time_is_not_begun(site, archive, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(search, "wanted", lambda i: [None] * 60)

    def slow(line, p):
        now[0] += 40 * 60  # a slow day: 40 seconds for each photo
        return line["days"], p

    archive[1].update({i: slow for i in ALL})
    go(DAY, site / "state", site / "a", answers(*ALL), clock=lambda: now[0])
    assert found(site / "a")["looked"] == 2 and found(site / "a")["left_out"] == [{"n": 6, "why": "they also have five answers, and wait for another day"}]


def flat(n=20, height=0.0, seed=1, only=None):
    v = np.random.default_rng(seed).normal(0, 1, (n, 97, 97)).astype("f4")
    v[slice(None) if only is None else only, 48, 48] += height
    return Photos(v, np.ones((n, 97, 97), "f4"), np.linspace(-1, 1, n), np.zeros(n), np.zeros(n))


def test_one_bad_photo_is_not_a_lead():
    got = search.measure(flat(height=60, only=3))[0]
    assert got["signal"] > 7 and not got["passes"]


def test_a_noisy_piece_needs_more_and_a_quiet_one_does_not_need_less():
    p = flat(height=2.0)  # about 9 in the sum of 20
    assert search.measure(p)[0]["passes"]
    loud = Photos(p.signal * 1.0, p.weight / 2, p.hours, p.dx, p.dy)  # the same light, and photos that say they are quieter than they are
    assert search.noise(loud) == pytest.approx(2**0.5, rel=0.05)
    assert search.measure(loud)[0]["signal"] == pytest.approx(search.measure(p)[0]["signal"], rel=0.05)
    quiet = Photos(p.signal * 0.5, p.weight, p.hours, p.dx, p.dy)
    assert not search.measure(quiet)[0]["passes"]


def test_a_slow_drift_is_followed_and_a_dot_farther_away_is_not_ours():
    p = flat(40)
    for k, t in enumerate(p.hours):
        p.signal[k, 48 + 1, 48 + round(2.1 * t)] += 2.5
        p.signal[k, 48 - 20, 48] += 9
    got = search.measure(p)[0]
    assert got["passes"] and got["vx"] == pytest.approx(2.1, abs=0.8) and got["y"] == 1
    assert not search.measure(flat(40), [(0, 0)])[0]["passes"]


def test_a_photo_is_asked_for_again_with_longer_pauses_and_never_after_the_time(monkeypatch):
    from asteroids import adopt

    asked, pauses, now = [], [], [0.0]

    def pause(s):
        pauses.append(s)
        now[0] += s

    def closed(url, longest):
        asked.append(longest)
        raise ConnectionResetError

    monkeypatch.setattr(adopt, "opened", closed)
    with pytest.raises(search.Silent):
        search.download("x", pause, clock=lambda: now[0])
    assert asked == [600, 570, 510, 420] and pauses == [30, 60, 90]  # refused at once, so it asks again, and always inside the ten minutes
    with pytest.raises(search.Late):
        search.download("x", pause, lambda: True)
    assert len(asked) == 4

    def silent(url, longest):
        asked.append(longest)
        now[0] += longest
        raise TimeoutError

    monkeypatch.setattr(adopt, "opened", silent)
    with pytest.raises(search.Silent):
        search.download("x", pause, clock=lambda: now[0])
    assert asked[4:] == [600] and len(pauses) == 3  # one request, which waited for all the time
    monkeypatch.setattr(adopt, "opened", lambda url, longest: b"photo")
    assert search.download("x", pause) == b"photo" and pauses[-1] == 1


# ---------------------------------------------------------------- again


def photo(listed, seed, height):
    """What the archive would send: a square around the predicted place, with a star in the middle or not."""
    w = WCS(naxis=2)
    w.wcs.ctype, w.wcs.crpix, w.wcs.cdelt = ["RA---TAN", "DEC--TAN"], [60, 60], [-1.0125 / 3600, 1.0125 / 3600]
    w.wcs.crval = [listed["ra"], listed["dec"]]
    header = w.to_header()
    header["MAGZP"] = 26.0
    y, x = np.mgrid[:119, :119]
    data = np.random.default_rng(seed).normal(0, 10, (119, 119)) + height * np.exp(-((x - 59) ** 2 + (y - 59) ** 2) / 2)
    file = io.BytesIO()
    fits.PrimaryHDU(data.astype("f4"), header).writeto(file)
    return file.getvalue()


REAL = search.from_the_start


@pytest.fixture
def one(site, monkeypatch):
    go(DAY, site / "state", site / "out", answers(EXAMPLE))
    monkeypatch.setattr(search, "from_the_start", REAL)
    start = dt.datetime(1858, 11, 17)
    rows = []
    for day in QUEUE["example"]["days"]:
        jd = (dt.datetime.fromisoformat(day) - start) / dt.timedelta(days=1) + 2400000.5
        rows.append({"piece": EXAMPLE, "filefracday": "20180815123456", "field": 1, "filtercode": "zr", "ccdid": 1, "qid": 1, "imgtypecode": "o", "seeing": 2.0, "jd": jd, "V": 21.0, "ra": 10.0, "dec": 5.0})
    monkeypatch.setattr(search, "wanted", lambda i: rows if i == EXAMPLE else [])
    return site, rows


@pytest.mark.parametrize("height, passes", [(25, True), (0, False)])
def test_again_measures_from_the_archive_and_leaves_no_photo(one, height, passes, capsys):
    site, rows = one
    seeds = iter(range(1000))
    assert search.again("2026-12-30-adopt-1", site / "state", site / "again", get=lambda url: photo(rows[0], next(seeds), height)) == 0
    got = json.loads((site / "again" / "again.json").read_text("utf8"))
    assert got["passes"] is passes and got["numbers"].keys() == {"signal", "signal again"} and got["different"]
    assert [f.name for f in (site / "again").iterdir()] == ["again.json"]
    assert got["about"] == []  # the name would say which piece it is
    assert [x["value"] for x in got["data"]] == [got["numbers"]["signal"], got["numbers"]["signal again"], 7, 0.5] and all(x.keys() == {"name", "value", "unit", "source"} for x in got["data"])
    assert not any(w in json.dumps(got).lower() for w in ("rm2", "photos\"", QUEUE["example"]["days"][0]))
    said = capsys.readouterr().out.lower()
    assert "rm2" not in said and "arcsec" not in said
    search.again("2026-12-30-adopt-1", site / "state", site / "again", tell=True, get=lambda url: photo(rows[0], next(seeds), height))
    assert "2018 rm2" in capsys.readouterr().out.lower()


def test_an_error_does_not_say_the_name_of_the_piece(site, monkeypatch, capsys):
    (search.SITE / f"{EXAMPLE}.bin").unlink()
    monkeypatch.setattr(search, "five", lambda *a: {EXAMPLE})
    monkeypatch.setattr("sys.argv", ["search", "--day", "2026-12-30", "--state", str(site / "s"), "--out", str(site / "o")])
    assert search.main() == 1
    said = "".join(capsys.readouterr()).lower()
    assert "filenotfounderror" in said and "rm2" not in said


def test_tell_is_refused_on_github(site, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setattr("sys.argv", ["search", "--again", "x", "--tell", "--state", str(site / "s"), "--out", str(site / "o")])
    assert search.main() == 1 and "only for the computer" in capsys.readouterr().out


def test_every_piece_has_its_photos_in_the_list():
    """Only names and numbers of the lists."""
    for i, line in search.lines(QUEUE).items():
        listed = Counter((dt.date(1858, 11, 17) + dt.timedelta(days=x["jd"] - 2400000.5)).isoformat() for x in search.wanted(i))
        assert not Counter(line["days"]) - listed, i


def test_a_whole_day_with_the_photos_as_the_archive_sends_them(one):
    """Nothing in the place of the second measure here: the photos are files made above, with a star on each."""
    site, rows = one
    seeds = iter(range(1000))
    got = search.one_day("2026-12-31", [EXAMPLE], search.queue(), {}, answers(), lambda url, *a: photo(rows[0], next(seeds), 25), lambda s: None, lambda: 0.0)
    assert got["pieces"] == [search.mark(EXAMPLE)] and got["known"] == [] and got["apart"][0]["why"] == "the signal is not the same"  # they are not the photos of the site
    assert got["apart"][0]["numbers"].keys() == {"signal", "signal again"} and not list(site.glob("day*"))
