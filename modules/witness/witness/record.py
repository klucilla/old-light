"""Records small pieces of the real answers in tests/fixtures/, so the answer key runs without the network.

    uv run python -m witness.record
"""
import csv
import gzip
import io
from pathlib import Path

import numpy as np

from witness import irsa, key, photos

FIXTURES = Path(__file__).parents[1] / "tests/fixtures"
SPOT = photos.Grid(key.RA, key.DEC, 1.0, 41, 41, 20, 20)  # 41 arcseconds around the star
FRAMES = {"may17": "20230517316343", "may19": "20230519322986"}
COLUMNS = ["pid", "expid", "obsjd", "exptime", "fid", "field", "ccdid", "qid", *(f"{c}{i}" for i in (1, 2, 3, 4) for c in ("ra", "dec"))]


def main() -> None:
    # Two days on each side of the explosion, only in the part of the sky around M101
    rows = irsa.table(
        f"SELECT {irsa.COLUMNS} FROM ztf.ztf_current_meta_sci WHERE obsjd BETWEEN 2460081.2 AND 2460086.0 "
        f"AND CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {key.RA}, {key.DEC}, 6)) = 1"
    )
    out = io.StringIO()
    w = csv.DictWriter(out, COLUMNS, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    w.writerows(sorted(rows, key=lambda r: (float(r["obsjd"]), int(r["ccdid"]), int(r["qid"]))))
    FIXTURES.mkdir(parents=True, exist_ok=True)
    (FIXTURES / "ztf_near_m101.csv.gz").write_bytes(gzip.compress(out.getvalue().encode(), mtime=0))
    np.savez_compressed(FIXTURES / "spot.npz", **{n: photos.load(irsa.science(f, 792, 7, 2), SPOT).astype("f4") for n, f in FRAMES.items()})
    print(len(rows), "images near M101 recorded")


if __name__ == "__main__":
    main()
