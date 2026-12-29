"""The draft of a version, for Zenodo: one on the first working day of each month, and one more when somebody outside confirms a finding. The rule is in docs/rhythm.md.

    python draft.py plan --releases releases.json [--now 2027-01-04]          prints what is due: tag=, title=, why=. Nothing when nothing is
    python draft.py body --releases releases.json --out notes.md [--tag v2027.01]    the text of the draft, with every number from the files

It only makes a draft. The owner reads it and clicks on Publish, and only then Zenodo keeps it for good. It never touches a tag, and never a version that is out.
`releases.json` comes from `gh release list --json tagName,isDraft,publishedAt`.
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(Path(__file__).parent)]
import week  # noqa: E402
import zenodo  # noqa: E402

HOLIDAYS = {(1, 1), (5, 1), (11, 2)}  # in Brazil, the ones that can fall on the first working day of a month


def first_working_day(day: dt.date) -> dt.date:
    d = day.replace(day=1)
    while d.weekday() > 4 or (d.month, d.day) in HOLIDAYS:
        d += dt.timedelta(days=1)
    return d


def confirmed(text_of: dict[str, str]) -> set[str]:
    """The findings that somebody outside has confirmed, from the text of each file of claims/."""
    return {name for name, text in text_of.items() if re.search(r"^confirmed_by:.*\n\s+- ", text, re.M)}


def claims(at: str | None = None) -> dict[str, str]:
    """The files of claims/, now or in an older version."""
    if at is None:
        return {f.stem: f.read_text("utf8") for f in sorted((ROOT / "claims").glob("[!_]*.yaml"))}
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True).stdout.decode("utf8")  # noqa: E731
    return {Path(n).stem: git("show", f"{at}:{n}") for n in git("ls-tree", "-r", "--name-only", at, "claims/").split() if n.endswith(".yaml") and not Path(n).name.startswith("_")}


def due(releases: list[dict], now: set[str], then: set[str], today: dt.date) -> dict | None:
    """What is owed today. A draft that still waits for the owner is enough: there is never a second one beside it."""
    if any(r["isDraft"] for r in releases):
        return None
    month, tags = f"v{today:%Y.%m}", {r["tagName"] for r in releases}
    mine = {t for t in tags if t == month or t.startswith(f"{month}.")}
    if not mine and today >= first_working_day(today):
        return {"tag": month, "title": f"Old Light, {today:%B %Y}", "why": "the first working day of the month"}
    if new := now - then:
        n = 1 + max([0, *(int(t.rsplit(".", 1)[1]) for t in mine if t != month)])
        return {"tag": f"{month}.{n}", "title": f"Old Light, {today:%B %Y}, extra {n}", "why": f"confirmed by somebody outside: {', '.join(sorted(new))}"}
    return None


def last(releases: list[dict]) -> str | None:
    out = [r for r in releases if not r["isDraft"]]
    return max(out, key=lambda r: r["publishedAt"])["tagName"] if out else None


def names(file: str) -> dict[str, str]:
    return {m[2]: m[1] for m in re.finditer(r"^\| (.+?) \| .*\(claims/([\w-]+)\.yaml\)", (ROOT / file).read_text("utf8"), re.M)}


def body(before: str | None, then: dict[str, str], now: dict[str, str]) -> str:
    """What is in it, by zenodo.py, and what changed since the last version."""
    description = json.loads(zenodo.make(zenodo.on_disk())[0])["description"]
    gone = lambda texts: {n for n, t in texts.items() if re.search(r"^status: *withdrawn", t, re.M)}  # noqa: E731
    groups = {
        "en": (names("README.md"), f"What changed since {before}", "New", "Confirmed by somebody outside this project", "Withdrawn", "Nothing changed in the findings."),
        "pt": (names("README.pt-BR.md"), f"O que mudou desde {before}", "Novos", "Confirmados por alguém de fora do projeto", "Retirados", "Nada mudou nos achados."),
    }
    out = [description, ""]
    for called, title, *words, none in groups.values():
        out += [f"## {title}", ""]
        lines = []
        for word, some in zip(words, (set(now) - set(then), confirmed(now) - confirmed(then), gone(now) - gone(then))):
            lines += [f"- **{word}:** [{called.get(n, n)}]({week.REPO}/blob/main/claims/{n}.yaml)" for n in sorted(some)]
        out += [*(lines or [none]), ""]
    return "\n".join(out)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("plan", "body"))
    p.add_argument("--releases", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--now", type=dt.date.fromisoformat, default=dt.datetime.now(week.BRASILIA).date())
    a = p.parse_args()
    releases = json.loads(a.releases.read_text("utf8"))
    before = last(releases)
    then, now = claims(before) if before else {}, claims()
    if a.step == "plan":
        for k, v in (due(releases, confirmed(now), confirmed(then), a.now) or {}).items():
            print(f"{k}={v}")
    else:
        a.out.write_text(body(before, then, now), "utf8", newline="\n")
        print(f"{a.out.stat().st_size} bytes, since {before}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
