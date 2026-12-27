"""Asks every public archive that speaks ObsTAP the same question, and keeps three answers apart: yes, no, no answer.

    uv run python -m witness.archives

An archive that fails, or that can't compare positions, has not said no. Its line says `no answer`.
Swift/BAT and similar detectors see half the sky at once but make no picture of the spot, so only images count.
"""
import json
import os
import warnings
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import UTC, datetime
from pathlib import Path

import pyvo
import requests

from witness import key

OUT = Path(__file__).parents[1] / "archives.json"
PATIENCE = 75  # seconds for the whole sweep
LARGE = {  # archives that matter and are not always in the registry's list
    "https://irsa.ipac.caltech.edu/TAP": "IRSA",
    "https://mast.stsci.edu/vo-tap/api/v0.1/caom": "MAST",
    "https://heasarc.gsfc.nasa.gov/xamin/vo/tap": "HEASARC",
}
WHEN = f"t_max > {key.FIRST_LIGHT} AND t_min < {key.ANNOUNCED} AND dataproduct_type = 'image'"
BY_SHAPE = f"SELECT TOP 50 obs_collection, t_min, t_max FROM ivoa.obscore WHERE {WHEN} AND CONTAINS(POINT('ICRS', {key.RA}, {key.DEC}), s_region) = 1"
# For archives that can't compare shapes: images whose centre is close enough for their own field of view
BY_CENTRE = f"SELECT TOP 50 obs_collection, t_min, t_max FROM ivoa.obscore WHERE {WHEN} AND CONTAINS(POINT('ICRS', s_ra, s_dec), CIRCLE('ICRS', {key.RA}, {key.DEC}, 0.5)) = 1"
CADC = (  # its ObsTAP view takes minutes, its own table takes seconds
    "SELECT o.collection, p.time_bounds_lower, p.time_bounds_upper FROM caom2.Plane AS p JOIN caom2.Observation AS o ON p.obsID = o.obsID "
    f"WHERE p.time_bounds_upper > {key.FIRST_LIGHT} AND p.time_bounds_lower BETWEEN {key.FIRST_LIGHT - 1} AND {key.ANNOUNCED} "
    f"AND p.dataProductType = 'image' AND INTERSECTS(CIRCLE('ICRS', {key.RA}, {key.DEC}, 0.001), p.position_bounds) = 1"
)


def tap(name: str, url: str) -> dict:
    trouble = ""
    for query in [CADC] if "argus" in url else [BY_SHAPE, BY_CENTRE]:
        try:
            session = requests.Session()
            session.headers["User-Agent"] = "Mozilla/5.0 (research script)"
            get = session.request
            session.request = lambda *a, **k: get(*a, **{"timeout": 60, **k})
            rows = pyvo.dal.TAPService(url, session=session).run_sync(query).to_table()
            # Combined products can span years. They say nothing about one night
            rows = [r for r in rows if float(r[2]) - float(r[1]) < 1]
            return {"name": name, "url": url, "answer": "yes" if rows else "no", "images": len(rows)}
        except Exception as error:  # every archive fails in its own way
            trouble = " ".join(str(error).split())[:140]
    return {"name": name, "url": url, "answer": "no answer", "why": trouble}


def las_cumbres() -> dict:
    url = "https://archive-api.lco.global/frames/"
    ask = {"covers": f"POINT({key.RA} {key.DEC})", "start": "2023-05-18T17:50:00", "end": "2023-05-19T17:27:15"}
    n = requests.get(url, ask, timeout=60).json()["count"]
    return {"name": "Las Cumbres Observatory", "url": url, "answer": "yes" if n else "no", "images": n}


def noirlab() -> dict:
    url = "https://astroarchive.noirlab.edu/api/adv_search/find/"
    ask = {"outfields": ["instrument"], "search": [["ra_center", 209.2, 212.6], ["dec_center", 53.3, 55.3], ["dateobs_center", "2023-05-18T17:50:00", "2023-05-19T17:27:15"]]}
    n = len(requests.post(url, json=ask, timeout=60).json()) - 1
    return {"name": "NOIRLab Astro Data Archive", "url": url, "answer": "yes" if n else "no", "images": n}


def main() -> None:
    warnings.filterwarnings("ignore")
    services = dict(LARGE)
    for r in pyvo.registry.search(datamodel="obscore"):
        services.setdefault(r.get_interface(service_type="tap").access_url, r.res_title)
    pool = ThreadPoolExecutor(16)
    asked = {pool.submit(tap, name, url): (name, url) for url, name in services.items()}
    asked |= {pool.submit(f): (n, u) for f, n, u in ((las_cumbres, "Las Cumbres Observatory", ""), (noirlab, "NOIRLab Astro Data Archive", ""))}
    done, _ = wait(asked, timeout=PATIENCE)
    answers = []
    for job, (name, url) in asked.items():
        ok = job in done and not job.exception()
        answers.append(job.result() if ok else {"name": name, "url": url, "answer": "no answer", "why": "too slow" if job not in done else str(job.exception())[:140]})
    answers.sort(key=lambda a: (["yes", "no", "no answer"].index(a["answer"]), a["name"].lower()))
    OUT.write_text(json.dumps({"asked": datetime.now(UTC).strftime("%Y-%m-%d"), "from_mjd": key.FIRST_LIGHT, "to_mjd": key.ANNOUNCED, "archives": answers}, indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
    print(dict(Counter(a["answer"] for a in answers)), [a for a in answers if a["answer"] == "yes"])
    os._exit(0)  # does not wait for the slow ones


if __name__ == "__main__":
    main()
