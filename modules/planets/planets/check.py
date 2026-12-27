"""Find planets whose listed energy cannot be true together with the rest of the row.

    uv run python -m planets.check                       the totals and the worst rows
    uv run python -m planets.check --target "TOI-6478 b"  one planet, step by step

A flag means "these values disagree with each other". It does not mean that a paper is wrong.
"""

import argparse
import sys
from dataclasses import dataclass

from planets import archive
from planets.rules import NORMAL, energy, factor, orbit, temperature_ratio


@dataclass(frozen=True)
class Result:
    name: str
    listed: float
    teq: float | None
    expected: float | None  # from the star and the period
    source: str
    teq_source: str

    @property
    def temperature(self) -> float | None:
        """Rule 1: the listed temperature against the listed energy."""
        return temperature_ratio(self.listed, self.teq) if self.teq else None

    @property
    def star(self) -> float | None:
        """Rule 2: the listed energy against the star and the period."""
        return self.listed / self.expected if self.expected else None

    @property
    def fails_temperature(self) -> bool:
        return self.temperature is not None and not NORMAL[0] <= self.temperature <= NORMAL[1]

    def fails_star(self, limit: float = 2) -> bool:
        return self.star is not None and factor(self.star) > limit


def check(row: dict) -> Result | None:
    if not row["pl_insol"]:
        return None
    star = [row[k] for k in ("st_rad", "st_teff", "st_mass", "pl_orbper")]
    expected = energy(star[0], star[1], orbit(star[2], star[3])) if all(star) else None
    return Result(row["pl_name"], row["pl_insol"], row["pl_eqt"], expected, row["pl_insol_reflink"], row["pl_eqt_reflink"])


def check_all(rows: list[dict]) -> list[Result]:
    return [r for r in map(check, rows) if r]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Find planets whose listed energy disagrees with the rest of the row.")
    p.add_argument("--target", help='for example "TOI-6478 b"')
    p.add_argument("--list", type=int, default=10, metavar="N")
    a = p.parse_args()
    results = check_all(archive.planets())

    if a.target:
        r = next((r for r in results if r.name == a.target), None)
        if not r:
            sys.exit(f"{a.target} has no energy in the snapshot of {archive.DATE}")
        print(f"{r.name}, NASA's table of {archive.DATE}")
        print(f"  energy listed      {r.listed:g}  (source: {r.source})")
        if r.expected:
            print(f"  energy expected    {r.expected:.3g}  from the star and the period, {factor(r.star):.3g}x apart")
        if r.teq:
            print(f"  temperature listed {r.teq:g} K  (source: {r.teq_source})")
            print(f"  temperature ratio  {r.temperature:.2f}  normal is {NORMAL[0]} to {NORMAL[1]}")
        print(f"  possible error: {'yes' if r.fails_temperature or r.fails_star() else 'no'}")
        return

    warm, star = [r for r in results if r.temperature], [r for r in results if r.star]
    print(f"NASA's table of {archive.DATE}, transiting planets")
    print(f"Rule 1, energy against temperature: {sum(r.fails_temperature for r in warm)} of {len(warm)} outside {NORMAL[0]} to {NORMAL[1]}")
    for limit in (2, 5):
        off = [r for r in star if r.fails_star(limit)]
        print(f"Rule 2, energy against the star: {len(off)} of {len(star)} off by more than {limit}x, {sum(r.source == 'ExoFOP' for r in off)} of them from ExoFOP, which gives {sum(r.source == 'ExoFOP' for r in star)} of the energies")
    for r in sorted(star, key=lambda r: -factor(r.star))[: a.list]:
        print(f"  {r.name}: listed {r.listed:g}, expected {r.expected:.3g}, source {r.source}")


if __name__ == "__main__":
    main()
