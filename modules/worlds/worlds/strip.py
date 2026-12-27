"""Runs the search over whole strips, piece by piece, to count how often it is wrong.

    uv run python -m worlds.strip          about two minutes; writes cache/strip.json

- `known`: 1971 against the 2009 strip that holds the published crater. We looked at its false alarms
  while writing the rules in detect.py, so its count is optimistic.
- `unseen`: 1971 against the strip next door, taken in the same second by the twin camera. The rules were
  frozen before we opened it (commit 9ff6fb6). That first run gave 34 false alarms in 66 km2, all in two
  corners where the photos had not lined up. We then added the check in align.py that leaves such ground
  out, and the count fell to 0 in 64 km2. So this strip is no longer a blind test of that last check.
- `backward`: the same photos with time reversed. Craters do not disappear, so every hit is a false alarm.
- `later`: 2009 against 2024. The crater is in both, so it must not come up.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np

from .align import align
from .detect import FADE, THRESHOLD, spots
from .sources import APOLLO, LRO_2009, LRO_2009_RIGHT, LRO_2024, Strip, film, lro

CACHE = Path(__file__).resolve().parent.parent / "cache"
GRID = 1.5  # metres per pixel of the search
PIXEL = {LRO_2009.name: (0.47, 0.55), LRO_2009_RIGHT.name: (0.47, 0.55), LRO_2024.name: (0.77, 0.83)}  # metres across and down, from the archive
FILM = 1.0  # metres per scanned pixel here: 113 km up, 610 mm lens, 5 micron scan, looking to the side
PIECE, STEP = 5000, 4600  # lines of the 2009 image
EDGE = 40  # columns at each side of the LRO camera that never see the Moon

# Where the pieces go, roughly: from the 2009 image (column, line) to the other two, full files.
# Found once by matching small versions. The alignment corrects whatever is left.
TO_FILM = np.array([[-0.1345, -0.4938, 29772.0], [-0.4368, 0.2055, 10383.0]])


def corners(strip: Strip, box: tuple[tuple[float, float], ...]) -> np.ndarray:
    """Affine map from (column, line, 1) to (longitude, latitude), from the four corners in the archive."""
    w, h = 5064, 52224
    here = np.array([[w, 0, 1], [w, h, 1], [0, h, 1], [0, 0, 1]], float)
    return np.linalg.lstsq(here, np.array(box), rcond=None)[0].T


TWIN = 4930  # columns from the left camera to the right one

MAP_2009 = corners(LRO_2009, ((40.47, 16.98), (40.46, 16.03), (40.54, 16.03), (40.55, 16.98)))
MAP_2024 = corners(LRO_2024, ((40.50, 17.24), (40.67, 15.81), (40.53, 15.80), (40.37, 17.22)))


def ground(strip: Strip, top: int, bottom: int, left: int = EDGE, right: int = 5064 - EDGE) -> np.ndarray:
    """A piece of an LRO image on square pixels of GRID metres. Lines and columns count from the full file."""
    top, bottom = max(top, strip.first), min(bottom, strip.first + strip.rows)
    piece = lro(strip, slice(top - strip.first, bottom - strip.first), slice(left, right))
    across, down = PIXEL[strip.name]
    size = round(piece.shape[1] * across / GRID), round(piece.shape[0] * down / GRID)
    return cv2.resize(piece, size, interpolation=cv2.INTER_AREA)


def film_around(top: int, shift: int = 0, margin: int = 1100) -> np.ndarray:
    """The part of the 1971 film that covers a piece of the 2009 image, at half the scan size."""
    ends = np.array([[c + shift, r, 1] for c in (0, 5064) for r in (top, top + PIECE)], float) @ TO_FILM.T
    (x0, y0), (x1, y1) = ends.min(0) - margin, ends.max(0) + margin
    rows = slice(max(0, int(y0) - APOLLO.first), max(0, int(y1) - APOLLO.first))
    return film(rows, slice(max(0, int(x0)), int(x1)), 2, 2)


def around_2024(top: int, margin: int = 900) -> np.ndarray:
    ends = np.array([[c, r, 1] for c in (0, 5064) for r in (top, top + PIECE)], float) @ MAP_2009.T
    turn = np.linalg.inv(np.vstack([MAP_2024, [0, 0, 1]]))[:2]
    lines = np.column_stack([ends, np.ones(4)]) @ turn[1]
    return ground(LRO_2024, int(lines.min()) - margin, int(lines.max()) + margin)


def look(run: str, top: int) -> dict:
    """One piece of one strip. Returns every bright spot with a score worth keeping."""
    cv2.setNumThreads(1)
    base = ground(LRO_2009_RIGHT if run == "unseen" else LRO_2009, top, top + PIECE)
    out: dict = {"run": run, "top": top}
    try:
        if run == "later":
            other = around_2024(top)
            fit = align(other, base, GRID, (GRID, GRID))
        else:
            other = film_around(top, TWIN if run == "unseen" else 0)
            fit = align(other, base, 2 * FILM, (GRID, GRID))
        seen = fit.warp(other)
        old, new = (base, seen) if run == "later" else (seen, base)
        keep = lambda found: [asdict(s) for s in found if s.score > 1]  # noqa: E731
        return out | {
            "km2": round(float(np.isfinite(seen).sum()) * GRID**2 / 1e6, 2),
            "match": round(fit.match, 2),
            "error_m": round(fit.error_px * GRID, 2),
            "forward": keep(spots(old, new)),
            "backward": keep(spots(new, old)),
        }
    except ValueError as error:
        return out | {"refused": str(error)}


def hits(found: list[dict]) -> list[dict]:
    return [s for s in found if s["score"] > THRESHOLD and s["fade"] > FADE]


def main() -> None:
    CACHE.mkdir(exist_ok=True)
    jobs = [(run, top) for run in ("known", "unseen", "later") for top in range(0, LRO_2009.rows - PIECE + 1, STEP)]
    with ProcessPoolExecutor(4) as pool:
        pieces = list(pool.map(look, *zip(*jobs, strict=True)))
    (CACHE / "strip.json").write_text(json.dumps(pieces))
    best = lambda found: " ".join(f"{s['score']:.1f}{'' if s['fade'] > FADE else 'x'}" for s in found[:5])  # noqa: E731
    for p in pieces:
        head = f"{p['run']:7} {p['top']:6}"
        if "refused" in p:
            print(head, p["refused"])
        else:
            print(head, f"{p['km2']:.1f} km2, match {p['match']:.2f}, {p['error_m']:.1f} m | forward", best(p["forward"]), "| backward", best(p["backward"]))
    for run in ("known", "unseen", "later"):
        done = [p for p in pieces if p["run"] == run and "refused" not in p]
        print(run, f"{sum(p['km2'] for p in done):.0f} km2,", *(f"{side} {sum(len(hits(p[side])) for p in done)}" for side in ("forward", "backward")))


if __name__ == "__main__":
    main()
