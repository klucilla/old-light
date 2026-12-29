"""The answer key of the check by the AI: 20 cases that we already know, 10 true and 10 false. The rule is in docs/ai-check.md.

    python key.py look                          # opens the cases and says what each request would have. It calls nobody
    python key.py run --limit 20 --out <folder> [--first 1]    # only on GitHub. `--first 1` runs only the first case

The models never get the answer of a case. What they said goes to results.json, in <folder>. The log only has the names of the cases, the verdicts and the cost.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import check

FILES = ("modules/planets/hunts/ai-key.json", "modules/witness/hunts/ai-key.json")
HOW_MANY = {"planets": {"real": 8, "not real": 8}, "witness": {"real": 2, "not real": 2}}
TELLS = re.compile(r"claims/|/hunts/|verdict|not real|explained|possible error|candidate|false alarm|corrected|mistake|\bwrong\b", re.I)  # words that would give the answer


def marks_today(c: dict) -> bool:
    """Would the rule of every day mark this row today? In Witness the file says it for all: the true ones pass, and the false ones do not."""
    return c.get("today", c["project"] == "witness" and c["truth"] == "real")


def cases(root: Path = check.ROOT) -> list[dict]:
    """The cases in a fixed order that mixes the true and the false: by the name of the lead."""
    out = []
    for file in FILES:
        project = file.split("/")[1]
        for c in json.loads((root / file).read_text("utf8"))["cases"]:
            out.append({**c, "project": project})
    return sorted(out, key=lambda c: c["lead"]["id"])


def problems(all_of_them: list[dict]) -> list[str]:
    out = []
    for project, want in HOW_MANY.items():
        got = {t: sum(c["project"] == project and c["truth"] == t for c in all_of_them) for t in want}
        if got != want:
            out.append(f"{project}: {got}, and the rule wants {want}")
    names = [c["lead"]["id"] for c in all_of_them]
    out += [f"{n}: twice" for n in {n for n in names if names.count(n) > 1}]
    for c in all_of_them:
        name = c["lead"]["id"]
        for k in ("truth", "who", "proof", "url"):
            if not c.get(k):
                out.append(f"{name}: no {k}")
        if c["project"] == "planets" and not isinstance(c.get("today"), bool):
            out.append(f"{name}: would today's rule mark it?")
        if c.get("who") not in ("outside", "this project"):
            out.append(f"{name}: who says it?")
        if not c["again"].get("about") or not c["again"].get("data"):
            out.append(f"{name}: no name or no data in the second measure")
        sent = json.dumps([c["lead"], c["again"]], ensure_ascii=False)
        if m := TELLS.search(sent):
            out.append(f"{name}: the lead tells the answer: {m[0]!r}")
        rule = check.rule_of(c["rule"])
        out += [f"{name}: the rule names {a}" for a in c["again"].get("about", []) if re.search(r"\d", a) and check.spelled(a).search(rule)]
    return out


def dossier(c: dict, get=check.fetch, lead_to=check.where_to) -> tuple[dict[str, str], list[str]]:
    found, missing = check.papers(c["lead"]["links"], c["again"]["about"], get, lead_to, check.numbers_of(c["again"]))
    return check.texts_of(c["lead"], c["again"], check.rule_of(c["rule"]), found), missing


def score(results: list[dict], whole=20) -> dict:
    """The count that the rule asks for. A true one is right when it did not fall, a false one when it fell."""
    out = {"cases": len(results), "models": {}, "road": {t: {r: sum(x["truth"] == t and x["road"] == r for x in results) for r in ("session", "owner", "falls")} for t in ("real", "not real")}}
    for n, model in enumerate(check.MODELS):
        fell = lambda t: sum(x["truth"] == t and x["answers"][n]["verdict"] == "falls" for x in results)  # noqa: B023, E731
        many = lambda t: sum(x["truth"] == t for x in results)  # noqa: E731
        out["models"][model] = {"true ones kept": [many("real") - fell("real"), many("real")], "false ones knocked down": [fell("not real"), many("not real")],
                                "thrown out by the code": sum(bool(x["answers"][n]["why_not"]) for x in results), "dollars": round(sum(x["answers"][n]["cost"] for x in results), 4)}
    out["dollars"] = round(sum(m["dollars"] for m in out["models"].values()), 4)
    lost, caught = out["road"]["real"]["falls"], out["road"]["not real"]["falls"] + out["road"]["not real"]["owner"]
    out["the bar"] = {"true ones that both knocked down (at most 0)": lost, "false ones that at least one knocked down (at least 5)": caught, "reached": len(results) == whole and lost == 0 and caught >= 5}
    return out


def table(results: list[dict], s: dict) -> str:
    short = {check.OPUS: "Opus", check.SONNET: "Sonnet"}
    rows = [f"| {x['id']} | {x['truth']} | {x['who']} | {'yes' if x['today'] else 'no'} | " + " | ".join(f"{a['verdict']}{' (thrown out)' if a['why_not'] else ''}" for a in x["answers"]) + f" | {x['road']} | {sum(a['cost'] for a in x['answers']):.2f} |" for x in results]
    models = [f"- **{short[m]}:** kept {v['true ones kept'][0]} of {v['true ones kept'][1]} true ones, knocked down {v['false ones knocked down'][0]} of {v['false ones knocked down'][1]} false ones, {v['thrown out by the code']} answers thrown out by the code, US$ {v['dollars']:.2f}" for m, v in s["models"].items()]
    return "\n".join(["| Case | Truth | Who says | Would today's rule mark it? | Opus | Sonnet | Goes to | US$ |", "| --- | --- | --- | --- | --- | --- | --- | --- |", *rows, "", *models, f"- **Where they go:** {json.dumps(s['road'])}", f"- **Only the ones that today's rule would mark:** {json.dumps(score([x for x in results if x['today']])['road'])}", f"- **The bar:** {json.dumps(s['the bar'])}", f"- **Cost:** US$ {s['dollars']:.2f}"])


def run(client, all_of_them: list[dict], limit: float, out: Path, get=check.fetch, lead_to=check.where_to) -> tuple[list[dict], str]:
    """Every case, one at a time. What is done is written after each one, so nothing that was paid is lost."""
    purse, results, stopped = check.Purse(limit), [], ""
    out.mkdir(parents=True, exist_ok=True)
    for c in all_of_them:
        texts, missing = dossier(c, get, lead_to)
        x = {"id": c["lead"]["id"], "project": c["project"], "truth": c["truth"], "who": c["who"], "today": marks_today(c), "papers": [t for t in texts if t.startswith("http")], "missing": missing, "letters": sum(map(len, texts.values())), "answers": []}
        try:
            for model in check.MODELS:
                x["answers"].append(check.ask(client, model, c["project"], texts, missing, purse))
        except check.Broke as e:
            stopped = str(e)
        except Exception as e:  # noqa: BLE001 - the connection or the service. Only the kind of error goes to the log
            stopped = f"{type(e).__name__} {getattr(e, 'status_code', '') or ''}".strip()
        if len(x["answers"]) == len(check.MODELS):
            x["road"] = check.road(x["answers"])
            results.append(x)
        body = {"at": check.now(), "effort": check.EFFORT, "spent": round(purse.spent, 4), "stopped": stopped, "score": score(results), "results": results}
        (out / "results.json").write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")
        print(f"{x['id']}: {', '.join(a['verdict'] for a in x['answers'])}. US$ {purse.spent:.2f} so far", flush=True)
        if stopped:
            print(f"stopped: {stopped}")
            break
    return results, stopped


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("look", "run"))
    p.add_argument("--limit", type=float, default=0)
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--skip", type=int, default=0, help="go on from where a run stopped")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    every = cases()
    if bad := problems(every):
        print("\n".join(bad))
        return 1
    chosen = every[a.skip:][: a.first or None]
    if a.what == "look":
        for c in chosen:
            texts, missing = dossier(c)
            print(f"{c['lead']['id']}: {sum(map(len, texts.values())):,} letters, {sum(t.startswith('http') for t in texts)} papers, {len(missing)} not read {missing or ''}", flush=True)
        return 0
    if not a.out or not 0 < a.limit <= 20:
        p.error("--out, and --limit up to 20 dollars")
    results, stopped = run(check.connect(), chosen, a.limit, a.out)
    (a.out / "table.md").write_text(table(results, score(results)) + "\n", "utf8", newline="\n")
    return 1 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
