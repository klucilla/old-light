"""The daily story of Mars: the place seen from orbit before the robot, one photo of the landing, and what it sees now.

    python -m worlds.daily --day 2026-12-29 --state <what we kept> --out <empty folder>

Ends with 0 when there is a story, 3 when everything worked but there is no new photo worth showing, and 1 when
something failed. The contract is in docs/daily.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from worlds import arrival, photo, picture, place, words

LIST = "https://mars.nasa.gov/rss/api/?feed=raw_images&category=mars2020&feedtype=json&ver=1.2&num=100"
PATH = "https://mars.nasa.gov/mmgis-maps/M20/Layers/json/M20_waypoints.json"
LAST = PATH.replace(".json", "_current.json")  # only the place where it is now
LANDING = dt.datetime(2021, 2, 18, 20, 44, tzinfo=dt.UTC)
SOL = 88775.244  # seconds
BACK, SOLS, MOST, OLD = 9, 3, 24, 30  # sols asked, sols judged, photos judged, days a photo is still "now"
WIDTHS = (1200, 600, 2400)  # metres of ground in the photo from orbit: nearer and farther while the robot stays
NOTHING_NEW = 3


class Nothing(Exception):
    """No new photo worth showing, in one sentence."""


def path() -> dict[tuple[int, int], dict]:
    """Every point where the robot stopped, by the two counters that each photo also carries."""
    try:
        body = json.loads(picture.get(PATH))
    except (OSError, ValueError):
        body = json.loads(picture.get(LAST))  # shorter, and enough for a photo of today
    points = [f["properties"] for f in body["features"]]
    return {(int(p["site"]), int(p["drive"])): p for p in points}


def listed(day: dt.datetime) -> list[dict]:
    """The raw photos of the last sols, from the two cameras."""
    last = int((day - LANDING).total_seconds() // SOL) + 1
    found: dict[str, dict] = {}
    for camera in ("NAVCAM_LEFT", "MCZ_LEFT"):
        for page in range(12):
            url = f"{LIST}&page={page}&order=sol+desc&search={camera}&condition_2={last - BACK}:sol:gte&condition_3={last}:sol:lte"
            some = json.loads(picture.get(url))["images"]
            found |= {i["imageid"]: i for i in some}
            if len(some) < 100:
                break
    return list(found.values())


def fresh(photos: list[dict], stops: dict, day: dt.datetime, since: str) -> list[dict]:
    """New since the last story, able to be a landscape, taken where the map knows. The last three sols, 24 photos."""
    until = f"{day:%Y-%m-%dT%H:%M:%SZ}"
    some = [
        i
        for i in photos
        if since <= i["date_received"] < until and photo.camera(i) and (int(i["site"]), int(i["drive"])) in stops
    ]
    if not some:
        return []
    top = max(int(i["sol"]) for i in some)
    once: dict[str, dict] = {}
    for i in sorted((i for i in some if int(i["sol"]) > top - SOLS), key=lambda i: i["imageid"]):
        once.setdefault(i["imageid"].rsplit("_", 1)[0][:23], i)  # the same shot can come twice
    some = sorted(once.values(), key=lambda i: (float(i["extended"]["sclk"]), i["imageid"]))
    return [some[k * len(some) // MOST] for k in range(MOST)] if len(some) > MOST else some


def judged(some: list[dict]) -> list[tuple[float, dict, dict]]:
    """The photos that pass the rule, best first."""

    def one(i: dict) -> tuple[float, dict, dict]:
        small = cv2.imdecode(np.frombuffer(picture.get(i["image_files"]["medium"]), np.uint8), cv2.IMREAD_COLOR)
        kind = photo.camera(i)
        m = photo.measure(small, kind)
        return photo.score(m, kind), i, m

    with ThreadPoolExecutor(2) as two:  # never more than two connections
        all_ = list(two.map(one, some))
    return sorted((x for x in all_ if x[0] >= photo.GOOD), key=lambda x: (-x[0], x[1]["imageid"]))


def view(item: dict, sky: float) -> bytes:
    """The chosen photo in full size, in colour, without the edges."""
    kind = photo.camera(item)
    full = cv2.imdecode(np.frombuffer(picture.get(item["image_files"]["full_res"]), np.uint8), cv2.IMREAD_UNCHANGED)
    full = photo.colour(full[..., :3] if full.ndim == 3 else full)
    full = picture.balance(photo.frame(full, kind), item["imageid"])
    return picture.webp(picture.lift(picture.cut(full, 0.5, 1.0 if sky > 0.3 else 0.0)))


def taken(item: dict) -> str:
    return item["date_taken_utc"][:10]


def tell(item: dict, m: dict, stops: dict, told: list[dict], among: int, out: Path, wide: float | None = None) -> tuple[dict, dict]:
    """Writes the three photos and gives the story and what to remember of it."""
    stop = stops[int(item["site"]), int(item["drive"])]
    n = len(told)
    side, angle = place.look(item)

    def seen(old: list[dict], wide: float) -> dict | None:
        if not old:
            raise ValueError("the list has no photo of this place before the landing")
        turn = (n + n // 3) % len(old)  # another photo, and another distance, each time
        return place.before(stop["lon"], stop["lat"], old[turn:] + old[:turn], wide, side, angle)

    wide = wide or WIDTHS[n % len(WIDTHS)]
    try:
        ground = seen(place.listed(stop["lon"], stop["lat"], arrival.LANDED), wide)
    except (OSError, ValueError, KeyError, zlib.error) as e:
        print(f"the photos from orbit did not come ({type(e).__name__}: {e}), so we use the copies we keep")
        ground = seen(place.copies(), max(wide, 1200))
    if not ground:
        raise Nothing("there is a new photo, but no photo from orbit fits the map where the robot is now")
    chapters = arrival.chapters()
    chapter = chapters[n % len(chapters)]
    kind = photo.camera(item)
    f = {
        "old": ground["date"], "new": taken(item), "wide": ground["wide"], "orbit_kind": ground["kind"], "camera": kind,
        "km": stop["dist_total_m"] / 1000, "moved": stop["dist_total_m"] - told[-1]["driven"] if told else 0,
        "parked": int(item["sol"]) - int(stop["sol"]), "sky": m["sky"] >= 0.06, "clock": item["date_taken_mars"].split("M")[1],
        "side": side, "off": ground["off"], "chapter": n % len(chapters) + 1, "chapters": len(chapters), "among": among,
    }  # fmt: skip
    (out / "before.webp").write_bytes(picture.webp(ground["picture"]))
    shutil.copyfile(arrival.HERE / chapter["file"], out / "after.webp")
    (out / "now.webp").write_bytes(view(item, m["sky"]))
    story = {
        "label": "story",
        "cover": "now",  # the question is about this one
        "photos": [
            {
                "when": "before", "file": "before.webp", "date": ground["date"],
                "phrase": words.before(n, int(ground["date"][:4]), ground["wide"]),
                "alt": words.both("The ground of Mars seen from orbit, with a small ring and a beam of light", "O chão de Marte visto da órbita, com um pequeno anel e um feixe de luz"),
                "source": {"name": "HiRISE, USGS Astrogeology", "url": ground["url"], "credit": place.CREDIT},
            },
            {
                "when": "after", "file": "after.webp", "date": arrival.LANDED, "phrase": chapter["phrase"], "alt": chapter["alt"],
                "source": {"name": "Mars 2020 raw images", "url": page(chapter["name"]), "credit": chapter["credit"]},
            },
            {
                "when": "now", "file": "now.webp", "date": f["new"], "phrase": words.now(n, f),
                "alt": words.both("The ground of Mars seen by the robot, with a horizon", "O chão de Marte visto pelo robô, com horizonte")
                if f["sky"] else words.both("Stones on the ground of Mars, seen by the robot", "Pedras no chão de Marte, vistas pelo robô"),
                "source": {"name": "Mars 2020 raw images", "url": page(item["imageid"]), "credit": item["credit"]},
            },
        ],
        "question": words.question(n, f),
        "how": words.how(f),
    }  # fmt: skip
    kept = {
        "photo": item["imageid"], "sol": int(item["sol"]), "site": int(item["site"]), "drive": int(item["drive"]),
        "driven": round(stop["dist_total_m"], 1), "orbit": ground["id"], "wide": ground["wide"], "chapter": chapter["file"],
    }  # fmt: skip
    return story, kept


def page(name: str) -> str:
    return f"https://mars.nasa.gov/mars2020/multimedia/raw-images/{name}"


def run(day: str, state: Path, out: Path) -> str:
    start = dt.datetime.fromisoformat(day).replace(tzinfo=dt.UTC)  # what came before this day began: the same all day long
    file = state / "told.json"
    told = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else []
    told = [t for t in told if t["day"] < day]
    stops = path()
    since = told[-1]["day"] if told else f"{start - dt.timedelta(days=OLD):%Y-%m-%d}"
    some = fresh(listed(start), stops, start, since)
    if not some:
        raise Nothing("no new landscape photo from the robot since the last story")
    best = judged(some)
    if not best:
        raise Nothing(f"none of the {len(some)} new photos is worth showing")
    value, item, m = best[0]
    if (start.date() - dt.date.fromisoformat(taken(item))).days > OLD:
        raise Nothing("the newest good photo is more than a month old")
    out.mkdir(parents=True, exist_ok=True)
    story, kept = tell(item, m, stops, told, len(some), out)
    (out / "story.json").write_text(json.dumps({"day": day} | story, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    state.mkdir(parents=True, exist_ok=True)
    told.append({"day": day} | kept)
    file.write_text(json.dumps(told, indent=1) + "\n", encoding="utf-8", newline="\n")
    return f"a story of sol {kept['sol']}, score {value:.2f}, among {len(some)} photos"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--day", required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    try:
        print(run(a.day, a.state, a.out))
        return 0
    except Nothing as e:
        print(e)
        return NOTHING_NEW
    except Exception as e:  # noqa: BLE001 the robot reads the last line
        print(f"{type(e).__name__}: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
