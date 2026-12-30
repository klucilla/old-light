"""The geometry, the light and the draw of the search on Mars, without the internet."""

import csv
from pathlib import Path

import numpy as np
import pytest

from worlds.mars import WIDTH, Shot, centric, light, read_index, shift, smooth_moves
from worlds.mars_lots import CLEAR, FAR, KNOWN, RANDOM, SPARE, TALL, TOGETHER, apart, choose, groups, opened, start

HUNTS = Path(__file__).resolve().parent.parent / "hunts"
# the line of the index for W13_094184_1767_XN_03S060W, with longitude already to the east
SHOT = Shot("W13", "x", 20695.2, 7168, 35.73, 5.52, 344.05, (263.58, -6.8), ((299.11, -3.69), (299.56, -3.63), (299.03, -2.96), (299.47, -2.91)), (299.29, -3.3))


def twin(name: str, day: float, incidence: float = 35.0) -> Shot:
    return Shot(name, name, day, SHOT.lines, incidence, 5.0, 0.0, SHOT.sun, SHOT.corners, SHOT.centre)


def test_a_place_goes_to_the_photo_and_back():
    for column, line in ((2528, 3584), (400, 700), (4700, 6500)):
        spot = SHOT.ground(SHOT.centre, column, line)
        there, turn = SHOT.find(SHOT.centre, tuple(spot))
        assert there == pytest.approx([column, line], abs=0.1)
        assert 4 < 1 / np.hypot(*turn[0]) < 7  # metres per column


def test_the_latitude_of_the_index_is_turned_into_the_one_of_the_maps():
    assert centric(np.array([0.0, 40.0, -40.0])) == pytest.approx([0, 39.6679, -39.6679], abs=0.001)


# the line of the index for D17_034003_1704_XI_09S167W, as the archive writes it
INDEX = {
    "VOLUME_ID": "MROX_1909", "FILE_SPECIFICATION_NAME": "DATA/D17_034003_1704_XI_09S167W.IMG", "PRODUCT_ID": "D17_034003_1704_XI_09S167W",
    "IMAGE_TIME": "2013-10-28T01:08:26.172", "LINE_SAMPLES": "5056", "LINES": "7168", "SPATIAL_SUMMING": "1", "EMISSION_ANGLE": "8.41", "INCIDENCE_ANGLE": "49.55",
    "CENTER_LONGITUDE": "167.19", "CENTER_LATITUDE": "-9.70", "UPPER_LEFT_LONGITUDE": "167.38", "UPPER_LEFT_LATITUDE": "-10.09",
    "UPPER_RIGHT_LONGITUDE": "166.92", "UPPER_RIGHT_LATITUDE": "-10.04", "LOWER_LEFT_LONGITUDE": "167.47", "LOWER_LEFT_LATITUDE": "-9.37",
    "LOWER_RIGHT_LONGITUDE": "167.01", "LOWER_RIGHT_LATITUDE": "-9.31", "TARGET_NAME": "MARS", "SUB_SOLAR_LONGITUDE": "209.75", "SUB_SOLAR_LATITUDE": "16.61",
    "SOLAR_LONGITUDE": "41.62", "DATA_QUALITY_DESC": "OK",
}  # fmt: skip


def test_a_known_impact_is_where_the_index_says(tmp_path):
    """The black spot of ESP_034003_1705 was measured in the photo itself, at column 2534 and line 4020. It is in the tuning part."""
    (tmp_path / "cumindex.lbl").write_text("".join(f"    NAME = {n}\n" for n in INDEX), encoding="latin1")
    (tmp_path / "cumindex.tab").write_text(",".join(f'"{v}"' for v in INDEX.values()) + "\n", encoding="latin1")
    shot = Shot.at(read_index(tmp_path), 0)
    (column, line), _ = shot.find((192.7961, -9.5484))  # the place in the table of Daubar and others
    assert np.hypot(column - 2534, line - 4020) < 180  # one kilometre. With the latitude not turned, it is wrong by more than 1,000 lines


def test_the_afternoon_sun_is_in_the_west():
    assert 250 < SHOT.sun_from(SHOT.centre) < 275


def test_light_is_the_square_and_columns_are_even():
    raw = np.full((800, WIDTH), 100, np.uint8)
    raw[:, 1000] = 110
    raw[400:, :] = 141
    out = light(raw)
    assert np.isnan(out[:, :40]).all()
    assert out[600, 2000] / out[100, 2000] == pytest.approx(1.41**2, rel=0.01)


def test_the_shift_is_found():
    rng = np.random.default_rng(3)
    import cv2

    ground = 1 + 0.1 * cv2.GaussianBlur(rng.normal(size=(2400, 2400)).astype(np.float32), (0, 0), 12) * 12
    x, y = shift(ground[200:2200, 200:2200], ground[280:2280, 120:2120])
    assert (x, y) == (-80, 80)


def test_one_wrong_patch_does_not_bend_the_field():
    where = np.array([(x, y) for y in range(32, 1000, 64) for x in range(32, 1000, 64)], np.float32)
    move = np.tile(np.float32([2, -1]), (len(where), 1))
    move[40] = 30
    field, error, share = smooth_moves(where, move, np.ones(len(where), np.float32), 64, (1000, 1000), 160)
    assert np.abs(field - [2, -1]).max() < 0.01 and error < 0.01 and share == 1


def test_the_pair_has_the_same_light_and_a_third_photo():
    shots = [twin("a", 14000), twin("b", 15000, 36), twin("c", 18500, 35.5), twin("d", 18600, 50)]
    assert [s.name for s in choose(shots, SHOT.centre, after=18231)] == ["a", "c", "b"]
    assert choose(shots, SHOT.centre, before=13000) == "no photo before"
    assert choose([shots[0], shots[2]], SHOT.centre) == "no third photo"
    assert 0 <= start(shots[0], SHOT.centre, 0.5) <= SHOT.lines - TALL


def test_close_places_stay_together():
    assert groups([(10, 0), (10.9, 0), (11.8, 0), (40, 0)]) == [0, 0, 0, 3] or len(set(groups([(10, 0), (10.9, 0), (11.8, 0), (40, 0)]))) == 2


def test_the_two_parts_of_the_lots_do_not_share_ground():
    known = list(csv.DictReader((HUNTS / "mars-known.csv").open(encoding="utf8")))
    random = list(csv.DictReader((HUNTS / "mars-random.csv").open(encoding="utf8")))
    place = lambda r: (float(r["lon"]), float(r["lat"]))  # noqa: E731
    part = lambda rows, p: [r for r in rows if r["part"] == p]  # noqa: E731
    for p in ("tuning", "closed"):
        assert len(part(known, p)) == KNOWN[p]
        assert [int(r["order"]) for r in part(random, p)] == list(range(1, int(RANDOM[p] * SPARE) + 1))
    middle = lambda r: (float(r["middle_lon"]), float(r["middle_lat"]))  # noqa: E731
    closed = [middle(r) for r in part(known, "closed") + part(random, "closed")]
    tuning = [middle(r) for r in part(known, "tuning") + part(random, "tuning")] + opened(HUNTS)
    assert min(apart(a, b) for a in closed for b in tuning) >= CLEAR - 20
    assert min(apart(place(a), place(b)) for a in part(known, "tuning") for b in part(known, "closed")) >= TOGETHER
    for i, a in enumerate(random):
        assert all(abs(float(a["lat"]) - float(b["lat"])) > 1 or apart(place(a), place(b)) >= FAR for b in [*random[:i], *known])
