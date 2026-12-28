"""The daily story, without the internet: small saved answers and drawn photos."""

import datetime as dt
import json
import math
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np
import pytest

from worlds import arrival, daily, orbit, photo, picture, place, words

HERE = Path(__file__).parents[1] / "daily"
SAVED = Path(__file__).parent / "daily"
ROOT = Path(__file__).parents[3]
RNG = np.random.default_rng(7)


def raw(name="ZL0_2076_0851235791_769ECM_N0940000ZCAM10076_0630LMJ", el=-2.0, az=20.0, size="(1648,1200)", **more):
    return {
        "imageid": name, "sample_type": "Full", "sol": 2076, "site": 94, "drive": "0",
        "extended": {"mastEl": str(el), "mastAz": str(az), "dimension": size, "sclk": "851235791.0", "subframeRect": "(1,1,1648,1200)"},
        "date_received": "2026-12-23T10:00:00Z", "date_taken_utc": "2026-12-22T20:00:00", "date_taken_mars": "Sol-02076M14:10:00.0",
        "image_files": {"medium": "medium:" + name, "full_res": "full:" + name}, "credit": "NASA/JPL-Caltech/ASU",
        "attitude": "(1,0,0,0)", "camera": {"camera_vector": "(1,0,0)"},
    } | more  # fmt: skip


def land(w=800, h=582, sky=0.3):
    """Smooth bright sky over rough darker ground, with the black edge that raw photos have."""
    a = np.full((h, w), 190, np.float32)
    ground = cv2.GaussianBlur(RNG.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 2.5) * 130 + 120
    a[int(h * sky) :] = ground[int(h * sky) :]
    return np.clip(a, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ the rule


def test_the_words_of_the_photo_leave_out_the_arm_the_deck_and_small_copies():
    assert photo.camera(raw()) == "colour"
    assert photo.camera(raw(name="ZL0_2076_0851235791_769ECM_N0940000ZCAM05076_0630LMJ")) is None  # the arm
    assert photo.camera(raw(el=-30)) is None  # the ground at the wheels
    assert photo.camera(raw(size="(320,240)")) is None
    assert photo.camera(raw(sample_type="Thumbnail")) is None
    wide = "NLF_2060_0849800000_000ECM_N0930000NCAM00500_01_295J"
    assert photo.camera(raw(name=wide, az=60, size="(1288,976)")) == "wide"
    assert photo.camera(raw(name=wide, az=180, size="(1288,976)")) is None  # behind: the deck
    assert photo.camera({"imageid": None}) is None


def test_a_landscape_passes_and_black_burnt_flat_or_blurred_photos_do_not():
    good = photo.score(photo.measure(land(), "colour"), "colour")
    assert good >= photo.GOOD
    flat = np.full((582, 800), 120, np.uint8)
    for bad in (np.zeros((582, 800), np.uint8), np.full((582, 800), 255, np.uint8), flat, cv2.GaussianBlur(land(), (0, 0), 25)):
        assert photo.score(photo.measure(bad, "colour"), "colour") < photo.GOOD


def test_the_hidden_colour_of_a_grey_photo_comes_out_red_where_mars_is_red():
    bayer = np.zeros((40, 40), np.uint8)
    bayer[0::2, 0::2], bayer[0::2, 1::2], bayer[1::2, 0::2], bayer[1::2, 1::2] = 180, 130, 130, 80
    blue, green, red = photo.colour(bayer)[10:-10, 10:-10].reshape(-1, 3).mean(0)
    assert (round(blue), round(green), round(red)) == (80, 130, 180)


# ------------------------------------------------------------------ what is new


def test_only_photos_that_came_after_the_last_story_and_before_the_day_count():
    stops = {(94, 0): {}}
    day = dt.datetime(2026, 12, 28, tzinfo=dt.UTC)
    late = raw(name="ZL0_2077_0851300000_000ECM_N0940000ZCAM10077_0630LMJ", date_received="2026-12-28T00:00:00Z")
    lost = raw(name="ZL0_2076_0851235999_000ECM_N0950000ZCAM10078_0630LMJ", site=95)
    some = [raw(), late, lost]
    assert [i["imageid"] for i in daily.fresh(some, stops, day, "2026-12-20")] == [raw()["imageid"]]
    assert daily.fresh(some, stops, day, "2026-12-24") == []


def test_never_more_than_24_photos_of_three_sols():
    many = [raw(name=f"ZL0_20{70 + k % 6}_08512{k:05d}_000ECM_N0940000ZCAM10076_0630LMJ", sol=2070 + k % 6) for k in range(120)]
    for k, i in enumerate(many):
        i["extended"]["sclk"] = str(k)
    some = daily.fresh(many, {(94, 0): {}}, dt.datetime(2026, 12, 28, tzinfo=dt.UTC), "2026-12-01")
    assert len(some) == 24 and {i["sol"] for i in some} == {2073, 2074, 2075}


# ------------------------------------------------------------------ the place


def tiff(image: np.ndarray, x0: float, y0: float, step: float, tile=64) -> bytes:
    """A small map-projected tiled TIFF, compressed like the ones of the survey."""
    h, w = image.shape
    blocks = []
    for r in range(0, h, tile):
        for c in range(0, w, tile):
            b = np.zeros((tile, tile), np.uint16)
            part = image[r : r + tile, c : c + tile]
            b[: part.shape[0], : part.shape[1]] = part
            blocks.append(zlib.compress(np.diff(b, axis=1, prepend=0).astype("<u2").tobytes()))
    tags = {256: ("I", [w]), 257: ("I", [h]), 258: ("H", [16]), 259: ("H", [8]), 277: ("H", [1]), 317: ("H", [2]), 322: ("H", [tile]), 323: ("H", [tile]),
            324: ("I", [0] * len(blocks)), 325: ("I", [len(b) for b in blocks]), 339: ("H", [1]), 33550: ("d", [step, step, 0]), 33922: ("d", [0, 0, 0, x0, y0, 0])}  # fmt: skip
    code = {"H": 3, "I": 4, "d": 12}
    start = 8 + 2 + 12 * len(tags) + 4
    extra = sum(len(v) * struct.calcsize(k) for k, v in tags.values() if len(v) * struct.calcsize(k) > 4)
    at, offsets = start + extra, []
    for b in blocks:
        offsets.append(at)
        at += len(b)
    tags[324] = ("I", offsets)
    head, tail, at = struct.pack("<2sHIH", b"II", 42, 8, len(tags)), b"", start
    for tag, (k, v) in sorted(tags.items()):
        body = struct.pack(f"<{len(v)}{k}", *v)
        head += struct.pack("<HHI", tag, code[k], len(v))
        if len(body) <= 4:
            head += body.ljust(4, b"\0")
        else:
            head += struct.pack("<I", at)
            tail += body
            at += len(body)
    return head + struct.pack("<I", 0) + tail + b"".join(blocks)


def test_a_piece_of_a_large_photo_is_the_right_piece():
    image = (np.arange(200)[:, None] * 200 + np.arange(150)[None] + 1).astype(np.uint16)
    body = tiff(image, 1000.0, 5000.0, 2.0)
    one = orbit.open_photo(lambda first, count: body[first : first + count])
    piece = one.piece(1000 + 100, 5000 - 200, 40, 20, 2.0)[..., 0]
    assert np.array_equal(piece, image[95:105, 40:60])
    assert np.isnan(one.piece(1000, 5000, 40, 40, 2.0)[..., 0]).mean() == pytest.approx(0.75)


def test_a_photo_with_a_wrong_position_is_found_again_on_the_map_of_the_landing():
    chart = place.chart()
    x, y = place.X0 + 800 * place.STEP, place.Y0 - (place.TOP + 900) * place.STEP
    half = place.SIDE // 12
    for east, north in ((48, -192), (-300, -168), (0, 0)):
        c, r = 800 - round(east / 6), 900 + round(north / 6)
        ground = chart[r - half : r + half, c - half : c + half].astype(np.float32) * 3 + 400
        found = place.fit(ground, chart, x, y)
        assert found and found[2] > 0.95 and math.dist(found[:2], (east, north)) < 7
    assert place.fit(RNG.normal(500, 30, (200, 200)).astype(np.float32), chart, x, y) is None
    assert place.fit(np.full((200, 200), np.nan, np.float32), chart, x, y) is None


def test_the_beam_points_where_the_camera_looked():
    assert place.look(raw())[0] == pytest.approx(0)
    east = raw(attitude=f"({math.sqrt(0.5)},0,0,{math.sqrt(0.5)})")
    assert place.look(east)[0] == pytest.approx(90)
    saved = json.loads((SAVED / "photo.json").read_text(encoding="utf-8"))  # a real one: the map says yaw + mast
    assert place.look(saved["photo"])[0] == pytest.approx(saved["map_says"], abs=5)
    black = np.zeros((400, 600, 3), np.uint8)
    lit = np.argwhere(place.mark(black, 90, 20).max(axis=2) > 40)
    beam = lit[np.abs(lit[:, 1] - 300) > 20]
    assert len(beam) and beam[:, 1].min() > 300  # to the right: east


# ------------------------------------------------------------------ the words


def facts(**more):
    return {"old": "2019-02-26", "new": "2026-12-22", "wide": 1200, "orbit_kind": "COLOR", "camera": "colour", "km": 45.28, "moved": 1234.0, "parked": 9,
            "sky": True, "clock": "14:23:11.0", "side": 200.0, "off": 193.0, "chapter": 3, "chapters": 22, "among": 24} | more  # fmt: skip


def test_every_sentence_fits_in_every_case():
    for n in range(40):
        for f in (facts(), facts(sky=False, parked=0, moved=0), facts(clock="05:01:00", side=315.0, parked=120), facts(camera="wide", orbit_kind="RED", among=0)):
            said = [words.before(n, 2019, f["wide"]), words.now(n, f), words.question(n, f)]
            for one in said:
                assert set(one) == {"en", "pt"} and all(0 < len(t) <= 90 for t in one.values()), one
            assert all(t.endswith("?") for t in said[2].values())
            assert len(words.how(f)) <= 4 and all(len(t) <= 700 for p in words.how(f) for t in p.values())


def test_two_days_in_a_row_do_not_read_the_same():
    for n in range(40):
        for tell in (lambda k: words.before(k, 2019, 600), lambda k: words.now(k, facts()), lambda k: words.question(k, facts())):
            assert tell(n) != tell(n + 1)


def test_numbers_follow_each_language():
    assert words.number(1234.5, 1) == {"en": "1,234.5", "pt": "1.234,5"}
    assert words.side(359)["pt"] == "o norte" and words.hour("17:00:00")["en"] == "late afternoon"


# ------------------------------------------------------------------ the whole story


@pytest.fixture
def offline(monkeypatch):
    item = json.loads((SAVED / "photo.json").read_text(encoding="utf-8"))["photo"]
    colour = cv2.cvtColor(land(1648, 1200), cv2.COLOR_GRAY2BGR)
    colour[..., 0] = colour[..., 0] // 2
    x, y = math.radians(77.23274418) * orbit.MARS, math.radians(18.43556365) * orbit.MARS
    c, r = round((x - place.X0) / 6), round((place.Y0 - y) / 6) - place.TOP
    size = 150  # map pixels to each side, made finer because the survey's photos are
    ground = cv2.resize(place.chart()[r - size : r + size, c - size : c + size], None, fx=6, fy=6).astype(np.uint16) * 3 + 300
    body = tiff(ground, place.X0 + (c - size) * 6, place.Y0 - (r - size + place.TOP) * 6, 1.0, 256)

    def get(url, **_):
        if "M20_waypoints" in url:
            stop = {"site": item["site"], "drive": int(item["drive"]), "sol": 2072, "lon": 77.23274418, "lat": 18.43556365, "dist_total_m": 45279.7}
            return json.dumps({"features": [{"properties": stop}]}).encode()
        if "rss/api" in url:
            return json.dumps({"images": [item] if "MCZ" in url else []}).encode()
        if "stac" in url:
            one = {"id": "ESP_1_RED", "properties": {"datetime": "2019-02-26T00:00:00Z"}, "assets": {"image": {"href": "https://x/orbit.tif"}, "thumbnail": {"href": "https://x/orbit.jpg"}}}
            return json.dumps({"features": [one, one | {"id": "ESP_2_RED", "properties": {"datetime": "2021-02-18T10:00:00Z"}}]}).encode()
        shown = cv2.resize(colour, (800, 582)) if url == item["image_files"]["medium"] else colour
        return cv2.imencode(".png", shown)[1].tobytes()

    monkeypatch.setattr(picture, "get", get)
    monkeypatch.setattr(orbit, "web", lambda url, agent, pause=0: lambda first, count: body[first : first + count])
    return item


def test_a_story_from_start_to_end_and_the_same_day_twice(offline, tmp_path):
    came = dt.date.fromisoformat(offline["date_received"][:10])
    day = f"{came + dt.timedelta(days=1)}"
    state = tmp_path / "state"
    daily.run(day, state, tmp_path / "a")
    told = (state / "told.json").read_text(encoding="utf-8")
    daily.run(day, state, tmp_path / "b")
    for name in ("story.json", "before.webp", "after.webp", "now.webp"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    assert (state / "told.json").read_text(encoding="utf-8") == told
    story = json.loads((tmp_path / "a" / "story.json").read_text(encoding="utf-8"))
    assert [p["date"] for p in story["photos"]] == ["2019-02-26", "2021-02-18", offline["date_taken_utc"][:10]]
    with pytest.raises(daily.Nothing):  # the next day, with nothing new, there is no story
        daily.run(f"{came + dt.timedelta(days=2)}", state, tmp_path / "c")
    assert (state / "told.json").read_text(encoding="utf-8") == told


def test_when_the_survey_is_down_our_own_copies_serve(offline, tmp_path, monkeypatch, capsys):
    def down(*_, **__):
        raise OSError("the survey is down")

    monkeypatch.setattr(place, "listed", down)
    monkeypatch.setattr(orbit, "web", down)
    x, y = math.radians(77.23274418) * orbit.MARS, math.radians(18.43556365) * orbit.MARS
    for item in place.copies():
        assert item["date"] < arrival.LANDED
        found = place.fit(place.opened(item, "RED").piece(x, y, place.SIDE, place.SIDE, place.STEP)[..., 0], place.chart(), x, y)
        assert found and found[2] > 0.55 and 100 < math.hypot(*found[:2]) < 350
    day = f"{dt.date.fromisoformat(offline['date_received'][:10]) + dt.timedelta(days=1)}"
    daily.run(day, tmp_path / "state", tmp_path / "out")
    assert "the copies we keep" in capsys.readouterr().out
    assert json.loads((tmp_path / "out" / "story.json").read_text(encoding="utf-8"))["photos"][0]["date"] in ("2019-02-26", "2019-02-21")
    assert cv2.imread(str(tmp_path / "out" / "before.webp")).shape[1] >= 400


def test_the_short_list_of_the_path_serves_when_the_long_one_fails(monkeypatch):
    def get(url, **_):
        if url == daily.PATH:
            raise OSError("no")
        return json.dumps({"features": [{"properties": {"site": 94, "drive": 0, "sol": 2072}}]}).encode()

    monkeypatch.setattr(picture, "get", get)
    assert list(daily.path()) == [(94, 0)]


def test_an_answer_that_is_not_a_piece_is_never_read(monkeypatch):
    class Whole:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self, *_):
            pytest.fail("it began to read the whole photo")

    monkeypatch.setattr(orbit, "urlopen", lambda *a, **k: Whole())
    monkeypatch.setattr(orbit.time, "sleep", lambda s: None)
    with pytest.raises(OSError, match="range"):
        orbit.web("https://x/orbit.tif", "test")(0, 100)


def test_a_place_that_no_orbit_photo_fits_is_not_a_failure(offline, tmp_path, monkeypatch):
    monkeypatch.setattr(place, "fit", lambda *a: None)
    day = f"{dt.date.fromisoformat(offline['date_received'][:10]) + dt.timedelta(days=1)}"
    with pytest.raises(daily.Nothing, match="orbit"):
        daily.run(day, tmp_path / "state", tmp_path / "out")
    assert not (tmp_path / "state").exists()


def test_the_robot_accepts_the_story_and_every_story_of_the_archive(offline, tmp_path):
    robot = ROOT / "tools" / "daily" / "robot.py"
    if not robot.is_file():
        pytest.skip("the robot is not in this copy")
    sys.path.insert(0, str(robot.parent))
    import robot as the_robot

    day = f"{dt.date.fromisoformat(offline['date_received'][:10]) + dt.timedelta(days=1)}"
    daily.run(day, tmp_path / "state", tmp_path / "out")
    the_robot.check(tmp_path / "out", day)
    shelf = sorted((HERE / "archive").iterdir())
    assert len(shelf) >= 14
    nows = set()
    for one in shelf:
        story = the_robot.check(one)
        nows.add(story["photos"][2]["file"])
        assert not any(p.get("plate") for p in story["photos"]), f"{one.name}: so pale that the page would dim it"
    assert len(nows) == len(shelf)


def test_the_arrival_has_all_its_photos():
    chapters = arrival.chapters()
    assert len({c["file"] for c in chapters}) == len(chapters) >= 20
    for c in chapters:
        assert (arrival.HERE / c["file"]).stat().st_size <= 120_000
        assert np.median(cv2.imread(str(arrival.HERE / c["file"]), cv2.IMREAD_GRAYSCALE)) < 190  # or the page dims it
        assert all(len(t) <= 90 for t in c["phrase"].values()) and c["credit"].startswith("NASA/")


def test_a_broken_source_ends_with_a_reason_and_no_story(tmp_path):
    code = "import sys; from worlds import daily, picture\ndef no(*a, **k): raise OSError('the site is down')\npicture.get = no\nsys.exit(daily.main())"
    run = subprocess.run([sys.executable, "-X", "utf8", "-c", code, "--day", "2026-12-28", "--state", str(tmp_path / "s"), "--out", str(tmp_path / "o")], capture_output=True, text=True, cwd=HERE.parent)
    assert run.returncode == 1 and run.stdout.strip().splitlines()[-1] == "OSError: the site is down"
    assert not (tmp_path / "s").exists() and not (tmp_path / "o").exists()
