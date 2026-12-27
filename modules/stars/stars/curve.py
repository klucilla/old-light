"""Turns raw plate measurements into a light curve we can trust, and decides whether a star changed."""
from dataclasses import dataclass

import numpy as np

# Bits of AFLAGS, from the AFlags class of daschlab
# https://github.com/pkgw/daschlab/blob/main/daschlab/photometry.py
HIGH_BACKGROUND = 1 << 6
LARGE_ISO_RMS = 1 << 11
LARGE_LOCAL_SMOOTH_RMS = 1 << 12
CLOSE_TO_LIMITING = 1 << 13
BIN_DRAD_UNKNOWN = 1 << 15
SUSPECTED_DEFECT = 1 << 25
TOO_BRIGHT = 1 << 29
# The first five are the standard rejections of the DASCH team. We also drop suspected defects
# and stars so bright that the plate is burnt.
REJECT = (HIGH_BACKGROUND | LARGE_ISO_RMS | LARGE_LOCAL_SMOOTH_RMS | CLOSE_TO_LIMITING | BIN_DRAD_UNKNOWN
          | SUSPECTED_DEFECT | TOO_BRIGHT)


@dataclass
class Curve:
    jd: np.ndarray
    mag: np.ndarray
    err: np.ndarray  # nan where the pipeline could not estimate it
    flags: np.ndarray
    series: np.ndarray

    def __len__(self) -> int:
        return len(self.jd)

    def pick(self, mask: np.ndarray) -> "Curve":
        return Curve(self.jd[mask], self.mag[mask], self.err[mask], self.flags[mask], self.series[mask])

    @property
    def year(self) -> np.ndarray:
        return 1900 + (self.jd - 2415020.5) / 365.25

    def good(self) -> "Curve":
        return self.pick(((self.flags & REJECT) == 0) & np.isfinite(self.err) & (self.err < 1))

    def burnt(self) -> "Curve":
        """Plates where the star is too bright to measure. The star was at least this bright."""
        return self.pick((self.flags & TOO_BRIGHT) != 0)


def _number(text: str) -> float:
    value = float(text) if text else np.nan
    return value if value < 90 else np.nan  # the pipeline writes 99 for "no value"


def read(rows: list[dict[str, str]]) -> Curve:
    """Keeps the detections. Rows without a magnitude are plates where the star was not seen."""
    seen = sorted((r for r in rows if np.isfinite(_number(r["magcal_magdep"]))), key=lambda r: float(r["date_jd"]))
    return Curve(
        np.array([float(r["date_jd"]) for r in seen]),
        np.array([_number(r["magcal_magdep"]) for r in seen]),
        np.array([_number(r["magcal_local_rms"]) for r in seen]),
        np.array([int(r["aflags"] or 0) for r in seen], dtype=np.int64),
        np.array([r["series"] for r in seen]),
    )


def spread(c: Curve) -> float:
    """Magnitudes between the brightest 5% and the faintest 5% of the good points."""
    low, high = np.percentile(c.mag, [5, 95])
    return float(high - low)


def steps(c: Curve, size: int = 10, least: int = 8) -> list[tuple[int, float, float, int]]:
    """Median, its error and the number of points in each decade that has enough of them."""
    out = []
    decade = (c.year // size * size).astype(int)
    for d in np.unique(decade):
        m = c.mag[decade == d]
        if len(m) < least:
            continue
        mid = np.median(m)
        out.append((int(d), float(mid), float(1.2533 * 1.4826 * np.median(np.abs(m - mid)) / np.sqrt(len(m))), len(m)))
    return out


def drift(c: Curve) -> float:
    """Magnitudes between the brightest and the faintest decade."""
    mids = [s[1] for s in steps(c)]
    return max(mids) - min(mids) if len(mids) > 1 else 0.0


def verdict(c: Curve, limits: dict[str, float]) -> dict:
    g = c.good()
    a, b = spread(g), drift(g)
    return {"points": len(g), "spread": round(a, 3), "drift": round(b, 3), "changed": bool(a > limits["spread"] or b > limits["drift"])}
