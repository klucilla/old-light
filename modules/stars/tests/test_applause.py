"""The short account of APPLAUSE and the two proofs of the search, with an invented server. Without the internet."""
import csv
import io
import math
import os
import random
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np
import pytest

from stars import applause, applause_lists, hunt
from stars import applause_search as proofs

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
    assert asked[:4] == [2, 2, 1, 1] and rests.count(0.01) == 1 and "1 of 2 stars were measured" in said
    assert {f.name for f in tmp_path.glob("seen-*.json")} == {"seen-000-1.json", "seen-001-1.json"}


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
    assert sorted(f.name for f in tmp_path.iterdir()) == ["seen-000-1.json", "seen-000-2.cut"]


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


def test_the_door_that_gets_tired_is_slow_and_not_a_refusal(server, tmp_path, monkeypatch):  # HTTP 504, seen once in 560 questions
    good, asked = applause.OPENER.open, []

    def tired(request, timeout):
        asked.append(1)
        if len(asked) == 1:
            raise urllib.error.HTTPError(request.full_url, 504, "x", {}, io.BytesIO(b"Gateway Time-out"))
        return good(request, timeout)

    monkeypatch.setattr(applause, "REST", 0)
    monkeypatch.setattr(applause.OPENER, "open", tired)
    assert "1 of 2 stars were measured" in applause.account(tmp_path, KEY, STARS) and (tmp_path / "seen-000-2.json").exists()

    def refused(request, timeout):
        asked.append(1)
        raise urllib.error.HTTPError(request.full_url, 503, "x", {}, io.BytesIO(b""))

    monkeypatch.setattr(applause.OPENER, "open", refused)
    del asked[:]
    with pytest.raises(applause.Stop, match="HTTP 503"):
        applause.account(tmp_path / "new", KEY, STARS)
    assert len(asked) == 1


# ---------------------------------------------------------------- the proofs

def plate(n, **more):
    return {"jd": 2430000.2 + 10 * n, "year": 1941 + n * 10 / 365.25, "term": 1.9, "scope": "AB"[n % 2], "limit": 15.0, "sizes": {n: 500}} | more


def star(n, ra, dec, **more):
    return {"id": str(n), "name": f"S{n}", "ra": ra, "dec": dec, "pmra": 0.0, "pmdec": 0.0, "pm": 0.0, "bp": 11.0, "rp": 10.0} | more  # 11.9 on these plates


def measure(p, s, mag, **more):
    return {"plate_id": str(p), "process_id": str(p), "ra_icrs": str(s["ra"]), "dec_icrs": str(s["dec"]), "annular_bin": "3", "sextractor_flags": "0", "model_prediction": "0.99",
            "natmag": str(mag), "color_term": "1.9", "phot_range_flags": "0", "cat_natmag": "11.9"} | {k: str(v) for k, v in more.items()}


def test_which_measurements_count():
    s, plates = star(1, 50.0, 20.0), {n: plate(n) for n in range(40)}
    rows = [measure(n, s, 11.9) for n in range(30)]
    rows[0] |= {"sextractor_flags": "2"}  # blended
    rows[1] |= {"annular_bin": "9"}
    rows[2] |= {"model_prediction": ""}
    rows[3] |= {"phot_range_flags": "2"}  # fainter than the limit
    rows[4] |= {"sextractor_flags": "5", "natmag": "9"}  # saturated: at least that bright
    rows[5] |= {"dec_icrs": "20.002"}  # 7 arcseconds away: something is there, and it is not this star
    rows += [measure(6, s, 12.9, process_id=77), measure(7, s, 8.0, dec_icrs=20.0005)]  # a second scan, and a second image that is farther away
    p, about = proofs.points(s, rows, {31, 99}, plates)
    at = {k: i for i, k in enumerate(p.plate)}
    assert not {"0", "1", "2", "3", "5", "30", "99"} & set(at)  # they say nothing, or are not plates that count
    assert p.burnt[at["4"]] and not p.good[at["4"]] and abs(p.mag[at["6"]] - 0.5) < 1e-9 and abs(p.mag[at["7"]]) < 1e-9
    assert math.isnan(p.mag[at["31"]]) and abs(p.limit[at["31"]] - (15 - 11.9 - 0.5)) < 1e-9 and about["31"]["process"] == 31 and p.good.sum() == 24
    assert "31" not in proofs.points(s | {"pm": 150.0}, rows, {31}, plates)[0].plate  # too swift to be called missing


def test_the_place_follows_the_star_and_the_night_follows_the_telescope(tmp_path, monkeypatch):
    s = star(1, 50.0, 60.0, pmra=1000.0, pmdec=-500.0)
    ra, dec = proofs.at(s, 1916)
    assert abs((50 - ra) * 3600 * math.cos(math.radians(60)) - 100) < 1e-6 and abs((dec - 60) * 3600 - 50) < 1e-6
    tables = {"plate": [{"plate_id": "1", "numexp": "1", "prism": "", "grating": "", "observatory": "O", "telescope": "T", "site_longitude": "170.5"}, {"plate_id": "2", "numexp": "2", "prism": "", "grating": "", "observatory": "O", "telescope": "T", "site_longitude": ""},
                        {"plate_id": "3", "numexp": "1", "prism": "", "grating": "", "observatory": "O", "telescope": "T", "site_longitude": ""}],
              "exposure": [{"plate_id": str(p), "jd_mid": "2438000.9", "year_mid": "1962.9"} for p in (1, 2, 3)],
              "process": [{"process_id": str(n), "plate_id": str(p), "color_term": c, "faint_limit": "14", "num_sources": "9"} for n, p, c in ((5, 1, "1.3"), (6, 1, "1.5"), (7, 2, "1.9"), (8, 3, "2.225"))]}
    monkeypatch.setattr(applause.Desk, "few", lambda self, name, k, part, sql: tables[name[4:]] if k == 1 else [])
    got = proofs.archive(applause.Desk(tmp_path, KEY))
    assert list(got) == [1] and got[1]["term"] == 1.4 and math.floor(got[1]["jd"]) == 2438001 and got[1]["sizes"] == {5: 9, 6: 9}  # two exposures, and a colour term at the end of the range, are out


def crowd(s, mags, **more):
    return [measure(0, star(9, s["ra"], s["dec"] + 0.02 * (k + 1)), m, **more) for k, m in enumerate(mags)]


def test_the_field_has_to_be_quiet_and_have_ten_stars_like_it():
    s = star(1, 50.0, 20.0)
    quiet = crowd(s, [12.1] * 12)
    look = lambda rows, far=2.0, cut=proofs.CUTS[0], bright=12.0: proofs.beside(s, 1941, bright, far, rows, cut)
    assert look(quiet)["passed"] and look(quiet)["like"] == 12
    assert not look(quiet[:9])["passed"] and not look(None)["passed"] and not look(quiet, bright=14)["passed"]
    assert not look(quiet, far=1.1)["passed"]  # not one magnitude more than the typical one
    assert not look(quiet + crowd(s, [12.9], cat_natmag=10.0))["passed"]  # another star is just as far
    assert not look(crowd(s, [12.6] * 12, cat_natmag=11.5), far=2.15)["passed"] and not look(crowd(s, [12.6] * 12, cat_natmag=11.7), far=2.5, cut=proofs.CUTS[2])["passed"]
    assert look(quiet + [measure(0, s, 12.0, cat_natmag=5)])["like"] == 12  # the star is not its own neighbour


def test_the_ring_is_told_by_the_three_nearest():
    s = star(1, 50.0, 20.0)
    near = crowd(s, [12] * 4)
    assert proofs.ring(s, near, 1941) and not proofs.ring(s, near[:2], 1941) and not proofs.ring(s, None, 1941)
    near[2]["annular_bin"] = "9"
    assert not proofs.ring(s, near, 1941)
    near[2]["annular_bin"], near[3]["annular_bin"] = "8", "9"
    assert proofs.ring(s, near, 1941) and not proofs.ring(s | {"dec": 19.8}, near, 1941)


def solve(s, mags, field, cut=proofs.CUTS[0], **more):
    """A star on plates 0, 1, 2... with these magnitudes. None means that it is missing."""
    plates = {n: plate(n, **more) for n in range(len(mags))}
    p, about = proofs.points(s, [measure(n, s, m) for n, m in enumerate(mags) if m], {n for n, m in enumerate(mags) if not m}, plates)
    opened = {}
    while (j := proofs.judge(s, p, about, plates, opened, cut))["needs"]:
        opened[j["needs"]] = field(int(j["needs"]))
    return j, opened


def test_a_flash_needs_two_plates_of_two_nights_that_pass_the_field():
    s, usual = star(1, 50.0, 20.0), [11.9, 12.0, 11.8, 11.9] * 6
    quiet = lambda n: crowd(s, [9.4] * 12, cat_natmag=9.4)
    j, opened = solve(s, usual + [9.4, 9.5] + usual, quiet)
    assert j["lead"]["kind"] == "flash" and j["lead"]["plates"] == ["24", "25"] and 2.3 < j["lead"]["size"] < 2.6 and j["lead"]["nights"] == 2 and j["good"] == 50
    assert solve(s, usual + [9.4] + usual, quiet)[0]["events"] == 0  # one plate is never enough
    assert solve(s, usual + [9.4, 11.9, 9.4] + usual, quiet)[0]["lead"] is None  # a normal plate in between
    assert solve(s, [11.9] * 19, quiet)[0] == {"good": 19, "events": 0, "lead": None, "needs": None}
    j, opened = solve(s, usual + [9.4, 9.5, 9.4] + usual, lambda n: None if n == 24 else quiet(n))
    assert j["lead"]["plates"] == ["25", "26"] and len(opened) == 3  # a field that is too heavy does not count, and the next one is opened
    j, opened = solve(s, usual + [9.4] * 9 + usual, lambda n: crowd(s, [9.4] * 12))
    assert j["lead"] is None and len(opened) == proofs.OPEN - 1  # the whole plate is wrong, and so are the next ones. The last one alone could not make two
    one = dict(scope="A")
    assert solve(s, usual + [9.4, 9.5] + usual, quiet, **one)[0]["lead"] and not solve(s, usual + [9.4, 9.5] + usual, quiet, proofs.CUTS[1], **one)[0]["lead"]
    assert solve(s, usual + [9.4, 9.5] + usual, quiet, proofs.CUTS[2])[0]["lead"] and not solve(s, usual + [9.4, 9.5] + usual, quiet, proofs.CUTS[3])[0]["lead"]


def test_the_colour_alone_cannot_make_a_change():
    """A very red star that never changes, and two plates whose colour term came out wrong."""
    s = star(1, 50.0, 20.0, bp=16.0, rp=10.0)
    plates = {n: plate(n) for n in range(50)}
    rows = [measure(n, s, 12.0 + n % 3 / 10, color_term=2.3 if n in (24, 25) else 1.9) for n in range(50)]
    p, about = proofs.points(s, rows, set(), plates)
    field = {str(n): crowd(s, [12.0] * 12, cat_natmag=12.0) for n in range(50)}
    j = proofs.judge(s, p, about, plates, field)
    assert j["events"] == 1 and j["lead"] is None
    for n in (24, 25):
        rows[n]["natmag"] = "9.5"
        field[str(n)] = crowd(s, [9.5] * 12, cat_natmag=9.5)
    p, about = proofs.points(s, rows, set(), plates)
    assert proofs.judge(s, p, about, plates, field)["lead"]["kind"] == "flash"


def test_two_plates_of_one_night_are_one_night():
    s, usual = star(1, 50.0, 20.0), [11.9, 12.0, 11.8, 11.9] * 6
    plates = {n: plate(n) for n in range(50)}
    plates[25]["jd"] = plates[24]["jd"] + 0.1
    p, about = proofs.points(s, [measure(n, s, m) for n, m in enumerate(usual + [9.4, 9.5] + usual)], set(), plates)
    assert proofs.judge(s, p, about, plates, {})["events"] == 0


def test_a_missing_star_needs_four_nights_that_could_show_it():
    s, usual = star(1, 50.0, 20.0), [11.9, 12.0, 11.8, 11.9] * 6
    quiet = lambda n: crowd(s, [11.9] * 12)
    j, opened = solve(s, usual + [None] * 5 + usual, quiet)
    assert j["lead"]["kind"] == "fade" and len(opened) == 4 and j["lead"]["looks"][0]["missing"]
    assert solve(s, usual + [None] * 3 + usual, quiet)[0]["events"] == 0
    assert solve(s, usual + [None] * 5 + usual, quiet, limit=13.8)[0]["events"] == 0  # 1.9 deeper than usual, and it asks for 2
    assert solve(s, usual + [None] * 5 + usual, quiet, limit=14.0)[0]["lead"]
    j, opened = solve(s, usual + [None] * 5 + usual, lambda n: crowd(s, [11.9] * 12, annular_bin=9) if n in (24, 26) else quiet(n))
    assert j["lead"] is None and j["events"] == 0  # two of the five are in the ring, so three nights are left
    assert solve(s, usual + [None] * 5 + usual, quiet, scope="A")[0]["events"] == 0  # one telescope


def test_a_plate_is_opened_only_if_it_can_still_change_the_answer():
    s, usual = star(1, 50.0, 20.0), [11.9, 12.0, 11.8, 11.9] * 6
    quiet = lambda n: crowd(s, [11.9] * 12)
    plates = {n: plate(n, scope="A" if 24 <= n < 31 else "B" if n % 2 else "A", limit=17.0 if 24 <= n < 31 else 15.0) for n in range(56)}
    mags = usual + [None] * 8 + usual
    p, about = proofs.points(s, [measure(n, s, m) for n, m in enumerate(mags) if m], set(range(24, 32)), plates)
    j = proofs.judge(s, p, about, plates, {})
    assert j["events"] == 1 and j["needs"] is None and j["lead"] is None  # the six deepest are of one telescope, and a fade needs two among them
    flash = usual + [9.4, 9.5, 9.4] + usual
    plates = {n: plate(n) for n in range(len(flash))}
    p, about = proofs.points(s, [measure(n, s, m) for n, m in enumerate(flash)], set(), plates)
    about["24"]["plain"] = 0.0  # the brightness as it was measured did not change there, so its field cannot help
    opened = {}
    while (j := proofs.judge(s, p, about, plates, opened))["needs"]:
        opened[j["needs"]] = crowd(s, [9.4] * 12, cat_natmag=9.4)
    assert list(opened) == ["25", "26"] and j["lead"]["plates"] == ["25", "26"]


@pytest.mark.parametrize("how", ["strips", "tilted", "late", "early", "edge", "none"])
def test_a_field_reads_one_piece_of_the_plate_and_loses_nobody(how, monkeypatch, tmp_path):
    """Ninety thousand measurements on a plate of 10 degrees, twice as crowded on one side, numbered from side to side."""
    rng = np.random.default_rng(5)
    many, place = 90_000, {"id": "1", "ra": 359.8, "dec": 48.0 if how != "edge" else 52.8, "pmra": 0, "pmdec": 0}
    x, y = rng.uniform(-5, 5, many), 10 * np.sqrt(rng.uniform(0.11, 1, many)) - 5
    turn = 0.6 if how == "tilted" else 0
    along = y * math.cos(turn) + x * math.sin(turn)
    along = along + (rng.random(many) < 0.2) * rng.uniform(0, 0.16, many) * (1 if how == "late" else -1) if how in ("late", "early") else rng.random(many) if how == "none" else along  # a big star is numbered when its last line is read
    o = np.argsort(along)
    ra, dec = (place["ra"] + (x / np.cos(np.radians(48 + y)))[o]) % 360, (48 + y)[o]
    asked, first = [], 40_000_000_000_000 + 9 * 10_000_000

    def answer(sql, key):
        asked.append(sql)
        if " IN (" in sql:
            n = [int(i) - first for i in re.findall(r"\d{14}", sql)]
        else:
            a, b = (int(i) - first for i in re.search(r"BETWEEN (\d+) AND (\d+)", sql).groups())
            assert b - a < proofs.STEP
            n = [i for i in range(max(a, 1), min(b, many) + 1) if abs(dec[i - 1] - place["dec"]) < 0.5]
        return [{"source_id": str(first + i), "ra_icrs": str(ra[i - 1]), "dec_icrs": str(dec[i - 1])} for i in n if i % 7]  # some numbers have no brightness

    monkeypatch.setattr(applause, "ask", answer)
    rows = proofs.field(applause.Desk(tmp_path, KEY), place, 1, 9, {1: {"year": 2016, "sizes": {9: many}}}, [])
    if how == "strips":  # a piece that came out too small grows to both sides until its ends are empty
        ends = [int(r["source_id"]) - first for r in rows]
        monkeypatch.setattr(proofs, "band", lambda *a: (min(ends) + len(rows) // 2, max(ends) - len(rows) // 2))
        grown = proofs.field(applause.Desk(tmp_path / "small", KEY), place, 1, 9, {1: {"year": 2016, "sizes": {9: many}}}, [])
        assert sorted(r["source_id"] for r in grown) == sorted(r["source_id"] for r in rows)
        asked = asked[:2]
    got, near = {int(r["source_id"]) - first for r in rows}, {i for i in range(1, many + 1) if i % 7 and proofs.daily.apart(place["ra"], place["dec"], ra[i - 1], dec[i - 1]) <= proofs.FIELD}
    assert got == near and len(rows) == len(near) > 200
    assert len(asked) == 8 if how == "none" else len(asked) <= 5  # with no order at all it reads the whole plate, and loses nobody


def test_the_curves_of_the_key_come_first_and_too_few_open_no_field(sky, tmp_path, monkeypatch):
    save, asked, _ = sky
    save("key", {str(k) for k in range(12)}, 12)
    said = proofs.proof(tmp_path / "out", KEY, "key")
    assert "the key cannot say anything: only 11 stars" in said and "0 fields opened" in said and not any("source_id" in q or "healpix" in q for q in asked)
    save("key", {str(k) for k in range(12)})
    del asked[:]
    proofs.proof(tmp_path / "b", KEY, "key")
    last, field = max(i for i, q in enumerate(asked) if "pos <@" in q), min(i for i, q in enumerate(asked) if "source_id" in q)
    assert last < field


def test_marks_that_say_nothing_and_a_star_of_the_477_among_them(monkeypatch, tmp_path):
    targets = [{"ra": 50.0, "dec": 20.0}]
    line = lambda sql: [{"source_id": i, "ra_icrs": str(50.0 + k * 7 % 10 / 2), "dec_icrs": str(20.0 + k / 20)} for k, i in enumerate(re.findall(r"\d{14}", sql)[:here])]
    monkeypatch.setattr(applause, "ask", lambda sql, key: line(sql))
    here = 100
    lo, hi = proofs.band(applause.Desk(tmp_path / "a", KEY), 50.0, 22.5, 9, 90_000, targets)
    assert 0 < lo < hi < 90_002 and '"20.0"' not in (tmp_path / "a" / "map-9-000-240.json").read_text("utf8") and '"20.05"' in (tmp_path / "a" / "map-9-000-240.json").read_text("utf8")
    here = 19
    assert proofs.band(applause.Desk(tmp_path / "b", KEY), 50.0, 30.0, 9, 90_000, []) == (0, 90_002)  # too few to show an order: the whole plate
    assert proofs.field(applause.Desk(tmp_path / "c", KEY), star(1, 50.0, 20.0), 1, 9, {1: {"year": 2016, "sizes": {9: 0}}}, []) is None and not list((tmp_path / "c").iterdir())  # a plate with no measurements


def test_a_faint_star_that_was_measured_needs_two_fields_and_four_nights():
    s, usual = star(1, 50.0, 20.0), [11.9, 12.0, 11.8, 11.9] * 6
    j, opened = solve(s, usual + [14.4] * 5 + usual, lambda n: crowd(s, [14.4] * 12, cat_natmag=14.4), limit=17.0)
    assert j["lead"]["kind"] == "fade" and len(opened) == 2 and len(j["lead"]["plates"]) == 2


@pytest.fixture
def sky(monkeypatch, tmp_path):
    """An invented archive: 60 plates, and a list with stars that flash or not. One of the 477 is in the field of all."""
    closed = applause.listed()[0]
    ra, dec = closed["ra"] + 0.2, closed["dec"]
    lists = tmp_path / "lists"
    lists.mkdir()

    def save(which, flashes, many=45):
        rows = [star(k, ra + 0.05 * k, dec + 0.1) for k in range(many)]
        with (lists / f"{which}.csv").open("w", encoding="utf8", newline="") as f:
            w = csv.DictWriter(f, ["id", "name", "ra", "dec", "pmra", "pmdec", "bp", "rp"], extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        here.update(stars=rows, flashes=flashes)

    here, asked = {}, []

    def answer(request, timeout):
        sql = urllib.parse.parse_qs(request.data.decode())["QUERY"][0]
        asked.append(sql)
        lo, hi = (int(x) for x in (re.search(r"_id BETWEEN (\d+) AND (\d+)", sql) or [0, 0, 0]).groups()) if "_id BETWEEN" in sql else (0, 0)
        ids = [n for n in range(1, 61) if lo <= n <= hi]
        names = re.search(r"SELECT (?:DISTINCT )?(.*?) FROM", sql)[1].split(", ")
        if "source_id BETWEEN" in sql:
            n, middle = (lo - 40_000_000_000_000) // 10_000_000, (lo // 10_000_000) * 10_000_000 + 250
            who = [star(0, ra + 0.05 * k, dec + 0.15) for k in range(45)] + [star(0, closed["ra"], closed["dec"])]
            rows = [measure(n, w, 9.4 if n in (30, 31) else 11.9, cat_natmag=9.4 if n in (30, 31) else 11.9, source_id=middle) for w in who if lo <= middle <= hi]
        elif "source_id IN" in sql:
            rows = [{"source_id": i, "ra_icrs": ra, "dec_icrs": dec + 0.15 + (int(i) % 10_000_000 - 250) / 50} for i in re.findall(r"\d{14,}", sql)]
        elif "source_calib" in sql:
            places = [(float(a), float(b)) for a, b in re.findall(r"RADIANS\((-?[\d.]+)\), RADIANS\((-?[\d.]+)\)\)", sql)]
            mine = [s for s in here["stars"] if any(abs(s["ra"] - a) < 1e-4 and abs(s["dec"] - b) < 1e-4 for a, b in places)]
            assert len(mine) == len(places)
            rows = [measure(n, s, 9.4 if n in (30, 31) and s["id"] in here["flashes"] else 11.9 + n % 3 / 10) for s in mine for n in range(1, 61) if s["id"] != "3" or n < 9]
        elif "healpix" in sql:
            rows = [{"plate_id": n, "healpix1024": h} for h in re.findall(r"\d{5,}", sql.split(" IN ")[1]) for n in range(1, 61)]
        elif ".plate " in sql:
            rows = [{"plate_id": n, "numexp": 1, "prism": "", "grating": "", "observatory": "O", "telescope": n % 2, "site_longitude": 11} for n in ids]
        elif ".exposure " in sql:
            rows = [{"plate_id": n, "jd_mid": 2430000.2 + 10 * n, "year_mid": 1941 + n / 36} for n in ids]
        else:
            rows = [{"process_id": n, "plate_id": n, "color_term": 1.9, "faint_limit": 15, "num_sources": 500} for n in ids]
        return io.BytesIO(votable("\n".join([",".join(names)] + [",".join(str(r[n]) for n in names) for r in rows])).encode())

    monkeypatch.setattr(applause, "PAUSE", 0)
    monkeypatch.setattr(applause, "REST", 0)
    monkeypatch.setattr(applause.OPENER, "open", answer)
    monkeypatch.setattr(proofs, "LISTS", lists)
    return save, asked, closed


def test_the_key_runs_to_the_end_and_again_from_the_folder(sky, tmp_path):
    save, asked, closed = sky
    save("key", {str(k) for k in range(12)} - {"3"})
    said = proofs.proof(tmp_path / "out", KEY, "key")
    assert said.startswith("key, cut 0: PASSED: 11 of 30 known stars came back") and "31 stars asked" in said  # one of them has too few plates
    body, before = (tmp_path / "out" / "key-0.csv").read_bytes(), len(asked)
    assert proofs.proof(tmp_path / "out", None, "key").split("questions")[0][:-2] in said.replace(f" {before} questions", " 0 questions") and len(asked) == before and (tmp_path / "out" / "key-0.csv").read_bytes() == body
    assert sum("source_id BETWEEN" in q for q in asked) == 22 and sum("source_id IN" in q for q in asked) == 2 and not any("natmag" in q and "pos <@" in q and f"{closed['ra']:.6f}" in q for q in asked)
    kept = "".join(f.read_text("utf8") for f in (tmp_path / "out").glob("field-*.json"))
    assert str(closed["dec"]) not in kept and str(closed["dec"] + 0.15) in kept and KEY not in kept  # the star of the 477 in the field was thrown away
    with pytest.raises(applause.Stop, match="not in the folder"):
        proofs.proof(tmp_path / "other", None, "key")


def test_the_command_stops_in_words_of_ours(tmp_path):
    for does, more, why in (("key", ["--stored"], "APPLAUSE stopped: the answer all-plate-001-5000 is not in the folder"), ("ordinary", ["--stored", "--cut", "1"], "APPLAUSE stopped: a tighter cut comes only after"), ("account", ["--stored"], "APPLAUSE: the key is not here")):
        r = subprocess.run([sys.executable, "-X", "utf8", "-m", "stars.applause", does, "--out", str(tmp_path), *more], capture_output=True, text=True, encoding="utf8", env={k: v for k, v in os.environ.items() if k != "APPLAUSE"}, cwd=proofs.LISTS.parents[1])
        assert r.returncode == 1 and r.stdout.startswith(why) and not r.stderr


def test_a_trial_opens_one_field_and_leaves_no_verdict(sky, tmp_path):
    save, asked, _ = sky
    save("key", set())
    body = (proofs.LISTS / "key.csv").read_text("utf8").splitlines(True)
    (proofs.LISTS / "key.csv").write_text(body[0] + body[4] + "".join(body[1:4]) + "".join(body[5:]), encoding="utf8")  # the star with few plates comes first
    said = proofs.proof(tmp_path / "out", KEY, "key", only=1)
    assert "only a trial" in said and "2 stars asked, 1 with 20 good points" in said and sum("source_id BETWEEN" in q for q in asked) == 1 and not list((tmp_path / "out").glob("*.csv"))
    many = len(asked)
    proofs.proof(tmp_path / "out", KEY, "key")
    assert sum("pos <@" in q for q in asked[:many]) == 1 and not set(q for q in asked[many:] if "pos <@" in q) & set(asked[:many])  # what the trial asked is not asked again


def test_the_false_alarm_stops_when_the_rule_says(sky, tmp_path, monkeypatch):
    save, asked, _ = sky
    monkeypatch.setattr(proofs, "ENOUGH", ((15, 0), (25, 1)))
    save("ordinary", set())
    assert "PASSED: 0 false leads in 15 ordinary" in proofs.proof(tmp_path / "a", KEY, "ordinary")
    save("ordinary", {"5"})
    assert "PASSED: 1 false leads in 25 ordinary" in proofs.proof(tmp_path / "b", KEY, "ordinary")
    with pytest.raises(applause.Stop, match="only after the one before"):
        proofs.proof(tmp_path / "b", KEY, "ordinary", 2)
    save("ordinary", {"5", "7"})
    assert "FAILED: 2 false leads in 7 ordinary" in proofs.proof(tmp_path / "c", KEY, "ordinary")
    assert "PASSED: 0 false leads in 15 ordinary" in proofs.proof(tmp_path / "c", KEY, "ordinary", 1)  # tighter, and on stars that nobody saw
    assert next(csv.DictReader((tmp_path / "c" / "ordinary-1.csv").open()))["id"] == "8"
    save("ordinary", {"5"}, 20)
    assert "not enough stars in the list: 1 false leads in 19" in proofs.proof(tmp_path / "d", KEY, "ordinary")


def test_a_run_that_stops_goes_on_and_a_heavy_field_is_given_up_once(sky, tmp_path, monkeypatch):
    save, asked, _ = sky
    save("key", {"0", "1"})
    good, heavy = applause.OPENER.open, []

    def slow(request, timeout):
        sql = urllib.parse.parse_qs(request.data.decode())["QUERY"][0]
        if "source_id BETWEEN 40000300000000" in sql:
            heavy.append(1)
            raise urllib.error.HTTPError(request.full_url, 504, "x", {}, io.BytesIO(b""))
        if len(asked) == 43:
            asked.append("")
            raise urllib.error.HTTPError(request.full_url, 400, "x", {}, io.BytesIO(b"remaining connection slots are reserved"))
        return good(request, timeout)

    monkeypatch.setattr(applause.OPENER, "open", slow)
    with pytest.raises(applause.Stop, match="no free connection. So far"):
        proofs.proof(tmp_path / "out", KEY, "key")
    assert (tmp_path / "out" / "key-0-part.csv").exists() and heavy
    many = len(heavy)
    assert "FAILED: 0 of 30" in proofs.proof(tmp_path / "out", KEY, "key") and len(heavy) == many  # plate 30 cannot be opened, so one plate is left
    assert not (tmp_path / "out" / "key-0-part.csv").exists() and "FAILED" in proofs.proof(tmp_path / "out", None, "key")


def test_a_list_with_one_of_the_477_is_refused_before_any_question(sky, tmp_path):
    save, asked, closed = sky
    save("key", set())
    with (proofs.LISTS / "key.csv").open("a", encoding="utf8") as f:
        f.write(f"77,X,{closed['ra'] + 0.001},{closed['dec']},0,0,11,10\n")
    with pytest.raises(applause.Stop, match="one of the 477"):
        proofs.proof(tmp_path / "out", KEY, "key")
    assert not asked


def test_the_draw_takes_ordinary_stars_that_are_alone():
    t = [{"id": "1", "ra": 50.0, "dec": 20.0, "bp": 11.0, "rp": 10.0}, {"id": "2", "ra": 90.0, "dec": 20.0, "bp": 11.0, "rp": 10.0}]
    s = lambda n, dec, bp=11.2, rp=10.2, ra=50.0: {"id": str(n), "ra": ra, "dec": dec, "pmra": 0.0, "pmdec": 0.0, "g": 11.0, "bp": bp, "rp": rp}
    near = {"1": [s(10, 20.1), s(11, 20.2), s(12, 20.21, 13.5, 12.0), s(13, 20.3), s(14, 20.31, 15, 14), s(15, 20.35, 14, 13), s(16, 20.49), s(17, 20.001), s(18, 20.4, None)], "2": [s(20, 20.1, ra=90.0)]}
    got = applause_lists.draw(t, near, random.Random(1))
    assert {r["id"] for r in got} == {"10", "13", "20"} or {r["id"] for r in got} == {"10", "11", "13", "20"}
    red = {"id": "0", "ra": 50.0, "dec": 20.0, "g": 10.0, "bp": 15.0, "rp": 10.0}
    assert applause_lists.alone(red, [red, s(1, 20.01, 12.5, 11.0)], 10.0) and not applause_lists.alone(red, [red, s(1, 20.01, 11.5, 10.0)], 10.0)  # 2 fainter than the maximum, in BP
    assert len({r["near"] for r in got[:2]}) == 2 and got == applause_lists.draw(t, near, random.Random(1))  # one of each first, and always the same


@pytest.mark.parametrize("which, least", [("ordinary", 1400), ("key", 100)])
def test_the_lists_that_were_saved_before_any_curve(which, least):
    stars, _ = proofs.chosen(which)  # it also refuses the 477
    assert len(stars) >= least and len({s["id"] for s in stars}) == len(stars) and all(s["bp"] and s["rp"] for s in stars)
    if which == "key":
        assert [s["name"] for s in stars] == sorted(s["name"] for s in stars) and all(float(s["min"]) - float(s["max"]) >= 3 and float(s["max"]) <= 13 and s["vsx"] >= "2026-10-18" for s in stars)


def test_the_result_of_the_key_is_that_of_the_text():
    folder = proofs.LISTS
    rows = list(csv.DictReader((folder / "key-result.csv").open(encoding="utf8")))
    assert [r["gaia_dr3"] for r in rows] == [r["id"] for r in csv.DictReader((folder / "key.csv").open(encoding="utf8"))]
    found = {r["name"] for r in rows if int(r["good_points"]) >= proofs.GOOD}
    assert len(found) == 12 < proofs.FEWEST and all(n in (folder.parent / "2026-12-applause.md").read_text("utf8") for n in found) and not any("mag" in k for k in rows[0])
