"""The limits of the third proof: only the positions that passed the four steps are judged."""

from asteroids.alone import passes


def row(east, north=0.0, error=0.1):
    return {"from_jpl_east": east, "from_jpl_north": north, "error_east": error, "error_north": error}


def test_limits():
    assert passes([row(0.1), row(-0.1), row(0.0), row(0.05), row(0.2)])
    assert not passes([row(0.0)] * 4)  # four are not enough
    assert not passes([row(0.15)] * 5)  # the average has to be below
    assert not passes([row(0.0, -0.16)] * 5)
    assert passes([row(0.0)] * 5 + [row(0.31)])  # one beyond 3 errors is allowed
    assert not passes([row(0.0)] * 5 + [row(0.31), row(-0.31)])
    assert not passes([])
