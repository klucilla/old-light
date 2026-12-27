"""The physics behind the checks. Every energy is relative to what Earth gets from the Sun."""

import math

T_EARTH = 278.3  # K, no reflection, heat spread over the whole planet, 1 au from the Sun
T_SUN = 5772.0  # K, IAU nominal
R_SUN_AU = 0.00465047  # solar radius in au
YEAR = 365.25  # days
NORMAL = (0.7, 1.4)  # rule 1: temperature over the temperature that the energy gives


def factor(x: float) -> float:
    """How many times too large or too small. 1 means agreement."""
    return max(x, 1 / x)


def orbit(star_mass: float, period: float) -> float:
    """Kepler's third law: size of the orbit in au. The planet's own mass is ignored."""
    return (star_mass * (period / YEAR) ** 2) ** (1 / 3)


def energy(star_radius: float, star_temp: float, a: float) -> float:
    """Energy from a star of that size and temperature at a distance of `a` au, on a round orbit."""
    return star_radius**2 * (star_temp / T_SUN) ** 4 / a**2


def energy_from_temperature(teq: float) -> float:
    """Energy that keeps a planet at `teq` kelvin when it reflects nothing."""
    return (teq / T_EARTH) ** 4


def temperature_ratio(s: float, teq: float) -> float:
    """Rule 1. Close to 1 when the listed temperature and the listed energy tell the same story."""
    return teq / (T_EARTH * s**0.25)


def period_for_energy(star_mass: float, star_radius: float, star_temp: float, s: float) -> float:
    """The year, in days, that a planet would need to get the energy `s` from this star."""
    a = star_radius * (star_temp / T_SUN) ** 2 / math.sqrt(s)
    return YEAR * math.sqrt(a**3 / star_mass)
