"""The night that opened today: where ZTF pointed 60 days ago, in the order of its photos, and the supernovas that nobody had noticed yet.

    night.py --day 2026-12-28 --out <folder> [--now 2026-12-28T14:30]

ZTF opens each photo to the public 60 days after it was taken, at the same clock time. After 14:00 UTC the whole night is open.
It writes `night.json`, or stops with 3 when there is nothing newer to tell. Only facts from lists: no photo is opened here, and
the page says so. Where the camera is named, it is in `Camera`, so that another public survey can take the place of ZTF.
"""
import argparse
import csv
import datetime as dt
import io
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AGENT = "OldLight/1.0 (+https://oldlight.refute.science)"
NOTHING_NEW = 3
WHOLE = 14  # hour, UTC: the last photo of a night at Palomar has opened
BACK = 6  # nights: how far to go back when the dome stayed shut
WAIT = 60  # days between the photo and its opening
EDGE = 122.0  # degrees from the north pole to the edge of the map. Palomar sees down to 31 south
QUADRANT = 0.86 / 2  # degrees: half of the side of one piece of the camera
EPOCH = dt.datetime(1858, 11, 17, tzinfo=dt.UTC)


def get(url: str, params: dict | list | None = None) -> bytes:
    if params:
        url += "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    for turn in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
                return r.read(40_000_000)
        except (urllib.error.URLError, TimeoutError):
            if turn == 2:
                raise
            time.sleep(20 * (turn + 1))
    raise AssertionError


class Camera:
    """ZTF, through IRSA. What another survey has to answer to take its place: the photos of one night, piece by piece."""

    name = "ZTF"

    @staticmethod
    def photos(night: dt.date) -> list[dict]:
        """Every piece of every public photo of the night: `photo`, `field`, `at` (MJD), `ra`, `dec`, in degrees."""
        first = (dt.datetime(night.year, night.month, night.day, tzinfo=dt.UTC) - EPOCH).days + 2400000.5
        text = get("https://irsa.ipac.caltech.edu/TAP/sync", {
            "FORMAT": "csv",
            "QUERY": f"select expid, field, obsjd, ra, dec from ztf.ztf_current_meta_sci where ipac_gid = 1 and obsjd >= {first} and obsjd < {first + 0.65}",
        }).decode()
        if not text.startswith("expid"):
            raise ValueError(f"IRSA answered: {text[:120]}")
        return [{"photo": r["expid"], "field": r["field"], "at": float(r["obsjd"]) - 2400000.5, "ra": float(r["ra"]), "dec": float(r["dec"])} for r in csv.DictReader(io.StringIO(text))]


def supernovas(night: dt.date) -> list[dict]:
    """The supernovas of the Bright Transient Survey with a peak from that night on."""
    text = get("https://sites.astro.caltech.edu/ztf/bts/explorer.php", {"f": "s", "subsample": "sn", "classstring": "", "startpeakdate": f"{night:%Y-%m-%d}", "format": "csv"}).decode().strip()
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or "IAUID" not in rows[0]:
        raise ValueError(f"the Bright Transient Survey answered: {text[:120]}")
    out = []
    for r in rows:
        h, m, s = map(float, r["RA"].split(":"))
        d, dm, ds = r["Dec"].split(":")
        dec = (abs(float(d)) + float(dm) / 60 + float(ds) / 3600) * (-1 if d.startswith("-") else 1)
        out.append({"name": r["IAUID"], "ztf": r["ZTFID"], "ra": (h + m / 60 + s / 3600) * 15, "dec": dec, "type": r["type"]})
    return out


def first_alerts(names: list[str]) -> dict[str, float]:
    """When ZTF first sent an alert about each one, in MJD, from ALeRCE."""
    out = {}
    for i in range(0, len(names), 50):
        part = names[i:i + 50]
        answer = json.loads(get("https://api.alerce.online/ztf/v1/objects", [*(("oid", n) for n in part), ("page_size", 100), ("count", "false")]))
        out |= {o["oid"]: o["firstmjd"] for o in answer["items"]}
    return out


# ---------------------------------------------------------------- geometry

def on_map(ra: float, dec: float) -> tuple[float, float]:
    """A place on the round map of the site: the north pole in the middle, equal areas, the edge at 1. The same as sky.webp."""
    r = math.sin(math.radians((90 - dec) / 2)) / math.sin(math.radians(EDGE / 2))
    a = math.radians(ra)
    return round(r * math.sin(a), 4), round(-r * math.cos(a), 4)


def flat(ra: float, dec: float, ra0: float, dec0: float) -> tuple[float, float] | None:
    """Degrees to the east and to the north of (ra0, dec0), on a flat photo. None behind the camera."""
    a, d, d0 = math.radians(ra - ra0), math.radians(dec), math.radians(dec0)
    z = math.sin(d) * math.sin(d0) + math.cos(d) * math.cos(d0) * math.cos(a)
    if z <= 0.2:
        return None
    return math.degrees(math.cos(d) * math.sin(a) / z), math.degrees((math.sin(d) * math.cos(d0) - math.cos(d) * math.sin(d0) * math.cos(a)) / z)


def curved(x: float, y: float, ra0: float, dec0: float) -> tuple[float, float]:
    """The way back from `flat`."""
    x, y, d0 = math.radians(x), math.radians(y), math.radians(dec0)
    z = math.cos(d0) - y * math.sin(d0)
    return (ra0 + math.degrees(math.atan2(x, z))) % 360, math.degrees(math.atan2(math.sin(d0) + y * math.cos(d0), math.hypot(x, z)))


def middle(pieces: list[dict]) -> tuple[float, float]:
    x = sum(math.cos(math.radians(p["dec"])) * math.cos(math.radians(p["ra"])) for p in pieces)
    y = sum(math.cos(math.radians(p["dec"])) * math.sin(math.radians(p["ra"])) for p in pieces)
    z = sum(math.sin(math.radians(p["dec"])) for p in pieces)
    return math.degrees(math.atan2(y, x)) % 360, math.degrees(math.atan2(z, math.hypot(x, y)))


def window(pieces: list[dict]) -> list[tuple[float, float]]:
    """The four corners of one photo on the map, from the pieces that are public."""
    ra0, dec0 = middle(pieces)
    at = [flat(p["ra"], p["dec"], ra0, dec0) for p in pieces]
    west, east = min(x for x, _ in at) - QUADRANT, max(x for x, _ in at) + QUADRANT
    south, north = min(y for _, y in at) - QUADRANT, max(y for _, y in at) + QUADRANT
    return [on_map(*curved(x, y, ra0, dec0)) for x, y in ((west, south), (east, south), (east, north), (west, north))]


def photographed(pieces: list[dict], ra: float, dec: float) -> bool:
    """Is this place inside one of the pieces? Not in the gaps between them."""
    for p in pieces:
        if abs(p["dec"] - dec) < 1:
            at = flat(ra, dec, p["ra"], p["dec"])
            if at and max(map(abs, at)) <= QUADRANT:
                return True
    return False


# ---------------------------------------------------------------- the story of the night

def tell(night: dt.date, pieces: list[dict], known: list[dict], alerts: dict[str, float]) -> dict:
    fields, photos = {}, {}
    for p in pieces:
        fields.setdefault(p["field"], []).append(p)
        photos.setdefault(p["photo"], p)
    order = {f: i for i, f in enumerate(fields)}
    start = (dt.datetime(night.year, night.month, night.day, tzinfo=dt.UTC) - EPOCH).days
    end = max(p["at"] for p in pieces)
    later = [s for s in known if alerts.get(s["ztf"], 0) > end and photographed(pieces, s["ra"], s["dec"])]
    later.sort(key=lambda s: alerts[s["ztf"]])
    return {
        "night": f"{night:%Y-%m-%d}",
        "camera": Camera.name,
        "photos": len(photos),
        "windows": [window(ps) for ps in fields.values()],
        # minutes after midnight, UTC, and which window
        "shots": [[round((p["at"] - start) * 1440), order[p["field"]]] for p in sorted(photos.values(), key=lambda p: p["at"])],
        "later": [{"name": s["name"], "type": s["type"], "at": on_map(s["ra"], s["dec"]), "days": math.ceil(alerts[s["ztf"]] - end)} for s in later],
    }


def newest(now: dt.datetime) -> dt.date:
    """The last night that is open from the first photo to the last."""
    return now.date() - dt.timedelta(days=WAIT + (now.hour < WHOLE))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--day", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--state", type=Path, default=Path("nothing"))
    parser.add_argument("--now", type=lambda t: dt.datetime.fromisoformat(t).replace(tzinfo=dt.UTC), default=dt.datetime.now(dt.UTC))
    a = parser.parse_args()
    told = a.state / "last.txt"
    before = told.read_text(encoding="utf-8").strip() if told.is_file() else ""
    top = newest(a.now)
    for back in range(BACK):
        night = top - dt.timedelta(days=back)
        if f"{night:%Y-%m-%d}" <= before:
            break
        pieces = Camera.photos(night)
        if not pieces:
            print(f"{night}: the dome stayed shut, or nothing is public")
            continue
        known = supernovas(night)
        inside = [s for s in known if photographed(pieces, s["ra"], s["dec"])]
        story = tell(night, pieces, inside, first_alerts([s["ztf"] for s in inside]))
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "night.json").write_text(json.dumps(story, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
        a.state.mkdir(parents=True, exist_ok=True)
        told.write_text(f"{night:%Y-%m-%d}\n", encoding="utf-8", newline="\n")
        print(f"night of {night}: {story['photos']} photos, {len(story['windows'])} windows, {len(inside)} supernovas inside, {len(story['later'])} noticed only later")
        return 0
    print(f"nothing newer than {before or 'nothing'}")
    return NOTHING_NEW


if __name__ == "__main__":
    sys.exit(main())
