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
- `drafts/nasa-email.md`: the message to NASA, sent on 27 December 2026 by the project's owner.
- Findings: [planets-toi-6478-b](../../claims/planets-toi-6478-b.yaml) and [planets-exofop-energies](../../claims/planets-exofop-energies.yaml).
- `raw/` and `cache/` hold downloads. Git ignores both.

## Sources

- NASA Exoplanet Archive, table pscomppars, <https://exoplanetarchive.ipac.caltech.edu/docs/pscp_about.html>, credited as they ask in <https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html>. This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program. DOI of the service: <https://doi.org/10.26133/NEA45>. Paper: Christiansen et al. 2025, <https://doi.org/10.3847/PSJ/ade3c2>.
- ExoFOP, list of TESS candidates, <https://exofop.ipac.caltech.edu/tess/>, credited as they ask in <https://exofop.ipac.caltech.edu/tess/pcp.php>. This research has made use of the Exoplanet Follow-up Observation Program (ExoFOP; DOI: 10.26134/ExoFOP5) website, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program.
- Scott et al. 2025, the discovery of TOI-6478 b, <https://arxiv.org/abs/2504.06848>
- Pagés Navarrete 2026, preprint on wrong periods in the TESS list, <https://arxiv.org/abs/2611.03019>
- Open Exoplanet Catalogue, MIT licence, <https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue>
