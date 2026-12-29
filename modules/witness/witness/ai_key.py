"""Known signals of hunts 1 and 3, written like the leads of witness/daily.py, to see whether the check by AI tells them apart.

    uv run python -X utf8 -m witness.ai_key      # writes hunts/ai-key.json, from the tables of hunts/ and without the internet

The AI may see only `lead`, `again` and `rule`. The rest of a case is the answer.

- **Who can be drawn:** a night of one place that passes step 1 of the rule of every day, from the day before the first ZTF alert to 30 days
  before it, with 3 usable photos or more of the same place a year before. "Real": hunt 1 or 3 found the light in what another team published, and
  the night also passes step 2, as every real lead does. "Not real": hunt 1 or 3 wrote that the light is not the star. None of these passes step 2. The candidates of this project and what is not settled stay out.
- **How it is drawn:** by the seed. One night for each star, because two nights of one place are the same question twice.
- **Step 1 and not the whole rule:** no known false signal passes step 2, so `passes`, `answer` and `why` would give the answer away. They
  are not in `again`, and `proof` says what the rule does. For the same reason `signal` is the one of step 1, before the year before is taken into account.
- What the tables do not have: the photos taken after the first record in the TNS, and the end of the night for the whole sky. So the days are counted from the last photo of the place.
"""
import json
import random
import re
from collections import defaultdict

from witness import daily, hunt, hunt3

OUT = hunt.HOME / "hunts" / "ai-key.json"
SEED, EACH = 20261229, 2
LIMIT = "None of the not real cases passes step 2 of the rule, so none of them would have reached the AI as a lead. The real ones pass steps 1 and 2. This key does not say how the AI does with a false lead that passes the whole rule: we know none."
FIRST = {  # MJD of the first alert of each star, `firstmjd` in ALeRCE, as hunts 1 and 3 read it
    "2019uat": 58792.51755, "2019yvr": 58850.5211, "2020aatb": 59176.372, "2020uxz": 59129.26552, "2021ass": 59232.1453, "2021gmj": 59293.24211, "2023fyq": 60051.31897,
    "2023wcr": 60249.49073, "2024abfl": 60635.24664, "2024iss": 60443.3035, "2024muv": 60487.22755, "2025fpz": 60756.24118}
HUNTS = "https://github.com/klucilla/old-light/blob/main/modules/witness/hunts/"
NOT_THE_STAR = {
    "2019yvr": ("Hunt 1: the photo shows no star. The light came from a zero level made of three bad photos.", HUNTS + "nearby-supernovas.md"),
    "2024muv": ("Hunt 1: the bright core of the galaxy does not subtract well there, and leaves a white and a black mark, already a year before the star.", HUNTS + "nearby-supernovas.md"),
    "2025fpz": ("Hunt 3, by eye: the core of the galaxy does not subtract well, and leaves the same white and black marks in older photos.", HUNTS + "nearby-supernovas-2.md")}


def published() -> dict[str, tuple[str, str]]:
    """The stars whose early light another team had already published, with who and where."""
    rows = [r for n in ("nearby-supernovas-known.csv", "nearby-supernovas-2-known.csv") for r in hunt.read(hunt.HOME / "hunts" / n)]
    return {r["name"]: (r["where"].rstrip(".") + ".", re.search(r"https://[^\s,]+", r["where"])[0]) for r in rows if r["standing"] == "already known"}


def nights() -> dict[str, dict]:
    """Every night that can be drawn, by the name that the lead would have."""
    objects = {s["name"]: s["ztf_name"] for n in ("nearby-supernovas-list.csv", "nearby-supernovas-2-list.csv") for s in hunt.read(hunt.HOME / "hunts" / n)}
    truths = {"real": published(), "not real": NOT_THE_STAR}
    rows, by, out = hunt.read(hunt.PHOTOS) + hunt3.settle(hunt.read(hunt3.PHOTOS), hunt.read(hunt3.AGAIN))[0], defaultdict(list), {}
    for r in rows:
        if r["name"] in FIRST:
            by[r["name"], int(float(r["mjd"]))].append(r)
    for (name, start), shot in sorted(by.items()):
        shot = daily.spread(sorted(shot, key=lambda r: float(r["mjd"])), daily.EACH)
        good = [r for r in shot if r["status"] == "ok"]
        near = [r | {"snr": daily.snr(r)} for r in good if float(r["away"]) <= hunt.NEAR]
        left = FIRST[name] - max(float(r["mjd"]) for r in shot)
        if not (start < int(FIRST[name]) and left <= daily.LATE and daily.passes([r["snr"] for r in near])):
            continue
        spots, (a, b) = {(r["field"], r["ccd"], r["q"]) for r in good}, hunt.WINDOWS["A"]
        old = sorted((r for r in rows if r["name"] == name and (r["field"], r["ccd"], r["q"]) in spots and a < float(r["mjd"]) - start < b), key=lambda r: float(r["mjd"]))
        before = daily.spread(old, daily.YEAR)
        if sum(r["status"] == "ok" for r in before) < 3:
            continue
        truth = next(t for t, names in truths.items() if name in names)
        proof, url = truths[truth][name]
        line = {"night": f"{daily.day_of(start)}", "name": f"SN{name}", "oid": objects[name], "days": round(left, 2), "signals": [], "hits": [daily.as_hit(r) for r in near if r["snr"] >= daily.CUT]}
        passes = daily.judge(good, before)[0]
        if truth == "real" and not passes:
            continue
        out[daily.lead_id(line)] = {
            "lead": daily.as_lead(line), "again": {"numbers": daily.numbers(line), "hits": line["hits"], "about": daily.called(line), "data": daily.facts(good, before)}, "rule": daily.RULE,
            "truth": truth, "who": "outside" if truth == "real" else "this project",
            "proof": f"{proof} It {'passes' if passes else 'does not pass'} steps 1 and 2 of the rule of today. Steps 3 and 4 were not asked again.", "url": url}
    return out


def key() -> dict:
    able, dice = nights(), random.Random(SEED)
    eligible = {t: sorted(i for i, c in able.items() if c["truth"] == t) for t in ("real", "not real")}
    cases = []
    for ids in eligible.values():
        stars = sorted({i[11:] for i in ids})
        cases += [able[dice.choice([i for i in ids if i[11:] == star])] for star in dice.sample(stars, min(EACH, len(stars)))]
    dice.shuffle(cases)
    return {"seed": SEED, "limit": LIMIT, "eligible": eligible, "cases": cases}


if __name__ == "__main__":
    made = key()
    OUT.write_text(json.dumps(made, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print({t: len(ids) for t, ids in made["eligible"].items()}, "able to be drawn")
    for c in made["cases"]:
        print(c["truth"], c["lead"]["id"], c["lead"]["numbers"], c["proof"], sep=" | ")
