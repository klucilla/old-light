"""Which story opens the page of each project on each day. The rule is in docs/many-people.md.

    opens.py [--state <branch daily>] [--from 2027-01-05] [--days 14]     the days ahead, and what is left in stock

The past never changes, and neither does today: everybody meets the same story, from midnight to midnight in Brasília.
A story is known by where it comes from: `archive/<name>` or `example/<name>`. What the robot finds is not here: it is told on
the page "Today" of its own day, and goes to the top of the deck of its project.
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


def ready(project: str) -> list[str]:
    home = ROOT / "modules" / project / "daily" / "archive"
    kept = [f"archive/{f.parent.name}" for f in home.glob("*/story.json")]
    page = json.loads((ROOT / "site/src/scenes" / project / "content.json").read_text(encoding="utf-8"))
    return sorted(kept) + [f"example/{n}" for n in page["examples"]]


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
    """First what never opened, then what rested the most. None when nothing has rested enough.
    Among the ones that never opened, the idea that is the most late goes first: with eight stories left it comes more often than with
    two, and both last until the end. The same idea waits more than APART days, while there is another one."""
    idea = lambda n: (about or {}).get(n, n)  # noqa: E731
    ago = lambda d: (dt.date.fromisoformat(day) - dt.date.fromisoformat(d)).days  # noqa: E731
    last = {name: d for d, name in sorted(opened.items()) if d < day}
    waits = {idea(name): ago(d) for name, d in sorted(last.items(), key=lambda x: x[1])}
    lately = {i for i, days in waits.items() if days <= APART}
    new = [n for n in names if n not in last]
    if new:
        left = collections.Counter(map(idea, new))
        never = max(map(ago, last.values()), default=0) + APART  # an idea that never opened waits since a little before the first day
        return min(new, key=lambda n: (idea(n) in lately, -waits.get(idea(n), never) * left[idea(n)], mixed(n)))
    rested = [n for n in names if n in last and ago(last[n]) >= REST]
    return min(rested, key=lambda n: (idea(n) in lately, last[n], mixed(n)), default=None)


def ahead(opened: dict[str, str], names: list[str], today: str, days=AHEAD, about: dict[str, str] | None = None) -> dict[str, str]:
    """The days that passed, today, and the ones to come. A day already planned stays as it is, because the pages keep its story out of the
    deck: if the plan moved, one that was already seen would open tomorrow. Only a story that left gives its place."""
    plan = {d: n for d, n in opened.items() if d < today or n in names}
    for i in range(days + 1):
        day = f"{dt.date.fromisoformat(today) + dt.timedelta(days=i)}"
        later = {n for d, n in plan.items() if d > day}
        if day not in plan and (name := choose(plan, [n for n in names if n not in later], day, about)):
            plan[day] = name
    return dict(sorted(plan.items()))


def today(now: dt.datetime | None = None) -> str:
    return f"{(now or dt.datetime.now(dt.UTC)).astimezone(BRASILIA):%Y-%m-%d}"


def calendar(state: Path, day: str) -> dict[str, dict[str, str]]:
    """What opened each project on each day, and the days ahead. It starts with what the page "Today" already took from the archive."""
    file = state / "opens.json"
    kept = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
    out = {}
    for project in PROJECTS:
        opened = kept.get(project)
        if opened is None:
            opened = {}
            for f in state.glob(f"stories/*/{project}.json"):
                try:
                    told = json.loads(f.read_text(encoding="utf-8"))
                    if told["kind"] == "archive" and f.parent.name <= day:
                        opened[f.parent.name] = f"archive/{told['name']}"
                except (ValueError, KeyError):
                    continue  # one broken day does not stop the calendar
        out[project] = ahead(opened, ready(project), day, AHEAD, ideas(project))
    return out


def spread(names: list[str], about: dict[str, str]) -> list[str]:
    """All of them once, with the ones that look alike far from each other."""
    return list(ahead({}, names, "2000-01-01", len(names) - 1, about).values())


def held(names: list[str]) -> int:
    """How many of the days ahead stay out of the deck, so that "there is more tomorrow" is true."""
    return max(1, min(AHEAD, len(names) // 2))


def never_seen(opened: dict[str, str], names: list[str], today: str) -> list[str]:
    return sorted(set(names) - {n for d, n in opened.items() if d <= today})


def low(state: Path, day: str) -> dict[str, int]:
    """The projects with few stories that never opened a page, and how many each one has."""
    plan = calendar(state, day)
    left = {p: len(never_seen(plan[p], ready(p), day)) for p in PROJECTS}
    return {p: n for p, n in left.items() if n < LOW}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--from", dest="today", default=today())
    parser.add_argument("--days", type=int, default=AHEAD)
    parser.add_argument("--low", action="store_true", help="only the projects with few stories left, for the notice of the robot")
    a = parser.parse_args()
    if a.low:
        for project, n in low(a.state, a.today).items():
            print(f"- **{project}**: {n} stories that never opened its page")
        return
    for project in PROJECTS:
        names = ready(project)
        about = ideas(project)
        opened = calendar(a.state, a.today)[project] if a.state else {}
        plan = {d: n for d, n in ahead(opened, names, a.today, a.days - 1, about).items() if d >= a.today}
        left = len(never_seen(plan, names, max(plan, default=a.today)))
        print(f"\n{project}: {len(names)} stories, {len(plan)} of {a.days} days with one, {left} never seen after that{'. LOW' if left < LOW else ''}")
        for day, name in plan.items():
            print(f"  {day}  {name:<32}{about.get(name, '')}")


if __name__ == "__main__":
    main()
