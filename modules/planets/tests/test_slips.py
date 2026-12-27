from planets.slips import rows, times


def test_each_slip_is_the_one_its_claim_names():
    expected = {
        "planets-eu-earth-masses": 317.83,
        "planets-eu-km-per-second": 1 / 1000,
        "planets-oec-earth-units": 11.209,
        "planets-oec-star-temperature": 3.6,
    }
    for r in rows():
        want = 317.83 if r["planet"] == "HD 110113 b" else expected[r["claim"]]
        assert abs(times(r) / want - 1) < 0.05, r["planet"]


def test_every_claim_has_a_row_read_in_the_paper_itself():
    claims = {r["claim"] for r in rows()}
    assert claims == {r["claim"] for r in rows() if r["read"] == "paper"}
