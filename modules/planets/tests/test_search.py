"""The daily search, on small invented catalogs. Nothing here uses the internet."""

import csv
import http.server
import importlib.util
import json
import sys
import threading
import time
from pathlib import Path

import pytest

from planets import hunt, search
from planets.catalogs import EXO_EU, NASA, NASA_SYSTEM, OEC_PLANET, OEC_STAR, Planet
from planets.search import Down, one_digit, unit

ROOT = Path(__file__).resolve().parents[3]
SUN = {"st_mass": 1.0, "st_rad": 1.0, "st_teff": 5772.0, "dist": 10.0}
WORLD = {"period": 365.25, "a": 1.0, "k": 28.4, "mass": 1.0, "radius": 1.0, "teq": 278.0}


def planet(catalog: str, name: str, numbers: dict, spot: float = 10.0) -> Planet:
    star = name[:-2]
    return Planet(catalog, name, star, {search.key(name)}, (spot, spot), {k: (v, 0.01, "") for k, v in numbers.items()}, transits=True, label="Mass")


class World:
    """Three catalogs in memory. `rows[catalog][planet]` are the numbers, and `down` the ones that do not answer."""

    def __init__(self, monkeypatch, tmp_path):
        self.rows = {c: {f"Quiet {i} b": SUN | WORLD | {"period": 365.25 + i / 1000} for i in range(40)} for c in search.ORDER}
        self.papers: dict[str, list[dict]] = {}
        self.down, self.no_papers, self.state = set(), False, tmp_path / "state"
        monkeypatch.setattr(search, "READ", {c: (c, lambda b, c=c: self.planets(c)) for c in search.ORDER})
        monkeypatch.setattr(search, "FLOOR", dict.fromkeys(search.ORDER, 1))
        monkeypatch.setattr(search, "papers_of", self.papers_of)
        monkeypatch.setattr(search, "table", lambda b: [])
        monkeypatch.setattr(search.ET, "fromstring", lambda b: search.ET.Element("systems"))

    def planets(self, c: str) -> list[Planet]:
        spots = {}
        return [planet(c, n, v, 10.0 + spots.setdefault(n[:-2], hash_of(n[:-2]))) for n, v in self.rows[c].items()]

    def papers_of(self, name: str, get) -> list[Planet]:
        if self.no_papers:
            raise Down("no papers")
        return [planet("NASA", name, x) for x in self.papers.get(name, [])]

    def get(self, url: str) -> bytes:
        if url in self.down:
            raise Down("503")
        return b""

    def day(self, day: str) -> tuple[int, dict]:
        return search.search(day, self.state, self.get, lambda name: "")

    def put(self, name: str, *catalogs: str, **numbers) -> None:
        for c in catalogs:
            self.rows[c][name] = SUN | WORLD | numbers


def hash_of(name: str) -> float:
    return sum(ord(x) * (i + 1) for i, x in enumerate(name)) % 50 + 0.0


@pytest.fixture
def world(monkeypatch, tmp_path) -> World:
    return World(monkeypatch, tmp_path)


def ids(found: dict) -> list[str]:
    return [x["id"] for x in found["leads"]]


def test_the_first_day_only_keeps(world):
    world.put("Old b", "EU", k=0.0284)  # km/s in a column of m/s, there before us
    code, found = world.day("2026-12-30")
    assert (code, found["looked"], found["leads"]) == (3, 0, [])
    assert len(search.load(world.state / "eu.csv")) == 41
    world.rows["EU"]["Old b"]["mass"] = 1.01  # somebody touches the row, and the old slip is not news
    code, found = world.day("2026-12-31")
    assert (code, found["looked"], found["leads"]) == (0, 1, [])


def test_nothing_changed_is_nothing_to_search(world):
    world.day("2026-12-30")
    assert world.day("2026-12-31") == (3, world.day("2026-12-31")[1])
    assert world.day("2026-12-31")[1]["looked"] == 0


def test_a_swapped_unit_in_a_new_row_is_a_lead_once(world):
    world.day("2026-12-30")
    world.put("Fresh b", "EU", k=0.0284)
    code, found = world.day("2026-12-31")
    assert code == 0 and found["looked"] == 1 and len(found["leads"]) == 1
    lead = found["leads"][0]
    assert lead["id"].startswith("eu-fresh-") and lead["numbers"]["times"] == pytest.approx(1000, rel=0.05)
    assert world.day("2026-12-31") == (code, found)  # the same day again gives the same
    world.rows["EU"]["Fresh b"]["mass"] = 1.02
    assert world.day("2027-01-01")[1]["leads"] == []  # and it never comes back


def test_a_row_that_fits_is_looked_at_and_is_not_a_lead(world):
    world.day("2026-12-30")
    world.put("Fine b", "EU")
    assert world.day("2026-12-31")[1]["looked"] == 1
    assert world.day("2026-12-31")[1]["leads"] == []


def test_the_number_of_the_neighbour(world):
    world.day("2026-12-30")
    world.put("Two b", "EU", period=100.123, a=0.4224, k=43.8, teq=427.0)
    world.put("Two c", "EU", a=0.4224, teq=427.0)
    assert len(world.day("2026-12-31")[1]["leads"]) >= 1
    with (world.state / "known.csv").open(encoding="utf-8") as f:
        assert "neighbour" in {r["shape"] for r in csv.DictReader(f)}


def test_one_digit_between_two_catalogs(world):
    world.put("Pair b", "EU", "OEC", period=547.0)
    world.day("2026-12-30")
    world.rows["EU"]["Pair b"]["period"] = 347.0
    found = world.day("2026-12-31")[1]
    assert ids(found) == ["eu-oec-pair-period"]
    assert (found["leads"][0]["numbers"]["listed"], found["leads"][0]["numbers"]["expected"]) == (347, 547)


def test_a_paper_with_the_other_number_explains_it(world):
    world.put("Pair b", *search.ORDER, period=547.0)
    world.day("2026-12-30")
    world.papers["Pair b"] = [SUN | WORLD | {"period": 347.0}, SUN | WORLD | {"period": 547.0}]
    world.rows["EU"]["Pair b"]["period"] = 347.0
    assert ids(world.day("2026-12-31")[1]) == []


def test_without_the_papers_the_row_waits_for_the_next_day(world):
    world.put("Pair b", *search.ORDER, period=547.0)
    world.day("2026-12-30")
    world.rows["EU"]["Pair b"]["period"], world.no_papers = 347.0, True
    found = world.day("2026-12-31")[1]
    assert ids(found) == [] and any("papers" in x["why"] for x in found["left_out"])
    world.no_papers = False
    assert ids(world.day("2027-01-01")[1]) == ["eu-oec-pair-period"]  # the pair with NASA rings too, and one of them speaks for both


def test_one_catalog_down_does_not_stop_the_others(world):
    world.day("2026-12-30")
    kept = (world.state / "nasa.csv").read_bytes()
    world.down = {"NASA"}
    world.put("Fine b", "EU", "NASA")
    code, found = world.day("2026-12-31")
    assert code == 0 and found["looked"] == 1
    assert any("NASA" in x["why"] for x in found["left_out"])
    assert (world.state / "nasa.csv").read_bytes() == kept
    world.down = set()
    assert world.day("2027-01-01")[1]["looked"] == 1  # now the row of NASA. The one of the other catalog was counted yesterday


def test_half_a_file_is_no_answer(world):
    world.day("2026-12-30")
    world.rows["EU"] = dict(list(world.rows["EU"].items())[:20])
    code, found = world.day("2026-12-31")
    assert code == 3 and any("Exoplanet.eu" in x["why"] for x in found["left_out"])
    assert len(search.load(world.state / "eu.csv")) == 40


def test_no_answer_at_all_and_too_many_leads_are_errors(world):
    world.day("2026-12-30")
    before = {f.name: f.read_bytes() for f in world.state.iterdir()}
    world.down = set(search.ORDER)
    with pytest.raises(Down, match="no catalog answered"):
        world.day("2026-12-31")
    world.down = set()
    for i in range(6):
        world.put(f"Broken {i} b", "EU", k=0.0284)
    with pytest.raises(Down, match="something broke"):
        world.day("2026-12-31")
    assert {f.name: f.read_bytes() for f in world.state.iterdir()} == before


def test_a_broken_day_stops_before_it_asks_nasa(world, monkeypatch):
    world.day("2026-12-30")
    asked = []
    monkeypatch.setattr(search, "papers_of", lambda name, get: asked.append(name) or [])
    for i in range(search.ASK + 1):
        world.put(f"Broken {i} b", "NASA", k=0.0284)
    with pytest.raises(Down, match="something broke"):
        world.day("2026-12-31")
    assert asked == []


def test_questions_are_polite():
    asked = []

    def get(url):
        asked.append(url)
        if url == "down":
            raise Down("503")
        return b"x"

    ask = search.politely(get, pause=0)
    assert ask("a") == ask("a") == b"x"
    for url in ("down", "b"):
        with pytest.raises(Down, match="503"):
            ask(url)
    assert asked == ["a", "down"]


def test_what_is_not_a_change():
    old = {"kind": "transits; Mass", "period": "0.5", "k": "28.4"}
    assert search.changed(old, old | {"period": "0.50"}) == set()
    assert search.changed(old, old | {"period": "0.51"}) == {"period"}
    assert search.changed(old, {"kind": "transits; Mass", "period": "0.5"}) == {"k"}


def test_a_planet_without_numbers_is_not_new_every_day():
    empty = Planet("EU", "Empty", "Empty", {"empty"}, None, {})
    assert search.news({"Empty": {}}, [empty]) == {}


def test_a_planet_that_changed_its_name_is_not_new():
    p = planet("EU", "New name b", WORLD)
    p.keys.add("oldnameb")
    assert search.news({"Old name b": search.written(p)}, [p]) == {}


def test_digits_and_units():
    assert one_digit(347, 547) and one_digit(3.8240801, 3.6240801) and one_digit(9.0885, 8.088516)
    assert not one_digit(1.2, 1.3) and not one_digit(347, 356) and not one_digit(347, 347)
    assert unit(1 / 317.8) and unit(1000) and unit(11.2) and unit(0.1) and not unit(9.0) and not unit(50)


def test_what_is_ours_is_known_by_cell():
    ours = search.ours()
    assert len(ours) > 300
    names = set(EXO_EU) | set(NASA) | set(NASA_SYSTEM) | set(OEC_PLANET) | set(OEC_STAR) | {"mass", "msini", "anymass", "angle", "dist", "st_teff"}
    assert {n for _, _, n in ours} <= names


def test_every_check_has_words():
    assert {c.name for c in search.CHECKS} | set(hunt.COMPARED) <= set(search.NOUNS)
    assert {c.name for c in search.CHECKS} == set(search.SUMS)
    assert {n for c in search.CHECKS for n in c.needs} | set(hunt.COMPARED) | {"e"} <= set(search.SAID)


def test_the_names_of_the_star_come_from_the_names_of_the_planet():
    p = planet("EU", "TOI-402 Ab", WORLD)
    p.star, p.names = "TOI-402", ["TOI-402 Ab", "WASP-83b", "BEBOP-3 (AB)b", "51 Peg b", "GU Psc b"]
    sky = search.Sky({"EU": [p]})
    lead = search.Lead("far", "orbit", (("EU", p.name),), p.star, 1, 1, 0)
    assert search.about(lead, sky) == [*p.names, "TOI-402", "WASP-83", "BEBOP-3", "51 Peg", "GU Psc"]
    p.star, p.names = "51 Peg", ["Dimidium", "Gl 417 C"]
    assert search.about(lead, sky) == ["TOI-402 Ab", "Dimidium", "Gl 417 C", "Gliese 417 C", "51 Peg", "Gl 417", "Gliese 417"]


def test_links_are_only_simple_addresses():
    page = '<a href="http://dx.doi.org/10.3847/1538-3881/ad3068 ">paper</a> <a href="https://arxiv.org/abs/2308.09617">arxiv</a> <a href="https://example.org/x">other</a>'
    assert search.cited(page) == ["https://dx.doi.org/10.3847/1538-3881/ad3068", "https://arxiv.org/abs/2308.09617"]


def test_the_same_lead_measured_again(world):
    world.day("2026-12-30")
    world.put("Fresh b", "EU", k=0.0284)
    lead = world.day("2026-12-31")[1]["leads"][0]
    again = search.again(lead["id"], world.state, world.get)
    assert again["numbers"] == lead["numbers"] and again["passes"]
    assert again["data"][-1]["value"] == lead["numbers"]["expected"] and all(set(x) == {"name", "value", "unit", "source"} for x in again["data"])
    assert [x for x in again["data"] if x["unit"] == "m/s"][0]["value"] == 0.0284
    assert again["about"][0] == "Fresh b"
    world.rows["EU"]["Fresh b"]["k"] = 28.4  # the catalog fixed it
    again = search.again(lead["id"], world.state, world.get)
    assert set(again["numbers"]) == set(lead["numbers"]) and not again["passes"]
    assert [x for x in again["data"] if x["unit"] == "m/s"][0]["value"] == 28.4
    with pytest.raises(Down):
        search.again("nothing", world.state, world.get)


CRUMBS = 1_500_000


class Site(http.server.BaseHTTPRequestHandler):
    """A site on this computer. /mute takes the call and never says a word, /slow gives a letter at a time, /half stops in the middle,
    and /crumbs gives everything at once but in pieces of one letter, as Exoplanet.eu does."""

    asked: list[str] = []

    def do_GET(self):
        self.asked.append(self.path)
        if self.path == "/mute":
            self.server.over.wait(30)
            return
        self.send_response(200)
        if self.path == "/crumbs":
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            self.wfile.write(b"1\r\nx\r\n" * CRUMBS + b"0\r\n\r\n")
            return
        self.send_header("Content-Length", "5" if self.path == "/good" else "5000")
        self.end_headers()
        self.wfile.write(b"hello")
        while self.path == "/slow" and not self.server.over.wait(0.05):
            self.wfile.write(b".")

    def log_message(self, *a):
        pass


@pytest.fixture
def site(monkeypatch):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
    server.daemon_threads, server.handle_error, server.over = True, lambda *a: None, threading.Event()
    monkeypatch.setattr(Site, "asked", [])
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.over.set()
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize("path", ("/mute", "/slow", "/half"))
def test_a_site_that_does_not_finish_is_left_in_time(site, path):
    start = time.monotonic()
    assert search.in_time(1, 0.4)(f"{site}/good") == b"hello"
    with pytest.raises(Down):
        search.in_time(1, 0.4)(f"{site}{path}")
    assert time.monotonic() - start < 3


def test_a_table_in_crumbs_is_read_in_time(site):
    """Exoplanet.eu sends its 3.8 MB in 3 million pieces. Copying what came before at each one took more than 300 seconds."""
    assert search.in_time(10, 5)(f"{site}/crumbs") == b"x" * CRUMBS


def test_a_lead_does_not_wait_for_a_catalog_of_another(world, site, monkeypatch):
    """NASA takes the call and never answers. The lead of Exoplanet.eu does not ask it, and the one of two others waits a little."""
    world.day("2026-12-30")
    world.put("Fresh b", "EU", k=0.0284)
    world.put("Pair b", "EU", "OEC", period=547.0)
    world.rows["EU"]["Pair b"]["period"] = 347.0
    found = {x["id"]: x for x in world.day("2026-12-31")[1]["leads"]}
    monkeypatch.setattr(search, "READ", {c: (f"{site}/{'mute' if c == 'NASA' else 'good'}", p) for c, (_, p) in search.READ.items()})
    monkeypatch.setattr(search, "AGAIN", (5, 5))
    monkeypatch.setattr(search, "OTHER", (1, 0.4))
    alone = next(i for i in found if i.startswith("eu-fresh-"))
    start = time.monotonic()
    again = search.again(alone, world.state)
    assert again["passes"] and again["numbers"] == found[alone]["numbers"] and Site.asked == ["/good"]
    again = search.again("eu-oec-pair-period", world.state)
    assert again["passes"] and again["numbers"] == found["eu-oec-pair-period"]["numbers"] and "/mute" in Site.asked
    assert time.monotonic() - start < 4


def test_the_catalog_of_the_lead_is_always_asked(world, site, monkeypatch):
    world.day("2026-12-30")
    world.put("Fresh b", "EU", k=0.0284)
    lead = world.day("2026-12-31")[1]["leads"][0]["id"]
    monkeypatch.setattr(search, "READ", search.READ | {"EU": (f"{site}/mute", search.READ["EU"][1])})
    monkeypatch.setattr(search, "AGAIN", (1, 0.4))
    with pytest.raises(Down, match="did not answer: Exoplanet.eu"):  # never from the copy of the day before
        search.again(lead, world.state)


def test_only_the_catalog_that_is_down_is_named(world, site, monkeypatch):
    world.day("2026-12-30")
    world.put("Pair b", "EU", "OEC", period=547.0)
    world.rows["EU"]["Pair b"]["period"] = 347.0
    world.day("2026-12-31")
    monkeypatch.setattr(search, "READ", {c: (f"{site}/{'mute' if c == 'EU' else 'good'}", p) for c, (_, p) in search.READ.items()})
    monkeypatch.setattr(search, "AGAIN", (1, 0.4))
    with pytest.raises(Down) as error:
        search.again("eu-oec-pair-period", world.state)
    assert str(error.value) == "did not answer: Exoplanet.eu" and set(Site.asked) == {"/mute"}


def test_the_time_fits_in_what_the_robot_gives():
    assert search.AGAIN[0] + search.AGAIN[1] < 8 * 60 and search.OTHER[0] + search.OTHER[1] < search.AGAIN[0]


def test_the_robot_takes_what_we_leave(world, tmp_path, monkeypatch):
    """The same check that the robot makes, from tools/daily/robot.py."""
    monkeypatch.syspath_prepend(str(ROOT / "tools" / "daily"))
    spec = importlib.util.spec_from_file_location("robot", ROOT / "tools" / "daily" / "robot.py")
    robot = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "robot", robot)
    spec.loader.exec_module(robot)
    world.day("2026-12-30")
    world.put("Fresh b", "EU", k=0.0284)
    world.put("Pair b", "EU", "OEC", period=547.0)
    world.rows["EU"]["Pair b"]["period"] = 347.0
    for day in ("2026-12-30", "2026-12-31"):
        file = tmp_path / f"{day}.json"
        file.write_text(json.dumps(world.day(day)[1], ensure_ascii=False), encoding="utf-8")
        robot.check_search(file, "planets")
    assert len(json.loads(file.read_text(encoding="utf-8"))["leads"]) == 2
