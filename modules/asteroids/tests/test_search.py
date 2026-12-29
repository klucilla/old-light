"""The search of the day, on the known example and on dots made here. Nothing goes to the internet, and no photo of the queue is opened."""

import datetime as dt
import io
import json
import shutil
from collections import Counter

import numpy as np
import pytest
from astropy.io import fits
from astropy.wcs import WCS

from asteroids import search
from asteroids.stack import Photos

EXAMPLE = "2018-rm2"
QUEUE = json.loads((search.SITE / "queue.json").read_text("utf8"))
DAY = dt.date(2026, 12, 30)


def answers(*ids):
    return lambda url: json.dumps({"done": list(ids), "looks": {i: 5 for i in ids}}).encode()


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


def found(folder):
    return json.loads((folder / "search.json").read_text("utf8"))


def test_the_known_example_comes_back_and_the_empty_ones_do_not(site, capsys):
    state, out = site / "state", site / "out"
    assert search.run(DAY, state, out, answers(EXAMPLE, "empty-0", "empty-3")) == 0
    got = found(out)
    assert got["looked"] == 3 and [x["id"] for x in got["leads"]] == ["2026-12-30-adopt-1"]
    assert got["leads"][0]["numbers"] == {"signal": 26}
    said = json.dumps(got) + capsys.readouterr().out
    assert not any(word in said.lower() for word in (EXAMPLE, "2018 rm2", "empty", "candidat", "discover", "descobert"))


def test_a_day_with_no_new_piece_ends_with_3_and_leaves_nothing(site):
    state, out = site / "state", site / "out"
    assert search.run(DAY, state, out, answers()) == 3
    assert search.run(DAY, state, out, answers("somebody-else")) == 3
    assert not out.exists() and not state.exists()


def test_the_same_day_again_says_the_same_and_a_measured_piece_does_not_come_back(site):
    state = site / "state"
    search.run(DAY, state, site / "a", answers(EXAMPLE))
    search.run(DAY, state, site / "b", answers(EXAMPLE, "empty-1"))  # one more came in the meantime
    assert found(site / "a") == found(site / "b")
    assert search.run(DAY + dt.timedelta(1), state, site / "c", answers(EXAMPLE, "empty-1")) == 0
    assert found(site / "c")["looked"] == 1 and found(site / "c")["leads"] == []
    assert search.run(DAY + dt.timedelta(2), state, site / "d", answers(EXAMPLE, "empty-1")) == 3


def test_five_pieces_a_day_at_most_and_the_others_wait(site):
    everybody = answers(EXAMPLE, *(f"empty-{k}" for k in range(7)))
    search.run(DAY, site / "state", site / "a", everybody)
    assert found(site / "a")["looked"] == 5 and found(site / "a")["left_out"][0]["n"] == 3
    search.run(DAY, site / "state", site / "again", everybody)
    assert found(site / "again") == found(site / "a")
    search.run(DAY + dt.timedelta(1), site / "state", site / "b", everybody)
    assert found(site / "b")["looked"] == 3


def test_no_answer_from_the_server_is_not_a_day_with_nothing_new(site):
    def silent(url):
        raise TimeoutError

    with pytest.raises(search.Trouble):
        search.run(DAY, site / "state", site / "out", silent, wait=lambda s: None)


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


@pytest.fixture
def lead(site, monkeypatch):
    search.run(DAY, site / "state", site / "out", answers(EXAMPLE))
    start = dt.datetime(1858, 11, 17)
    rows = []
    for day in QUEUE["example"]["days"]:
        jd = (dt.datetime.fromisoformat(day) - start) / dt.timedelta(days=1) + 2400000.5
        rows.append({"piece": EXAMPLE, "filefracday": "20180815123456", "field": 1, "filtercode": "zr", "ccdid": 1, "qid": 1, "imgtypecode": "o", "seeing": 2.0, "jd": jd, "V": 21.0, "ra": 10.0, "dec": 5.0})
    monkeypatch.setattr(search, "wanted", lambda i: rows if i == EXAMPLE else [])
    return site, rows


@pytest.mark.parametrize("height, passes", [(25, True), (0, False)])
def test_again_measures_from_the_archive_and_leaves_no_photo(lead, height, passes, capsys):
    site, rows = lead
    seeds = iter(range(1000))
    assert search.again("2026-12-30-adopt-1", site / "state", site / "again", get=lambda url: photo(rows[0], next(seeds), height)) == 0
    got = json.loads((site / "again" / "again.json").read_text("utf8"))
    assert got["passes"] is passes and got["numbers"].keys() == {"signal"}
    assert [f.name for f in (site / "again").iterdir()] == ["again.json"]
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
