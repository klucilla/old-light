"""The second rule of the daily search, and its two tests. The rule is in hunts/daily-pairs-2.md.

    uv run python -m worlds.second same            the number of this file on leads already seen: the same as in hunts/daily-words.csv?
    uv run python -m worlds.second develop         does the test of the craters run? On 3 craters used to build the program
    uv run python -m worlds.second practice        40 strips that nobody had opened
    uv run python -m worlds.second craters         the 22 published craters of the first rule, now with the new cut

Nothing of the first rule changed: a lead here is a lead there whose middle also stands out from the ground around it.
Each test goes on from where it stopped, and erases the photos of a strip once it is searched.
"""

from __future__ import annotations

import json
import sys
from urllib.error import HTTPError

from . import close, known, sources, third, trial
from . import pair_search as search
from .pairs import HERE, Pair, lookup, place

STRIPS = 40  # the first ones of hunts/daily-pairs.csv, in the order of the draw
STANDS = 20.0  # times that the change of the middle has to be larger than the usual change of the ground around it


def middle(before: str, after: str, e: dict) -> float | None:
    """How many times the change in the 5 m around the lead is larger than the usual one. None when it cannot be measured."""
    sources.PARTS, third.SIZES = 2, close.SIZES  # never more than two connections
    spot, files = e | {"before_img": before, "after_img": after}, []
    try:
        a, b = (third.views(lookup(n), lookup(after), spot, files) for n in (before, after))
        return round(close.rings(a[0], b[0])[0][1], 1)
    except ValueError as why:
        print("cannot measure the middle:", why, flush=True)
        return None
    finally:
        for f in files:
            f.path.unlink(missing_ok=True)


def stands(times: float | None) -> bool:
    return times is not None and abs(times) >= STANDS


def same() -> None:
    for r in trial.rows("daily-words"):
        spot = next(q for q in trial.rows(f"daily-{r['set']}-leads") if q["event"] == r["event"])
        print(r["set"], r["event"], r["word"], "written", r["middle_noise"], "now", middle(*r["pair"].split("-"), spot), flush=True)


def practice() -> None:
    keep = HERE / "cache" / "daily-second.json"
    done = json.loads(keep.read_text()) if keep.exists() else {}
    for n, r in enumerate(trial.rows("daily-pairs")[:STRIPS], 1):
        if str(n) in done:
            continue
        try:
            told = search.compare(r["before_img"], r["after_img"])
        except (HTTPError, LookupError) as why:
            if isinstance(why, HTTPError) and why.code != 404:
                raise  # the archive is out: nothing was searched, and this strip runs again later
            print("not in the archive:", why, flush=True)
            told = {"pair": f"{r['before_img']}-{r['after_img']}", "dates": [r["before"], r["after"]], "km2": 0, "refused": 0, "events": [], "leads": []}
        for e in told["leads"]:
            e["middle"] = middle(r["before_img"], r["after_img"], e)
        done[str(n)] = told
        keep.write_text(json.dumps(done))
        print(n, told["pair"], told["km2"], "km2,", len(told["leads"]), "leads of the first rule, middle", [e["middle"] for e in told["leads"]], flush=True)
    trial.write("checked-daily-second", ["strip", "pair", "before", "after", "km2", "pieces_refused", "events", "leads_first_rule", "leads"],
                [[n, t["pair"], *t["dates"], t["km2"], t["refused"], len(t["events"]), len(t["leads"]), sum(stands(e["middle"]) for e in t["leads"])] for n, t in done.items()])  # fmt: skip
    leads = [[f"{n}-{k}", t["pair"], e["lat"], e["lon"], e["column"], e["line"], round(e["score"], 1), round(e["halo"], 1), e["light"], e["middle"], stands(e["middle"])] for n, t in done.items() for k, e in enumerate(t["leads"], 1)]
    trial.write("daily-second-leads", ["event", "pair", "lat", "lon", "column", "line", "score", "halo", "light", "middle_noise", "lead"], leads)
    print(f"{sum(q[-1] for q in leads)} leads, {len(leads)} by the first rule, in {sum(t['km2'] for t in done.values()):.0f} km2 of {len(done)} strips")


def first_test() -> list[dict]:
    names = {(r["before_img"], r["after_img"]) for r in trial.rows("checked-daily-craters")}
    return [r for r in known.plan()["closed"] if (r["before_img"], r["after_img"]) in names]


def craters(which: list[dict], table: str = "") -> None:
    """The craters of the first test, with the new cut. A lead near the published place counts."""
    body = []
    for r in which:
        pair = Pair(lookup(r["before_img"]), lookup(r["after_img"]))
        files = pair.strips([tuple(r["piece"])])
        for strip in files:
            strip.download()
        out = known.check(r)
        for strip in files:
            strip.path.unlink()
        near = [c | dict(zip(("lon", "lat"), place(pair, c), strict=True)) for c in out.get("changes", []) if search.is_lead(c) and c["away_m"] <= known.NEAR]
        times = [middle(r["before_img"], r["after_img"], c) for c in near]
        body.append([r["before_img"], r["after_img"], r["diam_m"], bool(near), " ".join(map(str, times)), any(map(stands, times))])
        print(*body[-1], flush=True)
    if table:
        trial.write(table, ["before_img", "after_img", "diam_m", "lead_first_rule", "middle_noise", "lead"], body)
    print(f"{sum(b[-1] for b in body)} of {len(body)} craters")


if __name__ == "__main__":
    {"same": same, "practice": practice, "craters": lambda: craters(first_test(), "checked-daily-second-craters"), "develop": lambda: craters(known.plan()["develop"])}[sys.argv[1]]()
