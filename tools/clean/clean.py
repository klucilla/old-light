"""Shows what could leave the folder of the project, and why the rest stays. It touches nothing unless a person approves a list and types a word.

    python -X utf8 tools/clean/clean.py                                   shows
    python -X utf8 tools/clean/clean.py --out captures/clean-list.json    shows, and writes the list to approve
    python -X utf8 tools/clean/clean.py clean captures/clean-list.json    sends an approved list to the Recycle Bin of Windows
    python -X utf8 tools/clean/clean.py prove modules/worlds/raw/a.bin    two readings from the disk, and the line for proofs.csv
    python -X utf8 tools/clean/clean.py --draft                           shows, with the lines of done/ that are beside this file and not in main yet

Only the standard library. The rules are in README.md, what stays is in keep.json, what can be downloaded again is in proofs.csv,
and what a session says that it does not use any more is in done/.
"""

import argparse
import csv
import ctypes
import hashlib
import json
import mmap
import os
import re
import stat
import subprocess
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from fnmatch import fnmatchcase
from pathlib import Path, PureWindowsPath

HERE = Path(__file__).resolve().parent
QUIET = 48 * 3600  # seconds without any change before a worktree counts as left alone
STALE = 7 * 86400  # a list older than this is made again
PART = 1 << 30  # bytes sent to the Recycle Bin at a time, unless one file alone is larger
SPARE = 0.1  # of the Recycle Bin, never filled
LONGEST = 250  # letters in a path: past 260 Windows may delete for good
LIST = "clean-list"

DATA = re.compile(r"modules/[^/]+/(raw|cache)/")
BUILD = re.compile(r"(site/(dist|test-results|playwright-report)|(.+/)?\.pytest_cache)/?$")
# Not in the owner's order. Each one is made again by one command
REMADE = re.compile(r"(.+/)?(node_modules|\.venv|__pycache__|\.ruff_cache|\.vite)/?$|site/(public/daily|\.daily)/?$")
# These two may also leave alone, from a worktree that is finished: the owner said so on 29 December 2026
ALONE = re.compile(r"(.+/)?(node_modules|\.venv)$")
# Who may say that the data of a module are not in use any more
OWNERS = {"luz-1": "planets", "luz-2": "witness", "luz-3": "stars", "luz-4": "asteroids", "luz-5": "worlds"}


class Refused(Exception):
    """The program does not go on with this."""


# --- Places ----------------------------------------------------------------------------------------------------------------------


def is_link(path: str | Path) -> bool:
    """A junction, a symbolic link, a mount point or a file that lives in a cloud. Nothing here ever goes through one."""
    s = os.lstat(path)
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, "st_file_attributes", 0) & 0x400)


def folders(*names: str) -> list[Path]:
    return [Path(os.path.realpath(v)) for v in (os.environ.get(n) for n in names) if v]


def check_root(root: Path) -> Path:
    """The folder of the project, and never a folder of Windows or of a person."""
    if Path(os.path.realpath(root)) != root or not (root / ".git").is_dir():
        raise Refused(f"{root} is not the folder of a project")
    if len(root.parts) < 3:
        raise Refused(f"{root} is too close to the root of the disk")
    system = folders("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData", "APPDATA", "LOCALAPPDATA")
    for bad in [*system, *folders("USERPROFILE", "HOME"), Path.home()]:
        if root == bad or root in bad.parents or (bad in system and bad in root.parents):
            raise Refused(f"{root} is, holds or is inside {bad}")
    return root


def find_root(start: Path = HERE) -> Path:
    """The main checkout, even when the program runs from a worktree."""
    return check_root(Path(os.path.realpath(git(start, "rev-parse", "--path-format=absolute", "--git-common-dir").strip())).parent)


def guard(root: Path, name: str, link: bool = False) -> Path:
    """From a name in a list to a place on the disk. Everything that leaves goes through here, just before it leaves.

    With `link`, the last part has to be a junction, and it is the junction itself that is meant."""
    pure = PureWindowsPath(name)
    if not name or pure.drive or pure.root or name.startswith(("/", "\\")):
        raise Refused(f"{name!r}: only names inside the project")
    if re.search(r'[:*?"<>|\x00-\x1f]', name):
        raise Refused(f"{name!r}: a letter that Windows reads in another way")
    parts = re.split(r"[\\/]", name)
    if any(p in ("", ".", "..") or p != p.rstrip(". ") for p in parts):
        raise Refused(f"{name!r}: not a plain name")
    low = [p.casefold() for p in parts]
    if ".git" in low or "claims" in low or "hunts" in low or low in ([".claude"], [".claude", "worktrees"], ["modules"], ["site"], ["captures"]):
        raise Refused(f"{name!r}: this always stays")
    check_root(root)
    place = root
    for n, p in enumerate(parts, 1):
        place = place / p
        if not os.path.lexists(place):
            raise Refused(f"{name!r}: it is not there")
        if link and n == len(parts):
            if not (os.path.isjunction(place) and ALONE.match(name)):
                raise Refused(f"{name!r}: is not the junction of a node_modules or .venv")
            return place  # everything before it was looked at
        if is_link(place):
            raise Refused(f"{name!r}: goes through a link")
    real = os.path.realpath(place)
    if os.path.normcase(real) != os.path.normcase(str(place)) or root not in Path(real).parents:
        raise Refused(f"{name!r}: is in fact {real}")
    return place


@dataclass
class Seen:
    name: str  # from the folder where the walk began, with /
    bytes: int
    when: int  # when it was changed, in nanoseconds
    born: int = 0  # when it was made here. A copy keeps the old `when`, and only this one says that it is new


def seen(name: str, s: os.stat_result) -> Seen:
    return Seen(name, s.st_size, s.st_mtime_ns, getattr(s, "st_birthtime_ns", 0))


def walk(top: Path) -> tuple[list[Seen], list[str]]:
    """The files under a folder and what could not be entered: links, and folders that Windows does not open. With pauses, for the disk."""
    files, closed, left, count = [], [], [top], 0
    while left:
        folder = left.pop()
        try:
            entries = list(os.scandir(folder))
        except OSError:
            closed.append(folder.relative_to(top).as_posix())
            continue
        for e in entries:
            name = Path(e.path).relative_to(top).as_posix()
            if is_link(e.path):
                closed.append(name)
            elif e.is_dir(follow_symlinks=False):
                left.append(Path(e.path))
            else:
                s = os.lstat(e.path)
                files.append(seen(name, s))
            count += 1
            if count % 500 == 0:
                time.sleep(0.005)
    return files, closed


def mark(files: list[Seen]) -> str:
    """Changes when a file enters, leaves, grows or is written again."""
    text = "\n".join(f"{f.name}|{f.bytes}|{f.when}" for f in sorted(files, key=lambda f: f.name))
    return hashlib.sha256(text.encode()).hexdigest()[:24]


def sha256(file: Path) -> str:
    total = hashlib.sha256()
    with file.open("rb") as f:
        while block := f.read(1 << 23):
            total.update(block)
            time.sleep(0.002)
    return total.hexdigest()


def straight(file: Path) -> str:
    """The SHA-256 of what is on the disk, and not of the copy that Windows keeps in memory."""
    if sys.platform != "win32":
        return sha256(file)
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.restype, k.CreateFileW.argtypes = ctypes.c_void_p, [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    k.ReadFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = k.CreateFileW(str(file), 0x80000000, 7, None, 3, 0x20000000 | 0x08000000, None)  # read, shared, what exists, without the memory of Windows
    if handle in (None, ctypes.c_void_p(-1).value):
        raise Refused(f"{file.name} does not open: error {ctypes.get_last_error()}")
    total, seen, got = hashlib.sha256(), 0, ctypes.c_uint32()
    try:
        with mmap.mmap(-1, 1 << 23) as block:  # begins at a whole page, as this way of reading asks
            place = ctypes.c_char.from_buffer(block)
            while True:
                if not k.ReadFile(handle, ctypes.addressof(place), 1 << 23, ctypes.byref(got), None):
                    raise Refused(f"{file.name} stopped at {seen}: error {ctypes.get_last_error()}")
                if not got.value:
                    break
                total.update(block[: got.value])
                seen += got.value
            del place
    finally:
        k.CloseHandle(handle)
    if seen != file.stat().st_size:
        raise Refused(f"{file.name}: only {seen} bytes came")
    return total.hexdigest()


def together(place: Path, files: list[Seen], one=sha256) -> str:  # noqa: ANN001
    """One fingerprint for a whole folder: of the sorted list of names, sizes and fingerprints."""
    lines = [f"{f.name}|{f.bytes}|{one(place / f.name)}" for f in sorted(files, key=lambda f: f.name)]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def prove(root: Path, name: str) -> str:
    """The first columns of a line of proofs.csv. A folder gets one line for all of it, and its name ends with /."""
    place = Path(os.path.realpath(name))
    tree = next((t for t in [*place.parents] if (t / ".git").exists()), None)
    if not tree or not (tree == root or root in tree.parents):
        raise Refused(f"{name}: not in the project")
    inside = place.relative_to(tree).as_posix()
    if not DATA.match(inside + "/"):
        raise Refused(f"{name}: only what is in raw/ and cache/ needs a proof")
    if place.is_dir():
        files, closed = walk(place)
        if closed or not files:
            raise Refused(f"{name}: is empty, or has a link inside")
        size, both = sum(f.bytes for f in files), [together(place, files, straight) for _ in range(2)]
        inside += "/"
    else:
        size, both = place.stat().st_size, [straight(place) for _ in range(2)]
    if both[0] != both[1]:
        raise Refused(f"{name}: the two readings are not the same. The memory of this computer may be faulty")
    return f"{inside},{size},{both[0]}"


# --- Git, only questions ---------------------------------------------------------------------------------------------------------


def git(where: Path, *words: str, check: bool = True) -> str:
    # Without the optional locks, not even `git status` writes in the folder of another session
    done = subprocess.run(["git", "-C", str(where), *words], capture_output=True, encoding="utf8", env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    if check and done.returncode:
        raise Refused(f"git {' '.join(words)}: {done.stderr.strip()}")
    return done.stdout


def yes(where: Path, *words: str) -> bool:
    return subprocess.run(["git", "-C", str(where), *words], capture_output=True).returncode == 0


@dataclass
class Hub:
    """GitHub, as it is now. `None` when it did not answer, and then nothing that depends on it may leave."""

    heads: dict[str, str] | None  # branch: commit
    asked: set[str] | None  # branches of open pull requests, both ends


def ask_github(root: Path) -> Hub:
    done = subprocess.run(["git", "-C", str(root), "ls-remote", "--heads", "origin"], capture_output=True, encoding="utf8")
    heads = None if done.returncode else {n.removeprefix("refs/heads/"): c for c, n in (line.split("\t") for line in done.stdout.splitlines())}
    try:
        done = subprocess.run(["gh", "pr", "list", "--state", "open", "--limit", "500", "--json", "headRefName,baseRefName"], cwd=root, capture_output=True, encoding="utf8")
        asked = None if done.returncode else {p[k] for p in json.loads(done.stdout) for k in ("headRefName", "baseRefName")}
    except OSError:
        asked = None
    return Hub(heads, asked)


class Repo:
    def __init__(self, root: Path, hub: Hub, keep: dict, proofs: list[dict], now: float):
        self.root, self.hub, self.keep, self.now = root, hub, keep, now
        self.proofs = {p["file"]: p for p in proofs}
        main = (hub.heads or {}).get("main")
        self.main = main if main and yes(root, "cat-file", "-e", f"{main}^{{commit}}") else "refs/remotes/origin/main"
        self.trees = self._trees()
        self.published = self._published()
        self.sums = self._sums()
        self.done: list[Done] = []
        self.reached: list[Path] = []  # what the links of the worktrees point to
        self.current = self.main == main  # what GitHub has now is here, and not an older copy

    def _trees(self) -> list[dict]:
        out = []
        for block in git(self.root, "worktree", "list", "--porcelain").split("\n\n"):
            t = dict(line.partition(" ")[::2] for line in block.splitlines())
            if t:
                out.append({"path": Path(t["worktree"]), "head": t.get("HEAD", ""), "branch": t.get("branch", "").removeprefix("refs/heads/"), "locked": "locked" in t})
        return out

    def _published(self) -> dict[str, float]:
        """Name of each picture on the branch `captures`, without its ending, and when it last went there."""
        out: dict[str, float] = {}
        for line in git(self.root, "ls-tree", "-r", "--name-only", "refs/remotes/origin/captures", check=False).splitlines():
            if m := re.fullmatch(r"[^/]+/(\d{8}T\d{4})/([^/]+)\.webp", line):
                when = datetime.strptime(m[1], "%Y%m%dT%H%M").replace(tzinfo=UTC).timestamp() + 60
                out[m[2]] = max(when, out.get(m[2], 0))
        return out

    def _sums(self) -> set[tuple[str, str]]:
        """Module and name of the files whose fingerprint a hunt already keeps on main."""
        out = set()
        for line in git(self.root, "ls-tree", "-r", "--name-only", self.main, check=False).splitlines():
            if m := re.fullmatch(r"modules/([^/]+)/hunts/.*-sums\.csv", line):
                out |= {(m[1], row.split(",")[0]) for row in git(self.root, "show", f"{self.main}:{line}").splitlines()[1:]}
        return out

    def read_done(self) -> list[tuple[str, str]]:
        """Name and text of each file of done/, always as it is on main and never from a worktree."""
        names = git(self.root, "ls-tree", "--name-only", self.main, "tools/clean/done/", check=False).splitlines()
        return [(n.rsplit("/", 1)[1], git(self.root, "show", f"{self.main}:{n}")) for n in names]

    def merged(self, commit: str) -> bool:
        return bool(commit) and yes(self.root, "merge-base", "--is-ancestor", commit, self.main)

    def on_github(self, commit: str) -> bool:
        return any(yes(self.root, "merge-base", "--is-ancestor", commit, c) for c in {*(self.hub.heads or {}).values()} if yes(self.root, "cat-file", "-e", f"{c}^{{commit}}"))


# --- What a session does not use any more -----------------------------------------------------------------------------------------


@dataclass
class Done:
    """One line of done/<session>.csv. Reading a file leaves no mark on the disk, so only the session can say this."""

    session: str
    folder: str  # with / at the end, or one file
    date: str
    why: str
    refused: str = ""

    @property
    def since(self) -> float:
        """A day without an hour counts from its first minute: a file of that same day may be newer than the line."""
        return datetime.fromisoformat(self.date).timestamp()

    def covers(self, name: str) -> bool:
        return name == self.folder or (self.folder.endswith("/") and (name + "/").startswith(self.folder))

    def said(self) -> str:
        return f"{self.session}|{self.folder}|{self.date}|{self.why}"


def wrong(d: Done, now: float) -> str:
    """Why a line does not count, or nothing."""
    if d.session not in OWNERS:
        return "the name of the file is not the one of a session"
    pieces = d.folder.removesuffix("/").split("/")
    if re.search(r'[\\:*?"<>|\x00-\x1f]', d.folder) or any(p in ("", ".", "..") or p != p.strip().rstrip(".") for p in pieces):
        return "not a plain name inside the project"
    if not DATA.match(d.folder) or pieces[2] not in ("raw", "cache"):
        return "only what is in raw/ and cache/ of a module"
    if pieces[1] != OWNERS[d.session]:
        return f"{d.session} speaks only for {OWNERS[d.session]}"
    if not re.fullmatch(r"\d{4}-\d\d-\d\d(T\d\d:\d\d)?", d.date):
        return "the date is not like 2026-12-29 or 2026-12-29T15:30"
    try:
        since = d.since
    except ValueError:
        return "there is no such day"
    if since > now:
        return "the date is in the future"
    return "" if d.why.strip() else "it does not say why"


def lines_of(files: list[tuple[str, str]], now: float) -> list[Done]:
    out = []
    for name, text in files:
        session = name.removesuffix(".csv")
        rows = list(csv.reader(text.removeprefix("\ufeff").splitlines()))
        if not rows or rows[0] != ["folder", "date", "why"]:
            out.append(Done(session, "", "", "", f"{name}: the first line is not folder,date,why"))
            continue
        for row in rows[1:]:
            if len(row) != 3:
                out.append(Done(session, ",".join(row), "", "", "not three columns"))
            else:
                d = Done(session, *row)
                d.refused = wrong(d, now)
                out.append(d)
    return out


def left(tree: Path, d: Done, now: float) -> str:
    """Why this line does not hold in this worktree, or nothing. It looks at every file of the folder, also at the ones that have no proof."""
    place = tree
    for p in d.folder.removesuffix("/").split("/"):
        place = place / p
        if not os.path.lexists(place):
            return "not there"
        if is_link(place):
            return "goes through a link"
    if place.is_dir() != d.folder.endswith("/"):
        return "a folder ends with /, and a file does not"
    files, closed = walk(place) if place.is_dir() else ([seen("", os.lstat(place))], [])
    if closed:
        return "there is a link or a closed folder inside"
    if not files:
        return "empty"
    last = max(max(f.when, f.born) for f in files) / 1e9
    if last >= d.since:
        return f"used again: a file of {datetime.fromtimestamp(last):%Y-%m-%d %H:%M} is newer than the line"
    if now - last < QUIET:
        return f"a file of {(now - last) / 3600:.0f} hours ago, less than {QUIET // 3600}"
    return ""


# --- What could leave ------------------------------------------------------------------------------------------------------------

OUT, LATER, UNPROVEN, STAYS, OTHER = "out", "later", "unproven", "stays", "not in the order"


@dataclass
class Item:
    path: str  # from the root of the project
    folder: str  # the line of the table
    kind: str  # data, capture, build, remade, link, worktree or other
    bytes: int
    files: int
    verdict: str
    why: str
    mark: str = ""
    said: str = ""  # the line of done/ that lets it leave a worktree in use


def seal_of(files: list[Seen], said: str) -> str:
    """The mark of a thing. With a line of done/, it also changes when the line changes."""
    return hashlib.sha256(f"{mark(files)}|{said}".encode()).hexdigest()[:24] if said else mark(files)


def in_use(repo: Repo, tree: dict, newest: float) -> str:
    """Why a session may still need this worktree, or nothing."""
    if tree["locked"]:
        return "the worktree is locked"
    if git(tree["path"], "status", "--porcelain"):
        return "changes that were not saved"
    if repo.hub.heads is None:
        return "GitHub did not answer"
    if not repo.on_github(tree["head"]):
        return "a commit that is not on GitHub"
    if not repo.merged(tree["head"]):
        return "its branch is not in main yet"
    if repo.now - newest < QUIET:
        return f"changed {max(0, repo.now - newest) / 3600:.0f} hours ago, less than {QUIET // 3600}"
    return ""


def named(repo: Repo, name: str) -> str:
    """The reason, for a picture that the owner said by name that may leave, though it has no copy."""
    return next((rule["why"] for rule in repo.keep.get("leave", []) if name.startswith("captures/") and fnmatchcase(name, rule["match"])), "")


def held(repo: Repo, name: str) -> str:
    """The reason why a rule of keep.json holds a file, or nothing. `but` is what the owner took out of a rule by name, and it still needs its proof."""
    return next((r["why"] for r in repo.keep["files"] if fnmatchcase(name, r["match"]) and not any(fnmatchcase(name, b) for b in r.get("but", []))), "")


def judge(repo: Repo, tree: Path, name: str, f: Seen) -> tuple[str, str, str]:
    """Kind, verdict and reason of one file that git ignores. `name` begins at the worktree."""
    kind = "data" if DATA.match(name) else "capture" if name.startswith("captures/") else "build" if BUILD.match(name.rsplit("/", 1)[0]) else "other"
    if kind == "data" and (name.split("/")[1], name.rsplit("/", 1)[1]) in repo.sums:
        return kind, UNPROVEN, "fingerprint kept, download not tested: IRSA"
    if why := held(repo, name):
        return kind, STAYS, why
    if kind == "capture":
        if why := named(repo, name):
            return kind, OUT, why
        parts = name.split("/")
        if len(parts) == 2 and f.when / 1e9 <= repo.published.get(Path(parts[1]).stem, 0):
            return kind, OUT, "used: its light copy is on the branch captures"
        return kind, UNPROVEN, "not on the branch captures, or changed after that"
    if kind == "data":
        if p := repo.proofs.get(name):
            if not complete(p):
                return kind, UNPROVEN, "its proof is not complete"
            if f.bytes != int(p["bytes"]) or sha256(tree / name) != p["sha256"]:
                return kind, UNPROVEN, "the file is not the one of its proof"
            return kind, OUT, f"fingerprint kept, and downloaded again in part on {p['tested'][:10]}"
        return kind, UNPROVEN, "no fingerprint or no address in the repository"
    return kind, OTHER, ""


def complete(p: dict) -> bool:
    return bool(p["url"].startswith("https://") and re.fullmatch(r"[0-9a-f]{64}", p["sha256"]) and re.match(r"\d{4}-\d\d-\d\d", p["tested"]))


def whole_folders(repo: Repo, tree: Path, name: str, files: list[Seen], closed: list[str]) -> list[tuple[str, list[Seen], dict]]:
    """The folders in `name` that have one proof for all of it, and are still what the proof says. A rule of keep.json wins."""
    out = []
    for p in repo.proofs.values():
        folder = p["file"].rstrip("/")
        if not p["file"].endswith("/") or not (folder + "/").startswith(name + "/") or not complete(p):
            continue
        inside = folder[len(name) + 1 :] + "/" if folder != name else ""
        some = [Seen(f.name[len(inside) :], f.bytes, f.when, f.born) for f in files if f.name.startswith(inside)]
        if not some or any(c.startswith(inside) or inside.startswith(c + "/") for c in closed) or any(judge(repo, tree, f"{folder}/{f.name}", f)[1] == STAYS for f in some):
            continue
        if sum(f.bytes for f in some) == int(p["bytes"]) and together(tree / folder, some) == p["sha256"]:
            out.append((folder, some, p))
    return out


def line_of(name: str) -> str:
    """Which line of the table a file belongs to."""
    p = name.split("/")
    if DATA.match(name):
        return "/".join(p[:4]) + "/" if len(p) > 4 else "/".join(p[:3]) + "/ (loose files)"
    return "captures/" + (p[1] + "/" if len(p) > 2 else "") if p[0] == "captures" else name


def short(i: Item) -> str:
    """The same, for a table that a person reads."""
    tree = m[0] if (m := re.match(r"\.claude/worktrees/[^/]+/", i.folder)) else ""
    if i.verdict == OTHER or i.kind in ("remade", "link"):
        return (tree or "the main folder") + " (node_modules, .venv and the like)"
    return tree + (m[0] if (m := re.match(DATA, i.folder[len(tree):])) else i.folder[len(tree):])


def look_tree(repo: Repo, tree: dict) -> list[Item]:
    path, root = tree["path"], repo.root
    home = "" if path == root else path.relative_to(root).as_posix() + "/" if root in path.parents else None
    if home is None:
        return [Item(path.name, path.name, "worktree", 0, 0, STAYS, "outside the folder of the project")]
    if not path.is_dir():
        return [Item(home, home, "worktree", 0, 0, STAYS, "already gone from the disk, and git forgets it by itself")]
    listed = [n for n in git(path, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory").split("\0") if n]
    # Git may name a folder and also the ones inside it. Only the innermost ones count, or a file would be seen twice
    ignored = [n for n in listed if not n.startswith(".claude/worktrees") and not any(o != n and n.endswith("/") and o.startswith(n) for o in listed)]
    items: list[Item] = []
    walked: dict[str, list[Seen]] = {}  # the files of what may leave
    newest, blocked, links = 0.0, "", False  # `links` counts only the ones that hold the whole worktree

    def add(kind: str, name: str, folder: str, files: list[Seen], verdict: str, why: str) -> None:
        items.append(Item(home + name, home + folder, kind, sum(f.bytes for f in files), len(files), verdict, why, mark(files)))
        walked[home + name] = files

    for name in git(path, "ls-files", "-z").split("\0"):
        if name and os.path.lexists(path / name):
            newest = max(newest, os.lstat(path / name).st_mtime)
    for entry in ignored:
        name = entry.rstrip("/")
        if is_link(path / name):
            if home and ALONE.match(name) and os.path.isjunction(path / name):
                add("link", name, name + "/", [], OUT, f"only the junction, which has nothing of its own. It points to {inside_of(root, path / name)}, and that stays")
                items[-1].mark = hashlib.sha256(str(target(path / name)).casefold().encode()).hexdigest()[:24]  # another target, another list
                continue
            links = True
            repo.reached.append(Path(os.path.realpath(path / name)))
            add("other", name, name, [], STAYS, "a link: nobody touches it")
            continue
        if (path / name).is_dir():
            files, closed = walk(path / name)
        else:
            s = os.lstat(path / name)
            files, closed = [seen("", s)], []
        newest = max([newest, *(f.when / 1e9 for f in files if not Path(f.name or name).name.startswith(LIST))])
        links |= bool(closed)
        repo.reached += [Path(os.path.realpath(path / name / c)) for c in closed]
        if BUILD.match(name) or REMADE.match(name):
            build = bool(BUILD.match(name))
            alone = bool(home and ALONE.match(name))
            verdict, why = (OUT if build or alone else OTHER), "made again by one command"
            if (build or alone) and closed:
                verdict, why = STAYS, "there is a link or a closed folder inside"
            elif alone and any(len(str(path / name / f.name)) > LONGEST for f in files):
                verdict, why = STAYS, "a path inside is too long for the Recycle Bin"
            add("build" if build else "remade" if alone else "other", name, name + "/", files, verdict, why)
            continue
        proven = whole_folders(repo, path, name, files, closed) if (path / name).is_dir() else []
        for folder, some, p in proven:
            add("data", folder, line_of(folder + "/x"), some, OUT, f"one fingerprint kept for the folder, and tried again on {p['tested'][:10]}")
        for f in files:
            whole = f"{name}/{f.name}" if f.name else name
            if any(whole.startswith(folder + "/") for folder, *_ in proven):
                continue
            kind, verdict, why = judge(repo, path, whole, f)
            if kind == "other":
                same = whole == "CLAUDE.local.md" and (root / whole).is_file() and (root / whole).read_bytes() == (path / whole).read_bytes()
                why = "the same as in the main folder" if same else "private or unknown"
            if verdict != OUT and not (kind == "other" and why.startswith("the same")):
                blocked = blocked or whole
            add(kind, whole, line_of(whole) if kind != "other" else entry, [Seen("", f.bytes, f.when, f.born)], verdict, why)

    use = in_use(repo, tree, newest)
    if home and not use and not links and not blocked and not HERE.is_relative_to(path):
        files, _ = walk(path)
        alone = [i for i in items if i.kind == "link"]  # first the junctions, by themselves, so that no link is left when the folder goes
        return [*alone, Item(home.rstrip("/"), home, "worktree", sum(f.bytes for f in files), len(files), OUT, "its branch is in main and nobody uses it", mark(files))]
    holds = {d.said(): not left(path, d, repo.now) for d in repo.done if not d.refused} if use else {}
    for i in items:
        if i.verdict == OUT and use:
            if i.kind == "data" and (d := next((d for d in repo.done if holds.get(d.said()) and d.covers(i.path[len(home) :])), None)):
                i.said, i.why = d.said(), f"{d.session} does not use it since {d.date}; {i.why}"
                i.mark = seal_of(walked[i.path], i.said)
                continue
            if named(repo, i.path[len(home) :]) and all(repo.now - max(f.when, f.born) / 1e9 >= QUIET for f in walked[i.path]):
                continue  # the main folder is always in use, so here the 48 hours are the ones of the picture
            i.verdict, i.why = (OTHER, "leaves when its worktree is finished") if i.kind in ("remade", "link") else (LATER, f"in use: {use}")
    return items


def inside_of(root: Path, junction: Path) -> str:
    """Where a junction points, without the name of the person who uses this computer."""
    to = target(junction)
    return to.relative_to(root).as_posix() if root in to.parents else "a place outside the project"


def target(junction: Path) -> Path:
    return Path(os.readlink(junction).removeprefix("\\\\?\\"))


def look_branches(repo: Repo) -> list[dict]:
    """Labels already in main. The commits stay: only the name goes."""
    busy = {t["branch"] for t in repo.trees if t["branch"]}
    heads = repo.hub.heads
    form = "%(refname:short)%09%(objectname)%09%(committerdate:unix)%09%(upstream:short)"
    here = [line.split("\t") for line in git(repo.root, "for-each-ref", f"--format={form}", "refs/heads").splitlines()]
    seen = [("this computer", n, c, int(w), up.removeprefix("origin/")) for n, c, w, up in here]
    for name, commit in (heads or {}).items():
        when = git(repo.root, "show", "-s", "--format=%ct", commit, check=False).strip()
        seen.append(("GitHub", name, commit, int(when or 0), name))
    out = []
    for where, name, commit, when, up in seen:
        gone = where != "GitHub" and bool(up) and heads is not None and up not in heads
        if name in repo.keep["branches"]:
            why = repo.keep["branches"][name]
        elif heads is None:
            why = "GitHub did not answer"
        elif name in busy:
            why = "a worktree uses it"
        elif not repo.merged(commit):
            why = "not in main yet"
        elif repo.hub.asked is None or name in repo.hub.asked:
            why = "an open pull request uses it, or GitHub did not say"
        elif not gone and repo.now - when < QUIET and name not in repo.keep["asked"]:
            why = f"last commit less than {QUIET // 3600} hours ago"
        else:
            why = ""
        out.append({"where": where, "name": name, "commit": commit, "verdict": STAYS if why else OUT, "why": why or "already in main"})
    return out


def look(root: Path, hub: Hub, keep: dict, proofs: list[dict], now: float | None = None, draft: list[tuple[str, str]] | None = None) -> tuple[list[Item], list[dict], list[str]]:
    """Things, branches, and what became of each line of done/. `draft` takes the place of the lines on main, only to show."""
    repo = Repo(root, hub, keep, proofs, time.time() if now is None else now)
    if draft is not None or repo.current:
        repo.done = lines_of(repo.read_done() if draft is None else draft, repo.now)
    items = [i for t in repo.trees for i in look_tree(repo, t)]
    shared = [target(root / i.path) for i in items if i.kind == "link" and i.verdict != OUT]
    for i in items:  # a folder that a worktree in use reaches through a junction
        if i.verdict == OUT and any((root / i.path) == to or (root / i.path) in to.parents for to in shared):
            i.verdict, i.why = STAYS, "a worktree in use reaches it through a junction"
        if i.verdict == OUT and i.kind == "data" and any((root / i.path) == to or (root / i.path) in to.parents or to in (root / i.path).parents for to in repo.reached):
            i.verdict, i.why, i.said = STAYS, "a link reaches it", ""
    known = {t["path"].name for t in repo.trees}
    nest = root / ".claude" / "worktrees"
    for e in sorted(os.scandir(nest), key=lambda e: e.name) if nest.is_dir() else []:
        if e.name not in known:
            items.append(Item(f".claude/worktrees/{e.name}", f".claude/worktrees/{e.name}/", "other", 0, 0, STAYS, "git does not know this folder"))
    return items, look_branches(repo), report(repo, items, draft is not None)


def report(repo: Repo, items: list[Item], draft: bool) -> list[str]:
    """For each line of done/: who said it, when, and what it lets go."""
    if not draft and not repo.current:
        return ["The lines of done/ do not count now: what GitHub has in main is not on this computer. Run git fetch"]
    out = []
    for d in repo.done:
        if d.refused:
            out.append(f"| {d.folder or '-'} | {d.session} | {d.date or '-'} | | refused: {d.refused} |")
            continue
        size = sum(i.bytes for i in items if i.verdict == OUT and i.said == d.said())
        states = []
        for t in repo.trees:
            if t["path"].is_dir() and (why := left(t["path"], d, repo.now)) != "not there":
                states.append(f"{'main folder' if t['path'] == repo.root else t['path'].name}: {why or 'holds'}")
        out.append(f"| {d.folder} | {d.session} | {d.date} | {mb(size)} | {d.why}. {'; '.join(states) or 'not on the disk'} |")
    return ["| Not in use any more | Who said it | When | Out now, in MB | Why, and how it is now |", "| --- | --- | --- | ---: | --- |", *out] if out else []


def rules() -> tuple[dict, list[dict]]:
    with (HERE / "proofs.csv").open(encoding="utf8", newline="") as f:
        return json.loads((HERE / "keep.json").read_text("utf8")), list(csv.DictReader(f))


# --- The list --------------------------------------------------------------------------------------------------------------------


def seal(items: list[Item], branches: list[dict], made: float) -> dict:
    body = {
        "made": int(made),
        "items": [{"path": i.path, "kind": i.kind, "bytes": i.bytes, "files": i.files, "mark": i.mark} | ({"said": i.said} if i.said else {}) for i in items if i.verdict == OUT],
        "branches": [{k: b[k] for k in ("where", "name", "commit")} for b in branches if b["verdict"] == OUT],
    }
    return body | {"hash": stamp(body)}


def stamp(body: dict) -> str:
    return hashlib.sha256(json.dumps({k: v for k, v in body.items() if k != "hash"}, sort_keys=True).encode()).hexdigest()


def mb(n: int) -> str:
    return f"{n / 1e6:,.1f}" if n else "0"


def table(items: list[Item], branches: list[dict], long: bool = False) -> str:
    rows: dict[str, dict] = defaultdict(lambda: defaultdict(int))
    whys: dict[str, dict] = defaultdict(lambda: defaultdict(int))
    for i in items:
        line = i.folder if long else short(i)
        rows[line][i.verdict] += i.bytes
        whys[line][i.why] += i.bytes + 1
    out = ["| Folder | Out now | Later, a session uses it | No proof | Stays | Not in the order | Why |", "| --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    small = 0
    for folder, r in sorted(rows.items(), key=lambda x: -sum(x[1].values())):
        if not long and sum(r.values()) < 1e6 and not r[OUT]:
            small += 1
            continue
        why = "; ".join(w for w, _ in sorted(whys[folder].items(), key=lambda x: -x[1])[:2])
        out.append(f"| {folder} | {' | '.join(mb(r[v]) for v in (OUT, LATER, UNPROVEN, STAYS, OTHER))} | {why} |")
    if small:
        out.append(f"| {small} more, under 1 MB each, none to leave now | | | | | | `--long` shows them |")
    total = {v: sum(i.bytes for i in items if i.verdict == v) for v in (OUT, LATER, UNPROVEN, STAYS, OTHER)}
    out.append(f"| **Together, in MB** | {' | '.join(f'**{mb(n)}**' for n in total.values())} | |")
    for where in ("this computer", "GitHub"):
        mine = [b for b in branches if b["where"] == where]
        free = [b["name"] for b in mine if b["verdict"] == OUT]
        out += ["", f"Branches, {where}: {len(free)} of {len(mine)} already in main and free: {', '.join(free) or 'none'}"]
    return "\n".join(out)


# --- The Recycle Bin -------------------------------------------------------------------------------------------------------------


class FileOp(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p), ("wFunc", ctypes.c_uint), ("pFrom", ctypes.c_void_p), ("pTo", ctypes.c_void_p), ("fFlags", ctypes.c_ushort),
        ("fAnyOperationsAborted", ctypes.c_int), ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", ctypes.c_wchar_p),
    ]  # fmt: skip


class BinInfo(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("i64Size", ctypes.c_int64), ("i64NumItems", ctypes.c_int64)]


class Bin:
    """The Recycle Bin of the disk where the project is."""

    # To the bin | a warning if Windows would delete for good | not the folder `x_files` when `x.html` goes | no window of progress.
    # FOF_NOCONFIRMATION (0x10) is not here on purpose: it would answer yes to that warning
    FLAGS = 0x0040 | 0x4000 | 0x2000 | 0x0004

    def __init__(self, root: Path):
        self.drive = root.drive + "\\"

    def limit(self) -> int:
        """Bytes that fit. Read from the registry, never written."""
        import winreg

        name = ctypes.create_unicode_buffer(60)
        if not ctypes.windll.kernel32.GetVolumeNameForVolumeMountPointW(self.drive, name, 60):
            raise Refused("Windows did not say which disk this is")
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive, r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer") as key:
                    for value in ("NoRecycleFiles", "RecycleBinSize"):
                        try:
                            if winreg.QueryValueEx(key, value)[0]:
                                raise Refused(f"a policy of Windows changes the Recycle Bin: {value}")
                        except FileNotFoundError:
                            pass
            except FileNotFoundError:
                pass
        volume = re.search(r"\{.+?\}", name.value)[0]
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume\{volume}") as key:
                if winreg.QueryValueEx(key, "NukeOnDelete")[0]:
                    raise Refused("this disk is set to delete for good, without the Recycle Bin")
                return winreg.QueryValueEx(key, "MaxCapacity")[0] << 20
        except FileNotFoundError:
            raise Refused("Windows does not say how large the Recycle Bin of this disk is") from None

    def holds(self) -> tuple[int, int]:
        """Bytes and things in it now."""
        info = BinInfo(ctypes.sizeof(BinInfo))
        if ctypes.windll.shell32.SHQueryRecycleBinW(ctypes.c_wchar_p(self.drive), ctypes.byref(info)):
            raise Refused("Windows did not say what is in the Recycle Bin")
        return info.i64Size, info.i64NumItems

    def room(self) -> int:
        limit = self.limit()
        return int(limit * (1 - SPARE)) - self.holds()[0]

    def take(self, place: Path) -> None:
        names = ctypes.create_unicode_buffer(str(place) + "\0")  # and one more \0 of its own: the list ends with two
        op = FileOp(None, 3, ctypes.cast(names, ctypes.c_void_p), None, self.FLAGS, 0, None, None)
        code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if code or op.fAnyOperationsAborted:
            raise Refused(f"Windows did not take {place.name}: code {code}")


def parts(root: Path, name: str, most: int) -> list[tuple[str, int]]:
    """One thing, or its pieces when it is larger than `most`. Each piece goes back to its own place if somebody restores it."""
    place = guard(root, name)
    if place.is_file():
        size = os.lstat(place).st_size
        if size > most:
            raise Refused(f"{name}: {mb(size)} MB in one file, and the Recycle Bin has room for {mb(most)}")
        if len(str(place)) > LONGEST:
            raise Refused(f"{name}: the path is too long for the Recycle Bin")
        return [(name, size)]
    files, closed = walk(place)
    if closed:
        raise Refused(f"{name}: there is a link or a closed folder inside, {closed[0]}")
    if any(len(str(place / f.name)) > LONGEST for f in files):
        raise Refused(f"{name}: a path inside is too long for the Recycle Bin")
    size = sum(f.bytes for f in files)
    if size <= min(most, PART):
        return [(name, size)]
    return [p for e in sorted(os.scandir(place), key=lambda e: e.name) for p in parts(root, f"{name}/{e.name}", most)]


def send(root: Path, name: str, bin_: Bin) -> int:
    """To the Recycle Bin, in pieces, and each one has to be seen there before the next one goes."""
    sent = 0
    pieces = parts(root, name, bin_.room())
    if sum(size for _, size in pieces) > bin_.room():
        raise Refused(f"{name}: it does not fit in the Recycle Bin, and Windows would delete older things for good")
    for piece, size in pieces:
        if size > bin_.room():
            raise Refused(f"{piece}: the Recycle Bin has no room for it any more")
        place, before = guard(root, piece), bin_.holds()
        bin_.take(place)
        after = bin_.holds()
        if os.path.lexists(place) or after[0] - before[0] != size or after[1] - before[1] != 1:
            raise Refused(f"{piece}: the sums do not match. Before {before}, after {after}, expected {size} bytes more in 1 thing more. Nothing else is sent")
        sent += size
    return sent


# --- Clean -----------------------------------------------------------------------------------------------------------------------


def ask(word: str) -> bool:
    import msvcrt

    try:  # `isatty` also says yes to the empty device of Windows, so ask for a real console
        console = ctypes.windll.kernel32.GetConsoleMode(ctypes.c_void_p(msvcrt.get_osfhandle(sys.stdin.fileno())), ctypes.byref(ctypes.c_uint32()))
    except (OSError, ValueError):
        console = 0
    if not console:
        raise Refused("a person has to type the word, in a window")
    return input(f"To send this list to the Recycle Bin, type {word}: ").strip() == word


def unlink(root: Path, name: str) -> str:
    """Takes a junction away, and never what is behind it. It has no content, so the Recycle Bin would have nothing to keep."""
    place = guard(root, name, link=True)
    to = target(place)
    before = sorted(os.listdir(to)) if to.is_dir() else None
    os.rmdir(place)  # Windows takes the junction only: it does not enter it, and refuses a folder that has files
    if os.path.lexists(place) or (sorted(os.listdir(to)) if to.is_dir() else None) != before:
        raise Refused(f"{name}: the junction or its other side is not as expected")
    return f'junction gone, back with: cmd /c mklink /J "{name.replace("/", chr(92))}" "{to}"'


def same(root: Path, i: dict) -> None:
    """A person takes time to type, and sessions go on: the sizes and dates are read again just before each thing leaves."""
    if i["kind"] == "link":
        return
    place = guard(root, i["path"])
    files, closed = walk(place) if place.is_dir() else ([seen("", os.lstat(place))], [])
    if closed or seal_of(files, i.get("said", "")) != i["mark"]:
        raise Refused(f"{i['path']}: it changed after the look. Nothing else is sent")


def clean(root: Path, approved: dict, items: list[Item], branches: list[dict], bin_: Bin, now: float, asked=None) -> list[str]:  # noqa: ANN001
    """`items` and `branches` are a new look, made now. Only what is in the approved list, and did not change since, leaves."""
    if approved.get("hash") != stamp(approved):
        raise Refused("the list is not the one that was made: its hash does not match")
    if not 0 <= now - approved["made"] <= STALE:
        raise Refused("the list is too old: make a new one")
    if not (asked or ask)(f"clean-{approved['hash'][:6]}"):
        raise Refused("the word is not right. Nothing was touched")
    fresh = {(i.path, i.kind, i.bytes, i.files, i.mark) for i in items if i.verdict == OUT}
    said = []
    for i in sorted(approved["items"], key=lambda i: (i["kind"] != "link", i["bytes"], i["path"])):  # the small ones first: they show that the Recycle Bin takes things
        if (i["path"], i["kind"], i["bytes"], i["files"], i["mark"]) not in fresh:
            said.append(f"stays, it changed or somebody uses it now: {i['path']}")
            continue
        try:
            same(root, i)
            if i["kind"] == "link":
                said.append(unlink(root, i["path"]))
                continue
            said.append(f"in the Recycle Bin, {mb(send(root, i['path'], bin_))} MB: {i['path']}")
        except Refused as why:  # the first doubt stops everything
            return [*said, f"STOPPED: {why}"]
    free = {(b["where"], b["name"], b["commit"]) for b in branches if b["verdict"] == OUT}
    for b in approved["branches"]:
        if (b["where"], b["name"], b["commit"]) not in free:
            said.append(f"stays, it changed: branch {b['name']}, {b['where']}")
        elif b["where"] == "GitHub":  # this program never writes on GitHub
            said.append(f"by hand: git push --force-with-lease={b['name']}:{b['commit']} origin :{b['name']}")
        else:  # git itself checks that the branch is still at this commit
            git(root, "update-ref", "-d", f"refs/heads/{b['name']}", b["commit"])
            said.append(f"branch gone, back with: git branch {b['name']} {b['commit']}")
    return said


def reviewed(root: Path) -> None:
    """The program and its rules have to be the ones on main."""
    for name in ("clean.py", "keep.json", "proofs.csv"):
        done = subprocess.run(["git", "-C", str(root), "show", f"refs/remotes/origin/main:tools/clean/{name}"], capture_output=True)
        if done.returncode or done.stdout.replace(b"\r\n", b"\n") != (HERE / name).read_bytes().replace(b"\r\n", b"\n"):
            raise Refused(f"tools/clean/{name} is not the one on main")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", nargs="?", choices=("show", "clean", "prove"), default="show")
    ap.add_argument("list", nargs="?", type=Path)
    ap.add_argument("--long", action="store_true", help="one line for each folder")
    ap.add_argument("--draft", action="store_true", help="only to show: the lines of done/ beside this file, before they are in main")
    ap.add_argument("--out", type=Path, help=f"where to write the list: captures/{LIST}*.json")
    a = ap.parse_args()
    if sys.platform == "win32":  # the disk belongs to the owner first
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x00100000)
    if a.draft and (a.out or a.mode != "show"):
        raise Refused("--draft only shows. A list to approve is made with the lines that are in main")
    root = find_root()
    if a.mode == "prove":
        print(prove(root, str(a.list)))
        return
    if a.mode == "clean":
        if sys.platform != "win32" or not a.list or a.out:
            raise Refused("clean needs Windows and an approved list, and nothing else")
        reviewed(root)
        approved = json.loads(a.list.read_text("utf8"))
    if a.out and (a.out.resolve().parent.name != "captures" or root not in a.out.resolve().parents or not re.fullmatch(rf"{LIST}[\w-]*\.json", a.out.name)):
        raise Refused(f"the list goes to captures/{LIST}*.json")
    draft = [(f.name, f.read_text("utf8")) for f in sorted((HERE / "done").glob("*"))] if a.draft else None
    items, branches, said = look(root, ask_github(root), *rules(), draft=draft)
    if a.mode == "clean":
        print(*clean(root, approved, items, branches, Bin(root), time.time()), sep="\n")
        return
    print(table(items, branches, a.long))
    if said:
        print("", *said, sep="\n")
    if sys.platform == "win32":
        box = Bin(root)
        print(f"\nRecycle Bin: {mb(box.holds()[0])} MB in it, of {mb(box.limit())} MB. Room for {mb(box.room())} MB, with {SPARE:.0%} left free.")
    if a.out:
        made = seal(items, branches, time.time())
        a.out.write_text(json.dumps(made, indent=1, ensure_ascii=False) + "\n", "utf8", newline="\n")
        print(f"\nThe list: {len(made['items'])} things and {len(made['branches'])} branches, hash {made['hash'][:12]}. Nothing was touched.")


if __name__ == "__main__":
    try:
        main()
    except Refused as why:
        sys.exit(f"Refused. {why}")
