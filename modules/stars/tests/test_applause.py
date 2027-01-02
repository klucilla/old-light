"""The short account of APPLAUSE, with an invented server. Without the internet."""
import csv
import io
import re
import threading
import urllib.error
import urllib.parse
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from stars import applause

KEY = "a1" * 20
STARS = [{"id": "1", "ra": 239.87567, "dec": 25.92017}, {"id": "2", "ra": 10.0, "dec": -75.0}]


def votable(text, status="OK"):
    """What the service answered on 1 January 2027, with the lines of a CSV."""
    head, *lines = [line.split(",") for line in text.splitlines()]
    return f"""<?xml version="1.0"?>
<VOTABLE version="1.3" xmlns="http://www.ivoa.net/xml/VOTable/v1.3"><RESOURCE type="results"><INFO name="QUERY_STATUS" value="{status}" /><INFO name="QUERY" value="SELECT" />
<TABLE name="applause_user.2027">{"".join(f'<FIELD name="{n}" datatype="char"> <DESCRIPTION>x</DESCRIPTION> </FIELD>' for n in head)}<DATA><TABLEDATA>
{"".join("<TR>" + "".join(f"<TD>{v}</TD>" for v in line) + "</TR>" for line in lines)}</TABLEDATA></DATA></TABLE></RESOURCE><RESOURCE type="meta"><PARAM name="ID" /></RESOURCE></VOTABLE>"""


def test_the_pixels_are_those_of_healpix():  # the numbers come from astropy-healpix, which agreed on 42,000 places
    for ra, dec, want in ((239.87567, 25.92017, 2219368), (10.0, -75.0, 8522778), (200.0, 80.0, 3125691), (359.9999, 0.0, 4805973)):
        assert applause.pixel(ra, dec) == want


@pytest.fixture
def server(monkeypatch):
    asked = []
    where = {applause.pixel(s["ra"], s["dec"]): s for s in STARS}
    plates = {7: ("1", "", 1.1), 8: ("2", "", 1.1), 9: ("1", "", 1.15), 10: ("1", "UBK 7", 1.1)}

    def answer(request, timeout):
        assert KEY not in request.full_url and request.get_header("Authorization") == f"Token {KEY}"
        sql = urllib.parse.parse_qs(request.data.decode())["QUERY"][0]
        asked.append(sql)
        ids = [int(p) for p in re.findall(r"\d+", sql.split("plate_id IN")[-1])]
        if "source_calib" in sql:
            s = STARS[0]
            text = "plate_id,ra_icrs,dec_icrs\n" + "".join(f"{p},{s['ra']},{s['dec']}\n" for p in (7, 8, 10)) + f"9,{s['ra'] + 0.002},{s['dec']}\n"
        elif "solution_healpix" in sql:
            text = "plate_id,healpix1024\n" + "".join(f"{p},{h}\n" for h in where if str(h) in sql for p in plates)
        elif ".plate " in sql:
            text = "plate_id,archive_id,numexp,method_code,prism,grating,observatory,telescope\n" + "".join(f"{p},1,{plates[p][0]},1,{plates[p][1]},,Bamberg,T\n" for p in ids)
        elif ".exposure " in sql:
            text = "plate_id,year_mid\n" + "".join(f"{p},19{p + 30}.5\n" for p in ids)
        else:
            text = "plate_id,color_term,faint_limit\n" + "".join(f"{p},{plates[p][2]},14.5\n" for p in ids)
        return io.BytesIO(votable(text).encode())

    monkeypatch.setattr(applause, "PAUSE", 0)
    monkeypatch.setattr(applause.OPENER, "open", answer)
    return asked


def test_the_account_counts_plates_and_asks_for_no_brightness(server, tmp_path):
    said = applause.account(tmp_path, KEY, STARS)
    assert not any(re.search(r"mag\b|_mag|natmag|bpmag|rpmag|\*", q) for q in server)
    rows = {r["gaia_dr4"]: r for r in csv.DictReader((tmp_path / "stars.csv").open())}
    assert "pos <@ scircle" in server[0] and (rows["1"]["over"], rows["1"]["within_10"], rows["1"]["seen"], rows["1"]["usable"]) == ("4", "4", "3", "1")  # one is 6 arcseconds away, one has two exposures, one has a prism
    assert (rows["2"]["over"], rows["2"]["seen"], rows["2"]["first"]) == ("4", "0", "") and "1 of 2 stars were measured" in said
    before = len(server)
    assert applause.account(tmp_path, KEY, STARS).splitlines()[:-1] == said.splitlines()[:-1] and len(server) == before  # what came is not asked again
    assert not any(KEY in f.read_text("utf8") for f in tmp_path.iterdir())


def test_a_database_with_no_free_connection_stops_it_at_once(server, tmp_path, monkeypatch):
    calls = []

    def full(request, timeout):
        calls.append(1)
        raise urllib.error.HTTPError(request.full_url, 400, "x", {}, io.BytesIO(f"remaining connection slots are reserved {KEY}".encode()))

    monkeypatch.setattr(applause.OPENER, "open", full)
    with pytest.raises(applause.Stop, match="no free connection") as e:
        applause.account(tmp_path, KEY, STARS)
    assert len(calls) == 1 and KEY not in str(e.value) and not list(tmp_path.iterdir())


def test_a_slow_question_is_asked_again_and_then_in_halves(server, tmp_path, monkeypatch):
    good, asked, rests = applause.OPENER.open, [], []

    def slow(request, timeout):
        sql = urllib.parse.parse_qs(request.data.decode())["QUERY"][0]
        asked.append(sql.count("scircle"))
        if asked[-1] == 2:
            raise urllib.error.HTTPError(request.full_url, 400, "x", {}, io.BytesIO(b"TAP executing error: canceling statement due to statement timeout"))
        return good(request, timeout)

    monkeypatch.setattr(applause, "REST", 0.01)
    monkeypatch.setattr(applause.OPENER, "open", slow)
    monkeypatch.setattr(applause.time, "sleep", rests.append)
    said = applause.account(tmp_path, KEY, STARS)
    assert asked[:4] == [2, 2, 1, 1] and rests.count(0.01) == 2 and "1 of 2 stars were measured" in said
    assert {f.name for f in tmp_path.glob("seen-*")} == {"seen-000-1.json", "seen-001-1.json"}


def test_one_star_that_is_always_slow_stops_it_and_keeps_what_came(server, tmp_path, monkeypatch):
    good = applause.OPENER.open

    def slow(request, timeout):
        if "-75.0" in request.data.decode():
            raise urllib.error.HTTPError(request.full_url, 400, "x", {}, io.BytesIO(b"canceling statement due to statement timeout"))
        return good(request, timeout)

    monkeypatch.setattr(applause, "REST", 0)
    monkeypatch.setattr(applause.OPENER, "open", slow)
    with pytest.raises(applause.Slow, match="too slow"):
        applause.account(tmp_path, KEY, STARS)
    assert [f.name for f in tmp_path.iterdir()] == ["seen-000-1.json"]


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
def test_the_key_does_not_follow_to_another_address(monkeypatch, code):
    got = {"first": [], "second": []}

    def serve(name, to=None):
        class Here(BaseHTTPRequestHandler):
            def do_GET(self):
                got[name].append(self.headers.get("Authorization"))
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                self.send_response(code if to else 200)
                if to:
                    self.send_header("Location", to)
                self.end_headers()

            do_POST = do_GET

            def log_message(self, *_):
                pass

        s = HTTPServer(("127.0.0.1", 0), Here)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        return s, f"http://127.0.0.1:{s.server_port}/"

    second, there = serve("second")
    first, here = serve("first", there)
    monkeypatch.setattr(applause, "SITE", here)
    monkeypatch.setattr(applause, "PAUSE", 0)
    try:
        with pytest.raises(applause.Stop, match="another address") as e:
            applause.ask("SELECT plate_id FROM x", KEY)
    finally:
        for s in (first, second):
            s.shutdown()
            s.server_close()
    assert got == {"first": [f"Token {KEY}"], "second": []} and KEY not in str(e.value) and there not in str(e.value)


def test_an_answer_that_is_not_good_is_not_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(applause, "PAUSE", 0)
    good = "plate_id,ra_icrs,dec_icrs\n1,2,3"
    for text, why in ((votable(good)[:-40], "whole"), (votable(good).replace("<TD>3</TD>", ""), "not the table"), (votable("other,ra_icrs,dec_icrs\n1,2,3"), "not the table"), (good, "whole"), ("<html>", "whole"), ("", "whole"),
                      (votable(good, "ERROR"), "failed"), (votable(good, "OVERFLOW"), "cut"), (votable(good).replace("<TABLE ", '<INFO name="QUERY_STATUS" value="OVERFLOW" /><TABLE '), "cut")):
        monkeypatch.setattr(applause.OPENER, "open", lambda *_, text=text, **__: io.BytesIO(text.encode()))
        with pytest.raises(applause.Stop, match=why):
            applause.account(tmp_path, KEY, STARS)
    assert not list(tmp_path.iterdir())


def test_a_table_is_read_as_words_and_an_empty_one_is_no_error():
    assert applause.table(votable("plate_id,prism,year_mid\n45,,\n3,4-deg Obj.-Prisma,1912.21733864"), "plate_id") == [{"plate_id": "45", "prism": "", "year_mid": ""}, {"plate_id": "3", "prism": "4-deg Obj.-Prisma", "year_mid": "1912.21733864"}]
    assert applause.table(votable("plate_id,prism"), "plate_id") == []


def test_the_range_of_the_colour_term():
    assert applause.span(Counter({1.1: 100, 1.15: 40, 1.2: 9, 1.25: 50, 1.05: 10, 0.6: 80})) == (1.025, 1.175)
    assert applause.span(Counter()) is None


def test_the_list_is_that_of_hunt_1():
    assert len(applause.listed()) == 477
