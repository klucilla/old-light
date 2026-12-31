"""Writes the two light lists behind "The sky of your city tonight": `site/src/today/cities.json` and `site/src/today/stars.json`.

    uv run --project modules/sky python -X utf8 modules/sky/city/make.py <ne_10m_populated_places.geojson>

Cities: name and place from Natural Earth 5.1.2 (public domain). Its time zones are not used: it gives Prague the zone of
Chicago. The zone comes from the IANA list, `zone.tab`: the one of the country, and where a country has several, the
choice is written below and must be one of that country.
Stars, names and figures: the files that the site already has, in `site/public/data/`. The brightness of the stars with a
name comes from the Yale Bright Star Catalogue (`bsc5p` at NASA's HEASARC), because the older one is off by up to 0.8 there,
and "the brightest point" hangs on it. Two stars that the eye sees as one count together: Alpha Centauri, Acrux, Castor.
"""
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

import tzdata

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "modules/sky"))
from sky.stars import TAP, apart, fetch, votable  # noqa: E402

SITE = ROOT / "site"
WORLD = """Lisbon|Porto|Madrid|Barcelona|Paris|London|Edinburgh|Dublin|Brussels|Amsterdam|Berlin|Munich|Vienna|Zürich|Rome|Milan|Athens
Prague|Warsaw|Budapest|Bucharest|Sofia|Belgrade|Copenhagen|Stockholm|Oslo|Tromsø|Helsinki|Reykjavik|Kyiv|Moscow|Saint Petersburg|Istanbul|Longyearbyen
Luanda|Maputo|Praia|Bissau|São Tomé|Malabo|Dili|Macau|Rabat|Algiers|Tunis|Cairo|Khartoum|Addis Ababa|Nairobi|Kampala|Dar es Salaam|Kinshasa|Lagos|Accra|Dakar|Abidjan
Cape Town|Johannesburg|Harare|Lusaka|Windhoek|Antananarivo|Port Louis
Jerusalem|Beirut|Amman|Baghdad|Tehran|Riyadh|Doha|Dubai|Kabul|Karachi|New Delhi|Mumbai|Kolkata|Dhaka|Kathmandu|Colombo|Tashkent|Almaty|Yangon|Bangkok|Hanoi
Ho Chi Minh City|Kuala Lumpur|Singapore|Jakarta|Manila|Beijing|Shanghai|Hong Kong|Taipei|Seoul|Tokyo|Osaka|Ulaanbaatar|Novosibirsk|Vladivostok
Perth|Darwin|Melbourne|Sydney|Brisbane|Auckland|Wellington|Suva|Papeete|Honolulu
Anchorage|Vancouver|Toronto|Montreal|Seattle|San Francisco|Los Angeles|Denver|Houston|Chicago|Miami|Washington, D.C.|New York|Boston|Nuuk
Mexico City|Monterrey|Havana|Santo Domingo|San Juan|Guatemala City|San Salvador|Managua|San José|Panama City
Bogotá|Medellín|Caracas|Quito|Guayaquil|Lima|Cusco|La Paz|Santa Cruz de la Sierra|Asunción|Santiago|Punta Arenas|Buenos Aires|Córdoba|Ushuaia|Montevideo|Georgetown|Paramaribo|Cayenne""".replace("\n", "|").split("|")
# Natural Earth writes the Portuguese of Portugal. These are the names that Brazil uses
BRAZILIAN = {"Amsterdam": "Amsterdã", "Copenhagen": "Copenhague", "Helsinki": "Helsinque", "Moscow": "Moscou", "Tehran": "Teerã", "New York": "Nova York", "Tunis": "Túnis",
             "Mumbai": "Mumbai", "Baghdad": "Bagdá", "Karachi": "Karachi", "Bangkok": "Bangkok", "Córdoba": "Córdoba", "Monterrey": "Monterrey", "Tashkent": "Tashkent",
             "Guayaquil": "Guayaquil", "Colombo": "Colombo", "Istanbul": "Istambul", "Macau": "Macau", "Zürich": "Zurique"}
ENGLISH = {"New York City": "New York", "Medellin": "Medellín", "Cuzco": "Cusco", "Zürich": "Zurich", "Washington": "Washington, D.C."}
US = {"Honolulu": "Pacific/Honolulu", "Anchorage": "America/Anchorage", "Denver": "America/Denver", "Houston": "America/Chicago", "Chicago": "America/Chicago",
      **{c: "America/Los_Angeles" for c in ("Seattle", "San Francisco", "Los Angeles")}, **{c: "America/New_York" for c in ("Miami", "Washington, D.C.", "New York", "Boston")}}
SEVERAL = {**US, "Lisbon": "Europe/Lisbon", "Porto": "Europe/Lisbon", "Madrid": "Europe/Madrid", "Barcelona": "Europe/Madrid", "Berlin": "Europe/Berlin", "Munich": "Europe/Berlin",
           "Kyiv": "Europe/Kiev", "Moscow": "Europe/Moscow", "Saint Petersburg": "Europe/Moscow", "Novosibirsk": "Asia/Novosibirsk", "Vladivostok": "Asia/Vladivostok",
           "Kinshasa": "Africa/Kinshasa", "Tashkent": "Asia/Tashkent", "Almaty": "Asia/Almaty", "Kuala Lumpur": "Asia/Kuala_Lumpur", "Jakarta": "Asia/Jakarta",
           "Beijing": "Asia/Shanghai", "Shanghai": "Asia/Shanghai", "Ulaanbaatar": "Asia/Ulaanbaatar", "Perth": "Australia/Perth", "Darwin": "Australia/Darwin",
           "Melbourne": "Australia/Melbourne", "Sydney": "Australia/Sydney", "Brisbane": "Australia/Brisbane", "Auckland": "Pacific/Auckland", "Wellington": "Pacific/Auckland",
           "Papeete": "Pacific/Tahiti", "Vancouver": "America/Vancouver", "Toronto": "America/Toronto", "Montreal": "America/Toronto", "Nuuk": "America/Godthab",
           "Mexico City": "America/Mexico_City", "Monterrey": "America/Monterrey", "Quito": "America/Guayaquil", "Guayaquil": "America/Guayaquil", "Santiago": "America/Santiago",
           "Punta Arenas": "America/Punta_Arenas", "Buenos Aires": "America/Argentina/Buenos_Aires", "Córdoba": "America/Argentina/Cordoba", "Ushuaia": "America/Argentina/Ushuaia",
           **{c: "America/Sao_Paulo" for c in ("São Paulo", "Rio de Janeiro", "Belo Horizonte", "Vitória", "Brasília", "Goiânia", "Curitiba", "Florianópolis", "Porto Alegre")},
           **{c: "America/Fortaleza" for c in ("Fortaleza", "Natal", "João Pessoa", "Teresina", "São Luís")}, "Recife": "America/Recife", "Maceió": "America/Maceio",
           "Aracaju": "America/Maceio", "Salvador": "America/Bahia", "Palmas": "America/Araguaina", "Belém": "America/Belem", "Macapá": "America/Belem", "Manaus": "America/Manaus",
           "Boa Vista": "America/Boa_Vista", "Porto Velho": "America/Porto_Velho", "Rio Branco": "America/Rio_Branco", "Cuiabá": "America/Cuiaba", "Campo Grande": "America/Campo_Grande"}
# The older name of the same zone, which old phones know too
SAME = {"Europe/Kiev": "Europe/Kyiv", "America/Godthab": "America/Nuuk"}
OLD = {"Asia/Yangon": "Asia/Rangoon"}
# The name that people use for the pair
CALLED = {"Toliman": "Alpha Centauri", "Rigil Kentaurus": "Alpha Centauri"}
# The figures that people know, or that help to find the way
FIGURES = "Ori Tau Gem CMa Leo Vir Lib Sco Sgr Cap Aqr Psc Ari Cnc Cru Cen Car Vel Eri Gru PsA Phe Pav TrA Cas UMa UMi Cyg Lyr Aql Peg And Per Aur Boo CrB Her Cet Crv Hya".split()


def cities(source: str) -> list:
    zones = defaultdict(list)
    for line in (Path(tzdata.__file__).parent / "zoneinfo/zone.tab").read_text(encoding="utf8").splitlines():
        if line and line[0] != "#":
            code, _, zone, *_ = line.split("\t")
            zones[code].append(zone)
    rows = [f["properties"] for f in json.loads(Path(source).read_text(encoding="utf8"))["features"]]
    brazil = [p["NAME_PT"] for p in rows if p["ISO_A2"] == "BR" and "capital" in p["FEATURECLA"] and p["NAME_PT"] not in ("Timon", "Salto del Guairá", "Niterói")]
    assert len(brazil) == 27 == len(set(brazil)), brazil
    out = []
    for name in brazil + WORLD:
        home = name in brazil
        p = max((p for p in rows if name in (p["NAME"], p["NAME_EN"], p["NAMEASCII"], p["NAME_PT"]) and (p["ISO_A2"] == "BR") == home), key=lambda p: p["POP_MAX"])
        of = zones[p["ISO_A2"]]
        zone = SEVERAL[name] if len(of) > 1 or name in SAME.values() or name in SEVERAL else of[0]
        assert SAME.get(zone, zone) in of or zone in of, (name, zone, of)
        en = name if home else ENGLISH.get(p["NAME_EN"], p["NAME_EN"])
        pt = name if home else BRAZILIAN.get(name, p["NAME_PT"])
        # a tenth of a degree is 11 km: enough for the sky, and it is a city, not an address
        out.append([OLD.get(zone, zone), round(p["LATITUDE"], 1), round(p["LONGITUDE"], 1), en, pt])
    assert len({r[3] for r in out}) == len(out)
    return out


def stars() -> dict:
    yale = [(r["ra"], r["dec"], r["vmag"]) for r in votable(fetch("bsc.xml", TAP, {"REQUEST": "doQuery", "LANG": "ADQL", "QUERY": "SELECT hr,name,ra,dec,vmag FROM bsc5p WHERE vmag<3.5"}))]

    def bright(ra: float, dec: float, old: float) -> float:
        near = [m for a, d, m in yale if apart((a, d), (ra, dec)) < 120]
        new = round(-2.5 * math.log10(sum(10 ** (-0.4 * m) for m in near)), 1) + 0.0 if near else old
        assert near and abs(new - old) < 1, (ra, dec, old, near)
        return new

    data = SITE / "public/data"
    raw = (data / "sky/stars.bin").read_bytes()
    n = struct.unpack_from("<I", raw)[0]
    three = lambda o: int.from_bytes(raw[o:o + 3], "little") / 2**24
    names = dict(json.loads((data / "sky/names.json").read_text(encoding="utf8")))
    figures = json.loads((data / "adopt/sky.json").read_text(encoding="utf8"))
    called = json.loads((SITE / "src/scenes/sky/constellations.json").read_text(encoding="utf8"))
    out = []
    for i in range(n):
        mag, ra, dec = raw[4 + 6 * n + i] / 20 - 2, three(4 + 3 * i) * 360, three(4 + 3 * n + 3 * i) * 180 - 90
        if mag <= 4.3:
            named = mag < 1.7 and i in names
            out.append([round(ra, 1), round(dec, 1), bright(ra, dec, mag) if named else round(mag, 1)] + ([CALLED.get(names[i], names[i])] if named else []))
    return {"from": figures["from"], "licence": figures["licence"], "stars": out, "figures": [{"name": called[k], "lines": figures["lines"][k]} for k in FIGURES]}


if __name__ == "__main__":
    for name, value in (("cities", cities(sys.argv[1])), ("stars", stars())):
        file = SITE / f"src/today/{name}.json"
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        file.write_text((text.replace("],[", "],\n[") if name == "cities" else text) + "\n", encoding="utf8", newline="\n")
        print(file.name, len(value) if name == "cities" else len(value["stars"]), f"{file.stat().st_size / 1000:.1f} kB")
