"""Hunt 1: draw the rows to be read in the papers. The rule is in hunts/01-sample.md.

The 302 rows of the draw are frozen in hunts/01-sample-list.csv, as they were in commit d82dee6. So the order
stays the same when somebody reads one more of them and 01-sources-rest.csv changes.
"""

import csv
import random

from planets.archive import ROOT

LIST = ROOT / "hunts" / "01-sample-list.csv"
SEED = 20261228


def drawn() -> list[dict]:
    with LIST.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: (r["catalog"], r["check"], r["planet"]))
    random.Random(SEED).shuffle(rows)
    return rows


if __name__ == "__main__":
    for n, r in enumerate(drawn()[:60], 1):
        print(n, r["catalog"], r["check"], r["planet"], sep=" | ")
