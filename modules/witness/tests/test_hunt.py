"""The detector of the hunt, on real pieces of two ZTF photos of SN 2023ixf: the witness, and one from a year before."""
from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits

from witness import hunt, key, tns

SHOTS = np.load(Path(__file__).parent / "fixtures" / "hunt_key.npz")


def measured(label: str) -> dict:
    head = fits.Header()
    for line in str(SHOTS[f"{label}_head"]).splitlines():
        k, v = line.split("=", 1)
        head[k] = v if k.startswith("CTYPE") else float(v)
    psf = SHOTS[f"{label}_psf"].astype("f8")
    return hunt.measure(SHOTS[f"{label}_image"], head, psf / psf.sum(), key.RA, key.DEC, seed=1)


def test_the_witness_shines_with_the_published_brightness():
    m = measured("seen")
    assert m["flux"] / m["noise"] > 100 and m["away"] < 0.5
    assert hunt.ZERO - 2.5 * np.log10(m["flux"]) == pytest.approx(key.ZTF_MAG, abs=0.1)


def test_a_year_before_there_is_nothing():
    m = measured("quiet")
    assert abs(m["flux"] / m["noise"]) < 5


def photo(window: str, flux: float, away: float = 0.2, pid: str = "0") -> dict:
    return {"name": "x", "window": window, "pid": pid, "field": "1", "ccd": "1", "q": "1", "band": "zg", "status": "ok", "flux": str(flux), "noise": "1", "away": str(away)}


def test_a_hit_needs_the_cut_the_place_and_more_than_any_control_photo():
    quiet = [photo("A", 2, pid=str(n)) for n in range(4)]
    rows = hunt.signals([*quiet, photo("hunt", 6.9, pid="5"), photo("hunt", 7.1, pid="6"), photo("hunt", 50, away=1.6, pid="7")])
    assert [r["pid"] for r in hunt.hits(rows, "hunt", 5)] == ["6"]  # the old light of the spot, 2, is taken away
    loud = [photo("A", 9, pid="8")]
    assert not hunt.hits(hunt.signals([*quiet, *loud, photo("hunt", 7.1, pid="6")]), "hunt", 5)


def test_bad_control_photos_cannot_invent_a_star():
    """SN 2019yvr: three dark photos in A made a "zero" of -380, and an empty photo became a star of 19 times the noise."""
    dark = [photo("A", f, pid=str(n)) for n, f in enumerate((-380, -731, -37))]
    empty, star = photo("C", -5.6, pid="8"), photo("C", 4000, pid="9")
    rows = hunt.signals([*dark, empty, star])
    assert next(r for r in rows if r["pid"] == "8")["snr"] <= 0
    assert [r["pid"] for r in hunt.hits(rows, "C", 5)] == ["9"]


def test_the_verdict_follows_the_rule():
    def hit(exposure: str, snr: float) -> dict:
        return {"exposure": exposure, "snr": snr}

    assert hunt.verdict(1, 9, [hit("a", 50), hit("b", 50)]) == "not checked"
    assert hunt.verdict(0, 0, []) == "no photo"
    assert hunt.verdict(0, 9, []) == "nothing"
    assert hunt.verdict(0, 9, [hit("a", 6)]) == "lead"
    assert hunt.verdict(0, 9, [hit("a", 6), hit("a", 6)]) == "lead"  # one exposure, in two overlapping fields
    assert hunt.verdict(0, 9, [hit("a", 6), hit("b", 6)]) == "seen"
    assert hunt.verdict(0, 9, [hit("a", 11)]) == "seen"
    assert hunt.verdict(0, 9, [hit("a", 11)], rock=True) == "nothing"
    assert hunt.verdict(0, 9, [hit("a", 50), hit("b", 50)], history=False) == "lead"


def test_a_restless_spot_needs_a_louder_star():
    """The core of a bright galaxy never subtracts well, as at SN 2024muv: 30 up, 30 down, a year before the star."""
    jumps = [photo("A", f, pid=str(n)) for n, f in enumerate((-30, 30, -28, 31, -33, 29, 0))]
    calm = [photo("A", f, pid=str(n)) for n, f in enumerate((-1, 1, 0, 0.5, -0.5, 1, 0))]
    new = photo("hunt", 60, pid="99")
    assert not hunt.hits(hunt.signals([dict(r) for r in [*jumps, new]]), "hunt", 5)
    assert hunt.hits(hunt.signals([dict(r) for r in [*calm, new]]), "hunt", 5)


def test_the_first_detection_in_the_tns_is_not_always_the_first_report():
    def row(**cells: str) -> str:
        return "<tr>" + "".join(f'<td class="cell-{k}">{v}</td>' for k, v in cells.items()) + "</tr>"

    html = (
        row(time_received="2023-05-19 21:42:21", discovery_date="2023-05-19 17:27:15.000", source_group_name="")
        + row(obsdate="2023-05-19 07:45:07", flux="15.9", limflux="", tel_inst="P48", filter_name="g-ZTF", remarks="")
        + row(obsdate="2023-05-17 07:35:02", flux="", limflux="20.81", remarks="[Last non detection]")
    )
    assert tns.discovered(html) == "2023-05-19 17:27:15"
    assert tns.detections(html)[0][0] == "2023-05-19 07:45:07"


@pytest.mark.live
def test_skybot_knows_an_asteroid_and_an_empty_place():
    assert hunt.asteroids(344.5329, -18.0346, 59000.25) == ["2021 VJ97"]
    assert hunt.asteroids(200.0, 60.0, 59000.25) == []
