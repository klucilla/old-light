"""Hunt 4, only paper: which of the 61 supernovae that could not be tested have a better place than the one we used. Opens no plate.

uv run --group build python -X utf8 -m stars.places

The rule is in hunts/2026-12-better-places.md. This writes places.csv, with a row for each of the 61.
"""
import csv
from pathlib import Path

import numpy as np
from astropy.coordinates import FK4, SkyCoord
from astropy.time import Time

from .early import listed
from .early_run import HERE, places

OUT = HERE / "hunts" / "2026-12-better-places"
HUNT2 = HERE / "hunts" / "2026-12-before-discovery"
MEASURED, OFFSET = 8, 10  # arcseconds: the circle for a measured place, and for a galaxy plus an offset

# Measured on a photo, B1950, with the year of the photo
SPOTS = {
    "1984L": ("2h33m02.11s -7d22m34.1s", 1984.7, "IAUC 3985, Argyle"),
    "1985G": ("12h26m07.96s 9d32m14.7s", 1985.2, "IAUC 4050, Kiso Schmidt"),
    "1985A": ("9h08m00.38s 76d40m45.1s", 1985.1, "IAUC 4031, Schildknecht"),
    "1984M": ("1h25m46.73s 2d15m30.0s", 1984.7, "IAUC 3989, Argyle, corrected from IAUC 3985"),
    "1983R": ("1h47m23.74s 26d57m03.9s", 1983.7, "IAUC 3875"),
    "1986L": ("4h16m53.00s -62d54m19.1s", 1986.8, "IAUC 4261, UK Schmidt"),
    "1989M": ("12h35m09.23s 12d05m55.6s", 1989.5, "IAUC 4805, McNaught"),
    "1923A": ("13h34m20.0s -29d35m48s", 1923.4, "Pennington, Talbot and Dufour 1982, AJ 87, 1538, on the plates of the discoverer"),
    "1983E": ("9h51m08.05s 1d48m45.2s", 1983.2, "IAUC 3789, Sinclair, Royal Greenwich Observatory"),
}

# Centre of the galaxy in NED (J2000, degrees), where NED took it from, offset to the east and to the north in arcseconds, source of the offset
WISE, TWOMASS = "2013wise.rept....1C", "2006AJ....131.1163S"
CENTRES = {
    "1983P": ("NGC 5746", 221.23299, 1.95500, "2014ApJ...787...24B", 7, -5, "IAUC 3841"),
    "1937F": ("NGC 3184", 154.57057, 41.42428, TWOMASS, 5, -149, "Asiago"),
    "1970J": ("NGC 7619", 350.06053, 8.20626, WISE, -27, -30, "IAUC 2279"),
    "1950M": ("NGC 3266", 158.32334, 64.74940, TWOMASS, 2, 3, "Asiago"),
    "1945A": ("NGC 5195", 202.49808, 47.26617, WISE, -6, -4, "Asiago"),
    "1939A": ("NGC 4636", 190.70761, 2.68780, WISE, -26, 20, "Asiago"),
    "1980L": ("NGC 7448", 345.01485, 15.98041, WISE, -27, 4, "IAUC 3547"),
    "1976C": ("IC 1231", 251.74589, 58.42311, WISE, 35, -35, "IAUC 2959"),
    "1971R": ("IC 4798", 284.58704, -62.11840, WISE, 8.5, -8.5, "Asiago, 12 arcseconds to the south-east"),
    "1971R b": ("IC 4798", 284.58704, -62.11840, WISE, 0, -12, "Central Bureau, 12 arcseconds to the south"),
    "1940E": ("NGC 253", 11.88804, -25.28808, "2016ApJS..224...18P", -51, -17, "Asiago"),
    "1936A": ("NGC 4273", 184.98350, 5.34347, WISE, 0, 29, "Asiago"),
    "1934A": ("IC 4719", 278.29837, -56.73224, WISE, 6, -13, "Asiago"),
    "1981C": ("NGC 5090", 200.30352, -43.70468, "2021AJ....162..121H", 15, -20, "IAUC 3581"),
    "1975G": ("MCG +09-23-025", 210.31682, 54.41874, WISE, 14, -2, "Asiago. IAUC 2789 says 17 to the east, 4 arcseconds away"),
    "1974G": ("NGC 4414", 186.61312, 31.22353, WISE, 27, -56, "Asiago"),
    "1969C": ("NGC 3811", 175.31923, 47.69080, WISE, 9, 6, "Asiago"),
    "1968E": ("NGC 2713", 134.33551, 2.92140, WISE, 6, -14, "Asiago"),
    "1937E": ("NGC 1482", 58.66242, -20.50223, WISE, -24, 51, "Asiago"),
    "1917A": ("NGC 6946", 308.71801, 60.15391, "2010ApJS..189...37E", -37, -105, "Curtis 1917, by way of Van Dyk 1992"),
}


def b1950(text: str, year: float) -> tuple[float, float]:
    c = SkyCoord(text, frame=FK4(equinox="B1950", obstime=Time(year, format="jyear"))).icrs
    return round(float(c.ra.deg), 5), round(float(c.dec.deg), 5)


def beside(ra: float, dec: float, east: float, north: float) -> tuple[float, float]:
    return round(ra + east / 3600 / float(np.cos(np.radians(dec))), 5), round(dec + north / 3600, 5)


def apart(a, b) -> float:
    return float(np.hypot((a[0] - b[0]) * np.cos(np.radians(b[1])), a[1] - b[1]) * 3600)


def main() -> None:
    old, names, rows = places(), {s.name: s for s in listed()}, []
    for group in ("3", "10", "30"):
        for r in csv.DictReader(open(HUNT2 / f"verdicts-{group}.csv", encoding="utf8")):
            if r["verdict"] != "not tested":
                continue
            sn = r["sn"]
            ra, dec, exact = old.get(sn) or (names[sn].ra, names[sn].dec, names[sn].exact)
            was = {"sn": sn, "group": group, "old_ra": round(float(ra), 5), "old_dec": round(float(dec), 5), "old_circle": 8 if exact else 15}
            if sn == "1981A":
                rows.append(was | {"enters": "no", "why": "it had a test of its own in hunt 3, and luz-0-maestro asked not to repeat it with the plates already seen"})
            elif sn == "1987A":
                rows.append(was | {"enters": "no", "why": "the place is right. The image is bigger than what the method compares"})
            elif r["window_tested"] == "0":
                rows.append(was | {"enters": "no", "why": "no plate of the window could be compared: not tied to the stars, or fewer than 2 plates to compare with. No place fixes that"})
            if rows and rows[-1]["sn"] == sn:
                continue
            for key in (sn, sn + " b"):
                if key in SPOTS:
                    text, year, source = SPOTS[key]
                    new, circle, how = b1950(text, year), MEASURED, "measured"
                elif key in CENTRES:
                    galaxy, a, d, centre, east, north, source = CENTRES[key]
                    new, circle, how = beside(a, d, east, north), OFFSET, "galaxy and offset"
                    source = f"{galaxy} in NED ({centre}), offset from {source}"
                else:
                    continue
                move = apart(new, (ra, dec))
                row = was | {"sn": key, "ra": new[0], "dec": new[1], "circle": circle, "how": how, "source": source, "moved": round(move, 1)}
                if how == "measured" and exact and move < 1:
                    row |= {"enters": "no", "why": "hunt 2 already used this measured place"}
                elif move + circle <= was["old_circle"]:
                    row |= {"enters": "no", "why": "the old circle already held the whole new circle"}
                else:
                    row |= {"enters": "yes", "why": "part of the new circle was never looked at"}
                rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    fields = ["sn", "group", "enters", "why", "old_ra", "old_dec", "old_circle", "ra", "dec", "circle", "moved", "how", "source"]
    with open(OUT / "places.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len({r["sn"].split()[0] for r in rows}), "supernovae,", len(rows), "rows")
    for why in dict.fromkeys(r["why"] for r in rows):
        print(why, "|", *[r["sn"] for r in rows if r["why"] == why], sep="  ")
    for r in rows:
        if r.get("how"):
            print(r["sn"], r["how"], r["moved"], r["old_circle"], r["circle"], r["enters"])


if __name__ == "__main__":
    main()
