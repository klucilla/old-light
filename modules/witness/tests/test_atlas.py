"""The questions to ATLAS and the rule of hunts/atlas-eight.md. The server, the key and every number here are invented."""
import csv
import email.message
import io
import json
import random
import re
import urllib.error

import pytest

from witness import atlas, zfps

KEY, ACCOUNT = "k3y" * 13 + "x", "somebody-private"
HEAD = "###MJD m dm uJy duJy F err chi/N RA Dec x y maj min phi apfit mag5sig PA_DEG Sky Obs\n"


def line(mjd, flux, error=10.0, band="o", telescope="01a", **more):
    v = {"err": 0, "x": 5000, "y": 5000, "maj": 2.5, "min": 2.3, "apfit": -0.4, "mag5sig": 19.5, "Sky": 20.5} | more
    return (f"{mjd:.6f} 19.0 0.1 {flux} {error} {band} {v['err']} 1.0 10.0 20.0 {v['x']} {v['y']} {v['maj']} {v['min']} 10.0 {v['apfit']} {v['mag5sig']} 0.1 {v['Sky']} "
            f"{telescope}{int(mjd)}o{round(mjd % 1 * 1e5):05d}{band}\n")


def visit(mjd, flux, error=10.0, band="o", n=4, **more):
    return "".join(line(mjd + 0.012 * i, flux + (i % 2 - 0.5), error, band, **more) for i in range(n))


# ---- the requests

class Server:
    """ATLAS, as its guide describes it."""

    def __init__(self):
        self.tasks, self.next, self.asked, self.headers, self.script, self.errors = {}, 100, [], [], [], {}
        self.gives = lambda task: task  # what comes back of a request
        self.foreign = {"id": 7, "comment": "of the owner", "ra": 1.0, "dec": 1.0, "mjd_min": 1.0, "mjd_max": 2.0, "username": ACCOUNT}

    def open(self, request, timeout):
        url, method = request.full_url, request.get_method()
        self.headers.append((url, request.get_header("Authorization")))
        if self.script and self.script[0][0] == method:
            _, code, headers = self.script.pop(0)
            if code == "lost":  # it got in, and the answer did not come back
                self.add(json.loads(request.data))
                raise TimeoutError
            m = email.message.Message()
            for k, v in headers.items():
                m[k] = v
            raise urllib.error.HTTPError(url, code, f"secret {KEY}", m, io.BytesIO(f"{KEY} {ACCOUNT}".encode()))
        if method == "POST":
            self.add(json.loads(request.data))
            return self.reply(201, self.gives(self.tasks[self.next]))
        if method == "DELETE":
            del self.tasks[int(re.search(r"queue/(\d+)/$", url)[1])]
            return self.reply(204, None)
        if "/results/" in url:
            return self.reply(200, None, self.text(self.tasks[int(re.search(r"job(\d+)", url)[1])]))
        done = [dict(self.gives(t), finishtimestamp="2026-12-30T12:00:00Z", error_msg=self.errors.get(t["comment"]), result_url=f"http://fallingstar-data.com/results/job{i}.txt") for i, t in self.tasks.items()]
        first = "cursor" not in url
        return self.reply(200, {"next": "http://fallingstar-data.com/forcedphot/queue/?cursor=a" if first else None, "results": [self.foreign, *done[:9]] if first else done[9:]})

    def add(self, body):
        self.asked.append(body)
        self.next += 1
        self.tasks[self.next] = body | {"id": self.next, "timestamp": "2026-12-30T11:00:00Z", "username": ACCOUNT, "user_id": 42}

    def text(self, task):
        return HEAD + line(task["mjd_min"] + 1, 5.0)

    def reply(self, status, body, text=None):
        r = io.BytesIO((text if text is not None else json.dumps(body) if body is not None else "").encode())
        r.status = status
        return r


@pytest.fixture
def server(monkeypatch):
    s, slept = Server(), []
    s.slept = slept
    monkeypatch.setattr(atlas, "OPENER", s)
    monkeypatch.setattr(atlas.time, "sleep", slept.append)
    return s


def test_the_periods_are_the_ones_of_the_rule():
    wants = atlas.wanted()
    assert len(wants) == 16 and wants["SN 2024ahv", "main"]["mjd_min"] == pytest.approx(60293.52515) and wants["SN 2024ahv", "control"]["mjd_max"] == pytest.approx(59988.52515)
    for name in zfps.PLACES:
        w = wants[name, "main"]
        assert (w["ra"], w["dec"]) == zfps.PLACES[name] and w["mjd_max"] - w["mjd_min"] == pytest.approx(60) and not w["use_reduced"] and not w["send_email"]
        assert atlas.FIRST[name] < atlas.RECORD[name] <= zfps.FIRST[name] == atlas.PAGE.get(name, atlas.RECORD[name])


def test_it_asks_once_saves_everything_and_then_deletes(server, tmp_path, capsys):
    atlas.ask(tmp_path / "out", KEY)
    assert len(server.asked) == 16 and not server.tasks
    assert len(list((tmp_path / "out").glob("*.txt"))) == 16
    ids = [r["request"] for r in csv.DictReader((tmp_path / "out" / "requests.csv").open())]
    assert len(set(ids)) == 16
    everything = capsys.readouterr().out + "".join(f.read_text() for f in (tmp_path / "out").iterdir())
    assert KEY not in everything and ACCOUNT not in everything and "result" not in everything
    assert all(u.startswith("https://fallingstar-data.com/") and h == f"Token {KEY}" for u, h in server.headers)


def test_it_goes_on_from_the_line(server, tmp_path):
    for want in list(atlas.wanted().values())[:10]:
        server.add(want)
    server.asked.clear()
    atlas.ask(tmp_path, KEY)
    assert len(server.asked) == 6


def test_an_answer_that_was_lost_is_not_asked_again(server, tmp_path):
    server.script = [("POST", "lost", {})]
    atlas.ask(tmp_path, KEY)
    assert len(server.asked) == 16


@pytest.mark.parametrize("gives", [lambda t: t | {"mjd_min": round(t["mjd_min"], 2)}, lambda t: t | {"comment": None}, lambda t: {k: v for k, v in t.items() if k != "id"}, lambda t: {}])
def test_a_request_that_comes_back_different_is_the_last_one(server, tmp_path, gives):
    """ATLAS rounds a number, leaves the comment or the id out, or gives nothing back: the line would never show it as ours."""
    server.gives = gives
    with pytest.raises(atlas.Stop):
        atlas.ask(tmp_path, KEY)
    assert len(server.asked) == 1 and not list(tmp_path.iterdir())


@pytest.mark.parametrize("what", ["lost", "broken"])
def test_no_place_is_asked_more_than_three_times(server, tmp_path, monkeypatch, what):
    first = "old-light atlas-eight SN 2024ahv main"
    if what == "lost":  # it gets in, no answer comes, and the line never shows it
        real = server.add
        monkeypatch.setattr(server, "add", lambda body: (real(body), server.tasks.pop(server.next)))
        server.script = [("POST", "lost", {})] * 99
    else:
        server.errors = {first: "it broke"}
    with pytest.raises(atlas.Stop):
        atlas.ask(tmp_path, KEY)
    counts = [sum(a["comment"] == c for a in server.asked) for c in {a["comment"] for a in server.asked}]
    assert sum(a["comment"] == first for a in server.asked) == 3 and max(counts) <= 3


def test_a_request_that_the_line_does_not_show_is_not_asked_again(server, tmp_path, monkeypatch):
    monkeypatch.setattr(atlas.Atlas, "mine", lambda self: {})
    with pytest.raises(atlas.Stop):
        atlas.ask(tmp_path, KEY)
    assert len(server.asked) == 16


def test_it_waits_what_atlas_says(server, tmp_path):
    server.script = [("GET", 429, {"Retry-After": "77"}), ("POST", 429, {"Retry-After": "88"}), ("GET", 503, {})]
    atlas.ask(tmp_path, KEY)
    assert {77.0, 88.0, 30.0} <= set(server.slept) and len(server.asked) == 16


@pytest.mark.parametrize("script", [[("GET", 401, {})], [("GET", 302, {})], [("POST", 400, {})], [("GET", 500, {})] * 30])
def test_an_error_becomes_a_word_of_ours(server, tmp_path, monkeypatch, capsys, script):
    server.script = script
    monkeypatch.setenv("ATLAS", KEY)
    monkeypatch.setattr("sys.argv", ["atlas", "ask", "--out", str(tmp_path)])
    with pytest.raises(SystemExit) as e:
        atlas.main()
    said = str(e.value) + "".join(capsys.readouterr())
    assert "ATLAS" in said and KEY not in said and ACCOUNT not in said


@pytest.mark.parametrize("key", ["", "short", "has a space in the middle of it"])
def test_without_a_key_it_asks_nothing(server, tmp_path, monkeypatch, key):
    monkeypatch.setenv("ATLAS", key)
    monkeypatch.setattr("sys.argv", ["atlas", "ask", "--out", str(tmp_path)])
    with pytest.raises(SystemExit) as e:
        atlas.main()
    assert not server.headers and (not key or key not in str(e.value))


def test_the_key_goes_nowhere_else():
    with pytest.raises(atlas.Stop):
        atlas.Atlas(KEY).call("https://example.org/")
    assert atlas.Still().redirect_request(None, None, 302, "", {}, "https://example.org/") is None


def test_no_photos_is_an_answer_and_a_failure_is_not(server, tmp_path):
    server.errors = {"old-light atlas-eight SN 2020xqj main": "No data returned"}
    atlas.ask(tmp_path, KEY)
    assert (tmp_path / "2020xqj-main.txt").read_text() == ""
    server.errors = {"old-light atlas-eight SN 2020xqj main": f"broken {ACCOUNT}"}
    with pytest.raises(atlas.Stop) as e:
        atlas.ask(tmp_path, KEY)
    assert ACCOUNT not in str(e.value)


def test_a_table_cut_short_is_not_an_answer():
    assert len(atlas.read(HEAD + line(60000, 1))) == 1 and atlas.read("") == []
    for text in (HEAD + line(60000, 1)[:-1], HEAD + "60000 1 2\n", "<html></html>\n", HEAD.replace("duJy", "other") + line(60000, 1)):
        with pytest.raises(atlas.Stop) as e:
            atlas.read(text)
        assert "19.0" not in str(e.value) and "html" not in str(e.value)


def test_the_table_with_and_without_the_angle_of_the_photo():
    """The page of the service lists PA_DEG, and the tests of its own program do not have it."""
    old = " ".join(v for i, v in enumerate(line(60000, 7).split()) if i != 17) + "\n"
    r = atlas.read(HEAD.replace("PA_DEG ", "") + old)[0]
    assert (r["uJy"], r["Sky"], r["Obs"][:3]) == ("7", "20.5", "01a") and "PA_DEG" not in r and atlas.good(r)
    assert atlas.read(HEAD + line(60000, 7))[0] == r | {"PA_DEG": "0.1"}


# ---- could it serve when the alerts of ZTF stop?

def test_the_other_test_asks_its_own_and_keeps_no_measurement_from_before(server, tmp_path, monkeypatch):
    def text(task):
        name = next(n for n in atlas.SOUTH | atlas.CHANGED if n in task["comment"])
        if name in atlas.SOUTH:
            t = atlas.SOUTH[name][2]
            return HEAD + "".join(visit(t - 29 + i, 5) for i in range(18)) + visit(t - 3, 777) + visit(t + 2, 900, telescope="04a")
        t, step = atlas.CHANGED[name][2:]
        return HEAD + "".join(visit(t - 40 + 2 * i, 1000) for i in range(15)) + visit(t - 0.05, 1000 * 10 ** (-0.4 * step))

    monkeypatch.setattr(server, "text", text)
    atlas.south(tmp_path / "out", KEY)
    assert len(server.asked) == 12 and not server.tasks and [f.name for f in (tmp_path / "out").iterdir()] == ["south.csv"]
    assert max(a["mjd_max"] for a in server.asked) == atlas.LAST and all(atlas.LAST - t >= 9 and dec < -30 for _, dec, t in atlas.SOUTH.values())
    assert {a["use_reduced"] for a in server.asked if "ZTF" in a["comment"]} == {True}
    body = (tmp_path / "out" / "south.csv").read_text()
    rows = {r["name"]: r for r in csv.DictReader(io.StringIO(body))}
    assert set(rows) == set(atlas.SOUTH) | set(atlas.CHANGED) and {r["agrees"] for r in rows.values()} == {"yes"}
    assert rows["AT 2026amms"]["atlas"] == "seen in 1 of 1 with the old reference" and rows["AT 2026amms"]["telescopes"] == "01a 04a" and rows["ZTF18acmrfpz"]["atlas"] == "o -0.91"
    assert "777" not in body and "776" not in body and KEY not in body and ACCOUNT not in body


def test_a_star_that_did_not_change_there():
    t = atlas.CHANGED["ZTF18adawpem"][2]
    row = lambda text: atlas.south_line(("ZTF18adawpem", "star"), atlas.read(HEAD + text), {})  # noqa: E731
    flat = "".join(visit(t - 40 + 2 * i, 1000) for i in range(15))
    assert row(flat + visit(t, 1000))["agrees"] == "no" and row(flat)["agrees"] == "" and row("")["agrees"] == ""


# ---- the two rounds

def test_two_rounds_have_to_be_two_and_the_same(server, tmp_path):
    atlas.ask(tmp_path / "1", KEY)
    with pytest.raises(atlas.Stop):
        atlas.table(tmp_path / "1", tmp_path / "1", tmp_path / "t.csv")
    atlas.ask(tmp_path / "2", KEY)
    assert atlas.table(tmp_path / "1", tmp_path / "2", tmp_path / "t.csv") == []
    f = tmp_path / "2" / "2021qvv-main.txt"
    f.write_text(f.read_text().replace(" 5.0 ", " 5.1 "), newline="\n")
    assert atlas.table(tmp_path / "1", tmp_path / "2", tmp_path / "t.csv") == [("SN 2021qvv", "main")]
    for text in (f.read_text(), ""):  # another number, or no photo at all in one of the rounds
        for a, b in (("1", "2"), ("2", "1")):
            f.write_text(text, newline="\n")
            assert atlas.table(tmp_path / a, tmp_path / b, tmp_path / "t.csv") == [("SN 2021qvv", "main")]
            rows = [r for r in csv.DictReader((tmp_path / "t.csv").open()) if r["name"] == "SN 2021qvv"]
            assert atlas.decide("SN 2021qvv", rows)["answer"] == "no answer"


# ---- the rule

def sky(name, between="", before="", after=True, control="", quiet=0.0, nights=14, noise=0.0, dark=False):
    """A place with nothing in it, but for what the test puts there."""
    first, dice, out = atlas.FIRST[name], random.Random(3), {}
    main = "".join(visit(first - 29 + 1.3 * i, quiet + dice.gauss(0, noise)) for i in range(0 if dark else nights))
    if after:
        main += visit(atlas.RECORD[name] + 1, 900 + quiet) + visit(atlas.RECORD[name] + 3, 1200 + quiet)
    other = "".join(visit(first - 365 - 29 + 1.9 * i, quiet + dice.gauss(0, noise)) for i in range(nights)) + control
    for window, text in (("main", main + before + between), ("control", other)):
        out[window] = [{"name": name, "window": window, "same": "yes"} | r for r in atlas.read(HEAD + text)]
    return out["main"] + out["control"]


def test_the_three_answers():
    name, t = "SN 2024ahv", atlas.FIRST["SN 2024ahv"]
    assert atlas.decide(name, sky(name, visit(t + 1, 300)))["answer"] == "saw it"
    assert atlas.decide(name, sky(name, visit(t + 1, 0)))["answer"] == "should have seen it, and did not"
    d = atlas.decide(name, sky(name, visit(t + 1, 0, error=200)))
    assert (d["answer"], d["why"]) == ("can't tell", "not deep enough")
    assert atlas.decide(name, sky(name))["why"] == "no visit between our photo and the first record"
    assert "another one misses it" in atlas.decide(name, sky(name, visit(t + 1, 300) + visit(t + 2, 0)))["why"]


def test_a_place_that_invents_stars_answers_nothing():
    name, t = "SN 2024ahv", atlas.FIRST["SN 2024ahv"]
    for flux in (200, -200):
        assert "control" in atlas.decide(name, sky(name, visit(t + 1, 300), control=visit(t - 340, flux)))["why"]
    assert "too few" in atlas.decide(name, sky(name, visit(t + 1, 300), nights=5))["why"]
    assert "later" in atlas.decide(name, sky(name, visit(t + 1, 300), after=False))["why"]


def test_the_visit_of_the_record_and_the_one_going_on_at_our_photo():
    name = "SN 2024ahv"
    t, r = atlas.FIRST[name], atlas.RECORD[name]
    assert "no visit" in atlas.decide(name, sky(name, visit(r - 0.06, 300)))["why"]  # it ends 0.024 days before the record
    assert atlas.decide(name, sky(name, visit(t - 0.02, 300)))["answer"] == "saw it"
    d = atlas.decide(name, sky(name, before=visit(t - 0.1, 300)))
    assert len(d["before"]) == 1 and "no visit" in d["why"]
    assert not atlas.decide(name, sky(name, before=visit(t - 2, 0)))["before"]


def test_the_zero_goes_away_and_the_real_noise_comes_in():
    name, t = "SN 2024ahv", atlas.FIRST["SN 2024ahv"]
    d = atlas.decide(name, sky(name, visit(t + 1, 340), quiet=40))
    assert d["answer"] == "saw it" and d["between"][0]["flux"] == pytest.approx(300, abs=1) and d["noise"] == 1
    loud = atlas.decide(name, sky(name, visit(t + 1, 300), noise=20))  # each visit says 5 and they spread 20
    assert 2.5 < loud["noise"] < 6 and loud["false"] == 0
    dark = atlas.decide(name, sky(name, visit(t + 1, 340), quiet=40, dark=True))  # no visit in the days before
    assert dark["between"][0]["flux"] == pytest.approx(340) and dark["between"][0]["error"] > 40


def test_one_spoiled_photo_is_not_a_star():
    name, t = "SN 2024ahv", atlas.FIRST["SN 2024ahv"]
    spoiled = visit(t + 1, 0, n=3) + line(t + 1.04, 5000, error=10)
    assert atlas.decide(name, sky(name, spoiled))["answer"] != "saw it"
    assert "no visit" in atlas.decide(name, sky(name, visit(t + 1, 300, n=2)))["why"]
    for bad in ({"err": 1}, {"x": 50}, {"maj": 6}, {"apfit": 0}, {"mag5sig": 16}, {"Sky": 16}, {"error": 20000}, {"band": "H"}):
        assert "no visit" in atlas.decide(name, sky(name, visit(t + 1, 300, **bad)))["why"]


def test_what_we_expect():
    v = {"band": "o", "end": atlas.FIRST["SN 2022ubg"] + 6}
    r = (175.457 - 6.092) * 10 ** -0.44
    assert atlas.expected(zfps.OURS["SN 2022ubg"], v) == pytest.approx(r * 10 ** -0.2)
    assert atlas.expected(zfps.OURS["SN 2022ubg"], v | {"band": "c"}) == pytest.approx((76.391 - 6.348) * 10 ** -0.64)
    assert atlas.expected(zfps.OURS["SN 2024ahv"], {"band": "c", "end": 60324.5}) == pytest.approx((825.659 - 63.569) * 10 ** -0.84)


def test_the_night_of_january_that_we_knew():
    """SN 2021bhd, 24 January, cyan, limit 19.85: the rule expects 20.15 there, so it is not a miss."""
    hope = atlas.expected(zfps.OURS["SN 2021bhd"], {"band": "c", "end": 59238.65})
    assert -2.5 * atlas.math.log10(hope) + 23.9 == pytest.approx(20.15, abs=0.01)
    limit = 10 ** (0.4 * (23.9 - 19.85))
    assert not atlas.misses(zfps.OURS["SN 2021bhd"], {"band": "c", "end": 59238.65, "signal": 0.0, "flux": 0.0, "error": limit / 5})


def test_the_new_reference_photos_leave_the_control():
    name = "SN 2021bhd"
    d = atlas.decide(name, sky(name, control=visit(59890 - 1000, 500)))
    assert d["false"] == 0 and max(v["end"] for v in d["control"]) < 58882


def test_two_bad_controls_end_every_yes(tmp_path):
    rows = []
    for name in zfps.PLACES:
        t = atlas.FIRST[name]
        rows += sky(name, visit(t + 0.01, 900, n=3) if name == "SN 2024ahv" else "", control=visit(t - 340, 200) if name in ("SN 2021smj", "SN 2020xqj") else "")
    with (tmp_path / "t.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, ["name", "window", "same", *atlas.COLUMNS])
        w.writeheader()
        w.writerows(rows)
    out = atlas.judge(tmp_path / "t.csv")
    assert "more than one place" in out["SN 2024ahv"]["why"] and set(out) == set(zfps.PLACES) and "page" in out["SN 2022ubg"]


def test_a_download_cut_in_the_middle_is_tried_again(server, monkeypatch):
    real, broken = server.open, [atlas.http.client.IncompleteRead(b"half")]

    def open_(request, timeout):
        if broken:
            raise broken.pop()
        return real(request, timeout)

    monkeypatch.setattr(server, "open", open_)
    assert atlas.Atlas(KEY).mine() == {} and server.slept == [30.0]


# ---- the twelve places. The places, the photos and the closed file of these tests are invented

T = 60400.0
LIMIT = 10 ** (0.4 * (23.9 - 18.0))  # magnitude 18 in microjansky


def twelve(tmp_path, monkeypatch, between="", control="", note=T - 5, photos=((T - 10, 1000.0),), nights=14, other_control="", quiet=0.0):
    """Two places: X1, where our photos have the star, and X2, where they do not."""
    monkeypatch.setattr(atlas, "TWELVE", {"X1": (10.0, 20.0, T), "X2": (11.0, 21.0, T)})
    closed = {"places": {"X1": {"photos": [["e", m, "r", f, 10.0] for m, f in photos]}}, "nothing": [{"label": n, "mjd": note, "telescope": "01", "band": "o", "limit": 18.0} for n in ("X1", "X2")]}
    (tmp_path / "closed.json").write_text(json.dumps(closed), newline="\n")
    monkeypatch.setattr(atlas, "SEALED", atlas.hashlib.sha256((tmp_path / "closed.json").read_bytes()).hexdigest())
    rows = []
    for name, more in (("X1", control), ("X2", other_control)):
        main = "".join(visit(T - 59 + 1.3 * i, quiet) for i in range(35)) + between + visit(T + 1, 2000) + visit(T + 3, 2000)
        last = "".join(visit(T - 365 - 59 + 2 * i, quiet) for i in range(nights)) + more
        rows += [{"name": name, "window": w, "same": "yes"} | r for w, text in (("main", main), ("control", last)) for r in atlas.read(HEAD + text)]
    with (tmp_path / "t.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, ["name", "window", "same", *atlas.COLUMNS])
        w.writeheader()
        w.writerows(rows)
    return atlas.judge_twelve(tmp_path / "t.csv", tmp_path / "closed.json")


def test_the_requests_of_the_twelve(server, tmp_path, capsys):
    wants = atlas.wanted_twelve()
    assert len(wants) == 24 and all(w["mjd_max"] - w["mjd_min"] == pytest.approx(90) for w in wants.values())
    for (name, window), w in wants.items():
        assert w["mjd_max"] == pytest.approx(atlas.TWELVE[name][2] + 30 - (365 if window == "control" else 0)) and w["comment"] == f"old-light atlas-twelve {name} {window}"
    atlas.ask(tmp_path / "1", KEY, wants)
    atlas.ask(tmp_path / "2", KEY, wants)
    assert len(server.asked) == 48 and not server.tasks and atlas.table(tmp_path / "1", tmp_path / "2", tmp_path / "t.csv", wants) == []
    assert KEY not in capsys.readouterr().out
    with pytest.raises(atlas.Stop):  # the eight and the twelve are not mixed
        atlas.table(tmp_path / "1", tmp_path / "2", tmp_path / "t.csv")


def in_line(server, wants, hours=None):
    """Puts requests in the line, as an earlier run did. Some of them asked at another hour."""
    for request, want in wants.items():
        server.add(want)
        server.tasks[server.next]["timestamp"] = f"2026-12-30T{(hours or {}).get(request, '11:20')}:00Z"
    server.asked.clear()


def test_collect_brings_a_round_and_never_asks(server, tmp_path, capsys):
    wants = atlas.wanted_twelve()
    in_line(server, wants, {("P03", "main"): "11:24"})
    atlas.collect(tmp_path, KEY, wants)
    said = capsys.readouterr().out
    assert not server.asked and not server.tasks and len(list(tmp_path.glob("*.txt"))) == 24
    assert "24 of 24 requests in the line, asked from 2026-12-30 11:20 to 2026-12-30 11:24" in said and KEY not in said and ACCOUNT not in said
    assert {r["asked"][:13] for r in csv.DictReader((tmp_path / "requests.csv").open())} == {"2026-12-30T11"}


def test_collect_stops_when_a_request_is_gone(server, tmp_path, capsys):
    wants = atlas.wanted_twelve()
    in_line(server, {r: w for r, w in wants.items() if r != ("P02", "control")})
    with pytest.raises(atlas.Stop, match="gone"):
        atlas.collect(tmp_path, KEY, wants)
    said = capsys.readouterr().out
    assert not server.asked and len(server.tasks) == 23 and "23 of 24 requests" in said and "not in the line: P02 control" in said and not (tmp_path / "requests.csv").exists()


def test_collect_stops_with_an_empty_line(server, tmp_path):
    with pytest.raises(atlas.Stop, match="gone"):
        atlas.collect(tmp_path, KEY, atlas.wanted_twelve())
    assert not server.asked


def test_collect_does_not_mix_two_rounds(server, tmp_path, capsys):
    wants = atlas.wanted_twelve()
    in_line(server, wants, {("P02", "control"): "16:05"})
    with pytest.raises(atlas.Stop, match="two rounds"):
        atlas.collect(tmp_path, KEY, wants)
    assert not server.asked and len(server.tasks) == 24 and not list(tmp_path.iterdir()) and "asked later: P02 control, 2026-12-30 16:05" in capsys.readouterr().out


def test_collect_keeps_a_place_that_atlas_could_not_measure(server, tmp_path):
    wants = atlas.wanted_twelve()
    in_line(server, wants)
    server.errors = {wants["P02", "control"]["comment"]: "something broke"}
    with pytest.raises(atlas.Stop, match="P02 control"):
        atlas.collect(tmp_path, KEY, wants)
    assert not server.asked and len(server.tasks) == 24


def test_collect_waits_for_what_is_not_ready(server, tmp_path):
    """One place is not ready in the first two looks."""
    wants, looks, real = atlas.wanted_twelve(), [], server.open
    in_line(server, wants)

    def slow(request, timeout):
        r = real(request, timeout)
        if "pagesize" not in request.full_url and "cursor" not in request.full_url:
            return r
        page = json.loads(r.read())
        looks.append(1)
        for t in page["results"]:
            if t["comment"].endswith("P07 main") and len(looks) <= 4:
                t["finishtimestamp"] = None
        return server.reply(200, page)

    server.open = slow
    atlas.collect(tmp_path, KEY, wants)
    assert not server.asked and not server.tasks and server.slept.count(atlas.LOOK) == 2 and len(list(tmp_path.glob("*.txt"))) == 24


def test_the_closed_file_is_the_one_of_the_rule(tmp_path, monkeypatch):
    twelve(tmp_path, monkeypatch)
    with (tmp_path / "closed.json").open("a") as f:
        f.write(" ")
    with pytest.raises(atlas.Stop):
        atlas.judge_twelve(tmp_path / "t.csv", tmp_path / "closed.json")
    assert len(atlas.SEALED) == 64


def test_the_rule_has_the_same_seal():
    rule = (atlas.TABLE.parent / "atlas-twelve.md").read_text(encoding="utf-8")
    assert atlas.SEALED in rule and all(f"| {n} | {ra:.6f} | {dec:.6f} | {t:.5f} |" in rule for n, (ra, dec, t) in atlas.TWELVE.items())


def test_the_same_answers_as_the_eight(tmp_path, monkeypatch):
    out = twelve(tmp_path, monkeypatch, visit(T - 5, 900))
    assert out["X1"]["answer"] == "saw it" == out["X2"]["answer"]
    out = twelve(tmp_path, monkeypatch, visit(T - 5, 0))
    assert out["X1"]["answer"] == "should have seen it, and did not" and out["X2"]["answer"] == "can't tell"  # X2 has no photo of ours to compare
    assert "too few" in twelve(tmp_path, monkeypatch, visit(T - 5, 900), nights=5)["X1"]["why"]


def test_what_atlas_wrote_that_it_did_not_see(tmp_path, monkeypatch):
    def said(between, **more):
        out = twelve(tmp_path, monkeypatch, between, **{"note": T - 5.5} | more)
        return [out[n]["nothing"][0]["answer"] for n in ("X1", "X2")]

    clear = T - 5.5  # the other visits of the place end 14 days before the record
    assert said(visit(clear, LIMIT * 1.5)) == ["the light is there, brighter than their limit"] * 2
    assert said(visit(clear, LIMIT * 0.5)) == ["the light is there, fainter than their limit"] * 2
    assert said(visit(clear, 0)) == ["good photo, deep enough, and the light is not there", "nothing there, and we have no photo of the star before it"]
    assert said(visit(clear, 0, error=300))[0] == "can't tell"
    assert said("") == ["no good photo there"] * 2 == said(visit(clear, 900, n=2)) == said(visit(clear, 900, Sky=16))
    assert said(visit(clear, 900, telescope="02a")) == ["no good photo there"] * 2 == said(visit(clear, 900, band="c"))
    assert said(visit(clear, 0), photos=((T - 1, 1000.0),))[0] == "nothing there, and we have no photo of the star before it"
    assert said(visit(clear, LIMIT * 1.5), control=visit(T - 350.3, 900)) == ["can't tell", "the light is there, brighter than their limit"]
    assert said(visit(clear, LIMIT * 1.5), control=visit(T - 350.3, 900), other_control=visit(T - 350.3, 900)) == ["can't tell"] * 2


def test_two_rounds_that_differ_give_no_answer(tmp_path, monkeypatch):
    twelve(tmp_path, monkeypatch, visit(T - 5.5, 900))
    f = tmp_path / "t.csv"
    f.write_text(f.read_text().replace("X1,main,yes", "X1,main,no", 1), newline="\n")
    d = atlas.judge_twelve(f, tmp_path / "closed.json")["X1"]
    assert d["answer"] == "no answer" == d["nothing"][0]["answer"]


def test_only_the_longer_side_of_a_change_of_reference_stays():
    some = [{"start": t, "end": t + 0.04} for t in (58400, 58416, 58418, 58470)]
    assert [v["start"] for v in atlas.one_reference(some, 58391, 58481)] == [58418, 58470]
    assert [v["start"] for v in atlas.one_reference(some, 58340, 58430)] == [58400, 58416]
    assert atlas.one_reference(some, 58420, 58510) == some


def test_how_fast_it_would_have_to_fade():
    ours = [("a", T - 12, "r", 1000.0, 10.0), ("b", T - 10, "r", 1000.0, 10.0), ("c", T - 1, "r", 9000.0, 10.0)]
    v = {"telescope": "01a", "band": "o", "photos": 4, "start": T - 5, "end": T - 4.96, "flux": 0.0, "signal": 0.0, "rest": 0.0}
    hope = atlas.expected(ours, v | {"error": 1.0})
    days, rate = atlas.fading(ours, v | {"error": hope / 5 / 10 ** 0.4})  # the limit is 1 magnitude below what we expect, and 5 days passed
    assert (days, rate) == (pytest.approx(5), pytest.approx(0.2))
    assert atlas.fading(ours, v | {"error": hope})[1] == 0  # not deep enough, even without fading
    assert atlas.fading([], v | {"error": 1.0}) is None and atlas.fading(ours[2:], v | {"error": 1.0}) is None
    assert atlas.fading([("a", T - 4.98, "r", 1000.0, 10.0)], v | {"error": 1.0}) is None  # our photo is from the middle of the visit
    said = atlas.show(v | {"error": hope / 5 / 10 ** 0.4}, ours)
    assert "5.00 days after our last photo" in said and "0.20 magnitudes a day" in said and "days after" not in atlas.show(v | {"error": 1.0}, [])
