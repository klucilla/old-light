"""Three public catalogs, read into the same shape, for the hunts.

    uv run python -m planets.catalogs     downloads today's tables into raw/

A planet is a `Planet`: names, position and a dictionary of values. A value is (number, relative error, source).
Limits ("less than 5") are dropped, because they are not measurements.
"""

import csv
import gzip
import io
import math
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from planets.archive import ROOT, TAP, plain

RAW = ROOT / "raw"
EU = "https://exoplanet.eu/catalog/csv/"
OEC = "https://github.com/OpenExoplanetCatalogue/oec_gzip/raw/master/systems.xml.gz"

# our name -> column in NASA's tables. Masses and radii of planets are in Jupiters unless the name says otherwise.
NASA = {
    "period": "pl_orbper",
    "a": "pl_orbsmax",
    "e": "pl_orbeccen",
    "inc": "pl_orbincl",
    "radius": "pl_radj",
    "radius_earth": "pl_rade",
    "anymass": "pl_bmassj",
    "mass_earth": "pl_bmasse",
    "teq": "pl_eqt",
    "k": "pl_rvamp",
    "density": "pl_dens",
    "ratio": "pl_ratror",
    "a_stars": "pl_ratdor",
    "st_mass": "st_mass",
    "st_rad": "st_rad",
    "st_teff": "st_teff",
}
NASA_SYSTEM = {"dist": "sy_dist", "plx": "sy_plx"}  # no limit flags there
FLAGS = ("cb_flag", "tran_flag", "ima_flag", "pl_controv_flag", "pl_bmassprov", "discoverymethod", "ra", "dec")
EXO_EU = {
    "period": "orbital_period",
    "a": "semi_major_axis",
    "e": "eccentricity",
    "inc": "inclination",
    "radius": "radius",
    "mass": "mass",
    "msini": "mass_sini",
    "teq": "temp_calculated",
    "k": "k",
    "logg": "log_g",
    "dist": "star_distance",
    "st_mass": "star_mass",
    "st_rad": "star_radius",
    "st_teff": "star_teff",
}
OEC_PLANET = {"period": "period", "a": "semimajoraxis", "e": "eccentricity", "inc": "inclination", "radius": "radius", "teq": "temperature"}
OEC_STAR = {"st_mass": "mass", "st_rad": "radius", "st_teff": "temperature"}
ABSOLUTE = ("e", "inc", "logg")  # their errors stay as they are, not divided by the value


@dataclass
class Planet:
    catalog: str
    name: str
    star: str
    keys: set[str]
    position: tuple[float, float] | None
    values: dict[str, tuple[float, float | None, str]]
    transits: bool = False
    imaged: bool = False
    two_stars: bool = False
    paper: str = ""
    label: str = ""  # what kind of mass NASA lists
    half: str = field(default="")
    rounding: dict[str, float] = field(default_factory=dict)  # half a unit in the last digit
    names: list[str] = field(default_factory=list)  # all its names, as the catalog writes them


def key(name: str) -> str:
    """Spaces and dashes do not matter. The case of the last letter does: HD 3651 b is a planet, HD 3651 B is not."""
    short = re.sub(r"[\s_\-.]+", "", name)
    return short[:-1].lower() + short[-1:]


def rounding(text: str) -> float:
    """Half a unit in the last digit: 0.0005 for "0.007"."""
    digits, _, power = text.strip().lower().partition("e")
    return 0.5 * 10.0 ** (int(power or 0) - len(digits.partition(".")[2].rstrip("0")))  # NASA pads with zeros


def value(name: str, text: str | None, plus: str | None, minus: str | None, source: str = "") -> tuple | None:
    def number(x):
        try:
            x = float(x or "")
        except ValueError:
            return None
        return x if math.isfinite(x) else None

    v = number(text)
    if v is None or (v <= 0 and name not in ABSOLUTE):
        return None
    errors = [abs(e) for e in map(number, (plus, minus)) if e]
    error = max(errors) if errors else None
    return v, (error if name in ABSOLUTE or error is None else error / v), source


def put(values: dict, name: str, v: tuple | None) -> None:
    if v:
        values[name] = v


def nasa_query(table: str) -> str:
    mixed = table == "pscomppars"
    columns = ["pl_name", "hostname", "hd_name", "hip_name", *FLAGS]
    if not mixed:
        columns += ["pl_refname", "default_flag"]
    for c in NASA.values():
        columns += [c, f"{c}err1", f"{c}err2", f"{c}lim"] + ([f"{c}_reflink"] if mixed else [])
    for c in NASA_SYSTEM.values():
        columns += [c, f"{c}err1", f"{c}err2"]
    return f"select {','.join(columns)} from {table}"


def from_nasa(rows: list[dict]) -> list[Planet]:
    out = []
    for r in rows:
        values = {}
        for name, c in (NASA | NASA_SYSTEM).items():
            if r.get(f"{c}lim") not in ("1", "-1", "1.0", "-1.0"):
                put(values, name, value(name, r[c], r[f"{c}err1"], r[f"{c}err2"], plain(r.get(f"{c}_reflink"))))
        label = r["pl_bmassprov"]
        if label in ("Mass", "Msin(i)/sin(i)") and "anymass" in values:
            values["mass"] = values["anymass"]
        elif label == "Msini" and "anymass" in values:
            values["msini"] = values["anymass"]
        letter = r["pl_name"].rsplit(" ", 1)[-1]
        names = [r["pl_name"], *(f"{r[k]} {letter}" for k in ("hostname", "hd_name", "hip_name") if r[k])]
        out.append(
            Planet(
                "NASA", r["pl_name"], r["hostname"], set(map(key, names)), (float(r["ra"]), float(r["dec"])), values,
                transits=r["tran_flag"] == "1", imaged=r["ima_flag"] == "1" or r["discoverymethod"] == "Imaging",
                two_stars=r["cb_flag"] == "1", paper=plain(r.get("pl_refname")), label=label,
                rounding={n: rounding(r[NASA[n]]) for n in ("radius", "radius_earth", "anymass", "mass_earth") if n in values}, names=names,
            )
        )  # fmt: skip
    return out


def from_eu(rows: list[dict]) -> list[Planet]:
    out = []
    for r in rows:
        if r["planet_status"] != "Confirmed":
            continue
        values = {name: v for name, c in EXO_EU.items() if (v := value(name, r[c], r.get(f"{c}_error_max"), r.get(f"{c}_error_min")))}
        put(values, "angle", value("angle", r["angular_distance"], None, None))
        letter = r["name"].rsplit(" ", 1)[-1]
        names = [r["name"], *r["alternate_names"].split(",")]
        if re.fullmatch("[a-z]", letter):
            names += [f"{s} {letter}" for s in [r["star_name"], *r["star_alternate_names"].split(",")] if s.strip()]
        kind = r["detection_type"].lower()
        out.append(
            Planet(
                "EU", r["name"], r["star_name"] or r["name"], {key(n) for n in names if n.strip()},
                (float(r["ra"]), float(r["dec"])) if r["ra"] and r["dec"] else None, values,
                transits="primary transit" in kind, imaged="imaging" in kind, paper=r["publication"], names=[n.strip() for n in names if n.strip()],
            )
        )  # fmt: skip
    return out


def degrees(text: str | None, hours: bool) -> float | None:
    try:
        d, m, s = (text or "").split()
        v = abs(float(d)) + float(m) / 60 + float(s) / 3600
    except ValueError:
        return None
    return (-v if d.startswith("-") else v) * (15 if hours else 1)


def from_oec(root: ET.Element) -> list[Planet]:
    def read(node, columns):
        for name, tag in columns.items():
            x = node.find(tag)
            if x is not None and x.text and "upperlimit" not in x.attrib and "lowerlimit" not in x.attrib:
                yield name, value(name, x.text, x.get("errorplus"), x.get("errorminus"))

    out = []
    for system in root.iter("system"):
        ra, dec = degrees(system.findtext("rightascension"), True), degrees(system.findtext("declination"), False)
        position = (ra, dec) if ra is not None and dec is not None else None
        for host in system.iter():
            if host.tag not in ("star", "binary"):
                continue
            for p in host.findall("planet"):
                if not any("Confirmed" in (x.text or "") for x in p.findall("list")):
                    continue
                values = {}
                for name, v in (*read(p, OEC_PLANET), *read(system, {"dist": "distance"})):
                    put(values, name, v)
                if host.tag == "star":
                    for name, v in read(host, OEC_STAR):
                        put(values, name, v)
                transits = p.findtext("istransiting") == "1"
                m = p.find("mass")
                if m is not None and m.text and (m.get("type") == "msini" or transits):
                    put(values, "msini" if m.get("type") == "msini" else "mass", next(read(p, {"mass": "mass"}), (0, None))[1])
                names = [x.text for x in p.findall("name") if x.text]
                out.append(
                    Planet(
                        "OEC", names[0], host.findtext("name") or names[0], set(map(key, names)), position, values,
                        transits=transits, imaged=p.findtext("discoverymethod") == "imaging", two_stars=host.tag == "binary", names=names,
                    )
                )  # fmt: skip
    return out


def download(url: str, name: str) -> None:
    RAW.mkdir(exist_ok=True)
    with urllib.request.urlopen(url, timeout=600) as reply:
        body = reply.read()
    (RAW / name).write_bytes(body if body[:2] == b"\x1f\x8b" else gzip.compress(body, 6))


def table(name: str) -> list[dict]:
    text = gzip.decompress((RAW / f"{name}.csv.gz").read_bytes()).decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def main() -> None:
    def tap(t):
        return f"{TAP}?{urllib.parse.urlencode({'query': nasa_query(t), 'format': 'csv'})}"

    jobs = [(tap("pscomppars"), "pscomppars.csv.gz"), (tap("ps"), "ps.csv.gz"), (EU, "eu.csv.gz"), (OEC, "oec.xml.gz")]
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda j: download(*j), jobs))
    for _, name in jobs:
        print(f"{name}: {(RAW / name).stat().st_size / 1e6:.1f} MB packed")


if __name__ == "__main__":
    main()
