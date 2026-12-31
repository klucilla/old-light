"""The light list of stars and their names, for the page 'What sky is this?'.

Stars: SAO Star Catalog (Smithsonian 1966), version J2000 of 1989, from the table `sao` of NASA's HEASARC.
Names: IAU Catalog of Star Names, joined by the HD number and checked by the place.

    uv run python -m sky.stars            downloads to cache/ what is missing, and writes site/public/data/sky/
"""
import base64
import json
import math
import struct
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CACHE, OUT = HERE / "cache", HERE.parents[1] / "site" / "public" / "data" / "sky"
UA = {"User-Agent": "OldLight/1.0 (+https://oldlight.refute.science)"}
TAP = "https://heasarc.gsfc.nasa.gov/xamin/vo/tap/sync"
CSN = "https://www.pas.rochester.edu/~emamajek/WGSN/IAU-CSN.txt"
FAINT = 8.0  # magnitude. Stars fainter than this are not in the list
ONE = 60  # arcseconds. Two stars closer than this are one point of light in a photo of a phone
NS = "{http://www.ivoa.net/xml/VOTable/v1.3}"


def fetch(name: str, url: str, data: dict | None = None) -> bytes:
    path = CACHE / name
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        body = urllib.parse.urlencode(data).encode() if data else None
        with urllib.request.urlopen(urllib.request.Request(url, body, UA), timeout=300) as r:
            path.write_bytes(r.read())
    return path.read_bytes()


def votable(raw: bytes) -> list[dict]:
    """The rows of a VOTable written in BINARY, as HEASARC sends it."""
    table = ET.fromstring(raw).find(f".//{NS}TABLE")
    fields = [(f.get("name"), f.get("datatype"), f.get("arraysize")) for f in table.findall(f"{NS}FIELD")]
    data, at, rows = base64.b64decode(table.find(f".//{NS}STREAM").text), 0, []
    while at < len(data):
        row = {}
        for name, kind, many in fields:
            if many:
                n = struct.unpack_from(">i", data, at)[0]
                row[name], at = data[at + 4:at + 4 + n].decode("latin1"), at + 4 + n
            else:
                code, size = {"double": ("d", 8), "float": ("f", 4), "short": ("h", 2), "int": ("i", 4)}[kind]
                row[name], at = struct.unpack_from(">" + code, data, at)[0], at + size
        rows.append(row)
    return rows


def apart(a: tuple, b: tuple) -> float:
    """Arcseconds between two places in degrees."""
    d1, d2, r = math.radians(a[1]), math.radians(b[1]), math.radians(a[0] - b[0])
    h = math.sin((d1 - d2) / 2) ** 2 + math.cos(d1) * math.cos(d2) * math.sin(r / 2) ** 2
    return math.degrees(2 * math.asin(min(1, math.sqrt(h)))) * 3600


def numbers(row: dict) -> set[str]:
    """The HD number. Code 9 means two numbers in a row, one for each star of the pair, and the table gives the lower."""
    hd = row["hd"].strip()
    if not hd:
        return set()
    return {hd, str(int(hd) + 1)} if row["hd_component"].strip() == "9" and hd.isdigit() else {hd}


def merge(stars: list[dict]) -> list[dict]:
    """SAO writes each star of a pair in its own row. In a photo they are one point, with the light of both."""
    stars = sorted(stars, key=lambda s: s["mag"])
    rows, out = {}, []
    for s in stars:
        near = [t for d in (-1, 0, 1) for t in rows.get(math.floor(s["dec"] * 10) + d, []) if apart((s["ra"], s["dec"]), (t["ra"], t["dec"])) < ONE]
        if near:
            t = near[0]
            t["light"] += 10 ** (-0.4 * s["mag"])
            t["hd"] |= s["hd"]
            continue
        s = {**s, "light": 10 ** (-0.4 * s["mag"]), "hd": set(s["hd"])}
        rows.setdefault(math.floor(s["dec"] * 10), []).append(s)
        out.append(s)
    for s in out:
        s["mag"] = -2.5 * math.log10(s["light"])
    return sorted(out, key=lambda s: (s["mag"], s["ra"]))


def names(text: str) -> list[dict]:
    """Name, HD number and place of each star that the IAU has named. The last columns are counted from the date."""
    out = []
    for line in text.splitlines():
        if not line.strip() or line[0] in "#$":
            continue
        cut = line[36:].split()
        day = next(i for i, c in enumerate(cut) if len(c) == 10 and c[4] == c[7] == "-" and c[:4].isdigit())
        out.append({"name": line[18:36].strip(), "hd": cut[day - 3], "ra": float(cut[day - 2]), "dec": float(cut[day - 1]), "mag": cut[day - 6]})
    return out


def pack(stars: list[dict]) -> bytes:
    """All the RA, then all the Dec, 24 bits each, then the magnitudes, 8 bits. Brightest first."""
    n = len(stars)
    ra = b"".join((round(s["ra"] / 360 * 2**24) % 2**24).to_bytes(3, "little") for s in stars)
    dec = b"".join(min(2**24 - 1, round((s["dec"] + 90) / 180 * 2**24)).to_bytes(3, "little") for s in stars)
    mag = bytes(max(0, min(255, round((s["mag"] + 2) * 20))) for s in stars)
    return struct.pack("<I", n) + ra + dec + mag


def main() -> None:
    query = {"REQUEST": "doQuery", "LANG": "ADQL", "MAXREC": 60000, "QUERY": f"SELECT * FROM sao WHERE vmag < {FAINT:g}"}
    rows = votable(fetch("sao.xml", TAP, query))
    stars = merge([{"ra": r["ra"], "dec": r["dec"], "mag": r["vmag"], "hd": numbers(r)} for r in rows])
    by_hd = {hd: i for i, s in enumerate(stars) for hd in s["hd"]}
    named, far, absent = [], [], []
    for n in names(fetch("csn.txt", CSN).decode("utf8")):
        i = by_hd.get(n["hd"])
        if i is None:
            absent.append(n)
        elif apart((n["ra"], n["dec"]), (stars[i]["ra"], stars[i]["dec"])) > 120:
            far.append(n)
        else:
            named.append([i, n["name"]])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stars.bin").write_bytes(pack(stars))
    (OUT / "names.json").write_text(json.dumps(sorted(named), ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="\n")
    print(len(rows), "rows,", len(stars), "points of light,", sum(s["mag"] <= 6.5 for s in stars), "to 6.5,", (OUT / "stars.bin").stat().st_size, "bytes")
    print(len(named), "names. Far from their place:", [n["name"] for n in far])
    print("Not in the list, but brighter than 6:", [(n["name"], n["mag"], n["hd"]) for n in absent if n["mag"] != "_" and float(n["mag"]) < 6])


if __name__ == "__main__":
    main()
