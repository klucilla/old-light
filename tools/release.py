"""What would the next release hold? It makes the same file that GitHub makes, and that Zenodo keeps for good, and looks inside.

    python tools/release.py            looks at the last commit
    python tools/release.py --keep x   also leaves the file open in the folder x, to run the tests from there

It stops with 1 when a picture that has terms of its own is in the file (see DATA.md), when a file of a hunt is missing, when
the file is too heavy, or when .zenodo.json is not valid or has an old number (see zenodo.py). It does not make a release: the
owner does that, by hand.
"""
import argparse
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import zenodo

ROOT = Path(__file__).parents[1]
LIMIT = 25_000_000  # bytes
OUT = ("site/public/data/adopt/", "site/public/data/witness/sky.json", "site/public/today/", "site/tests/daily/photos/", "modules/sky/tests/photos/", "site/public/data/sky/example.webp", "site/public/data/sky/invite.", "site/public/data/sky/link.", "site/stills/", "site/public/data/findings/", "docs/media/")
PICTURE = re.compile(r"\.(webp|png|jpe?g|gif|avif|bin|fits)$", re.I)
# the only places where a picture may be, and whose they are in DATA.md
PICTURES = ("site/public/data/asteroids/", "site/public/data/sky/stars.bin", "site/public/data/worlds/", "modules/worlds/tests/photos/", "modules/worlds/daily/", "modules/worlds/hunts/", "site/public/og.en.jpg", "site/public/og.pt.jpg")
NEEDED = ("LICENSE", "DATA.md", ".zenodo.json", "CITATION.cff", "README.md", "README.pt-BR.md")


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def problems(names: list[str], kept: list[str], size: int) -> list[str]:
    """`names` is what is in the release file, `kept` what is in the repository."""
    out = [f"has terms of its own: {n}" for n in names if n.startswith(OUT)]
    out += [f"a picture that DATA.md does not place: {n}" for n in names if PICTURE.search(n) and not n.startswith((*PICTURES, *OUT))]
    must = [*NEEDED, *(n for n in kept if re.match(r"claims/|modules/[a-z]+/hunts/", n) and not PICTURE.search(n))]
    out += [f"missing: {n}" for n in must if n not in set(names)]
    if size > LIMIT:
        out.append(f"{size / 1e6:.0f} MB, and the limit is {LIMIT / 1e6:.0f}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--keep", type=Path)
    a = parser.parse_args()
    data = git("archive", "--format=zip", "HEAD")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        shown = zenodo.problems(zenodo.Files(names, z.read))
        if a.keep:
            z.extractall(a.keep)
    kept = git("ls-tree", "-r", "--name-only", "HEAD").decode().splitlines()
    print(f"{git('rev-parse', '--short', 'HEAD').decode().strip()}: {len(names)} of {len(kept)} files, {len(data) / 1e6:.1f} MB")
    found = list(dict.fromkeys(problems(names, kept, len(data)) + shown))
    print("\n".join(found) or "nothing out of place")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
