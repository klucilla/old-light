"""The daily robot: runs the collector of each project, checks its story, and keeps what passed. The contract is docs/daily.md.

    robot.py plan    --state <branch daily> [--slow <runs.json>]    which projects still owe today's story. --slow: the runs of slow-search.yml, from GitHub
    robot.py collect --state <branch daily> --project worlds --result <folder>
    robot.py again   --state <branch daily> --project planets-search --result <folder>      right after a search: every lead is measured again
    robot.py publish --state <branch daily> --results <folder> --photos <folder for new photos>
    robot.py keep    --state <branch daily> --results <folder>      what the searches of the day found: docs/daily-search.md
    robot.py leads   --state <branch daily> [--soon]                the leads that nobody was told about yet, for a notice. --soon: only the ones that cannot wait
    robot.py told    --state <branch daily>                         writes down that the notice went out
    robot.py photos  --state <branch daily> --photos <folder> --repo <clone>    one rewritten commit for `daily-photos`
    robot.py site    --state <branch daily> --photos <branch daily-photos> --out site/public/daily
    robot.py check   <folder of a story>
    robot.py shelf   [--project worlds] [--out captures/shelf.png]   the stories ready, the repeats, and a sheet to look at

Only `publish`, `keep` and `told` write to the state. It takes what the collectors left, one project at a time: a story that does not pass
never gets in, and never takes the others down.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import night  # noqa: E402
import opens  # noqa: E402
import share  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PROJECTS = ("planets", "witness", "stars", "asteroids", "worlds")
NIGHT = "night"  # not a project: the whole night of photos that opened today. Its collector is night.py
SEARCH = "-search"  # "planets-search" is the search of Planets: another program, with its own tables. Its contract is docs/daily-search.md
WAKES, LAST_CALL = 9, 20  # hours, UTC. Before the first nothing is asked. After the second an old story may fill the day
AGAIN = dt.timedelta(hours=5)  # a project that told its story is asked again after this
PATIENCE, LONG = 12 * 60, 20 * 60  # seconds for one collector, and for one search
ALONE = {"witness": 120 * 60, "asteroids": 125 * 60}  # a search that may wait minutes for each photo, and its seconds. They have a workflow of their own, slow-search.yml, one after the other
COLLECTS = {"witness"}  # its collector of stories searches the night that opened, and its other search takes what stayed behind. Both count in the same file of the day
SKY = ("witness", NIGHT)  # they ask the archive that the slow search asks, so they wait while it works
STUCK = dt.timedelta(hours=5)  # more than all of ALONE together. A run of GitHub older than this does not count as working: one was left waiting for good on 29 December 2026
SECOND, SECONDS = 8 * 60, 20 * 60  # seconds to measure one lead again, and all the leads of one search
PHOTO, STATE, SHELF = 120_000, 5_000_000, 200_000_000  # bytes: one photo, the tables of one project, all the photos kept
LEADS = 5  # of one search in one day
NEWS = 30  # days that a story of the robot stays in the deck of its project
FRESH = 30  # days: how old the photo of "now" may be in a new story
NOTHING_NEW = 3
# What the pictures of these links ask
TODAY = {"en": "What is new in the sky today?", "pt": "O que há de novo no céu hoje?"}
FOUND = {"en": "What have we found in old photos?", "pt": "O que já achamos em fotos antigas?"}
ADOPT = {"en": "Do you see a dot in the circle?", "pt": "Você vê um ponto no círculo?"}

FORBIDDEN = re.compile(r"candidat|possible errors?|poss[ií]ve(l|is) erros?|descobrimos|we (have )?(found|discovered)|confirmed discovery|descoberta confirmada|\u2014|[\w.]+@\w+\.\w+", re.I)
DATE = re.compile(r"\d{4}(-\d\d(-\d\d)?)?")


class Refused(Exception):
    """Why a story stays out, in one sentence."""


def need(ok, why: str) -> None:
    if not ok:
        raise Refused(why)


# ---------------------------------------------------------------- one story

def words(value, where: str, most: int) -> dict:
    need(isinstance(value, dict) and set(value) == {"en", "pt"}, f"{where}: needs the two languages")
    for lang, text in value.items():
        need(isinstance(text, str) and text.strip(), f"{where}: empty in {lang}")
        need(len(text) <= most, f"{where}: {len(text)} letters in {lang}, the limit is {most}")
    return value


def real_date(text, where: str) -> str:
    need(isinstance(text, str) and DATE.fullmatch(text), f"{where}: the date {text!r} is not a year, a month or a day")
    try:
        dt.date.fromisoformat((text + "-01-01")[:10])
    except ValueError:
        raise Refused(f"{where}: {text} does not exist") from None
    return text


def picture(path: Path, where: str) -> dict:
    from PIL import Image, ImageStat

    need(path.is_file(), f"{where}: the photo is missing")
    body = path.read_bytes()
    need(len(body) <= PHOTO, f"{where}: {len(body) // 1000} kB, the limit is {PHOTO // 1000}")
    try:
        with Image.open(path) as im:
            kind, (w, h) = im.format, im.size
            grey = im.convert("L")
    except Exception as e:
        raise Refused(f"{where}: the photo does not open ({type(e).__name__})") from None
    need(kind == "WEBP", f"{where}: {kind}, and it has to be WebP")
    need(400 <= w <= 1200 and 200 <= h <= 1600, f"{where}: {w} by {h} pixels")
    look = ImageStat.Stat(grey)
    need(look.stddev[0] >= 4, f"{where}: a flat photo, nothing to see")
    known = {"file": hashlib.sha256(body).hexdigest()[:16] + ".webp", "w": w, "h": h, "bytes": len(body)}
    return known | ({"plate": True} if look.median[0] >= 190 else {})  # black stars on white glass: the page dims it


def claim_status(name: str) -> str:
    need(re.fullmatch(r"[a-z0-9-]+", name or ""), f"claim: {name!r} is not a file of claims/")
    file = ROOT / "claims" / f"{name}.yaml"
    need(file.is_file(), f"claim: there is no claims/{name}.yaml")
    status = re.search(r"^status:\s*([a-z-]+)", file.read_text(encoding="utf-8"), re.M)
    need(status and status[1] in ("candidate", "possible-error"), f"claim: {name} is not open any more")
    return status[1]


def corrected(name: str) -> str:
    """The seal of a story about a row that a catalog corrected after our notice: the claim has to say so."""
    text = (ROOT / "claims" / f"{name}.yaml").read_text(encoding="utf-8")
    need(re.search(r"^confirmed_by:\r?\n(?:[ -].*\n)*? +rows: *[1-9]", text, re.M), f"corrected: {name} names no catalog that corrected its rows")
    return "corrected"


def check(folder: Path, day: str | None = None) -> dict:
    """The story as it will be kept, with its photos named by their content. `day` is None for a story of the archive."""
    try:
        raw = json.loads((folder / "story.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"story.json does not open ({type(e).__name__})") from None
    need(isinstance(raw, dict), "story.json is not an object")
    need(raw.get("label") in ("story", "lead"), f"label: {raw.get('label')!r}")
    if day:
        need(raw.get("day") == day, f"day: {raw.get('day')!r}, and today is {day}")
    story = {"label": raw["label"]}
    if raw.get("claim") is not None:
        story |= {"claim": raw["claim"], "seal": claim_status(raw["claim"])}
        if raw.get("corrected") is True:
            story["seal"] = corrected(raw["claim"])

    photos = raw.get("photos")
    need(isinstance(photos, list) and [p.get("when") for p in photos if isinstance(p, dict)] == ["before", "after", "now"], "photos: three, in the order before, after, now")
    cover = raw.get("cover", "after")
    need(cover in ("before", "after", "now"), f"cover: {cover!r} is not one of the three photos")
    if cover != "after":
        story["cover"] = cover  # the photo that opens the page, and goes with the link
    story["photos"] = []
    for p in photos:
        where = p["when"]
        name = p.get("file")
        need(isinstance(name, str) and re.fullmatch(r"[\w-]+\.webp", name), f"{where}: the file name {name!r}")
        source = p.get("source")
        need(isinstance(source, dict) and all(isinstance(source.get(k), str) and source[k].strip() for k in ("name", "url", "credit")), f"{where}: the source needs name, url and credit")
        need(re.match(r"https?://[^\s\"<>]+$", source["url"]), f"{where}: the address of the source")
        kept = {"when": where, "date": real_date(p.get("date"), where)}
        kept |= picture(folder / name, where)
        kept |= {"phrase": words(p.get("phrase"), f"{where}, phrase", 90), "alt": words(p.get("alt"), f"{where}, alt", 300)}
        kept["source"] = {k: source[k] for k in ("name", "url", "credit")}
        if p.get("drawn"):
            kept["drawn"] = True
        story["photos"].append(kept)
    dates = [p["date"] for p in story["photos"]]
    for a, b in zip(dates, dates[1:]):
        n = min(len(a), len(b))
        need(a[:n] <= b[:n], f"the dates go back: {a}, then {b}")
    if day:
        latest = (dates[-1] + "-12-31"[len(dates[-1]) - 4:])[:10] if len(dates[-1]) < 10 else dates[-1]
        need(len(dates[-1]) == 10, "now: a new story needs the exact day of its last photo")
        age = (dt.date.fromisoformat(day) - dt.date.fromisoformat(latest)).days
        need(-1 <= age <= FRESH, f"now: the photo is {age} days old")

    story["question"] = words(raw.get("question"), "question", 90)
    for lang, text in story["question"].items():
        need(text.rstrip().endswith("?"), f"question: it does not ask anything in {lang}")
    how = raw.get("how")
    need(isinstance(how, list) and 1 <= len(how) <= 4, "how: one to four paragraphs")
    story["how"] = [words(x, f"how, paragraph {i + 1}", 700) for i, x in enumerate(how)]

    if "claim" not in story:
        said = [t for p in story["photos"] for t in (*p["phrase"].values(), *p["alt"].values())]
        said += [*story["question"].values(), *(t for x in story["how"] for t in x.values())]
        for text in said:
            bad = FORBIDDEN.search(text)
            need(not bad, f"the robot may not write {bad and bad[0]!r}: {text[:60]!r}")
    return story


def check_night(folder: Path, now: dt.datetime) -> dict:
    """The map of one night. It goes into the page, so every value is looked at."""
    try:
        n = json.loads((folder / "night.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"night.json does not open ({type(e).__name__})") from None
    need(isinstance(n, dict) and set(n) == {"night", "camera", "photos", "windows", "shots", "later"}, "night: other fields than the ones of the contract")
    need(len(real_date(n["night"], "night")) == 10 and n["night"] <= f"{night.newest(now)}", f"night: {n['night']} is not open yet")
    need(re.fullmatch(r"[\w ]{2,20}", str(n["camera"])), "night: the name of the camera")
    place = lambda p: isinstance(p, list) and len(p) == 2 and all(isinstance(x, (int, float)) and abs(x) <= 1.2 for x in p)  # noqa: E731
    need(isinstance(n["windows"], list) and 1 <= len(n["windows"]) <= 1500 and all(isinstance(w, list) and len(w) == 4 and all(map(place, w)) for w in n["windows"]), "night: a window is not four places on the map")
    minutes = [s[0] for s in n["shots"] if isinstance(s, list) and len(s) == 2 and all(isinstance(x, int) for x in s) and 0 <= s[0] < 1440 and 0 <= s[1] < len(n["windows"])]
    need(len(minutes) == len(n["shots"]) == n["photos"] and minutes == sorted(minutes), "night: the photos are not in order")
    for s in n["later"]:
        need(set(s) == {"name", "type", "at", "days"} and place(s["at"]) and isinstance(s["days"], int) and 1 <= s["days"] <= 90, "night: a supernova without its place or its days")
        need(re.fullmatch(r"(SN|AT) ?\d{4}[A-Za-z]{1,8}", s["name"]) and re.fullmatch(r"[\w .?/+-]{2,24}", s["type"]), f"night: the name {s['name']!r}, {s['type']!r}")
    return n


NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def good_numbers(n) -> bool:
    return isinstance(n, dict) and 1 <= len(n) <= 30 and all(re.fullmatch(r"[A-Za-z][\w ]{0,39}", k) and isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for k, v in n.items())


def check_again(file: Path) -> dict:
    """The second measure of a lead, or why there is none. docs/daily-search.md has the fields."""
    try:
        a = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"again.json does not open ({type(e).__name__})") from None
    need(isinstance(a, dict) and NAME.fullmatch(str(a.get("id"))) and file.stat().st_size <= 100_000, "the second measure: its name or its size")
    if "failed" in a:
        return {"id": a["id"], "at": str(a.get("at"))[:20], "failed": str(a["failed"])[:300]}
    need(isinstance(a.get("passes"), bool) and good_numbers(a.get("numbers")), "the second measure: `passes` or its numbers")
    a.setdefault("data", [])
    a.setdefault("about", [])
    need(isinstance(a["data"], list) and all(isinstance(d, dict) and {"name", "value", "unit", "source"} <= set(d) for d in a["data"]), "the second measure: its data")
    need(isinstance(a["about"], list) and len(a["about"]) <= 20 and all(isinstance(n, str) and 0 < len(n) <= 80 for n in a["about"]), "the second measure: the names of the object")
    return a


def check_search(file: Path, project: str) -> dict:
    """What one search looked at, and its leads. The page adds the numbers up, and a notice shows the leads."""
    try:
        s = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"search.json does not open ({type(e).__name__})") from None
    need(isinstance(s, dict) and {"looked", "of", "rule", "leads"} <= set(s) <= {"looked", "of", "rule", "leads", "data", "left_out", "known"}, "search: other fields than the ones of the contract")
    whole = lambda n: isinstance(n, int) and not isinstance(n, bool) and n >= 0  # noqa: E731
    need(whole(s["looked"]), "search: how many it looked at is not a whole number")
    words(s["of"], "search, of", 40)
    need(re.fullmatch(rf"modules/{project}/hunts/[\w-]+\.md", str(s["rule"])) and (ROOT / s["rule"]).is_file(), f"search: there is no rule in {s['rule']!r}")
    need(s.get("data") is None or re.fullmatch(r"[\w .:-]{4,40}", str(s["data"])), "search: the day of the data")
    for x in s.get("left_out", []):
        need(isinstance(x, dict) and set(x) == {"n", "why"} and whole(x["n"]) and isinstance(x["why"], str) and 0 < len(x["why"]) <= 200, "search: what was left out needs a number and a reason")
    need(isinstance(s["leads"], list) and len(s["leads"]) <= LEADS, f"search: more than {LEADS} leads in one day means that something broke")
    known = s.get("known", [])  # an asteroid that already has a name, seen in an older photo. It is not a lead, and it has no limit of the day
    need(isinstance(known, list) and (project == "asteroids" or not known), "search: only Asteroids sees again what is known")
    need(s["looked"] or not (s["leads"] or known), "search: leads, and nothing looked at")
    for lead in (*s["leads"], *known):
        need(isinstance(lead, dict) and {"id", "what", "numbers", "links"} <= set(lead) <= {"id", "what", "numbers", "links", "soon"}, "lead: other fields than the ones of the contract")
        need(lead.get("soon", True) is True and not ("soon" in lead and lead in known), "lead: `soon` is only for a lead, and only true")
        need(NAME.fullmatch(str(lead["id"])) and len(lead["id"]) <= 80, f"lead: the name {str(lead['id'])[:80]!r}")
        what = words(lead["what"], "lead, what", 160)
        need(good_numbers(lead["numbers"]), "lead: its numbers")
        need(isinstance(lead["links"], list) and len(lead["links"]) <= 10 and all(isinstance(u, str) and re.fullmatch(r"https://[\w.-]+/[^\s<>()|\"'`\[\]]{0,400}", u) for u in lead["links"]), "lead: a link that is not a simple https address")
        for text in (*what.values(), *lead["numbers"]):
            need(not FORBIDDEN.search(text), f"lead: words that the robot may not write in {text!r}")
    need(len({x["id"] for x in (*s["leads"], *known)}) == len(s["leads"]) + len(known), "lead: the same one twice")
    return s


# ---------------------------------------------------------------- the state: the branch `daily`

def load(path: Path, empty):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else empty


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    look = {"separators": (",", ":")} if isinstance(value, dict) and "windows" in value else {"indent": 1}  # thousands of numbers, one line
    path.write_text(json.dumps(value, ensure_ascii=False, **look) + "\n", encoding="utf-8", newline="\n")


def kept(state: Path, day: str, project: str) -> Path:
    return state / "stories" / day / f"{project}.json"


def second_turn(state: Path) -> Path:
    """The last day on which the other search of a project of COLLECTS had something to search: its collector has already written the file of that day."""
    return state / "second-turn.json"


def night_file(state: Path, date) -> Path:
    return state / "nights" / f"{date}.json"


KINDS = ("leads", "known")
FIRST = {"leads": "An automatic lead, not checked yet. The program found it by a rule that was written before, and nobody has looked.",
         "known": "Asteroids that already have a name, seen in photos older than their first report. The program measured each one twice. They are not new asteroids, and nothing has to be done."}


def search_file(state: Path, day: str, project: str) -> Path:
    return state / "searches" / day / f"{project}.json"


def note_why(state: Path, project: str, r: dict) -> None:
    """A day without a table says why, beside where the table would be. It is written once for each reason, so a run that finds the same writes nothing."""
    file = search_file(state, r["day"], project).with_suffix(".md")
    if search_file(state, r["day"], project).is_file():
        return
    told = r["said"] if r["code"] == NOTHING_NEW or project != "asteroids" else "the reason is in the log of the run"  # an error could carry a name of the queue of Adopt
    said = "`" + re.sub(r"\s+", " ", told or "no reason was given").replace("`", "'") + "`"  # the words of a site stay words, and never a link
    if file.is_file() and said in file.read_text(encoding="utf-8").splitlines():
        return
    what = ("The program ended well and says that there was nothing to search, so there is no table.", "O programa terminou bem e diz que não havia o que procurar. Por isso não há tabela.") if r["code"] == NOTHING_NEW else \
        ("The search did not work. The robot tries again in its next run of the day.", "A busca não funcionou. O robô tenta de novo na próxima rodada do dia.")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("\n".join([f"# {project}, {r['day']}", "", *(f"{w}\n" for w in what), "In its own words / Nas palavras do programa:", "", said, "", f"First said at / Dito pela primeira vez às {r['at'][11:16]} UTC.", ""]), encoding="utf-8", newline="\n")


def keep_search(state: Path, project: str, day: str, found: dict, at: str) -> str:
    """Adds one search to its day. A lead that was already told, on any day, does not come back, and the same data do not count twice."""
    told = {x["id"] for f in state.glob(f"searches/*/{project}.json") for kind in KINDS for x in load(f, {}).get(kind, [])}
    fresh = {kind: [x for x in found.get(kind, []) if x["id"] not in told] for kind in KINDS}
    file = search_file(state, day, project)
    before = load(file, {"looked": 0, "leads": [], "left_out": [], "read": []})
    read = [found["data"]] if found.get("data") else []
    if read and any(read[0] in load(f, {}).get("read", []) for f in state.glob(f"searches/*/{project}.json")):
        return f"it had already searched {read[0]}"
    file.with_suffix(".md").unlink(missing_ok=True)  # the reason why there was no table
    save(file, {**found, "day": day, "project": project, "at": at, "looked": before["looked"] + found["looked"], "read": before["read"] + read,
                **{kind: before.get(kind, []) + fresh[kind] for kind in KINDS}, "left_out": before["left_out"] + found.get("left_out", [])})
    return f"looked at {found['looked']} {found['of']['en']}, {len(fresh['leads'])} leads" + (f", {len(fresh['known'])} known" if fresh["known"] else "")


def waits(lead: dict) -> bool:
    """It has no second measure yet, or the last try did not work."""
    return "again" not in lead or "failed" in lead["again"]


def keep_again(state: Path, name: str, folder: Path) -> str:
    """Puts each second measure in its lead. The first one that worked stays."""
    done, project = {}, name.removesuffix(SEARCH)
    for file in sorted((folder / "again").glob("*.json")):
        try:
            a = check_again(file)
        except Refused as e:
            a = {"id": file.stem, "failed": str(e)}
        for f in sorted(state.glob(f"searches/*/{project}.json")):
            s = load(f, {})
            for lead in s.get("leads", []):
                if lead["id"] == a["id"] and waits(lead):
                    lead["again"] = a
                    done[a["id"]] = "not measured again" if "failed" in a else "still there" if a["passes"] else "gone"
                    save(f, s)
    return "; ".join(f"{k}: {v}" for k, v in done.items())


def shelf(project: str) -> Path:
    return ROOT / "modules" / project / "daily" / "archive"


def calendar(state: Path, now: dt.datetime) -> dict:
    """What opens each project on each day. If it cannot be made, the old one stays, and the news of the day go out all the same."""
    try:
        return opens.calendar(state, opens.today(now))
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"::warning::the calendar stays as it was: {type(e).__name__} {e}", file=sys.stderr)
        return load(state / "opens.json", {})


def stale(read: str | None, now: dt.datetime) -> bool:
    """A project that told its story is asked again after a while: the page says when the robot last looked."""
    return not read or now - dt.datetime.fromisoformat(read) >= AGAIN


def working(runs: list[dict], now: dt.datetime) -> bool:
    """Is a slow search asking the archive right now?"""
    return any(r["status"] != "completed" and now - dt.datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00")) < STUCK for r in runs)


def plan(state: Path, now: dt.datetime, slow: list[dict] | None = None) -> dict:
    """`searches` go after the stories, one at a time. The ones `alone` go in their own workflow, and only when no other is there."""
    day, busy = f"{now:%Y-%m-%d}", working(slow or [], now)
    turned = calendar(state, now) != load(state / "opens.json", {})
    if now.hour < WAKES:
        return {"projects": [], "searches": [], "alone": [], "publish": turned}
    read = load(state / "index.json", {"projects": {}})["projects"]
    owe = [p for p in PROJECTS if not kept(state, day, p).is_file() or stale(read.get(p, {}).get("read"), now)]
    collect = [p for p in owe if (ROOT / "modules" / p / p / "daily.py").is_file()]
    if not night_file(state, night.newest(now)).is_file():
        collect.append(NIGHT)
    if busy:
        collect = [p for p in collect if p not in SKY]
    old = [p for p in PROJECTS if now.hour >= LAST_CALL and shelf(p).is_dir() and not kept(state, day, p).is_file()]
    turns = load(second_turn(state), {})
    searched = lambda p: turns.get(p) == day if p in COLLECTS else search_file(state, day, p).is_file()  # noqa: E731
    searches = [p + SEARCH for p in PROJECTS if (ROOT / "modules" / p / p / "search.py").is_file() and not searched(p)]
    alone = [s for s in searches if s.removesuffix(SEARCH) in ALONE]
    return {"projects": collect, "searches": [s for s in searches if s not in alone], "alone": [] if busy else alone, "publish": bool(collect or old or turned)}


# ---------------------------------------------------------------- collecting: one project, on its own machine

def command(project: str, day: str, state: Path, out: Path, beside: Path | None = None) -> list[str]:
    code = [str(Path(night.__file__).resolve())] if project == NIGHT else ["-m", f"{project.removesuffix(SEARCH)}.{'search' if project.endswith(SEARCH) else 'daily'}"]
    return ["uv", "run", "--no-project" if project == NIGHT else "--locked", "python", "-X", "utf8", *code, "--day", day, "--state", str(state), "--out", str(out),
            *(["--beside", str(beside)] if beside else [])]


def collect(project: str, state: Path, result: Path, now: dt.datetime) -> dict:
    """Never raises: what went wrong is written down, for the page and for the log."""
    day = f"{now:%Y-%m-%d}"
    result.mkdir(parents=True, exist_ok=True)
    mine, out, beside = result / "state", result / "out", None
    if (state / "state" / project).is_dir():
        shutil.copytree(state / "state" / project, mine)  # a copy: a broken run leaves no trace
    if project.endswith(SEARCH) and project.removesuffix(SEARCH) in COLLECTS:  # the tables of its collector, only to read: they say what stayed behind
        beside = (state / "state" / project.removesuffix(SEARCH)).resolve()
    mine.mkdir(exist_ok=True)
    out.mkdir()
    patience = ALONE.get(project.removesuffix(SEARCH), LONG) if project.endswith(SEARCH) else PATIENCE
    try:
        run = subprocess.run(command(project, day, mine.resolve(), out.resolve(), beside), cwd=ROOT if project == NIGHT else ROOT / "modules" / project.removesuffix(SEARCH),
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=patience)
        # The last line is what is kept. When all went well it is of the program, and not of uv, which writes "Installed 13 packages" beside the errors
        code, text = run.returncode, "\n".join((run.stderr, run.stdout) if run.returncode in (0, NOTHING_NEW) else (run.stdout, run.stderr))
    except subprocess.TimeoutExpired as e:
        code, text = 124, f"{e.stdout or ''}\nstopped after {patience // 60} minutes"
    except OSError as e:
        code, text = 127, str(e)
    print(text.strip())
    said = next((line.strip() for line in reversed(text.splitlines()) if line.strip()), "")[:300]
    answer = {"project": project, "day": day, "code": code, "said": said, "at": f"{now:%Y-%m-%dT%H:%MZ}"}
    save(result / "result.json", answer)
    return answer


def second(name: str, state: Path, result: Path, now: dt.datetime) -> dict[str, dict]:
    """Every lead of a search is measured again, on the same day, from new downloads: another run of the same program. So are the older ones that still
    have no second measure. Never raises: a source that is down leaves the reason, and the next day tries again."""
    project, program = name.removesuffix(SEARCH), "search" if name.endswith(SEARCH) else "daily"
    there = (ROOT / "modules" / project / project / "search.py").is_file()
    if project not in PROJECTS or (program == "search") != there and not (project in COLLECTS and program == "daily"):
        return {}
    fresh, tables = load(result / "out" / "search.json", {}).get("leads", []), result / "state"
    older = [x for f in sorted(state.glob(f"searches/*/{project}.json"), reverse=True) for x in load(f, {}).get("leads", []) if waits(x)]
    done, end = {}, time.monotonic() + SECONDS
    for lead in [x for x in dict.fromkeys(str(x.get("id")) for x in (*fresh, *older)) if NAME.fullmatch(x)][:LEADS]:
        at = {"id": lead, "at": f"{now:%Y-%m-%dT%H:%MZ}"}
        with tempfile.TemporaryDirectory() as folder:
            out, mine = Path(folder) / "out", Path(folder) / "state"
            source = tables if tables.is_dir() and any(tables.iterdir()) else state / "state" / name
            shutil.copytree(source, mine) if source.is_dir() else mine.mkdir()
            out.mkdir()
            left = min(SECOND, end - time.monotonic())
            try:
                need(left > 30, "no time left today")
                run = subprocess.run(["uv", "run", "--locked", "python", "-X", "utf8", "-m", f"{project}.{program}", "--day", f"{now:%Y-%m-%d}", "--state", str(mine), "--out", str(out), "--again", lead],
                                     cwd=ROOT / "modules" / project, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=left)
                said = next((line.strip() for line in reversed((run.stdout + "\n" + run.stderr).splitlines()) if line.strip()), "")
                need(run.returncode == 0 and (out / "again.json").is_file(), said[:300] or f"it ended with {run.returncode}")
                done[lead] = {**json.loads((out / "again.json").read_text(encoding="utf-8")), **at}
            except subprocess.TimeoutExpired:
                done[lead] = {**at, "failed": f"stopped after {left / 60:.0f} minutes"}
            except (Refused, OSError, ValueError, TypeError) as e:
                done[lead] = {**at, "failed": str(e)[:300]}
        save(result / "again" / f"{lead}.json", done[lead])
    return done


# ---------------------------------------------------------------- publishing: the only step that writes

def told_before(state: Path, project: str) -> set[str]:
    """The photos of "now" that this project has already shown."""
    return {json.loads(f.read_text(encoding="utf-8"))["photos"][2]["file"] for f in state.glob(f"stories/*/{project}.json")}


def take(state: Path, photos: Path, folder: Path, project: str, day: str, story: dict) -> None:
    names = [p["file"] for p in json.loads((folder / "story.json").read_text(encoding="utf-8"))["photos"]]
    photos.mkdir(parents=True, exist_ok=True)
    for p, name in zip(story["photos"], names):
        shutil.copyfile(folder / name, photos / p["file"])
    save(kept(state, day, project), story)


def from_archive(state: Path, photos: Path, project: str, day: str) -> str | None:
    used_file = state / "archive-used.json"
    used = load(used_file, {})
    names = sorted(f.name for f in shelf(project).iterdir() if (f / "story.json").is_file()) if shelf(project).is_dir() else []
    done = [n for n in used.get(project, []) if n in names]
    # The one that opens the page of the project today goes first, so that both pages tell the same. The ones of the next days go last
    opens_on = {n.removeprefix("archive/"): d for d, n in load(state / "opens.json", {}).get(project, {}).items() if d >= day}
    names.sort(key=lambda n: (opens_on.get(n) != day, n in opens_on))
    for again in (False, True):  # once the list is over, it starts again
        for name in names:
            if name in done and not again:
                continue
            try:
                story = check(shelf(project) / name)
            except Refused as e:
                print(f"{project}, archive {name}: {e}")
                continue
            take(state, photos, shelf(project) / name, project, day, {"day": day, "project": project, "kind": "archive", "name": name, **story})
            used[project] = [name] if again else [*done, name]
            save(used_file, used)
            return name
    return None


def look(path: Path) -> tuple[int, bytes]:
    """The photo in two small ways: 64 bits of where it gets darker, and 16 by 16 dots of colour."""
    from PIL import Image

    with Image.open(path) as im:
        p, dots = im.convert("L").resize((9, 8)).tobytes(), im.convert("RGB").resize((16, 16)).tobytes()
    return sum((p[r * 9 + c] > p[r * 9 + c + 1]) << (r * 8 + c) for r in range(8) for c in range(8)), dots


def alike(a: tuple[int, bytes], b: tuple[int, bytes]) -> bool:
    """The same photo, even saved again. Two different ones that only go from dark to light have the same bits, but not the same dots."""
    return (a[0] ^ b[0]).bit_count() <= 2 and sum(abs(x - y) for x, y in zip(a[1], b[1])) / len(a[1]) < 12


def stock() -> dict[str, dict]:
    """The stories ready in each project, and the ones that a visitor would call a repeat: a photo or a question seen before."""
    asked, seen, found = {}, [], {}
    for project in PROJECTS:
        ready, again = [], []
        for file in sorted(shelf(project).glob("*/story.json")):
            name = f"{project}/{file.parent.name}"
            try:
                story = check(file.parent)
            except Refused as e:
                again.append(f"{name}: refused, {e}")
                continue
            raw = json.loads(file.read_text(encoding="utf-8"))
            looks = [(look(file.parent / p["file"]), f"{name}, {p['when']}") for p in raw["photos"]]
            twins = [f"{mine} looks like {other}" for photo, mine in looks for known, other in seen if alike(photo, known)]
            twins += [f"{name} asks the same as {asked[k]}" for lang, q in story["question"].items() if (k := (lang, q.strip().lower())) in asked]
            if twins:
                again.append(twins[0])
                continue
            seen += looks
            asked |= {(lang, q.strip().lower()): name for lang, q in story["question"].items()}
            ready.append(file.parent.name)
        found[project] = {"ready": ready, "again": again}
    return found


def sheet(folders: list[Path], out: Path, across=4) -> None:
    """The cover of each story, cut the way an upright phone cuts it, with the question under it."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    w, h, foot, gap = 360, 450, 132, 12
    page = Image.new("RGB", (across * (w + gap), -(-len(folders) // across) * (h + foot + gap)), "#130e16")
    letters = ROOT / "site/node_modules/@fontsource-variable/schibsted-grotesk/files/schibsted-grotesk-latin-wght-normal.woff2"
    size = lambda n: ImageFont.truetype(letters, n) if letters.is_file() else ImageFont.load_default(n)  # noqa: E731
    draw, font, small = ImageDraw.Draw(page), size(24), size(15)
    for i, folder in enumerate(folders):
        x, y = i % across * (w + gap), i // across * (h + foot + gap)
        story = json.loads((folder / "story.json").read_text(encoding="utf-8"))
        cover = next(p for p in story["photos"] if p["when"] == story.get("cover", "after"))
        with Image.open(folder / cover["file"]) as im:
            page.paste(ImageOps.fit(im.convert("RGB"), (w, h)), (x, y))
        lines = [""]
        for word in story["question"]["pt"].split():
            wider = f"{lines[-1]} {word}".strip()
            lines = [*lines[:-1], wider] if draw.textlength(wider, font) < w - 16 else [*lines, word]
        draw.multiline_text((x + 8, y + h + 8), "\n".join(lines), "#fff6e6", font)
        draw.text((x + 8, y + h + foot - 18), folder.name, "#a4a9b4", small)
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out)


def arrived(results: Path, day: str):
    """The results of today. download-artifact puts each one in its own folder, except when there is only one: then it has none."""
    for file in sorted([*results.glob("result.json"), *results.glob("*/result.json")]):
        r = json.loads(file.read_text(encoding="utf-8"))
        if r["day"] == day:
            yield r, r["project"], file.parent


def sound(r: dict, folder: Path) -> None:
    need(r["code"] in (0, NOTHING_NEW), r["said"] or f"the collector ended with {r['code']}")
    size = sum(f.stat().st_size for f in (folder / "state").rglob("*") if f.is_file())
    need(size <= STATE, f"its tables have {size // 1000} kB, the limit is {STATE // 1000}")


def keep_tables(state: Path, project: str, folder: Path) -> None:
    shutil.rmtree(state / "state" / project, ignore_errors=True)
    if any((folder / "state").rglob("*")):
        shutil.copytree(folder / "state", state / "state" / project)


def keep(state: Path, results: Path, now: dt.datetime) -> dict:
    """The searches of the day. They run after the stories went out, and never touch them."""
    report, seconds = {}, []
    for r, name, folder in arrived(results, f"{now:%Y-%m-%d}"):
        project, file = name.removesuffix(SEARCH), folder / "out" / "search.json"
        if name != project + SEARCH or project not in PROJECTS:
            continue
        try:
            sound(r, folder)
            need(r["code"] or file.is_file(), "it says that it searched, and left no search.json")
            report[name] = keep_search(state, project, r["day"], check_search(file, project), r["at"]) if file.is_file() else r["said"] or "nothing to search today"
            if not file.is_file():
                note_why(state, project, r)
            elif project in COLLECTS:
                save(second_turn(state), load(second_turn(state), {}) | {project: r["day"]})
        except Refused as e:
            report[name] = str(e)
            note_why(state, project, r | {"code": 1, "said": str(e)})
            continue
        finally:
            seconds.append((name, folder))
        keep_tables(state, name, folder)
    for name, folder in seconds:
        if again := keep_again(state, name, folder):
            report[name] += f"; measured again: {again}"
    return report


def leads(state: Path, told=False, kind="leads", before="9", soon=False) -> str:
    """The notice with the leads that nobody was told about yet. With `told`, it also writes down that it went out. With `soon`, only the ones that lose their worth in days."""
    out = []
    for file in sorted(state.glob("searches/*/*.json")):
        s = load(file, {})
        fresh = [x for x in s.get(kind, []) if not x.get("told") and (x.get("soon") or not soon)] if file.parent.name < before else []
        for x in fresh:
            out += [f"### {s['project']}, {s['day']}: {x['what']['en']}", "", x["what"]["pt"], "", f"`{x['id']}`, by the rule in [{s['rule']}](https://github.com/klucilla/old-light/blob/main/{s['rule']})", "",
                    "| Number | |", "| --- | --- |", *(f"| {k} | {v} |" for k, v in x["numbers"].items()), "", *(f"- {u}" for u in x["links"]), ""]
            x["told"] = True
        if fresh and told:
            save(file, s)
    return "\n".join([FIRST[kind], "", *out]) if out else ""


def known(state: Path, now: dt.datetime, told=False) -> str:
    """What was seen again, all together, once a week: on Monday, or on the first run after it, with everything up to Sunday."""
    return leads(state, told, "known", f"{now.date() - dt.timedelta(days=now.weekday()):%Y-%m-%d}")


def publish(state: Path, results: Path, photos: Path, now: dt.datetime) -> dict:
    day = f"{now:%Y-%m-%d}"
    index = load(state / "index.json", {"last": None, "projects": {}})
    report = {}
    for r, project, folder in arrived(results, day):
        if project not in (*PROJECTS, NIGHT):
            continue
        told = project != NIGHT and load(kept(state, day, project), {}).get("kind")
        line = index["projects"].setdefault(project, {"day": None, "read": None})
        line["problem"] = None
        try:
            sound(r, folder)
            if r["code"] == 0 and project == NIGHT:
                n = check_night(folder / "out", now)
                save(night_file(state, n["night"]), n)
                line["day"] = n["night"]
            elif r["code"] == 0:
                story = check(folder / "out", day)
                again = story["photos"][2]["file"] in told_before(state, project)
                if told == "new":  # one a day. What came later is told tomorrow, so its tables are not kept
                    line["read"] = index["last"] = r["at"]
                    report[project] = "nothing new yet" if again else "one more, for tomorrow"
                    continue
                need(not again, "now: this photo was already shown")
                take(state, photos, folder / "out", project, day, {"day": day, "project": project, "kind": "new", **story})
                line["day"] = day
            report[project] = "new" if r["code"] == 0 else "nothing new yet"
        except Refused as e:
            line["problem"] = report[project] = str(e)
            continue
        line["read"] = index["last"] = r["at"]
        if project != NIGHT and (folder / "out" / "search.json").is_file():  # a collector that also searches, like the one of Witness
            try:
                report[project] += "; " + keep_search(state, project, day, check_search(folder / "out" / "search.json", project), r["at"])
            except Refused as e:  # the story and its tables are good all the same: without them it would be told again
                line["problem"] = str(e)
                report[project] += f"; {e}"
        keep_tables(state, project, folder)
    for _, project, folder in arrived(results, day):
        if again := keep_again(state, project, folder):
            report[project] = f"{report.get(project, '')}; measured again: {again}"
    if now.hour >= LAST_CALL:
        for project in PROJECTS:
            if not kept(state, day, project).is_file() and (name := from_archive(state, photos, project, day)):
                index["projects"].setdefault(project, {"day": None, "read": None, "problem": None})["day"] = day
                report[project] = f"{report.get(project, 'no collector')}; from the archive: {name}"
    save(state / "index.json", index)
    save(state / "opens.json", calendar(state, now))
    return report


# ---------------------------------------------------------------- the photos: one commit, rewritten every time

def wanted(state: Path) -> dict[str, int]:
    """The photos worth keeping, newest days first, up to the size of the shelf."""
    keep, total = {}, 0
    for day in sorted((d for d in state.glob("stories/*") if d.is_dir()), reverse=True):
        new = {p["file"]: p["bytes"] for f in day.glob("*.json") for p in json.loads(f.read_text(encoding="utf-8"))["photos"] if p["file"] not in keep}
        if total + sum(new.values()) > SHELF:
            break
        keep |= new
        total += sum(new.values())
    return keep


def rewrite_photos(state: Path, photos: Path, repo: Path, old: str | None) -> str:
    """A commit with no parent. Photos already on the branch are named, not downloaded."""
    def git(*args, text=""):  # bytes, because Windows would change the line ends
        return subprocess.run(["git", "-C", str(repo), *args], input=text.encode(), check=True, stdout=subprocess.PIPE).stdout.decode().strip()

    have = {}
    if old:
        for line in git("ls-tree", old).splitlines():
            meta, name = line.split("\t")
            have[name] = meta.split()[2]
    for f in photos.glob("*.webp"):
        have[f.name] = git("hash-object", "-w", str(f.resolve()))
    keep = wanted(state)
    lost = [n for n in keep if n not in have]
    if lost:
        print(f"{len(lost)} photos of older stories are not on the branch: {lost[:3]}")
    tree = git("mktree", "--missing", text="".join(f"100644 blob {have[n]}\t{n}\n" for n in sorted(keep) if n in have))
    return git("commit-tree", tree, "-m", f"Photos of the daily stories: {len(keep) - len(lost)}, {sum(keep.values()) / 1e6:.1f} MB")


# ---------------------------------------------------------------- the site: one small file per day, and the photos

def key(question: dict) -> str:
    """What the device of the visitor keeps: two stories with the same question are the same story for who has seen one."""
    return hashlib.sha256(question["pt"].strip().lower().encode()).hexdigest()[:8]


def deck(state: Path, photos: Path, out: Path, project: str, today: str, links: share.Pictures) -> dict:
    """The page of a project: what opens each day, and every story in the order of the deck, news first. The plan is only read here."""
    scenes = ROOT / "site/src/scenes" / project / "examples"
    stories = {}
    for name in opens.ready(project):
        kind, short = name.split("/")
        if kind == "example":
            example = json.loads((scenes / f"{short}.json").read_text(encoding="utf-8"))
            stories[name] = {"key": key(example["phrase"]), "share": links.example(project, short, example)}
            continue
        try:
            story = check(shelf(project) / short)
        except Refused as e:
            print(f"::warning::{project}, archive {short}: {e}")
            continue
        raw = json.loads((shelf(project) / short / "story.json").read_text(encoding="utf-8"))
        for p, file in zip(story["photos"], raw["photos"]):
            shutil.copyfile(shelf(project) / short / file["file"], out / "photos" / p["file"])
        stories[name] = {"key": key(story["question"]), "project": project, "kind": "archive", "name": short, **story, "share": links.story(story, out / "photos")}
    news, asked = {}, {s["key"] for s in stories.values()}
    since = f"{dt.date.fromisoformat(today) - dt.timedelta(days=NEWS)}"
    for file in sorted(state.glob(f"stories/*/{project}.json"), reverse=True):
        story = json.loads(file.read_text(encoding="utf-8"))
        if story["kind"] != "new" or file.parent.name < since or key(story["question"]) in asked:
            continue
        if all((photos / p["file"]).is_file() for p in story["photos"]):
            asked.add(key(story["question"]))
            news[f"day/{file.parent.name}"] = {"key": key(story["question"]), **story, "share": links.story(story, photos)}
    plan = load(state / "opens.json", {}).get(project, {})
    yesterday = f"{dt.date.fromisoformat(today) - dt.timedelta(days=1)}"
    return {
        "opens": {d: n for d, n in plan.items() if d >= yesterday and n in stories},
        "hold": opens.held(list(stories)),
        "order": [*news, *opens.spread(list(stories), opens.ideas(project))],
        "stories": news | stories,
    }


def for_site(state: Path, photos: Path, out: Path, now: dt.datetime) -> int:
    """What the site copies. A file that does not open is left out: a bad day never stops the site."""
    shutil.rmtree(out, ignore_errors=True)
    days, links = {}, share.Pictures(out / "share")
    for file in sorted(state.glob("stories/*/*.json")):
        try:
            story = json.loads(file.read_text(encoding="utf-8"))
            need(DATE.fullmatch(file.parent.name) and file.stem in PROJECTS, "a name that the site does not know")
            for p in story["photos"]:
                if (photos / p["file"]).is_file():
                    (out / "photos").mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(photos / p["file"], out / "photos" / p["file"])
                else:
                    p["gone"] = True  # it left the shelf. The words and the link stay
            story["share"] = links.story(story, photos)
            days.setdefault(file.parent.name, {})[file.stem] = story
        except (Refused, ValueError, KeyError, TypeError) as e:
            print(f"::warning::{file.parent.name}, {file.name}: {type(e).__name__} {e}")
    nights = {}
    for file in sorted(state.glob("nights/*.json")):
        try:
            opened = dt.date.fromisoformat(file.stem) + dt.timedelta(days=night.WAIT)
            nights[f"{opened}"] = {"opened": f"{opened}", **json.loads(file.read_text(encoding="utf-8"))}
        except (ValueError, TypeError) as e:
            print(f"::warning::{file.name}: {type(e).__name__} {e}")
    for day, stories in days.items():
        save(out / f"{day}.json", {"day": day, "stories": [stories[p] for p in PROJECTS if p in stories], "night": nights.get(day)})
    searched = {}
    for file in sorted(state.glob("searches/*/*.json")):
        try:
            s = json.loads(file.read_text(encoding="utf-8"))
            need(DATE.fullmatch(file.parent.name) and file.stem in PROJECTS, "a name that the site does not know")
            searched.setdefault(file.parent.name, []).append({"project": file.stem, "looked": s["looked"], "of": s["of"], "leads": len(s["leads"]), **({"known": len(s["known"])} if s.get("known") else {})})
        except (Refused, ValueError, KeyError, TypeError) as e:
            print(f"::warning::the search in {file.parent.name}, {file.name}: {type(e).__name__} {e}")
    if searched:
        save(out / "searches.json", [{"day": d, "by": searched[d]} for d in sorted(searched, reverse=True)[:7]])
    if days:
        index = load(state / "index.json", {})
        news = {p: day for day, stories in sorted(days.items()) for p, s in stories.items() if s.get("kind") == "new"}  # the last day with news of each one
        save(out / "index.json", {"last": index.get("last"), "projects": index.get("projects", {}), "days": sorted(days, reverse=True), "news": news})
    (out / "photos").mkdir(parents=True, exist_ok=True)
    for project in PROJECTS:
        try:
            file = out / "deck" / f"{project}.json"
            file.parent.mkdir(exist_ok=True)
            file.write_text(json.dumps(deck(state, photos, out, project, opens.today(now), links), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        except (Refused, OSError, ValueError, KeyError, TypeError) as e:  # its page then shows the examples, as before
            print(f"::warning::the deck of {project}: {type(e).__name__} {e}")
    try:
        pages(links, days, photos)
    except Exception as e:  # these links then show the picture of the site
        print(f"::warning::the pictures of the links: {type(e).__name__} {e}")
    print(f"{links.draw()} pictures for the links")
    return len(days)


def pages(links: share.Pictures, days: dict, photos: Path) -> None:
    """The links of the pages themselves: `page-stars` and so on. The home page has its own picture in the site."""
    scenes = ROOT / "site/src/scenes"
    for project in PROJECTS:
        content = json.loads((scenes / project / "content.json").read_text(encoding="utf-8"))
        if not content["examples"]:
            continue
        first = content["examples"][0]
        links.example(project, first, json.loads((scenes / project / "examples" / f"{first}.json").read_text(encoding="utf-8")), f"page-{project}", content["question"])
    words = json.loads((scenes / "adopt/words.json").read_text(encoding="utf-8"))
    links.example(".", "adopt", {**words, "seal": "known"}, "page-adopt", ADOPT)
    cards = [(f, json.loads(f.read_text(encoding="utf-8"))) for f in sorted(scenes.glob("*/findings/*.json"))]
    for f, card in cards:
        weak = any(re.search(r"^claim:\s*(>-\s*)?weak candidate", (ROOT / "claims" / f"{c}.yaml").read_text(encoding="utf-8"), re.I | re.M) for c in card["claims"])
        links.finding(card, f"finding-{f.stem}", ROOT / "site/public/data/findings" / f.stem, weak=weak)
    if cards:
        f, card = min(cards, key=lambda x: (x[1]["order"], bool(x[1].get("drawn"))))
        links.finding(card, "page-findings", ROOT / "site/public/data/findings" / f.stem, FOUND)
    if days:
        newest = sorted(days[max(days)].values(), key=lambda s: s["kind"] != "new")
        links.story(newest[0], photos, "page-today", TODAY)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("plan", "collect", "again", "publish", "keep", "leads", "told", "known", "known-told", "photos", "site", "check", "shelf"))
    parser.add_argument("folder", type=Path, nargs="?")
    for name in ("state", "result", "results", "photos", "repo", "out", "slow"):
        parser.add_argument(f"--{name}", type=Path)
    parser.add_argument("--project", choices=(*PROJECTS, NIGHT, *(p + SEARCH for p in PROJECTS)))
    parser.add_argument("--old", default=None)
    parser.add_argument("--soon", action="store_true")
    parser.add_argument("--now", type=dt.datetime.fromisoformat, default=dt.datetime.now(dt.UTC))
    a = parser.parse_args()
    if a.step == "plan":
        p = plan(a.state, a.now, load(a.slow, []) if a.slow else None)
        print(f"projects={json.dumps(p['projects'])}\nsearches={json.dumps(p['searches'])}\nalone={json.dumps(p['alone'])}\npublish={'yes' if p['publish'] else 'no'}")
    elif a.step == "collect":
        r = collect(a.project, a.state, a.result, a.now)
        if r["code"] not in (0, NOTHING_NEW):
            print(f"::warning title={a.project}::{r['said']}")
    elif a.step == "again":
        for lead, x in second(a.project, a.state, a.result, a.now).items():
            print(f"{lead}: {x['failed'] if 'failed' in x else 'still there' if x.get('passes') else 'gone'}")
    elif a.step == "publish":
        for project, what in publish(a.state, a.results, a.photos, a.now).items():
            print(f"- **{project}**: {what}")
    elif a.step == "keep":
        for project, what in keep(a.state, a.results, a.now).items():
            print(f"- **{project}**: {what}")
    elif a.step == "leads":
        print(leads(a.state, soon=a.soon))
    elif a.step == "told":
        leads(a.state, told=True, soon=a.soon)
    elif a.step == "known":
        print(known(a.state, a.now))
    elif a.step == "known-told":
        known(a.state, a.now, told=True)
    elif a.step == "photos":
        print(rewrite_photos(a.state, a.photos, a.repo, a.old))
    elif a.step == "site":
        print(f"{for_site(a.state, a.photos, a.out, a.now)} days for the site")
    elif a.step == "shelf":
        found = stock()
        for project, x in found.items():
            print(f"{project}: {len(x['ready'])} ready, {len(x['again'])} not", *x["again"], sep="\n  ")
        if a.out:
            sheet([shelf(p) / n for p in ([a.project] if a.project else PROJECTS) for n in found[p]["ready"]], a.out)
    else:
        try:
            raw = load(a.folder / "story.json", {})
            check(a.folder, raw.get("day"))
        except Refused as e:
            print(f"No: {e}")
            return 1
        print("It passes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
