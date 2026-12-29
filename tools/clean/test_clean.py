"""The program against planted folders. Each test makes its own small project, with its own GitHub, inside `captures/` of this one.

    python -X utf8 -m unittest discover -s tools/clean
"""

import contextlib
import ctypes
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import clean as c

CAPTURES = Path(__file__).resolve().parents[2] / "captures"
OLD = time.time() - 10 * 86400
KEEP = {"branches": {"main": "the project"}, "asked": {}, "files": [{"match": "captures/pagina-achados/*", "why": "belongs to the owner"}, {"match": "modules/m/raw/open*", "why": "open"}]}


def git(where: Path, *words: str) -> str:
    who = ["-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false"]
    return subprocess.run(["git", "-C", str(where), *who, *words], check=True, capture_output=True, encoding="utf8").stdout.strip()


def put(file: Path, body: bytes = b"x", when: float = OLD) -> Path:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(body)
    os.utime(file, (when, when))
    return file


def made(file: Path, when: float) -> None:
    """Sets the day when a file was made here, which `os.utime` does not touch."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.restype, k.CreateFileW.argtypes = ctypes.c_void_p, [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    k.SetFileTime.argtypes, k.CloseHandle.argtypes = [ctypes.c_void_p] * 4, [ctypes.c_void_p]
    handle = k.CreateFileW(str(file), 0x100, 7, None, 3, 0, None)
    stamp = ctypes.c_int64(int((when + 11644473600) * 10**7))
    assert k.SetFileTime(handle, ctypes.byref(stamp), None, None), ctypes.get_last_error()
    k.CloseHandle(handle)


def junction(link: Path, to: Path) -> None:
    subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(to)], check=True, capture_output=True)


class FakeBin:
    """Counts as Windows does, and only moves things aside, inside the planted folder."""

    def __init__(self, aside: Path, room: int = 10**9, lies: bool = False):
        self.aside, self.left, self.lies, self.size, self.n = aside, room, lies, 0, 0
        aside.mkdir(exist_ok=True)

    def room(self) -> int:
        return self.left - self.size

    def holds(self) -> tuple[int, int]:
        return self.size, self.n

    def take(self, place: Path) -> None:
        size = sum(f.bytes for f in c.walk(place)[0]) if place.is_dir() else place.stat().st_size
        place.rename(self.aside / f"{self.n}")
        self.n += 1
        self.size += 0 if self.lies else size


@unittest.skipUnless(sys.platform == "win32", "the program cleans only on Windows")
class Planted(unittest.TestCase):
    def setUp(self):
        CAPTURES.mkdir(exist_ok=True)
        self.top = Path(os.path.realpath(tempfile.mkdtemp(prefix="clean-test-", dir=CAPTURES)))
        self.links: list[Path] = []
        self.addCleanup(self.away)
        self.root, self.hub = self.top / "project", self.top / "hub.git"
        self.root.mkdir()
        git(self.top, "init", "-q", "--bare", "-b", "main", str(self.hub))
        git(self.root, "init", "-q", "-b", "main")
        put(self.root / ".gitignore", b"site/dist/\nsite/test-results/\nsite/playwright-report/\nsite/public/daily/\ncaptures/\nmodules/*/raw/\nmodules/*/cache/\n.env\n.venv/\nnode_modules/\n.claude/worktrees/\n")
        put(self.root / "claims/one.yaml")
        put(self.root / "modules/m/hunts/a-sums.csv", b"file,sha256\ncut.fits,00\n")
        git(self.root, "add", "."), git(self.root, "commit", "-qm", "first")
        git(self.root, "remote", "add", "origin", str(self.hub)), git(self.root, "push", "-q", "-u", "origin", "main")
        for f in self.root.rglob("*"):
            if f.is_file() and ".git" not in f.parts:
                os.utime(f, (OLD, OLD))

    def away(self):
        for link in self.links:  # the link only, never what is behind it
            os.rmdir(link)
        shutil.rmtree(self.top, onexc=lambda do, path, _: (os.chmod(path, 0o700), do(path)))

    def link(self, link: Path, to: Path) -> Path:
        link.parent.mkdir(parents=True, exist_ok=True)
        junction(link, to)
        self.links.append(link)
        return link

    def tree(self, name: str) -> Path:
        path = self.root / ".claude/worktrees" / name
        git(self.root, "worktree", "add", "-q", "-b", name, str(path))
        for f in path.rglob("*"):
            if f.is_file():
                os.utime(f, (OLD, OLD))
        return path

    def look(self, proofs: list = (), now: float | None = None, keep: dict = KEEP):
        heads = dict(reversed(line.replace("refs/heads/", "").split("\t")) for line in git(self.root, "ls-remote", "--heads", "origin").splitlines())
        items, branches, self.said = c.look(self.root, c.Hub(heads, set()), keep, list(proofs), now)
        return {i.path: i for i in items}, branches

    # --- what is refused

    def test_places_that_are_refused(self):
        put(self.top / "outside.txt")
        put(self.root / "site/dist/a.js")
        names = ("..", "../outside.txt", "site/../../outside.txt", "site\\..\\..\\outside.txt", str(self.top / "outside.txt"), "C:", "C:\\", "C:/Windows", "\\Windows", "/Windows",
                 "\\\\server\\share", "\\\\?\\C:\\Windows", "", ".", "./", "site/./dist", "site//dist", "site/dist/*", "site/dist/a.js:hidden", "site/dist/a.js\0", "site/dist.", "site/dist ",
                 ".git", ".GIT/config", "claims", "Claims/one.yaml", "modules/m/hunts/a-sums.csv", ".claude", ".claude/worktrees", "modules", "site", "captures", "not/there")  # fmt: skip
        for name in names:
            with self.subTest(name), self.assertRaises(c.Refused):
                c.guard(self.root, name)
        self.assertEqual(c.guard(self.root, "site/dist"), self.root / "site" / "dist")

    def test_roots_that_are_refused(self):
        places = [Path(self.root.anchor), Path.home(), Path.home().parent, *c.folders("SystemRoot", "ProgramFiles", "APPDATA", "LOCALAPPDATA"), self.top]
        for place in places:
            with self.subTest(place), self.assertRaises(c.Refused):
                c.check_root(place)
        # Even with a folder .git in it
        for name in ("USERPROFILE", "APPDATA"):
            with self.subTest(name), mock.patch.dict(os.environ, {name: str(self.root)}), self.assertRaises(c.Refused):
                c.check_root(self.root)
        self.assertEqual(c.check_root(self.root), self.root)
        self.assertEqual(c.find_root(self.tree("side")), self.root)

    def test_a_junction_is_never_followed(self):
        secret = put(self.top / "outside/secret.txt")
        self.link(self.root / "site/dist/way-out", self.top / "outside")
        put(self.root / "site/dist/a.js")
        self.link(self.root / "captures/way-out", self.top / "outside")
        for name in ("site/dist/way-out", "site/dist/way-out/secret.txt", "captures/way-out/secret.txt"):
            with self.subTest(name), self.assertRaises(c.Refused):
                c.guard(self.root, name)
        with self.assertRaises(c.Refused):
            c.send(self.root, "site/dist", FakeBin(self.top / "aside"))
        items, _ = self.look()
        self.assertEqual(items["site/dist"].verdict, c.STAYS)
        self.assertFalse([p for p in items if "secret" in p])
        self.assertTrue(secret.exists())

    def test_a_worktree_with_another_junction_stays(self):
        self.link(self.tree("side") / "captures", self.top / "hub.git")
        items, _ = self.look()
        self.assertNotIn(c.OUT, {i.verdict for i in items.values()})

    def test_only_the_junction_of_node_modules_leaves(self):
        shared = put(self.root / "site/node_modules/a/index.js")
        self.link(self.tree("side") / "site/node_modules", shared.parents[1])
        items, _ = self.look()
        name = ".claude/worktrees/side/site/node_modules"
        self.assertEqual((items[name].kind, items[name].bytes, items[name].verdict), ("link", 0, c.OUT))
        self.assertNotIn("site/node_modules", {p for p, i in items.items() if i.verdict == c.OUT})
        for wrong in (name + "/a", "site/node_modules", ".claude/worktrees/side", "../outside"):
            with self.subTest(wrong), self.assertRaises(c.Refused):
                c.unlink(self.root, wrong)
        with self.assertRaises(c.Refused):  # and the Recycle Bin never gets it
            c.send(self.root, name, FakeBin(self.top / "aside"))
        good, bin_ = self.approve(), FakeBin(self.top / "aside")
        said = self.clean(good, bin_)
        self.links.clear()
        self.assertIn("junction gone", said[0])
        self.assertIn("in the Recycle Bin", said[1])
        self.assertTrue(shared.exists())
        self.assertFalse((self.root / ".claude/worktrees/side").exists())

    def test_a_junction_with_a_new_target_stays(self):
        put(self.root / "site/node_modules/a.js"), put(self.top / "other/b.js")
        side = self.tree("side")
        put(side / ".env")
        link = self.link(side / "site/node_modules", self.root / "site/node_modules")
        good = self.approve()
        self.assertEqual([i["kind"] for i in good["items"]], ["link"])
        os.rmdir(link), junction(link, self.top / "other")
        self.assertIn("stays", self.clean(good, FakeBin(self.top / "aside"))[0])
        self.assertTrue(os.path.lexists(link))

    def test_node_modules_leave_only_from_a_finished_worktree(self):
        side = self.tree("side")
        put(side / ".env")
        for place in (side, self.root):
            put(place / "site/node_modules/a.js"), put(place / "site/public/daily/a.webp")
        name = ".claude/worktrees/side/site/node_modules"
        seen = {p: i.verdict for p, i in self.look()[0].items()}
        self.assertEqual((seen[name], seen["site/node_modules"]), (c.OUT, c.OTHER))
        self.assertNotIn(c.OUT, {v for p, v in seen.items() if "daily" in p})
        user = self.tree("user")  # it takes the folder from the finished one
        put(user / "new.txt")
        self.link(user / "site/node_modules", self.root / name)
        self.assertEqual(self.look()[0][name].verdict, c.STAYS)

    def test_node_modules_of_a_worktree_in_use_stay(self):
        side = self.tree("side")
        put(side / "site/node_modules/a.js"), put(side / "new.txt")
        self.assertEqual(self.look()[0][".claude/worktrees/side/site/node_modules"].verdict, c.OTHER)

    # --- what is shown

    def test_what_a_session_uses_stays(self):
        path = self.tree("side")
        put(path / "site/dist/a.js")
        name, whole = ".claude/worktrees/side/site/dist", ".claude/worktrees/side"
        self.assertEqual(self.look()[0][whole].verdict, c.OUT)
        put(path / "site/dist/a.js", when=time.time() - 47 * 3600)
        self.assertEqual(self.look()[0][name].verdict, c.LATER)
        put(path / "site/dist/a.js")
        put(path / "new.txt")
        self.assertIn("not saved", self.look()[0][name].why)
        git(path, "add", "."), git(path, "commit", "-qm", "second")
        self.assertIn("not on GitHub", self.look()[0][name].why)
        git(path, "push", "-q", "origin", "side")
        self.assertIn("not in main", self.look()[0][name].why)
        items, *_ = c.look(self.root, c.Hub(None, None), KEEP, [])
        self.assertNotIn(c.OUT, {i.verdict for i in items if "side" in i.path})

    def test_nothing_is_seen_twice(self):
        put(self.tree("side") / "site/dist/a.js", when=time.time())
        put(self.root / "site/dist/a.js")
        self.assertEqual(set(self.look()[0]), {"site/dist", ".claude/worktrees/side/site/dist"})

    def test_an_unknown_file_holds_the_whole_worktree(self):
        path = self.tree("side")
        put(path / ".env", b"KEY=1")
        put(path / "site/dist/a.js")
        items, _ = self.look()
        self.assertNotIn(".claude/worktrees/side", items)
        self.assertEqual(items[".claude/worktrees/side/.env"].verdict, c.OTHER)
        self.assertEqual(items[".claude/worktrees/side/site/dist"].verdict, c.OUT)

    def test_data_needs_a_proof(self):
        for name in ("good.bin", "other.bin", "open.bin", "nothing.bin", "cut.fits"):
            put(self.root / "modules/m/raw" / name, name.encode())
        good = {"bytes": "8", "url": "https://example.org/a", "start": "0", "tested": "2026-12-29: the same"}
        proofs = [good | {"file": f"modules/m/raw/{n}", "bytes": str(len(n)), "sha256": c.hashlib.sha256(b"good.bin").hexdigest()} for n in ("good.bin", "other.bin", "open.bin")]
        items, _ = self.look(proofs)
        seen = {p.rsplit("/", 1)[1]: i.verdict for p, i in items.items()}
        self.assertEqual(seen, {"good.bin": c.OUT, "other.bin": c.UNPROVEN, "open.bin": c.STAYS, "nothing.bin": c.UNPROVEN, "cut.fits": c.UNPROVEN})
        self.assertIn("IRSA", items["modules/m/raw/cut.fits"].why)
        proofs[0]["tested"] = ""
        self.assertEqual(self.look(proofs)[0]["modules/m/raw/good.bin"].verdict, c.UNPROVEN)

    def test_one_proof_for_a_folder(self):
        folder = self.root / "modules/m/cache/many"
        for name in ("a", "deep/b"):
            put(folder / name, name.encode())
        put(self.root / "modules/m/cache/alone")
        line = c.prove(self.root, str(folder)).split(",")
        self.assertEqual(line[:2], ["modules/m/cache/many/", "7"])
        proof = dict(zip(("file", "bytes", "sha256"), line, strict=True)) | {"url": "https://example.org/", "start": "", "tested": "2026-12-29: the same"}
        items, _ = self.look([proof])
        self.assertEqual((items["modules/m/cache/many"].verdict, items["modules/m/cache/many"].files), (c.OUT, 2))
        self.assertEqual(items["modules/m/cache/alone"].verdict, c.UNPROVEN)
        put(folder / "a", b"z")
        self.assertEqual(self.look([proof])[0]["modules/m/cache/many/a"].verdict, c.UNPROVEN)
        put(folder / "a", b"a")
        stays = KEEP | {"files": [{"match": "modules/m/cache/many/deep/*", "why": "open"}]}
        items, *_ = c.look(self.root, c.Hub({}, set()), stays, [proof])
        self.assertNotIn(c.OUT, {i.verdict for i in items if "many" in i.path})

    def test_what_the_owner_took_out_of_a_rule_still_needs_its_proof(self):
        for name in ("proof/a.fits", "proof/notes.txt", "other/a.fits"):
            put(self.root / "modules/m/cache" / name, name.encode())
        rule = {"match": "modules/m/cache/*", "but": ["modules/m/cache/proof/*.fits"], "why": "open"}
        looked = lambda proofs: {name: i.verdict for name, i in self.look(proofs, keep=KEEP | {"files": [rule]})[0].items()}  # noqa: E731
        bare = looked([])
        self.assertEqual(bare["modules/m/cache/proof/a.fits"], c.UNPROVEN)
        self.assertEqual({bare["modules/m/cache/proof/notes.txt"], bare["modules/m/cache/other/a.fits"]}, {c.STAYS})
        folder = self.root / "modules/m/cache/proof"
        proof = lambda: dict(zip(("file", "bytes", "sha256"), c.prove(self.root, str(folder)).split(","), strict=True)) | {"url": "https://example.org/", "start": "", "tested": "2026-12-29: the same"}  # noqa: E731
        self.assertNotIn(c.OUT, {v for p, v in looked([proof()]).items() if "proof" in p})  # a file that the rule still holds is in the folder
        (folder / "notes.txt").unlink()
        self.assertEqual(looked([proof()])["modules/m/cache/proof"], c.OUT)
        self.assertEqual(looked([proof()])["modules/m/cache/other/a.fits"], c.STAYS)

    def test_the_fingerprint_comes_from_the_disk(self):
        file = put(self.root / "modules/m/raw/a.bin", os.urandom((1 << 23) + 4097))
        self.assertEqual(c.straight(file), c.sha256(file))
        for wrong in ("site", "../outside", "modules/m/hunts"):
            with self.subTest(wrong), self.assertRaises(c.Refused):
                c.prove(self.root, str(self.root / wrong))

    # --- what a session does not use any more

    def data(self, name: str, body: bytes = b"photo", when: float = OLD) -> dict:
        """A file made ten days ago in the main folder, which is in use, and its proof."""
        put(self.root / "new.txt")
        made(put(self.root / name, body, when), when)
        return {"file": name, "bytes": str(len(body)), "sha256": hashlib.sha256(body).hexdigest(), "url": "https://example.org/", "start": "", "tested": "2026-12-29: the same"}

    def says(self, *lines: str, session: str = "luz-5", head: str = "folder,date,why") -> None:
        """Puts a file of done/ in main, on the GitHub of the test."""
        put(self.root / f"tools/clean/done/{session}.csv", "\n".join([head, *lines, ""]).encode(), time.time())  # with an old date, git would not see a line of the same length
        git(self.root, "add", "tools"), git(self.root, "commit", "-qm", "done", "--allow-empty"), git(self.root, "push", "-q")

    def day(self, ago: float) -> str:
        return time.strftime("%Y-%m-%dT%H:%M", time.localtime(time.time() - ago * 86400))

    def test_data_leave_a_worktree_in_use_only_with_a_line(self):
        a, b = "modules/worlds/raw/a.bin", "modules/worlds/cache/b.bin"
        proofs = [self.data(a), self.data(b)]
        self.assertEqual({self.look(proofs)[0][n].verdict for n in (a, b)}, {c.LATER})
        self.says(f"modules/worlds/raw/,{self.day(1)},the hunt is over")
        items, _ = self.look(proofs)
        self.assertEqual((items[a].verdict, items[b].verdict), (c.OUT, c.LATER))
        self.assertIn(f"luz-5 does not use it since {self.day(1)}", items[a].why)
        said = "\n".join(self.said)
        self.assertIn(f"| modules/worlds/raw/ | luz-5 | {self.day(1)} |", said)
        self.assertIn("main folder: holds", said)
        bin_ = FakeBin(self.top / "aside")
        self.assertIn("in the Recycle Bin", self.clean(self.approve(proofs), bin_, proofs=proofs)[0])
        self.assertTrue((self.root / b).exists() and not (self.root / a).exists())

    def test_one_file_may_be_named(self):
        a, b = "modules/worlds/raw/a.bin", "modules/worlds/raw/ab.bin"
        proofs = [self.data(a), self.data(b)]
        self.says(f"{a},{self.day(1)},over")
        items, _ = self.look(proofs)
        self.assertEqual((items[a].verdict, items[b].verdict), (c.OUT, c.LATER))

    def test_a_line_is_not_enough(self):
        bare, kept, name = "modules/worlds/raw/bare.bin", "modules/worlds/raw/kept.bin", "modules/worlds/raw/a.bin"
        self.data(bare)
        proofs = [self.data(kept), self.data(name) | {"tested": ""}]
        self.says(f"modules/worlds/raw/,{self.day(1)},over")
        items, _ = self.look(proofs, keep=KEEP | {"files": [{"match": kept, "why": "open"}]})
        self.assertEqual([items[n].verdict for n in (bare, kept, name)], [c.UNPROVEN, c.STAYS, c.UNPROVEN])

    def test_a_folder_used_again_stays(self):
        name, other = "modules/worlds/raw/a.bin", "modules/worlds/raw/deep/b.txt"
        proofs = [self.data(name)]
        self.says(f"modules/worlds/raw/,{self.day(5)},over")
        self.assertEqual(self.look(proofs)[0][name].verdict, c.OUT)
        for ago, new, words in ((4, True, "used again"), (4, False, "used again"), (1, True, "used again")):  # changed, or only made, in any file of the folder
            with self.subTest(ago=ago, changed=new):
                put(self.root / other, b"x", time.time() - ago * 86400 if new else OLD)
                made(self.root / other, OLD if new else time.time() - ago * 86400)
                self.assertEqual(self.look(proofs)[0][name].verdict, c.LATER)
                self.assertIn(words, "\n".join(self.said))

    def test_forty_eight_hours_of_the_folder(self):
        name = "modules/worlds/raw/a.bin"
        proofs = [self.data(name, when=time.time() - 47 * 3600)]
        self.says(f"modules/worlds/raw/,{self.day(0.5)},over")
        self.assertEqual(self.look(proofs)[0][name].verdict, c.LATER)
        self.assertIn("less than 48", "\n".join(self.said))
        self.assertEqual(self.look(proofs, now=time.time() + 2 * 3600)[0][name].verdict, c.OUT)

    def test_a_day_without_an_hour_is_its_first_minute(self):
        name = "modules/worlds/raw/a.bin"
        noon = time.mktime((*time.localtime(OLD)[:3], 12, 0, 0, 0, 0, -1))
        proofs = [self.data(name, when=noon)]
        for date, verdict in ((time.strftime("%Y-%m-%d", time.localtime(noon)), c.LATER), (time.strftime("%Y-%m-%dT13:00", time.localtime(noon)), c.OUT)):
            with self.subTest(date):
                self.says(f"modules/worlds/raw/,{date},over")
                self.assertEqual(self.look(proofs)[0][name].verdict, verdict)

    def test_lines_that_are_refused(self):
        name, ok = "modules/worlds/raw/a.bin", self.day(1)
        proofs = [self.data(name), self.data("modules/stars/raw/s.bin")]
        lines = {
            f"modules/stars/raw/,{ok},over": "speaks only for worlds", f"modules/worlds/hunts/,{ok},over": "only what is in raw/", f"modules/worlds/,{ok},over": "only what is in raw/",
            f"claims/,{ok},over": "only what is in raw/", f"modules/worlds/raw/../../stars/raw/,{ok},over": "not a plain name", f"../modules/worlds/raw/,{ok},over": "not a plain name",
            f"modules\\worlds\\raw\\,{ok},over": "not a plain name", f"modules/worlds/raw/*,{ok},over": "not a plain name", f"C:/modules/worlds/raw/,{ok},over": "not a plain name",
            f"modules/worlds//raw/,{ok},over": "not a plain name", f"modules/worlds/raw,{ok},over": "only what is in raw/", f"/modules/worlds/raw/,{ok},over": "not a plain name",
            "modules/worlds/raw/,yesterday,over": "the date is not like", "modules/worlds/raw/,2026-13-40,over": "no such day", f"modules/worlds/raw/,{self.day(-1)},over": "in the future",
            f"modules/worlds/raw/,{ok},": "does not say why", f"modules/worlds/raw/,{ok}": "not three columns", ",,": "not a plain name",
        }  # fmt: skip
        self.says(*lines)
        items, _ = self.look(proofs)
        self.assertNotIn(c.OUT, {i.verdict for i in items.values() if i.kind == "data"})
        self.assertEqual(len(self.said), len(lines) + 2)
        for (line, why), row in zip(lines.items(), self.said[2:], strict=True):
            with self.subTest(line):
                self.assertIn(why, row)
        good = f"modules/worlds/raw/,{ok},over"
        self.says(good, session="luz-9"), self.says(good, session="luz-3"), self.says(good, head="folder,why,date")
        self.assertEqual(self.look(proofs)[0][name].verdict, c.LATER)
        for why in ("not the one of a session", "speaks only for stars", "the first line is not"):
            self.assertIn(why, "\n".join(self.said))

    def test_done_is_read_from_main_only(self):
        name = "modules/worlds/raw/a.bin"
        proofs, line = [self.data(name)], f"folder,date,why\nmodules/worlds/raw/,{self.day(1)},over\n"
        put(self.root / "tools/clean/done/luz-5.csv", line.encode())  # on the disk, not in main
        put(self.tree("side") / "tools/clean/done/luz-5.csv", line.encode())
        self.assertEqual(self.look(proofs)[0][name].verdict, c.LATER)
        items = {i.path: i for i in c.look(self.root, c.Hub({"main": git(self.root, "rev-parse", "main")}, set()), KEEP, proofs, draft=[("luz-5.csv", line)])[0]}
        self.assertEqual(items[name].verdict, c.OUT)
        with mock.patch.object(sys, "argv", ["clean.py", "--draft", "--out", "captures/clean-list.json"]), self.assertRaises(c.Refused):
            c.main()
        self.says(f"modules/worlds/raw/,{self.day(1)},over")
        for heads in (None, {"main": "0" * 40}):  # GitHub did not answer, or has something that is not here yet
            items, _, said = c.look(self.root, c.Hub(heads, set()), KEEP, proofs)
            self.assertNotEqual({i.path: i for i in items}[name].verdict, c.OUT)
            self.assertIn("do not count now", said[0])

    def test_the_mark_changes_with_the_line(self):
        name = "modules/worlds/raw/a.bin"
        proofs = [self.data(name)]
        self.says(f"modules/worlds/raw/,{self.day(1)},over")
        good = self.approve(proofs)
        self.assertEqual([i["path"] for i in good["items"]], [name])
        self.assertIn("luz-5|modules/worlds/raw/", good["items"][0]["said"])
        for lines in ([f"modules/worlds/raw/,{self.day(2)},over"], [f"modules/worlds/raw/,{self.day(1)},other words"], []):
            with self.subTest(lines):
                self.says(*lines)
                self.assertNotIn(good["items"][0]["mark"], [i["mark"] for i in self.approve(proofs)["items"]])
                self.assertIn("stays", self.clean(good, FakeBin(self.top / "aside"), proofs=proofs)[0])
        self.assertTrue((self.root / name).exists())

    def test_what_changes_while_the_person_types_stops_everything(self):
        name = "modules/worlds/raw/a.bin"
        proofs = [self.data(name)]
        self.says(f"modules/worlds/raw/,{self.day(1)},over")
        good = self.approve(proofs)
        items, branches = self.look(proofs)
        typed = lambda word: bool(put(self.root / name, b"other", OLD + 5))  # noqa: E731
        said = c.clean(self.root, good, list(items.values()), branches, FakeBin(self.top / "aside"), time.time(), typed)
        self.assertTrue(len(said) == 1 and said[0].startswith("STOPPED") and "changed after the look" in said[0])
        self.assertTrue((self.root / name).exists())

    def test_a_proof_larger_than_the_line_stays(self):
        self.data("modules/worlds/cache/many/a"), self.data("modules/worlds/cache/many/deep/b")
        line = c.prove(self.root, str(self.root / "modules/worlds/cache/many")).split(",")
        proof = dict(zip(("file", "bytes", "sha256"), line, strict=True)) | {"url": "https://example.org/", "start": "", "tested": "2026-12-29: the same"}
        for folder, verdict in (("many/deep/", c.LATER), ("many/", c.OUT)):
            with self.subTest(folder):
                self.says(f"modules/worlds/cache/{folder},{self.day(1)},over")
                self.assertEqual(self.look([proof])[0]["modules/worlds/cache/many"].verdict, verdict)

    def test_data_that_a_link_reaches_stay(self):
        name = "modules/worlds/raw/a.bin"
        proofs = [self.data(name)]
        self.says(f"modules/worlds/raw/,{self.day(1)},over")
        self.assertEqual(self.look(proofs)[0][name].verdict, c.OUT)
        self.link(self.tree("user") / "modules/worlds/raw", self.root / "modules/worlds/raw")
        self.assertEqual(self.look(proofs)[0][name].verdict, c.STAYS)

    def test_a_line_frees_only_data(self):
        self.data("modules/worlds/raw/a.bin")
        put(self.root / "site/dist/a.js")
        self.says(f"modules/worlds/raw/,{self.day(1)},over", f"site/dist/,{self.day(1)},over")
        self.assertEqual(self.look()[0]["site/dist"].verdict, c.LATER)

    def test_a_named_capture_leaves_the_main_folder_in_use(self):
        put(self.root / "new.txt")
        keep = KEEP | {"files": [], "leave": [{"match": "captures/named/*", "why": "said so"}]}
        for ago, verdict in ((10, c.OUT), (1, c.LATER)):
            with self.subTest(ago):
                made(put(self.root / "captures/named/a.png", when=time.time() - ago * 86400), OLD)
                self.assertEqual(self.look(keep=keep)[0]["captures/named/a.png"].verdict, verdict)

    def test_captures(self):
        for name in ("used.png", "again.png", "new.png", "pagina-achados/used.png"):
            put(self.root / "captures" / name)
        put(self.root / "captures/again.png", when=OLD + 7200)
        folder = time.strftime("%Y%m%dT%H%M", time.gmtime(OLD + 60))
        for name in ("used", "again"):
            put(self.top / "pictures/m" / folder / f"{name}.webp")
        git(self.top, "init", "-q", "-b", "captures", "pictures")
        git(self.top / "pictures", "add", "."), git(self.top / "pictures", "commit", "-qm", "c"), git(self.top / "pictures", "push", "-q", str(self.hub), "captures")
        git(self.root, "fetch", "-q")
        items, _ = self.look()
        self.assertEqual([items[f"captures/{n}"].verdict for n in ("used.png", "again.png", "new.png", "pagina-achados/used.png")], [c.OUT, c.UNPROVEN, c.UNPROVEN, c.STAYS])

    def test_a_capture_that_the_owner_named(self):
        put(self.root / "captures/named/a.png"), put(self.root / "captures/other/a.png")
        put(self.root / "modules/m/raw/a.bin")
        items, _ = self.look(keep=KEEP | {"leave": [{"match": "captures/named/*", "why": "said so"}, {"match": "modules/*", "why": "never"}]})
        seen = {n: i.verdict for n, i in items.items()}
        self.assertEqual((seen["captures/named/a.png"], seen["captures/other/a.png"]), (c.OUT, c.UNPROVEN))
        self.assertNotIn(c.OUT, {v for n, v in seen.items() if n.startswith("modules")})

    def test_showing_changes_nothing(self):
        put(self.tree("side") / "site/dist/a.js")
        before = c.mark(c.walk(self.root)[0])
        self.look()
        self.assertEqual(c.mark(c.walk(self.root)[0]), before)

    def test_branches(self):
        git(self.root, "branch", "done"), git(self.root, "push", "-q", "origin", "done")
        git(self.root, "branch", "used"), git(self.root, "push", "-q", "origin", "used")
        self.tree("side")
        later = time.time() + 3 * 86400
        heads = {n: git(self.root, "rev-parse", "main") for n in ("main", "done", "used")}

        def free(hub: c.Hub, now: float) -> set:
            return {(b["where"], b["name"]) for b in c.look(self.root, hub, KEEP, [], now)[1] if b["verdict"] == c.OUT}

        self.assertEqual(free(c.Hub(heads, {"used"}), later), {("this computer", "done"), ("GitHub", "done")})
        self.assertEqual(free(c.Hub(heads, set()), time.time()), set())
        self.assertEqual(free(c.Hub(None, None), later) | free(c.Hub(heads, None), later), set())

    # --- what is cleaned, with a false Recycle Bin

    def approve(self, proofs: list = ()):
        items, branches = self.look(proofs)
        return c.seal(list(items.values()), branches, time.time())

    def clean(self, approved: dict, bin_: FakeBin, asked=lambda word: True, now: float | None = None, proofs: list = ()):
        items, branches = self.look(proofs)
        return c.clean(self.root, approved, list(items.values()), branches, bin_, now or time.time(), asked)

    def test_clean_needs_the_list_the_hash_and_the_word(self):
        put(self.root / "site/dist/a.js")
        good, bin_ = self.approve(), FakeBin(self.top / "aside")
        self.assertEqual([i["path"] for i in good["items"]], ["site/dist"])
        forged = json.loads(json.dumps(good))
        forged["items"][0]["path"] = "captures"
        for args in ((forged,), (good | {"hash": ""},), (good, lambda word: False)):
            with self.subTest(args), self.assertRaises(c.Refused):
                self.clean(args[0], bin_, *args[1:])
        with self.assertRaises(c.Refused):
            self.clean(good, bin_, now=time.time() + 8 * 86400)
        with mock.patch.object(sys, "stdin", open(os.devnull)) as nobody, self.assertRaises(c.Refused):  # noqa: SIM115
            self.addCleanup(nobody.close)
            self.clean(good, bin_, c.ask)
        self.assertEqual(bin_.n, 0)
        self.assertTrue((self.root / "site/dist/a.js").exists())
        self.assertIn("in the Recycle Bin", self.clean(good, bin_)[0])
        self.assertFalse((self.root / "site/dist").exists())

    def test_what_changed_after_the_list_stays(self):
        put(self.root / "site/dist/a.js")
        good, bin_ = self.approve(), FakeBin(self.top / "aside")
        put(self.root / "site/dist/b.js")
        self.assertIn("stays", self.clean(good, bin_)[0])
        self.assertEqual(bin_.n, 0)

    def test_too_large_for_the_bin(self):
        put(self.root / "site/dist/a.js", b"x" * 1000)
        with self.assertRaisesRegex(c.Refused, "one file"):
            c.send(self.root, "site/dist/a.js", FakeBin(self.top / "aside", room=999))
        put(self.root / "site/dist/b.js", b"x" * 1000)
        with self.assertRaisesRegex(c.Refused, "does not fit"):
            c.send(self.root, "site/dist", FakeBin(self.top / "aside", room=1500))
        self.assertEqual(len(list((self.root / "site/dist").iterdir())), 2)

    def test_goes_in_pieces(self):
        for name in ("a/1", "a/2", "b"):
            put(self.root / "site/dist" / name, b"x" * 1000)
        bin_ = FakeBin(self.top / "aside")
        with mock.patch.object(c, "PART", 2000):
            self.assertEqual(c.send(self.root, "site/dist", bin_), 3000)
        self.assertEqual(bin_.n, 2)

    def test_stops_when_the_sums_do_not_match(self):
        put(self.root / "site/dist/a.js"), put(self.root / "site/test-results/a.txt")
        good, bin_ = self.approve(), FakeBin(self.top / "aside", lies=True)
        with mock.patch.object(c, "in_use", return_value=""):
            said = self.clean(good, bin_)
        self.assertTrue(said[-1].startswith("STOPPED"))
        self.assertEqual(bin_.n, 1)

    def test_the_small_ones_go_first_and_the_first_doubt_stops(self):
        put(self.root / "site/dist/a.js", b"x" * 900), put(self.root / "site/test-results/a.txt", b"x" * 5), put(self.root / "site/playwright-report/a.txt", b"x" * 60)
        good = self.approve()
        self.assertEqual(len(good["items"]), 3)
        said = self.clean(good, FakeBin(self.top / "aside", lies=True))
        self.assertTrue(len(said) == 1 and said[0].startswith("STOPPED") and "test-results" in said[0])
        self.assertTrue((self.root / "site/dist/a.js").exists())
        put(self.root / "site/test-results/a.txt", b"x" * 5)
        said = self.clean(good, FakeBin(self.top / "aside2"))
        self.assertEqual([s.rsplit("/", 1)[1] for s in said if "Bin" in s], ["test-results", "playwright-report", "dist"])

    def test_a_name_that_is_too_long_stays(self):
        put(self.root / "site/dist/a.js")
        with mock.patch.object(c, "LONGEST", 10), self.assertRaisesRegex(c.Refused, "too long"):
            c.send(self.root, "site/dist", FakeBin(self.top / "aside"))

    def test_the_flags_let_windows_warn(self):
        self.assertFalse(c.Bin.FLAGS & 0x10)
        self.assertTrue(c.Bin.FLAGS & 0x40 and c.Bin.FLAGS & 0x4000)

    # --- the real one, with a file of 3 KB and a folder of 5 KB made here. They stay in the Recycle Bin: emptying it is not for a program

    @unittest.skipUnless(os.environ.get("CLEAN_REAL_BIN"), "set CLEAN_REAL_BIN=1 to send two small things to the real Recycle Bin")
    def test_the_real_recycle_bin(self):
        put(self.root / "site/dist/old-light-clean-test.txt", b"made by a test\n" * 200)
        for n in range(2):
            put(self.root / f"site/test-results/old-light-clean-test/{n}.txt", b"x" * 2500)
        real = c.Bin(self.root)
        self.assertGreater(real.limit(), real.holds()[0])
        for name, size in (("site/dist/old-light-clean-test.txt", 3000), ("site/test-results/old-light-clean-test", 5000)):
            before = real.holds()
            self.assertEqual(c.send(self.root, name, real), size)
            print(f"\n{name}: Recycle Bin before {before}, after {real.holds()}")
            self.assertFalse((self.root / name).exists())

    @unittest.skipUnless(os.environ.get("CLEAN_REAL_BIN"), "set CLEAN_REAL_BIN=1 to send a planted worktree and a large file to the real Recycle Bin")
    def test_from_end_to_end(self):
        """`clean.py --out` and `clean.py clean`, as a person runs them. Only the word is typed by the test, and GitHub is a folder."""
        side = self.tree("side")
        put(side / "site/dist/a.js", b"x" * 700)
        put(side / ".venv/lib/b.py", b"x" * 800)
        shared = put(self.root / "site/node_modules/keep.js")
        self.link(side / "site/node_modules", shared.parent)
        big = put(self.root / "site/dist/old-light-clean-test.bin", b"")
        subprocess.run(["fsutil", "sparse", "setflag", str(big)], check=True, capture_output=True)
        with big.open("r+b") as f:  # more than one part, and no room on the disk
            f.truncate(c.PART + 12345)
        os.utime(big, (OLD, OLD))
        heads = dict(reversed(line.replace("refs/heads/", "").split("\t")) for line in git(self.root, "ls-remote", "--heads", "origin").splitlines())
        listed, real = self.root / "captures/clean-list.json", c.Bin(self.root)
        listed.parent.mkdir()

        def run(*words: str) -> str:
            said = io.StringIO()
            with (
                mock.patch.object(sys, "argv", ["clean.py", *words]), mock.patch.object(c, "find_root", lambda: self.root), mock.patch.object(c, "reviewed", lambda root: None),
                mock.patch.object(c, "rules", lambda: (KEEP, [])), mock.patch.object(c, "ask_github", lambda root: c.Hub(heads, set())),
                mock.patch("builtins.input", lambda text: text.split("type ")[1].rstrip(": ")), mock.patch.object(c, "ask", lambda word: input(f"type {word}: ") == word),
                contextlib.redirect_stdout(said),
            ):  # fmt: skip
                c.main()
            return said.getvalue()

        self.assertIn("3 things", run("--out", str(listed)))
        self.assertTrue(big.exists() and side.exists())
        before = real.holds()
        said = run("clean", str(listed)).splitlines()
        after = real.holds()
        self.links.clear()
        print("\n" + "\n".join(said).replace(str(self.root), "<planted>"), f"\nRecycle Bin before {before}, after {after}")
        self.assertEqual([s.split(":")[0].split(",")[0] for s in said[:3]], ["junction gone", "in the Recycle Bin", "in the Recycle Bin"])
        self.assertIn("side", said[1])
        self.assertEqual(after[1] - before[1], 2)
        self.assertGreater(after[0] - before[0], c.PART)
        self.assertTrue(shared.exists())
        self.assertFalse(big.exists() or side.exists())


if __name__ == "__main__":
    unittest.main()
