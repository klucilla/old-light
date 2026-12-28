"""Hunt 1: draw the rows to be read in the papers. The rule is in hunts/01-sample.md.

`sample` in the column `read` marks what was read because of the draw. Those rows were `numbers` before it.
"""

import csv
import random

from planets.verdicts import FILE

SEED = 20261228


def drawn() -> list[dict]:
    with FILE.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["read"] in ("numbers", "sample")]
    rows.sort(key=lambda r: (r["catalog"], r["check"], r["planet"]))
    random.Random(SEED).shuffle(rows)
    return rows


if __name__ == "__main__":
    for n, r in enumerate(drawn()[:60], 1):
        print(n, r["catalog"], r["check"], r["planet"], r["ratio"], r["verdict"], r["note"], sep=" | ")
