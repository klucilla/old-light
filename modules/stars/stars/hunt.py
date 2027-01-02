"""The search for explosions and disappearances in one curve. The rule is in hunts/2026-12-500-stars.md.

Every plate gets one of three states: normal, brighter or fainter than usual by a clear step.
An event is a run of plates in the same odd state, with no normal plate in between.
"""
from dataclasses import dataclass

import numpy as np

from . import curve

STEP = (1.0, 2.0)  # magnitudes: three times the usual scatter of the star, but never outside this range
MARGIN = 0.5  # a plate must reach this much deeper than the step before a missing star means anything
BRIGHT_GAP, FAINT_GAP = 60, 400  # days: a longer silence cuts a run in two
FILTERED = ("dnr", "dny")  # red and yellow plates: a red star always looks brighter there
SERIES_LEAST = 5  # a camera that saw the star fewer times than this cannot tell what is usual
APART, FAINTER = 90, 2.0  # no neighbour closer than 90 arcseconds, unless it is 2 magnitudes fainter
SERIES, FAINT_NIGHTS = 2, 4  # different cameras for any event, and nights for a disappearance


@dataclass
class Plates:
    """One star on every plate that covers it, seen or not. `mag` is nan where the star is missing."""
    jd: np.ndarray
    mag: np.ndarray
    limit: np.ndarray  # the faintest star on that part of the plate
    good: np.ndarray
    burnt: np.ndarray
    series: np.ndarray
    plate: np.ndarray


@dataclass
class Event:
    kind: str  # "explosion", "weak" (one plate or one camera only) or "disappearance"
    start: float
    end: float
    plates: list[str]
    nights: int
    missing: int  # plates where the star does not show up at all
    size: float  # magnitudes away from normal. For a missing star, the least it can be


def alone(entry: dict[str, str], near: list[dict[str, str]]) -> bool:
    """True when no other star is close enough to melt into this one on a plate."""
    ra, dec, mag = (float(entry[k]) for k in ("ra_deg", "dec_deg", "stdmag"))
    for e in near:
        if e["ref_number"] == entry["ref_number"] or not e["stdmag"] or float(e["stdmag"]) > mag + FAINTER:
            continue
        away = np.hypot((float(e["ra_deg"]) - ra) * np.cos(np.radians(dec)), float(e["dec_deg"]) - dec) * 3600
        if away < APART:
            return False
    return True


def read(rows: list[dict[str, str]]) -> Plates:
    """Blue plates only, with each camera moved to agree with the others on what is usual for this star."""
    rows = sorted((r for r in rows if r["date_jd"] and r["series"] not in FILTERED), key=lambda r: float(r["date_jd"]))
    number = lambda key: np.array([curve._number(r[key]) for r in rows])
    mag, err = number("magcal_magdep"), number("magcal_local_rms")
    flags = np.array([int(r["aflags"] or 0) for r in rows], dtype=np.int64)
    p = Plates(
        np.array([float(r["date_jd"]) for r in rows]), mag, number("limiting_mag_local"),
        np.isfinite(mag) & ((flags & curve.REJECT) == 0) & (np.nan_to_num(err, nan=9) < 1),
        np.isfinite(mag) & ((flags & curve.TOO_BRIGHT) != 0) & ((flags & curve.SUSPECTED_DEFECT) == 0),
        np.array([r["series"] for r in rows]),
        np.array([f"{r['series']}{int(r['plate_number']):05d}" for r in rows]),
    )
    return agree(p)


def agree(p: Plates) -> Plates:
    """Each camera moved to agree with the others on what is usual for this star. One that saw it too few times is out."""
    keep = np.zeros(len(p.jd), dtype=bool)
    middle = np.median(p.mag[p.good]) if p.good.any() else np.nan
    for name in np.unique(p.series):
        mine = p.series == name
        if (mine & p.good).sum() < SERIES_LEAST:
            continue
        keep |= mine
        offset = np.median(p.mag[mine & p.good]) - middle
        p.mag[mine] -= offset
        p.limit[mine] -= offset
    return Plates(*(getattr(p, f)[keep] for f in Plates.__dataclass_fields__))


def normal(p: Plates) -> tuple[float, float]:
    """The usual magnitude and the step that counts as odd."""
    m = p.mag[p.good]
    mid = float(np.median(m))
    return mid, float(np.clip(3 * 1.4826 * np.median(np.abs(m - mid)), *STEP))


def states(p: Plates) -> np.ndarray:
    """1 brighter, -1 fainter or missing, 0 normal, 9 for a plate that says nothing."""
    mid, step = normal(p)
    out = np.full(len(p.jd), 9)
    out[p.good] = 0
    out[p.good & (p.mag > mid + step)] = -1
    out[(p.good | p.burnt) & (p.mag < mid - step)] = 1  # a burnt star was at least that bright
    out[np.isnan(p.mag) & (p.limit > mid + step + MARGIN)] = -1
    return out


def events(p: Plates) -> list[Event]:
    if p.good.sum() < 20:
        return []
    mid, _ = normal(p)
    state = states(p)
    use = np.flatnonzero(state != 9)
    runs: list[list[int]] = []
    for i in use:
        if state[i] == 0:
            runs.append([])
        elif runs and runs[-1] and state[runs[-1][-1]] == state[i] and p.jd[i] - p.jd[runs[-1][-1]] <= (BRIGHT_GAP if state[i] > 0 else FAINT_GAP):
            runs[-1].append(i)
        else:
            runs.append([i])
    out = []
    for run in filter(None, runs):
        r = np.array(run)
        nights = len(np.unique(np.floor(p.jd[r])))
        missing = int(np.isnan(p.mag[r]).sum())
        if state[r[0]] > 0:
            kind = "explosion" if len(set(p.series[r])) >= SERIES else "weak"
            size = float(mid - np.nanmin(p.mag[r]))
        else:
            if nights < FAINT_NIGHTS or len(set(p.series[r])) < SERIES:
                continue
            kind = "disappearance"
            size = float(np.nanmax(np.where(np.isnan(p.mag[r]), p.limit[r], p.mag[r])) - mid)
        out.append(Event(kind, float(p.jd[r[0]]), float(p.jd[r[-1]]), list(dict.fromkeys(p.plate[r].tolist())), nights, missing, round(size, 2)))
    return out


def plant(p: Plates, start: float, days: float, change: float) -> Plates:
    """The same plates, as if the star had been `change` magnitudes fainter (or brighter, if negative) for some days."""
    inside = (p.jd >= start) & (p.jd <= start + days)
    mag, good, burnt = p.mag.copy(), p.good.copy(), p.burnt.copy()
    mag[inside] += change
    lost = inside & (mag > p.limit)
    mag[lost], good[lost], burnt[lost] = np.nan, False, False
    return Plates(p.jd, mag, p.limit, good, burnt, p.series, p.plate)


def shared(event: Event, others: list[Plates]) -> bool:
    """True when ordinary stars nearby did the same thing on the same plates. Then the plates are at fault."""
    sign = -1 if event.kind == "disappearance" else 1
    guilty = asked = 0
    for p in others:
        mid, _ = normal(p)
        on = np.isin(p.plate, event.plates) & (p.good | p.burnt | (np.isnan(p.mag) & (p.limit > mid + 0.5)))
        if not on.any():
            continue
        asked += 1
        moved = sign * (mid - np.where(np.isnan(p.mag[on]), p.limit[on], p.mag[on]))
        guilty += np.median(moved) > event.size / 3
    return asked > 0 and guilty * 2 >= asked


def modern(jd: np.ndarray, bp: np.ndarray, g: np.ndarray) -> list[Event]:
    """The same question for the visits of Gaia, 2014 to 2020. The blue band and the white band must agree."""
    ok = np.isfinite(jd) & np.isfinite(bp) & np.isfinite(g)
    jd, bp, g = (a[ok][np.argsort(jd[ok])] for a in (jd, bp, g))
    if len(jd) < 10:
        return []
    mid, white = np.median(bp), np.median(g)
    step = float(np.clip(3 * 1.4826 * np.median(np.abs(bp - mid)), *STEP))
    state = np.where((bp < mid - step) & (g < white - step / 2), 1, np.where((bp > mid + step) & (g > white + step / 2), -1, 0))
    out, run = [], []
    for i in range(len(jd) + 1):
        if run and (i == len(jd) or state[i] != state[run[-1]] or jd[i] - jd[run[-1]] > (BRIGHT_GAP if state[run[-1]] > 0 else FAINT_GAP)):
            if len(np.unique(np.floor(jd[run]))) >= 2:
                out.append(Event("explosion" if state[run[0]] > 0 else "disappearance", float(jd[run[0]]), float(jd[run[-1]]), [],
                                 len(np.unique(np.floor(jd[run]))), 0, round(float(np.max(np.abs(bp[run] - mid))), 2)))
            run = []
        if i < len(jd) and state[i]:
            run.append(i)
    return out
