"""One number for each spot of Mars: how much it looks like a new impact, and not like a shadow, a streak or dust in the air.

The recipe was written before the third round of the tuning, in hunts/daily-mars.md. It has two steps:
a spot weaker than nearly all known impacts is dropped, and a straight line through the measures scores the others.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

EDGE = 1  # per cent of the known impacts that each limit may lose
CALM = 0.01  # how strongly the weights are held back
SHARE = (
    0.1  # weight of all known impacts together, against the weight of everything else
)
FOLDS, TIMES = 10, 5
LIMITS = {"stand": "low", "depth": "low", "other": "high", "bright": "high"}
MEASURES = (
    "score", "over", "stand", "clear", "other", "bright", "depth", "was", "area", "long", "full",
    "contrast", "alike", "third_alike", "off", "third_off", "crowd", "agrees", "scale", "edge", "rough",
)  # fmt: skip


def log(value: float, least: float) -> float:
    return float(np.log(max(value, least)))


def agrees(spot: dict, when: str) -> float | None:
    """How well the third photo agrees: 1 is well, 0 is not at all. Nothing when it does not show the place."""
    if spot["third"] is None or spot["third_like"] is None:
        return None
    same = spot["third_same"] if np.isfinite(spot["third_same"]) else 0.0
    there = float(np.clip(spot["third_like"], -0.5, 1.2) * np.clip(same, 0, 1))
    return {"after": there, "before": 1 - there, "between": max(there, 1 - there)}[when]


def measures(spot: dict, when: str) -> list[float] | None:
    """The measures of a spot on scales where a straight line makes sense. Nothing without a third photo."""
    third = agrees(spot, when)
    if third is None:
        return None
    deep = max(-spot["depth"], 0.01)
    return [
        log(spot["score"], 1), log(spot["over"], 0.1), log(min(spot["stand"], 50), 1), log(spot["clear"], 0.1),
        log(spot["other"], 0.05), log(spot["bright"], 0.05), log(-spot["depth"], 0.003), float(np.clip(spot["was"] / deep, -1.5, 1.5)),
        log(spot["area"], 100), log(min(spot["long"], 10), 1), spot["full"], abs(log(spot["contrast"], 0.1)),
        spot["alike"], spot["third_alike"] or 0.0, float(np.log1p(spot["off"])), float(np.log1p(spot["third_off"])),
        float(np.log1p(spot["crowd"])), third, log(spot["scale"], 1), float(np.clip(spot["edge"], 0, 1.5)), log(spot["rough"], 1e-4),
    ]  # fmt: skip


@dataclass
class Line:
    limits: dict[str, float]
    middle: np.ndarray
    spread: np.ndarray
    weights: np.ndarray
    start: float

    def passes(self, rows: np.ndarray) -> np.ndarray:
        ok = np.ones(len(rows), bool)
        for name, side in LIMITS.items():
            column = rows[:, MEASURES.index(name)]
            ok &= (
                column >= self.limits[name]
                if side == "low"
                else column <= self.limits[name]
            )
        return ok

    def score(self, rows: np.ndarray) -> np.ndarray:
        """Minus infinity for what a limit drops."""
        return np.where(
            self.passes(rows),
            (rows - self.middle) / self.spread @ self.weights + self.start,
            -np.inf,
        )


def learn(rows: np.ndarray, new: np.ndarray) -> Line:
    """The limits and the line, from spots known to be new and from others."""
    limits = {
        n: float(
            np.percentile(
                rows[new, MEASURES.index(n)], EDGE if side == "low" else 100 - EDGE
            )
        )
        for n, side in LIMITS.items()
    }
    line = Line(
        limits,
        np.zeros(rows.shape[1]),
        np.ones(rows.shape[1]),
        np.zeros(rows.shape[1]),
        0.0,
    )
    ok = line.passes(rows)
    x, y = rows[ok], new[ok].astype(float)
    line.middle, line.spread = x.mean(0), x.std(0) + 1e-9
    z = (x - line.middle) / line.spread
    weight = np.where(y > 0, SHARE * (y == 0).sum() / y.sum(), 1.0)
    weight /= weight.sum()

    def cost(b: np.ndarray) -> tuple[float, np.ndarray]:
        s = z @ b[1:] + b[0]
        slope = weight * (1 / (1 + np.exp(-s)) - y)
        return float(
            (weight * (np.logaddexp(0, s) - y * s)).sum()
            + CALM * (b[1:] ** 2).sum() / 2
        ), np.r_[slope.sum(), z.T @ slope + CALM * b[1:]]

    b = minimize(
        cost,
        np.zeros(z.shape[1] + 1),
        jac=True,
        method="L-BFGS-B",
        options={"maxiter": 2000},
    ).x
    line.weights, line.start = b[1:], float(b[0])
    return line


def unseen(rows: np.ndarray, new: np.ndarray, place: np.ndarray) -> np.ndarray:
    """The score of each spot by lines that did not see its place, limits included: the mean of five splits in ten groups."""
    names = np.unique(place)
    total = np.zeros(len(rows))
    for time in range(TIMES):
        group = dict(
            zip(names, np.random.default_rng(time).permutation(len(names)) % FOLDS)
        )
        at = np.array([group[p] for p in place])
        for k in range(FOLDS):
            total[at == k] += learn(rows[at != k], new[at != k]).score(rows[at == k])
    return total / TIMES
