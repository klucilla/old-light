"""The request to the photometry service of ZTF and the rules of hunts/zfps-eight.md. Every number and password here is invented."""

import csv
import datetime as dt
import json
import socket
import subprocess
import sys
import time
import urllib.parse

import pytest

from witness import zfps

EMAIL, SITE, OWN = "someone@example.org", "site-secret-1", "own-secret-2"


@pytest.fixture
def place(tmp_path, monkeypatch):
    monkeypatch.setattr(zfps, "SENT", tmp_path / "sent.json")
    monkeypatch.setattr(zfps, "copies", lambda: [zfps.SENT])
    monkeypatch.setattr(zfps, "RAW", tmp_path / "raw")
    monkeypatch.setattr(zfps, "RESULT", tmp_path / "result.csv")
    return tmp_path


@pytest.fixture
def typed(monkeypatch):
    answers = [EMAIL, EMAIL, SITE, OWN]
    monkeypatch.setattr(zfps, "window", lambda: True)
    monkeypatch.setattr(zfps.getpass, "getpass", lambda q: (print(q), answers.pop(0))[1])
    monkeypatch.setattr("builtins.input", lambda q: zfps.WORD)
    return answers


def clean(text: str, folder) -> None:
    text += "".join(f.read_text(encoding="utf-8") for f in folder.rglob("*") if f.is_file())
    for secret in (EMAIL, urllib.parse.quote(EMAIL), SITE, OWN):
        assert secret not in text


# ---- the request

def test_the_period_and_the_places_hold_every_photo_that_we_measured():
    hunts = zfps.HOME / "hunts"
    rows = [r for f in ("nearby-supernovas-photos.csv", "nearby-supernovas-2-photos.csv") for r in csv.DictReader((hunts / f).open(encoding="utf-8")) if f"SN {r['name']}" in zfps.PLACES]
    assert {f"SN {r['name']}" for r in rows} == set(zfps.PLACES) == set(zfps.OURS) == set(zfps.SPOT) == set(zfps.FIRST) and len(zfps.PLACES) == 8
    assert len(rows) == 266 + 398 + 5  # the 5 have no difference image
    assert all(zfps.START < float(r["mjd"]) + 2400000.5 < zfps.END for r in rows)
    by = {(f"SN {r['name']}", r["exposure"]): r for r in rows if r["window"] == "hunt"}
    for name, photos in zfps.OURS.items():
        for photo, mjd, band, flux, noise in photos:
            r = by[name, photo]
            assert (abs(float(r["mjd"]) - mjd) < 1e-4, r["band"], float(r["flux"]), float(r["noise"])) == (True, "z" + band, flux, noise)
            assert (int(r["field"]), int(r["ccd"]), int(r["q"])) == zfps.SPOT[name]
    checked = 0
    for f in ("nearby-supernovas-list.csv", "nearby-supernovas-2-list.csv"):
        for r in csv.DictReader((hunts / f).open(encoding="utf-8")):
            if at := zfps.PLACES.get(f"SN {r['name']}"):
                assert zfps.apart(at, (float(r["ra"]), float(r["dec"]))) < 1
                day = dt.datetime.fromisoformat(r["t0"]) - dt.datetime(1858, 11, 17)
                assert abs(day / dt.timedelta(days=1) - zfps.FIRST[f"SN {r['name']}"]) < 1e-4
                checked += 1
    assert checked == 8


def test_the_tables_of_the_rule_and_the_program_say_the_same():
    said = (zfps.HOME / "hunts/zfps-eight.md").read_text(encoding="utf-8").replace("**", "")
    for name, (ra, dec) in zfps.PLACES.items():
        assert f"| {name} | {ra:.7f} | {dec:.7f} |" in said
    for name in list(zfps.PLACES)[3:]:
        for photo, mjd, band, flux, noise in zfps.OURS[name]:
            assert f"| {name} | {photo} | {mjd:.5f} | {band} | {flux:.3f} | {noise:.3f} |" in said


def test_the_form_is_the_one_of_the_guide():
    form = zfps.form(EMAIL, OWN)
    assert list(form) == ["ra", "dec", "jdstart", "jdend", "email", "userpass"]
    assert json.loads(form["ra"]) == [244.692977, 187.0121521, 186.6940138, 42.7431321, 207.0615172, 180.9564023, 114.396942, 233.2702313]
    assert json.loads(form["dec"]) == [7.4124595, 9.8028668, 8.8826864, 41.0621203, 68.0897023, 29.7171323, 35.6056348, -1.6251732]


def test_the_test_opens_no_connection_and_asks_nothing(place, monkeypatch, capsys):
    def no(*_, **__):
        raise AssertionError("the test must not do this")
    monkeypatch.setattr(socket, "socket", no)
    monkeypatch.setattr(socket, "create_connection", no)
    monkeypatch.setattr(zfps.getpass, "getpass", no)
    monkeypatch.setattr("builtins.input", no)
    zfps.test()
    out = capsys.readouterr().out
    assert "nenhuma conexão" in out and "2458200.5" in out and "escondida" in out
    assert list(place.iterdir()) == []


def test_send_puts_each_password_in_its_place_and_shows_none(place, typed, monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(zfps, "ask", lambda *a: (seen.append(a), (200, f"thanks {EMAIL} {OWN}".encode()))[1])
    zfps.send()
    assert (zfps.RAW / "reply.txt").read_text() == "thanks [hidden] [hidden]"
    url, site_password, fields = seen[0]
    assert (url, site_password) == (zfps.SUBMIT, SITE) and "?" not in url
    assert fields["email"] == EMAIL and fields["userpass"] == OWN and SITE not in fields.values()
    clean(capsys.readouterr().out, place)
    with pytest.raises(SystemExit, match="90 dias"):
        zfps.send()
    assert len(seen) == 1


@pytest.mark.parametrize(("status", "again"), [(401, True), (413, True), (302, False), (500, False), (None, False)])
def test_only_a_clear_refusal_lets_the_owner_send_again(place, typed, monkeypatch, capsys, status, again):
    def ask(*_):
        if status is None:
            raise zfps.NoAnswer("TimeoutError")
        return status, b""
    monkeypatch.setattr(zfps, "ask", ask)
    with pytest.raises(SystemExit) as stop:
        zfps.send()
    assert (zfps.blocked() is None) == again
    clean(capsys.readouterr().out + str(stop.value), place)


def test_without_a_real_window_it_asks_nothing(place):
    """With an empty input, which Windows takes for a window, the program has to stop by itself."""
    code = f"import sys; sys.path.insert(0, {str(zfps.HOME / 'witness')!r}); import zfps; zfps.ask = None; zfps.who()"
    done = subprocess.run([sys.executable, "-X", "utf8", "-c", code], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert done.returncode == 1 and "Nada foi enviado" in done.stderr


def test_a_200_that_complains_is_not_called_sent_and_still_blocks(place, typed, monkeypatch, capsys):
    monkeypatch.setattr(zfps, "ask", lambda *a: (200, f"<b>Error</b>: {urllib.parse.quote(EMAIL)} is not registered".encode()))
    zfps.send()
    out = capsys.readouterr().out
    assert "reclamar" in out and "check" in out and json.loads(zfps.SENT.read_text())["requests"][-1]["state"].startswith("unknown") and zfps.blocked()
    clean(out, place)


def test_check_says_which_places_are_in_the_list(place, typed, monkeypatch, capsys):
    seen = []
    pages = {"Pending": f"<td>{EMAIL}</td><td>244.6929770</td><td>187.0121521</td><td>186.694014</td>", "All": "<p>no jobs</p>"}
    monkeypatch.setattr(zfps, "ask", lambda url, *a, **k: (seen.append(url), (200, pages["Pending" if "Pending" in url else "All"].encode()))[1])
    zfps.check()
    out = capsys.readouterr().out
    assert "na fila: 3 de 8 (SN 2024ahv, SN 2021qvv, SN 2021smj)" in out and "recentes: 0 de 8" in out and "http" not in out
    assert len(seen) == 2 and not any(zfps.SUBMIT in u for u in seen) and not zfps.SENT.exists()
    clean(out, place)


def test_another_word_cancels(place, typed, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda q: "sim")
    monkeypatch.setattr(zfps, "ask", lambda *a: pytest.fail("it must not send"))
    with pytest.raises(SystemExit, match="Cancelado"):
        zfps.send()
    assert not zfps.SENT.exists()


def sent(file, days, places, state="sent: the service answered 200"):
    file.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(file.read_text())["requests"] if file.exists() else []
    file.write_text(json.dumps({"requests": [*old, {"state": state, "when": "2026-12-30T00:00:00Z", "seconds": time.time() - days * 86400, "places": places}]}))


def test_one_place_is_enough_to_block_for_90_days(place):
    sent(zfps.SENT, 89.5, {"another": (10.0, 10.0)})
    assert zfps.blocked() is None
    sent(zfps.SENT, 90.1, {"the same": zfps.PLACES["SN 2020xqj"]})
    assert zfps.blocked() is None
    ra, dec = zfps.PLACES["SN 2021bhd"]
    sent(zfps.SENT, 60, {"other name": (ra + 6 / 3600, dec)})  # 2.2 arcseconds at that height of the sky
    assert "SN 2021bhd" in zfps.blocked() and "faltam 30" in zfps.blocked() and "2020xqj" not in zfps.blocked()


def test_a_refused_request_does_not_erase_the_older_ones(place):
    sent(zfps.SENT, 10, {"x": zfps.PLACES["SN 2024jz"]})
    zfps.note("unknown: it left", new=True)
    zfps.note("refused: the service answered 401")
    assert [r["state"][:7] for r in json.loads(zfps.SENT.read_text())["requests"]] == ["sent: t", "refused"]
    assert "SN 2024jz" in zfps.blocked()


def test_a_list_that_does_not_open_blocks(place):
    for text in ("", "[]", '{"requests": [{"state": "sent"}]}'):
        zfps.SENT.write_text(text)
        assert "Não consegui ler" in zfps.blocked()


def test_a_request_from_another_copy_of_the_project_counts(tmp_path, monkeypatch):
    monkeypatch.setattr(zfps, "HOME", tmp_path / ".claude/worktrees/one/modules/witness")
    monkeypatch.setattr(zfps, "SENT", zfps.HOME / "hunts/zfps-sent.json")
    assert zfps.blocked() is None
    for there in (tmp_path / "modules/witness", tmp_path / ".claude/worktrees/two/modules/witness"):
        file = there / "hunts/zfps-sent.json"
        sent(file, 1, zfps.PLACES)
        assert zfps.blocked()
        monkeypatch.setattr(zfps, "HOME", tmp_path / "modules/witness")  # and the main one sees the others
        assert zfps.blocked()
        monkeypatch.setattr(zfps, "HOME", tmp_path / ".claude/worktrees/one/modules/witness")
        file.unlink()


def test_an_error_of_the_connection_never_carries_the_address(monkeypatch):
    class Bad:
        def open(self, request, timeout):
            raise zfps.http.client.InvalidURL(f"wrong address: {request.full_url}")
    monkeypatch.setattr(zfps.urllib.request, "build_opener", lambda *_: Bad())
    with pytest.raises(zfps.NoAnswer) as stop:
        zfps.ask(f"{zfps.STATUS}?userpass={OWN}", SITE)
    assert str(stop.value) == "InvalidURL" and stop.value.__context__ is None


def test_fetch_keeps_two_equal_copies_and_shows_no_address(place, typed, monkeypatch, capsys):
    page = b'<a href="/ztf/ops/forcedphot/lc/batchfp/br01/32/3f30/batchfp_req0000043161_lc.txt">x</a>'
    monkeypatch.setattr(zfps, "ask", lambda url, *a, **k: (200, page if "?" in url else b"numbers"))
    zfps.fetch()
    out = capsys.readouterr().out
    assert (zfps.RAW / "batchfp_req0000043161_lc.txt").read_bytes() == b"numbers"
    assert "3f30" not in out and "http" not in out
    clean(out, place)


# ---- the rule

NAMES = "index, field, ccdid, qid, filter, infobitssci, scisigpix, sciinpseeing, zpdiff, jd, forcediffimflux, forcediffimfluxunc, forcediffimchisq, procstatus"


def row(name, mjd, band, flux, error=20.0, **other):
    field, ccd, q = zfps.SPOT[name]
    zp = 26.0  # so the numbers of the file are 2.512 times ours
    k = 10 ** (0.4 * (zp - 25))
    r = {"index": 0, "field": field, "ccdid": ccd, "qid": q, "filter": f"ZTF_{band}", "infobitssci": 0, "scisigpix": 8, "sciinpseeing": 2, "zpdiff": zp,
         "jd": mjd + 2400000.5, "forcediffimflux": flux * k, "forcediffimfluxunc": error * k, "forcediffimchisq": 1, "procstatus": 0} | other
    return r


def night(name, times=1.0, level=0.0, change=None):
    """40 quiet photos in each filter, going up and down by one error, and then the photos of the claim."""
    first = zfps.FIRST[name]
    quiet = [row(name, first - 100 - i, b, level + 20 * (-1) ** i) for b in "gri" for i in range(40)]
    ours = [row(name, m, b, f * times, min(20, f / 6), **((change or {}).get(p, {}))) for p, m, b, f, _ in zfps.OURS[name]]
    return [{k: str(v) for k, v in r.items()} for r in quiet + ours]


def text(rows):
    return "# Forced photometry\n# jd = Julian date\n" + NAMES + "\n" + "\n".join(" ".join(r[n] for n in NAMES.split(", ")) for r in rows) + "\n"


Q, S, A, J = "SN 2021qvv", "SN 2021smj", "SN 2024ahv", "SN 2024jz"
FIRST_Q, LAST_Q = zfps.OURS[Q][0][0], zfps.OURS[Q][3][0]


@pytest.mark.parametrize(("rows", "name", "said"), [
    (night(Q), Q, "matches"),
    (night(Q, 1.06), Q, "matches"),
    (night(Q, 1.5), Q, "seen, only the scale differs (1.500)"),
    (night(A, 2.0), A, "seen, brightness differs"),
    (night(A), A, "matches"),
    (night(A, change={zfps.OURS[A][0][0]: {"forcediffimfluxunc": 100 * 2.512}}), A, "matches, but the only photo is below 10"),
    (night(Q, 0.01), Q, "the first photo fails"),
    (night(Q, change={LAST_Q: {"forcediffimflux": 0}}), Q, "the first photo holds and another fails"),
    (night(Q, change={FIRST_Q: {"infobitssci": 33554432}}), Q, "not checked"),
    (night(Q, change={LAST_Q: {"procstatus": 56}}), Q, "matches"),
    (night(Q, change={FIRST_Q: {"procstatus": 57}}), Q, "matches"),
    (night(Q, change={FIRST_Q: {"forcediffimflux": -99999}}), Q, "not checked"),
    (night(Q)[:-4], Q, "not checked"),
    (night(Q, change={FIRST_Q: {"forcediffimflux": 0, "forcediffimfluxunc": 9000}}), Q, "not checked"),
])
def test_the_verdicts_of_the_rule(rows, name, said):
    assert zfps.judge(name, zfps.table(text(rows)))[1] == said


def test_the_error_grows_when_the_quiet_photos_say_so_and_never_shrinks():
    rows = night(S)
    for r in rows[:120]:
        r["forcediffimchisq"] = "4"
    level, factor, n = zfps.ground(zfps.ready(rows, zfps.SPOT[S]), zfps.FIRST[S])["g"]
    assert (round(level, 6), n) == (0, 40) and factor == pytest.approx(2)
    for r in rows[:120]:
        r["forcediffimchisq"] = "0.1"
    assert zfps.ground(zfps.ready(rows, zfps.SPOT[S]), zfps.FIRST[S])["g"][1] == pytest.approx(1)


def test_a_zero_level_is_taken_from_the_signal_and_not_from_the_brightness():
    lines, said = zfps.judge(S, zfps.table(text(night(S, level=150))))
    assert lines[0]["signal"] == pytest.approx((195.484 - 150) / 20, abs=0.01) and abs(lines[0]["difference"]) < 0.01
    assert said == "the first photo fails"


def test_a_cell_can_hold_two_codes_and_an_empty_value():
    rows = night(Q, change={FIRST_Q: {"procstatus": "57,58"}, LAST_Q: {"forcediffimfluxunc": "null"}})
    lines, said = zfps.judge(Q, zfps.table(text(rows)))
    assert said == "matches" and [x["answer"] for x in lines] == ["matches"] * 3 + ["not checked: not usable"]


def test_an_earlier_signal_is_only_a_lead():
    rows = night(Q) + [{k: str(v) for k, v in row(Q, 59386.23323, "i", 272).items()}]
    lines, said = zfps.judge(Q, zfps.table(text(rows)))
    assert said == "matches" and [x["answer"] for x in lines if x["filter"] == "i"] == ["before: a lead"]
    too_old = rows + [{k: str(v) for k, v in row(Q, zfps.OURS[Q][0][1] - 30.5, "i", 272).items()}]  # the rule: 30 days before the first photo, not before the TNS
    assert len(zfps.judge(Q, zfps.table(text(too_old)))[0]) == len(lines)


def test_compare_knows_whose_file_it_is(place, capsys):
    zfps.RAW.mkdir()
    for i, name in enumerate(reversed(zfps.PLACES)):
        (zfps.RAW / f"batchfp_req{i}_lc.txt").write_text(text(night(name)))
    zfps.compare(read=lambda p: p.read_bytes())
    out = capsys.readouterr().out
    assert all(f"{n}: {'confirmed by the service' if n in zfps.WEAK else 'matches'}" in out for n in zfps.PLACES)
    assert sum(1 for _ in zfps.RESULT.open()) == 1 + 7 + 5 + 2 + 3 + 1 + 5


# ---- the rule of SN 2024jz

P = [x[0] for x in zfps.OURS[J]]
NOISY = {"scisigpix": 44.3}  # as in the public alert of the photo 20240102564572


def every(**change):
    return dict.fromkeys(P, change)


@pytest.mark.parametrize(("change", "extra", "said"), [
    ({}, [], "confirmed by the service"),
    (every(**NOISY), [], "not checked (0 of 5 photos usable)"),
    ({p: NOISY for p in P[:3]}, [], "not checked (2 of 5 photos usable)"),
    ({p: NOISY for p in P[:2]}, [], "confirmed by the service"),
    (every(forcediffimflux=40 * 2.512), [], "the service does not see it"),
    ({p: {"forcediffimflux": 90 * 2.512} for p in P[1:]}, [], "still weak: fewer than two photos at 5"),
    ({P[0]: {"forcediffimflux": 0}}, [], "still weak: a photo does not have it"),
    (every(forcediffimflux=300 * 2.512), [], "confirmed by the service"),  # twice as bright, but the same for the five: one scale
    ({P[0]: {"forcediffimflux": 600 * 2.512}}, [], "still weak: the brightness differs"),
    ({}, [(60200.2, 200), (60200.3, 200)], "still weak: the place invents stars"),
    ({}, [(60200.2, 200), (60201.3, 200)], "confirmed by the service"),  # one photo on each of two nights
    ({}, [(60290.2, 200), (60290.3, 200)], "confirmed by the service"),  # less than 30 days before: a lead, not a false alarm
])
def test_the_rule_of_the_weak_one(change, extra, said):
    rows = night(J, change=change) + [{k: str(v) for k, v in row(J, m, "r", f).items()} for m, f in extra]
    assert zfps.judge(J, zfps.table(text(rows)))[1] == said


def test_the_one_with_a_single_photo_cannot_pass_as_a_scale():
    c = "SN 2022acfz"
    assert zfps.judge(c, zfps.table(text(night(c, 1.5))))[1] == "seen, brightness differs"
    assert zfps.judge(c, zfps.table(text(night(c, change={zfps.OURS[c][0][0]: {"forcediffimfluxunc": 70 * 2.512}}))))[1] == "matches, but the only photo is below 10"
