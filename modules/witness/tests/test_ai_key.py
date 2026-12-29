"""The answer key for the check by AI: made again from the tables, and nothing that the AI sees gives the answer away."""
import json
import re

import pytest

from witness import ai_key, daily, hunt

KEY = json.loads(ai_key.OUT.read_text("utf-8"))
SHOWN = [{"lead": c["lead"], "again": c["again"]} for c in KEY["cases"]]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(hunt, "ask", lambda *a, **k: pytest.fail("a test asked the internet"))
    monkeypatch.setattr(daily, "get", lambda *a, **k: pytest.fail("a test asked the internet"))


def shape(x):
    return {k: shape(v) for k, v in x.items()} if isinstance(x, dict) else [shape(x[0])] if isinstance(x, list) and x else type(x) in (int, float) or type(x).__name__


def test_the_file_is_what_the_program_makes():
    assert KEY == json.loads(json.dumps(ai_key.key()))
    drawn = [c["lead"]["id"] for c in KEY["cases"]]
    assert len({i[11:] for i in drawn}) == len(drawn)  # a star comes once
    assert sorted(c["truth"] for c in KEY["cases"]) == ["not real"] * 2 + ["real"] * 2


def test_the_real_ones_pass_the_rule_and_the_limit_of_the_others_is_said():
    able = ai_key.nights()
    assert {t: {"It passes steps 1 and 2" in c["proof"] for c in able.values() if c["truth"] == t} for t in KEY["eligible"]} == {"real": {True}, "not real": {False}}
    assert KEY["limit"] == ai_key.LIMIT and "None of the not real cases passes step 2" in KEY["limit"]


def test_every_case_says_who_and_where():
    assert all(c["lead"]["id"] in KEY["eligible"][c["truth"]] and c["who"] == {"real": "outside", "not real": "this project"}[c["truth"]] and c["url"].startswith("https://") for c in KEY["cases"])


def test_our_candidates_and_what_is_not_settled_stay_out():
    open_ones = {r["name"] for n in ("nearby-supernovas-known.csv", "nearby-supernovas-2-known.csv") for r in hunt.read(hunt.HOME / "hunts" / n) if r["standing"] in ("candidate", "not settled", "only a lead")}
    assert len(open_ones) == 17 and not open_ones & {i[13:] for ids in KEY["eligible"].values() for i in ids}


def test_a_case_looks_like_a_lead_of_the_day():
    row = {"night": "2026-10-30", "name": "SN2026abc", "oid": "ZTF26abc", "days": 4.0, "signals": [], "hits": []}
    for c in KEY["cases"]:
        lead = c["lead"]
        assert set(lead) == set(daily.as_lead(row)) and set(lead["numbers"]) == set(daily.numbers(row)) and c["rule"] == daily.RULE
        assert 0 < lead["numbers"]["days_before_first_alert"] <= daily.LATE and lead["numbers"] == c["again"]["numbers"]
        assert c["again"]["about"][:2] == [f"SN {lead['id'][13:]}", lead["id"][13:]] and lead["links"][0].endswith(c["again"]["about"][2])


def test_nothing_gives_the_answer_away():
    assert len({json.dumps(shape(x), sort_keys=True) for x in SHOWN}) == 1  # the same fields, of the same kind
    rule = (hunt.HOME.parents[1] / daily.RULE).read_text("utf-8")
    for case, x in zip(KEY["cases"], SHOWN, strict=True):
        text, name = json.dumps(x, ensure_ascii=False), case["lead"]["id"][13:]
        assert not {"passes", "answer", "why", "truth", "who", "proof", "url"} & (set(x["again"]) | set(x["lead"]))
        assert not re.search(r"doi|arxiv|github|et al|hunt [13]|window|control|known|published|candidate|by eye|core|galaxy|false|real\b|artifact|not a star", text, re.I)
        assert case["proof"] not in text and case["url"] not in text
        assert [re.sub(r"/[^/]*$", "", u) for u in x["lead"]["links"]] == ["https://alerce.online/object", "https://www.wis-tns.org/object"]
        assert name not in rule.lower()  # the rule goes to the AI too
        # Every sentence is one of the program, with other numbers: nothing was written by hand for this case.
        assert {re.sub(r"\d+(?= of the night)|(?<=before, photo )\d+|(?<=filter )[gri]", "_", d["name"]) for d in x["again"]["data"]} == {
            re.sub(r"\d+(?= of the night)|(?<=before, photo )\d+|(?<=filter )[gri]", "_", d["name"]) for d in SHOWN[0]["again"]["data"]}
