"""The rehearsal: two leads marked TESTE walk the whole road, in a copy of the state that is thrown away. The rule is in docs/rhythm.md.

    python trial.py plant --state <copy of the branch daily> --result <empty folder>

They are rows that the first search already knew, and that are still in Exoplanet.eu. One has a number that we think is wrong, and the other
is unusual and right, and was a false case of the answer key. They test the pipes, and never count as cases of the key.
What `plant` leaves in --result has the form of a search of today, so that robot.py measures them again and keeps them as it does with any lead.
"""
import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

LEADS = {
    "eu-toi-677-mass": ("In a world list, the weight of a planet does not fit its other numbers.", "Em uma lista mundial, o peso de um planeta não combina com os outros números dele."),
    "eu-gj-229-orbit": ("In a world list, the orbit of a companion does not fit its other numbers.", "Em uma lista mundial, a órbita de um companheiro não combina com os outros números dele."),
}
LINKS = {"eu-toi-677-mass": ["https://arxiv.org/abs/2402.07346"], "eu-gj-229-orbit": ["https://arxiv.org/abs/2410.11953"]}


def plant(state: Path, result: Path, now: dt.datetime) -> dict:
    (result / "out").mkdir(parents=True)
    shutil.copytree(state / "state/planets-search", result / "state")
    found = {"looked": len(LEADS), "of": {"en": "TEST rows", "pt": "linhas de TESTE"}, "rule": "modules/planets/hunts/daily-rows.md", "leads": [
        {"id": i, "what": {"en": f"TEST. {en}", "pt": f"TESTE. {pt}"}, "numbers": {"test": 1}, "links": LINKS[i]} for i, (en, pt) in LEADS.items()]}  # fmt: skip
    for name, body in {"out/search.json": found, "result.json": {"project": "planets-search", "day": f"{now:%Y-%m-%d}", "code": 0, "said": "TEST", "at": f"{now:%Y-%m-%dT%H:%MZ}"}}.items():
        (result / name).write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")
    return found


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("plant",))
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--result", type=Path, required=True)
    a = p.parse_args()
    print(f"{len(plant(a.state, a.result, dt.datetime.now(dt.UTC))['leads'])} leads marked TESTE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
