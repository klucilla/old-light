"""What the page names besides the stars: clusters, nebulae and galaxies, and the novae and supernovae with their dates.
The figures of the constellations are the ones of "Adopt an asteroid", in site/public/data/adopt/sky.json.

    uv run python -m sky.things            downloads to cache/ what is missing, and writes site/public/data/sky/things.json
"""
import html
import json
import re
import urllib.parse

from .stars import OUT, TAP, fetch, votable

NOVAE = "https://asd.gsfc.nasa.gov/Koji.Mukai/novae/novae.html"
SUPERNOVAE = "https://raw.githubusercontent.com/astrocatalogs/supernovae/master/output/catalog.json"
WIKIDATA = "https://query.wikidata.org/sparql"
READ = "2026-12-30"
FAINT = 7.0  # clusters and nebulae fainter than this are not named
NOVA_FAINT, SUPERNOVA_FAINT = 13.0, 13.0  # at its brightest. A phone never gets near this
KINDS = {"GB": "globular", "OC": "open", "DI": "nebula", "PL": "planetary", "S": "galaxy", "E": "galaxy", "IR": "galaxy", "": "cloud"}
NAMES = {
    "M8": ("Lagoon Nebula", "Nebulosa da Lagoa"), "M42": ("Orion Nebula", "Nebulosa de Órion"), "M45": ("Pleiades", "Plêiades"), "M31": ("Andromeda Galaxy", "Galáxia de Andrômeda"),
    "M44": ("Beehive Cluster", "Presépio"), "M7": ("Ptolemy's Cluster", "Aglomerado de Ptolomeu"), "M6": ("Butterfly Cluster", "Aglomerado da Borboleta"), "M13": ("Hercules Cluster", "Aglomerado de Hércules"),
    "M17": ("Omega Nebula", "Nebulosa Ômega"), "M16": ("Eagle Nebula", "Nebulosa da Águia"), "M20": ("Trifid Nebula", "Nebulosa Trífida"), "M24": ("Sagittarius Star Cloud", "Nuvem Estelar de Sagitário"),
    "M11": ("Wild Duck Cluster", "Aglomerado do Pato Selvagem"), "M33": ("Triangulum Galaxy", "Galáxia do Triângulo"),
}
# Messier, in France, never saw these. The places are from Wikidata, and the brightness is left out
SOUTH = {
    "Large Magellanic Cloud": ("Large Magellanic Cloud", "Grande Nuvem de Magalhães", "galaxy", 300), "Small Magellanic Cloud": ("Small Magellanic Cloud", "Pequena Nuvem de Magalhães", "galaxy", 180),
    "Carina Nebula": ("Carina Nebula", "Nebulosa de Carina", "nebula", 120), "Omega Centauri": ("Omega Centauri", "Ômega Centauri", "globular", 36), "47 Tucanae": ("47 Tucanae", "47 Tucanae", "globular", 31),
}


def clusters() -> list[dict]:
    rows = votable(fetch("messier.xml", TAP, {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "votable", "QUERY": "select name,ra,dec,dimension,vmag,object_type from messier"}))
    out = []
    for r in rows:
        name = r["name"].replace(" ", "")
        size = max((float(x) for x in re.findall(r"\d+\.?\d*", str(r["dimension"]))), default=0)
        if r["vmag"] <= FAINT or name in NAMES:
            en, pt = NAMES.get(name, (name, name))
            out.append({"id": name, "en": en, "pt": pt, "kind": KINDS[r["object_type"].strip(" ?")], "ra": round(r["ra"], 2), "dec": round(r["dec"], 2), "size": size, "mag": round(r["vmag"], 1)})
    asked = " ".join(f'"{n}"@en' for n in SOUTH)
    query = f"SELECT ?i ?n ?ra ?dec WHERE {{ VALUES ?n {{ {asked} }} ?i rdfs:label ?n; wdt:P6257 ?ra; wdt:P6258 ?dec. }}"
    got = json.loads(fetch("south.json", f"{WIKIDATA}?{urllib.parse.urlencode({'query': query, 'format': 'json'})}"))["results"]["bindings"]
    for label, (en, pt, kind, size) in SOUTH.items():
        r = next(x for x in got if x["n"]["value"] == label)
        out.append({"id": r["i"]["value"].rsplit("/", 1)[-1], "en": en, "pt": pt, "kind": kind, "ra": round(float(r["ra"]["value"]), 2), "dec": round(float(r["dec"]["value"]), 2), "size": size})
    return out


def degrees(place: str) -> tuple[float, float] | None:
    m = re.match(r"\s*(\d+) (\d+) ([\d.]+)\s*([+\-−–])\s*(\d+) (\d+) ([\d.]+)", place)
    if not m:
        return None
    h, mi, s, sign, d, dm, ds = m.groups()
    dec = int(d) + int(dm) / 60 + float(ds.replace("..", ".")) / 3600
    return round(15 * (int(h) + int(mi) / 60 + float(s) / 3600), 3), round(dec if sign == "+" else -dec, 3)


def novae() -> tuple[list[dict], list[str]]:
    """The first name before its aliases, the place, the day it was found, and the brightest value written on the list. What cannot be read is told."""
    page = re.sub(r"<!--.*?-->", "", fetch("novae.html", NOVAE).decode("utf8", "replace"), flags=re.S)
    text = lambda x: " ".join(html.unescape(re.sub(r"<[^>]+>", " ", x)).split())
    out, lost = [], []
    for row in re.findall(r"<tr.*?>(.*?)</tr>", page, flags=re.S | re.I):
        cells = [text(x) for x in re.findall(r"<td.*?>(.*?)(?=<td|$)", row, flags=re.S | re.I)]
        if len(cells) < 5 or not cells[0]:
            continue
        at, day = degrees(cells[1]), re.match(r"(?:20)?(\d\d-\d\d-\d\d)", cells[2])  # one row has the year with two digits
        peaks = [float(x) for x in re.findall(r"(?<![\w.])(\d{1,2}(?:\.\d+)?)(?![\d.])(?! \(w1\))", cells[3])]  # w1 is infrared, which a phone does not see
        if not at or not day or not peaks:
            lost.append(cells[0][:40])
            continue
        name = re.match(r"(?:V\d+|[A-Z]{1,2}) [A-Z][A-Za-z]{2}\b|\S+(?: J\S+| \d{4}\w*)?", cells[0])[0]
        if min(peaks) <= NOVA_FAINT:
            out.append({"name": name, "ra": at[0], "dec": at[1], "day": "20" + day[1], "mag": min(peaks)})
    return out, lost


def supernovae() -> tuple[list[dict], str]:
    """Those that got brighter than the limit, and the day of the last one on the list. The catalog has no band for the brightness."""
    first = lambda r, k: (r.get(k) or [{}])[0].get("value", "")
    out, last = [], ""
    for r in json.loads(fetch("supernovae.json", SUPERNOVAE)):
        day, mag, ra, dec, kind = (first(r, k) for k in ("discoverdate", "maxappmag", "ra", "dec", "claimedtype"))
        if re.fullmatch(r"20\d\d/\d\d/\d\d", day) and kind.startswith("I"):
            last = max(last, day)
        if not (re.match(r"20[0-3]\d/", day) and day >= "2008" and mag and ra and dec and kind) or not 0 < float(mag) <= SUPERNOVA_FAINT or not kind.startswith("I") or len(day.split("/")) != 3:
            continue
        h, d = [float(x) for x in ra.split(":")], [float(x) for x in dec.lstrip("+-").split(":")]
        turn = lambda v: sum(x / 60**i for i, x in enumerate(v))
        out.append({"name": r["name"], "ra": round(15 * turn(h), 3), "dec": round(-turn(d) if dec.startswith("-") else turn(d), 3), "day": day.replace("/", "-"), "mag": float(mag), "type": kind})
    return sorted(out, key=lambda x: x["mag"]), last.replace("/", "-")


if __name__ == "__main__":
    found, lost = novae()
    super_, last = supernovae()
    things = {"read": READ, "clusters": clusters(), "novae": found, "supernovae": super_, "supernovae_until": last}
    (OUT / "things.json").write_text(json.dumps(things, ensure_ascii=False, separators=(",", ":")) + "\n", "utf8", newline="\n")
    print({k: len(v) for k, v in things.items() if isinstance(v, list)}, "supernovae until", last, "novae not read:", lost, (OUT / "things.json").stat().st_size)
