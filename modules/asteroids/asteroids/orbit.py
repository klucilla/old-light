"""Where a dot seen for three hours may be weeks before or after.

One night gives a place and a speed, not a distance. So we try every distance, keep the orbits an asteroid can have,
and see where all of them go. The Sun alone pulls: over a month the planets change the place by about an arcsecond.

    uv run --group build python -m asteroids.orbit
"""

from dataclasses import dataclass

import numpy as np

GM = 0.01720209895**2  # au^3 / day^2
LIGHT = 173.144632674  # au / day
AU_ARCSEC = 206264.80625


@dataclass
class Dot:
    """Place (degrees) and speed (arcseconds per hour, along the sky) at one moment, and their errors."""

    jd: float
    ra: float
    dec: float
    east: float
    north: float
    place_error: float = 0.5  # arcseconds
    speed_error: float = 0.3  # arcseconds per hour


# Measured with measure.py. The errors are not the formal ones (0.12 and 0.14): they are how far the same
# measurement of the eight known asteroids of that night landed from NASA/JPL's places and speeds
CANDIDATE = Dot(2458862.791921, 95.17905, 22.32150, -28.08, 0.74)


def observer(jd: np.ndarray, place: str = "palomar") -> tuple[np.ndarray, np.ndarray]:
    """Where the telescope is, seen from the Sun, and how fast it goes. In au and au per day, equator axes."""
    from astropy import units as u
    from astropy.coordinates import EarthLocation, get_body_barycentric_posvel
    from astropy.time import Time

    lon, lat, height = {"palomar": (-116.8650, 33.3563, 1712), "ctio": (-70.8065, -30.1691, 2207)}[place]
    t = Time(np.atleast_1d(jd), format="jd", scale="utc")
    t.delta_ut1_utc = 0.0
    site = EarthLocation.from_geodetic(lon * u.deg, lat * u.deg, height * u.m)
    p, v = site.get_gcrs_posvel(t)
    earth, earth_v = get_body_barycentric_posvel("earth", t)
    sun, sun_v = get_body_barycentric_posvel("sun", t)
    au, day = u.au, u.au / u.day
    return (earth - sun + p).xyz.to_value(au).T, (earth_v - sun_v + v).xyz.to_value(day).T


def axes(ra, dec):
    """The direction of a place on the sky, and the directions of east and north there."""
    a, d = np.radians(ra), np.radians(dec)
    zero = np.zeros_like(a)
    return (
        np.stack([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)], -1),
        np.stack([-np.sin(a), np.cos(a), zero], -1),
        np.stack([-np.sin(d) * np.cos(a), -np.sin(d) * np.sin(a), np.cos(d)], -1),
    )


def elements(r, v):
    """Size (au), eccentricity and tilt to the ecliptic (degrees)."""
    q = np.linalg.norm(r, axis=-1)
    a = 1 / (2 / q - (v**2).sum(-1) / GM)
    h = np.cross(r, v)
    e = np.linalg.norm(np.cross(v, h) / GM - r / q[..., None], axis=-1)
    tilt = np.radians(23.4392911)
    pole = np.array([0, -np.sin(tilt), np.cos(tilt)])
    return a, e, np.degrees(np.arccos((h @ pole) / np.linalg.norm(h, axis=-1)))


def drift(r, v, dt):
    """Two-body motion for `dt` days, by the f and g functions of a closed orbit."""
    q = np.linalg.norm(r, axis=-1)
    a = 1 / (2 / q - (v**2).sum(-1) / GM)
    n = np.sqrt(GM / a**3)
    c, s = 1 - q / a, (r * v).sum(-1) / np.sqrt(GM * a)
    E = n * dt
    for _ in range(12):
        E = E - (E - c * np.sin(E) + s * (1 - np.cos(E)) - n * dt) / (1 - c * np.cos(E) + s * np.sin(E))
    f, g = 1 - a / q * (1 - np.cos(E)), dt - (E - np.sin(E)) / n
    r2 = f[..., None] * r + g[..., None] * v
    q2 = np.linalg.norm(r2, axis=-1)
    fd, gd = -np.sqrt(GM * a) / (q * q2) * np.sin(E), 1 - a / q2 * (1 - np.cos(E))
    return r2, fd[..., None] * r + gd[..., None] * v


def look(r, v, jd0, jd, place="palomar"):
    """RA, Dec (degrees), distance from here and from the Sun (au), for orbits known at `jd0`."""
    o, _ = observer(np.array([jd]), place)
    far = np.linalg.norm(r - o[0], axis=-1)
    for _ in range(3):
        there, _ = drift(r, v, jd - jd0 - far / LIGHT)
        d = there - o[0]
        far = np.linalg.norm(d, axis=-1)
    return np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360, np.degrees(np.arcsin(d[:, 2] / far)), far, np.linalg.norm(there, axis=-1)


def orbits(dot: Dot, n=400_000, seed=1801, belt=True):
    """Random distances and approach speeds that agree with the dot and make an orbit an asteroid can have."""
    g = np.random.default_rng(seed)
    ra = dot.ra + g.normal(0, dot.place_error, n) / 3600 / np.cos(np.radians(dot.dec))
    dec = dot.dec + g.normal(0, dot.place_error, n) / 3600
    east, north = (x + g.normal(0, dot.speed_error, n) for x in (dot.east, dot.north))
    far, closing = g.uniform(0.3, 4.5, n), g.uniform(-0.02, 0.02, n)
    o, ov = observer(np.array([dot.jd]))
    to, e, nn = axes(ra, dec)
    turn = (east[:, None] * e + north[:, None] * nn) * 24 / AU_ARCSEC
    r, v = o + far[:, None] * to, ov + closing[:, None] * to + far[:, None] * turn
    a, ecc, tilt = elements(r, v)
    q = a * (1 - ecc)
    ok = (a > 1.8) & (a < 4.1) & (ecc < 0.4) & (q > 1.5) & (tilt < 35) if belt else (a > 0) & (ecc < 0.97)
    # the light left a little earlier
    return r[ok], v[ok], dot.jd - far[ok] / LIGHT, far[ok], np.c_[a, ecc, tilt][ok]


def forecast(dot: Dot, jd: float, place="palomar", **more):
    """RA, Dec, speed east and north, and how much fainter in magnitudes, for every orbit that fits."""
    r, v, t0, far, kind = orbits(dot, **more)
    out = [look(r, v, t0, jd + h / 24, place) for h in (-1, 0, 1)]
    (a1, d1, *_), (ra, dec, far2, sun2), (a2, d2, *_) = out
    east, north = (a2 - a1) * 3600 * np.cos(np.radians(dec)) / 2, (d2 - d1) * 3600 / 2
    o, _ = observer(np.array([dot.jd]))
    fainter = 5 * np.log10(far2 * sun2 / (far * np.linalg.norm(r, axis=-1)))
    return ra, dec, east, north, fainter, kind
