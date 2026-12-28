"""Which story opens the page of each project on each day. The rule is in docs/many-people.md.

    opens.py [--state <branch daily>] [--from 2027-01-05] [--days 14]     the days ahead, and what is left in stock

The past never changes, and neither does today: everybody meets the same story, from midnight to midnight in Brasília.
A story is known by where it comes from: `archive/<name>`, `example/<name>`, or `day/<date>` when the robot found it.
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECTS = ("planets", "witness", "stars", "asteroids", "worlds")
REST = 60  # days before a story may open the page again
APART = 3  # days before the same idea may open again, while there is another one
AHEAD = 14  # days that go with the site, in case the robot stops
LOW = 20  # fewer than this never seen, and somebody has to make more
BRASILIA = dt.timezone(dt.timedelta(hours=-3))


def ready(project: str, state: Path | None = None) -> list[str]:
    home = ROOT / "modules" / project / "daily" / "archive"
    kept = [f"archive/{f.parent.name}" for f in home.glob("*/story.json")]
    page = json.loads((ROOT / "site/src/scenes" / project / "content.json").read_text(encoding="utf-8"))
    found = [f for f in state.glob(f"stories/*/{project}.json")] if state else []
    return kept + [f"example/{n}" for n in page["examples"]] + [f"day/{f.parent.name}" for f in found if json.loads(f.read_text(encoding="utf-8"))["kind"] == "new"]


def ideas(project: str) -> dict[str, str]:
    """What each story is about, in one word, as the story itself says. Two of the same look alike to who comes every day."""
    archive, page = ROOT / "modules" / project / "daily" / "archive", ROOT / "site/src/scenes" / project / "examples"
    files = {f"archive/{f.parent.name}": f for f in archive.glob("*/story.json")} | {f"example/{f.stem}": f for f in page.glob("*.json")}
    said = {name: json.loads(f.read_text(encoding="utf-8")).get("idea") for name, f in files.items()}
    return {name: idea for name, idea in said.items() if idea}


def mixed(name: str) -> str:
    """An order that mixes the ideas, and that does not move when a story comes or goes."""
    return hashlib.sha256(name.encode()).hexdigest()


def choose(opened: dict[str, str], names: list[str], day: str, about: dict[str, str] | None = None) -> str | None:
    """News first, then what never opened, then what rested the most. None when nothing has rested enough.
    Among the ones that never opened, the idea with more stories left goes first, unless it opened a moment ago."""
    idea = lambda n: (about or {}).get(n, n)  # noqa: E731
    lately = {idea(n) for d, n in opened.items() if d < day and (dt.date.fromisoformat(day) - dt.date.fromisoformat(d)).days <= APART}
    last = {name: d for d, name in sorted(opened.items()) if d < day}
    new = [n for n in names if n not in last]
    if news := [n for n in new if n.startswith("day/") and n[4:] <= day]:
        return max(news)
    if new := [n for n in new if not n.startswith("day/")]:
        left = collections.Counter(map(idea, new))
        return min(new, key=lambda n: (idea(n) in lately, -left[idea(n)], mixed(n)))
    rested = [n for n in names if n in last and (dt.date.fromisoformat(day) - dt.date.fromisoformat(last[n])).days >= REST]
    return min(rested, key=lambda n: (idea(n) in lately, last[n], mixed(n)), default=None)


def ahead(opened: dict[str, str], names: list[str], today: str, days=AHEAD, about: dict[str, str] | None = None) -> dict[str, str]:
    """The days that passed, today, and the ones to come. What was planned gives way to news. A story that left gives its place."""
    plan = {d: n for d, n in opened.items() if d < today or (d == today and n in names)}
    for i in range(days + 1):
        day = f"{dt.date.fromisoformat(today) + dt.timedelta(days=i)}"
        if day not in plan and (name := choose(plan, names, day, about)):
            plan[day] = name
    return dict(sorted(plan.items()))


def never_seen(opened: dict[str, str], names: list[str], today: str) -> list[str]:
    return sorted(set(names) - {n for d, n in opened.items() if d <= today})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--from", dest="today", default=f"{dt.datetime.now(BRASILIA):%Y-%m-%d}")
    parser.add_argument("--days", type=int, default=AHEAD)
    a = parser.parse_args()
    for project in PROJECTS:
        names = ready(project, a.state)
        about = ideas(project)
        plan = ahead({}, names, a.today, a.days - 1, about)
        left = len(never_seen(plan, names, max(plan, default=a.today)))
        print(f"\n{project}: {len(names)} stories, {len(plan)} of {a.days} days with one, {left} never seen after that{'. LOW' if left < LOW else ''}")
        for day, name in plan.items():
            print(f"  {day}  {name:<32}{about.get(name, '')}")


if __name__ == "__main__":
    main()
