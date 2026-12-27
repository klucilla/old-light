# planets

Checks how much light NASA's catalog says each planet gets, and writes the light file for the `planets` scene.

```powershell
uv run pytest -q                                      # the answer key
uv run python -m planets.check                        # every rule, on the whole table
uv run python -m planets.check --target "TOI-6478 b"  # one planet
uv run python -m planets.cause                        # where the wrong values seem to come from
```

These need no download: they read the copy of 27 December 2026 in `snapshot/`. It is in git on purpose. NASA may fix a value tomorrow, and the answer key has to keep working.

## The answer key

The check has to flag TOI-6478 b, TOI-178 f and TOI-1136 d without help, and it does.

| Rule | Planets checked | Flagged |
| --- | --- | --- |
| Temperature against listed light, normal from 0.7 to 1.4 | 4,622 | 104 |
| Listed light against star and period, more than 2 times off | 4,621 | 383 |
| Same, more than 5 times off | 4,621 | 60, and 40 of them come from ExoFOP |

A flag means a possible error. The table joins numbers from different papers, so a mismatch does not prove a mistake.

## To start again from live data

```powershell
uv run python -m planets.archive   # downloads today's tables into snapshot/
git clone https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue cache/oec
uv run python -m planets.build     # writes site/public/data/planets/planets.json
```

New tables change the totals above and the ones in the tests. Update `DATE` in `planets/archive.py` too.

## What is where

- `planets/rules.py`: the physics. `check.py`: the rules on the whole table. `cause.py`: the likely reasons.
- `planets/sizes.py`: the size of eight planets, year by year, from the git history of the Open Exoplanet Catalogue (MIT licence).
- `drafts/nasa-email.md`: a draft for NASA. Nobody sent it.
- Findings: [planets-toi-6478-b](../../claims/planets-toi-6478-b.yaml) and [planets-exofop-energies](../../claims/planets-exofop-energies.yaml).
- `raw/` and `cache/` hold downloads. Git ignores both.
