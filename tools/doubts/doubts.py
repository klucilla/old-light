"""Tells the owner when a visitor thinks that a finding is wrong: one issue for each finding, with the reasons and how many people gave each one.

It reads the numbers of the small server (GET /said) and the issues that this robot opened before. It never touches `claims/`.

  python doubts.py said.json issues.json out/     writes one file for each issue to open or to update, and prints the plan
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE, REPO = "https://oldlight.refute.science", "https://github.com/klucilla/old-light"
REASONS = {"flaw": "It's a flaw in the photo", "other": "It's something else in that place", "published": "Somebody had already published it"}
OF_NUMBERS = {**REASONS, "other": "The number in the list is right"}  # a drawn card is about a number: the page asks this there
MARK = re.compile(r"<!-- doubts ([a-z0-9-]+) flaw=(\d+) other=(\d+) published=(\d+) links=(\d+) -->")


def cards(root: Path = ROOT) -> dict:
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (root / "site/src/scenes").glob("*/findings/*.json")}


def numbers(words: dict) -> tuple:
    return (*(int(words.get(r, 0)) for r in REASONS), len(words.get("links", [])) + int(words.get("other links", 0)))


def body(name: str, card: dict, words: dict, before: tuple) -> str:
    now = numbers(words)
    rows = [f"| {text} | {now[i]} | {now[i] - before[i] or ''} |" for i, text in enumerate((OF_NUMBERS if card.get("drawn") else REASONS).values()) if now[i]]
    lines = [f"Visitors of the page think that this finding is wrong: [{card['question']['en']}]({SITE}/findings/{name}/)", "",
             "| The reason | People | New |", "| --- | --- | --- |", *rows, ""]
    # Only what looks like an address, and never as a link that somebody could dress up
    links = [x for x in words.get("links", []) if re.fullmatch(r"https://[^\s`<>]{1,300}", x)]
    if links:
        lines += ["Where they say it was published. Nobody has opened these links yet:", "", *(f"- `{x}`" for x in links), ""]
    if words.get("other links"):
        lines += [f"{words['other links']} more to places that we do not know. Only the owner reads them, in the table `links` of the database.", ""]
    lines += ["To check: " + ", ".join(f"[{c}]({REPO}/blob/main/claims/{c}.yaml)" for c in card["claims"]) + ".", "",
              "If it falls, the file in `claims/` gets `status: withdrawn` and the reason, and the page shows it under \"Knocked down\".", "",
              "<!-- doubts {} flaw={} other={} published={} links={} -->".format(name, *now)]
    return "\n".join(lines) + "\n"


def plan(said: dict, issues: list, known: dict) -> list:
    """What to do: `{"name", "number", "title", "body"}`. `number` is None for a new issue. A closed one is opened again only by something new."""
    told, last = {}, {}
    for issue in sorted(issues, key=lambda x: x["number"]):
        for name, *n in MARK.findall(issue.get("body") or ""):
            told[name] = tuple(max(a, int(b)) for a, b in zip(told.get(name, (0,) * 4), n))
            last[name] = issue["number"]
    out = []
    for about, words in sorted(said.items()):
        name = about.removeprefix("findings/")
        if about == name or name not in known or not isinstance(words, dict):
            continue
        before = told.get(name, (0,) * 4)
        if any(a > b for a, b in zip(numbers(words), before)):
            out.append({"name": name, "number": last.get(name), "title": f"Is this finding wrong? {known[name]['question']['en']}", "body": body(name, known[name], words, before)})
    return out


def main() -> int:
    said, issues, out = (Path(a) for a in sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=True)
    for i, todo in enumerate(plan(json.loads(said.read_text(encoding="utf-8")), json.loads(issues.read_text(encoding="utf-8")), cards())):
        (out / f"{i}.md").write_text(todo["body"], encoding="utf-8", newline="\n")
        print(json.dumps({"file": str(out / f"{i}.md"), "number": todo["number"], "title": todo["title"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
