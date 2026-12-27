"""Why ExoFOP energies miss the star: two likely reasons, measured on ExoFOP's own list.

    uv run python -m planets.cause

TESS candidates come from two pipelines. ExoFOP says which one each row comes from.

SPOC energies follow the star and the period. They go wrong when somebody corrects the period and the energy stays.
QLP energies often miss the star. They respect the limit that the length of the shadow sets, which suggests that
they come from the shape of the shadow. That is our reading of the numbers, not a documented rule.
"""

import math
import re
from statistics import median

from planets import archive
from planets.check import check_all
from planets.rules import R_SUN_AU, T_SUN, YEAR, factor

GRAVITY_SUN = 27400.0  # cm/s2


def distance_from_energy(t: dict) -> float:
    """Star to planet distance that the energy implies, in star radii."""
    return (t["star_temp"] / T_SUN) ** 2 / math.sqrt(t["energy"]) / R_SUN_AU


def distance_from_star(t: dict) -> float:
    """The same distance, from the star's gravity and the period."""
    mass = 10 ** t["logg"] / GRAVITY_SUN * t["star_radius"] ** 2
    return (mass * (t["period"] / YEAR) ** 2) ** (1 / 3) / (R_SUN_AU * t["star_radius"])


def longest_distance_from_shadow(t: dict) -> float:
    """The largest distance that the length of the shadow allows on a round orbit, in star radii."""
    return t["period"] * 24 / (math.pi * t["hours"]) * (1 + math.sqrt((t["ppm"] or 0) / 1e6))


def complete(t: dict) -> bool:
    return all(t[k] for k in ("period", "hours", "energy", "star_temp", "star_radius", "logg"))


def off(t: dict) -> float:
    """Energy listed over energy expected."""
    return (distance_from_star(t) / distance_from_energy(t)) ** 2


def fitting_period(t: dict) -> float:
    """The year that would give the listed energy around the same star."""
    return t["period"] * off(t) ** -0.75


def pipeline(t: dict) -> str:
    return next((p for p in ("qlp", "spoc") if t["pipeline"].startswith(p)), "other")


def noted_multiples(rows: list[dict]) -> list[tuple[dict, float]]:
    """Rows whose comment says that the first period was N times the real one."""
    found = []
    for t in rows:
        m = re.search(r"(\d+)x (?:the )?(?:actual|correct) period|(\d+)x the period|1/(\d+) of (?:the )?(?:alias|SPOC)|actual period is 1/(\d+)", t["comment"])
        if m:
            found.append((t, float(next(g for g in m.groups() if g))))
    return found


def for_planets() -> dict[str, dict]:
    """The ExoFOP row behind each planet, matched by the period and the energy that NASA copied."""
    by_energy: dict[str, list[dict]] = {}
    for t in archive.tois():
        if t["period"] and t["energy"]:
            by_energy.setdefault(f"{t['period']:.4f}", []).append(t)
    out = {}
    for name, r in archive.exofop_rows().items():
        if r["pl_orbper"] and r["pl_insol"]:
            same = [t for t in by_energy.get(f"{r['pl_orbper']:.4f}", []) if abs(t["energy"] - r["pl_insol"]) <= max(1e-4, 1e-3 * r["pl_insol"])]
            if len(same) == 1:
                out[name] = same[0]
    return out


def main() -> None:
    rows = [t for t in archive.tois() if complete(t)]
    print(f"ExoFOP's list of {archive.DATE}: {len(rows)} candidates with every value we need")
    for name in ("spoc", "qlp"):
        mine = [t for t in rows if pipeline(t) == name]
        bad = [t for t in mine if factor(off(t)) > 2]
        over = sum(distance_from_energy(t) > 1.05 * longest_distance_from_shadow(t) for t in bad)
        print(f"  {name.upper()}: {len(mine)} rows, energy typically {100 * (median(factor(off(t)) for t in mine) - 1):.1f}% off the star, {len(bad)} ({100 * len(bad) / len(mine):.0f}%) off by more than 2x")
        print(f"        of those {len(bad)}, {over} break the limit set by the shadow")

    print("\nThe comment gives the factor between the first period and the corrected one:")
    for t, n in noted_multiples(rows):
        print(f"  TOI {t['toi']} ({pipeline(t)}): real year {t['period']:.2f} d, first {n * t['period']:.0f} d, energy fits {fitting_period(t):.0f} d")

    toi = for_planets()
    print("\nPlanets in NASA's table whose energy comes from ExoFOP:")
    listed = [r for r in check_all(archive.planets()) if r.source == "ExoFOP" and r.star and r.name in toi]
    for name in ("spoc", "qlp"):
        mine = [r for r in listed if pipeline(toi[r.name]) == name]
        print(f"  {name.upper()}: {len(mine)}, off by more than 2x: {sum(r.fails_star(2) for r in mine)}, by more than 5x: {sum(r.fails_star(5) for r in mine)}")
    for name in ("TOI-6478 b", "TOI-178 f", "TOI-1136 d"):
        t = toi[name]
        print(f"  {name}: {t['pipeline']}, ExoFOP year {t['period']:.2f} d, energy fits {fitting_period(t):.3g} d. {t['comment']}")


if __name__ == "__main__":
    main()
