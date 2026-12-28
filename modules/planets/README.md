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

## The hunt in other columns

[hunts/01-other-columns.md](hunts/01-other-columns.md) has the rule, written before looking, the false alarm and the results. 8,200 planets, 56,924 checks in three catalogs, nine possible errors, and two more found while checking the papers again. The sources of the largest flags are in [hunts/01-sources.csv](hunts/01-sources.csv).

[hunts/02-density.md](hunts/02-density.md) asks if a planet with that mass and that size can exist. 426 more planets and nothing by the rule. It led to one more possible error: [planets-oec-nasa-labels](../../claims/planets-oec-nasa-labels.yaml).

[hunts/01-sample.md](hunts/01-sample.md) tests the 302 flags of hunt 1 that only a program had judged. 30 were drawn and read in their sources. No slip was hidden.

[hunts/04-old-distances.md](hunts/04-old-distances.md) compares NASA's distances with the catalog that they came from, as it is today. 4,480 stars, and three have an old number.

```powershell
uv run python -m planets.catalogs        # downloads today's three catalogs into raw/, about 9 MB
uv run python -m planets.hunt --half A   # every check on half of the stars, with the false alarm. B is the other half
uv run python -m planets.slips           # the rows behind the claims, beside their papers. Needs no download
uv run python -m planets.density         # hunt 2, with its false alarm
uv run python -m planets.distances       # hunt 4. First: python -m planets.distances get a, and later get b
uv run python -m planets.labels          # masses that lost their label on the way from NASA
uv run python -m planets.neighbors       # writes the map of nearby stars for the page, from raw/
```

The catalogs change every day, so a new download gives slightly different counts. The tables of 27 December 2026 are in `hunts/`.

## To start again from live data

```powershell
uv run python -m planets.archive   # downloads today's tables into snapshot/
git clone https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue cache/oec
uv run python -m planets.build     # writes site/public/data/planets/planets.json
```

New tables change the totals above and the ones in the tests. Update `DATE` in `planets/archive.py` too.

## The page

The drawings are in `site/src/scenes/planets/`, one file for each example.

| Example | Drawing | Where its numbers come from |
| --- | --- | --- |
| `toi-6478-b` | `dark.ts` | `planets.build` |
| `toi-451-d` | `bite.ts` | [hunts/01-slips.csv](hunts/01-slips.csv) |
| `lalande-21185` | `neighbors.ts` | `planets.neighbors`: directions and distances from Exoplanet.eu, the wrong distances from NASA's table |
| `qatar-3-b` | `twins.ts` | [hunts/01-slips.csv](hunts/01-slips.csv) |
| `kmt-2023-blg-1431l-b` | `scales.ts` | [hunts/01-slips.csv](hunts/01-slips.csv) |

## What is where

- `planets/rules.py`: the physics. `check.py`: the rules on the whole table. `cause.py`: the likely reasons.
- `planets/sizes.py`: the size of eight planets, year by year, from the git history of the Open Exoplanet Catalogue (MIT licence).
- `drafts/nasa-email.md`: the message to NASA, sent on 27 December 2026 by the project's owner.
- Findings: [planets-toi-6478-b](../../claims/planets-toi-6478-b.yaml) and [planets-exofop-energies](../../claims/planets-exofop-energies.yaml).
- Findings of the hunt: [planets-eu-earth-masses](../../claims/planets-eu-earth-masses.yaml), [planets-eu-km-per-second](../../claims/planets-eu-km-per-second.yaml), [planets-oec-earth-units](../../claims/planets-oec-earth-units.yaml), [planets-oec-star-temperature](../../claims/planets-oec-star-temperature.yaml), [planets-eu-wobble-angle](../../claims/planets-eu-wobble-angle.yaml), [planets-eu-gravity-units](../../claims/planets-eu-gravity-units.yaml), [planets-solar-radii](../../claims/planets-solar-radii.yaml), [planets-single-cells](../../claims/planets-single-cells.yaml), [planets-paper-tables](../../claims/planets-paper-tables.yaml), [planets-eu-other-companion](../../claims/planets-eu-other-companion.yaml), [planets-oec-old-radii](../../claims/planets-oec-old-radii.yaml) and [planets-nasa-old-distance](../../claims/planets-nasa-old-distance.yaml).
- `drafts/exoplanet-eu.md`: the message sent to Exoplanet.eu on 27 December 2026.
- `drafts/exoplanet-eu-2.md` and `drafts/open-exoplanet-catalogue.md`: the messages sent on 27 December 2026 to Exoplanet.eu, correcting the first one, and to the Open Exoplanet Catalogue.
- `drafts/open-exoplanet-catalogue-2.md` and `drafts/exoplanet-eu-3.md`: the next message to each of the two catalogs, about [planets-digits](../../claims/planets-digits.yaml), [planets-other-line](../../claims/planets-other-line.yaml), [planets-oec-before-errata](../../claims/planets-oec-before-errata.yaml), [planets-paper-tables](../../claims/planets-paper-tables.yaml) and [planets-eu-before-erratum](../../claims/planets-eu-before-erratum.yaml). Not sent.
- `drafts/nasa-second-email.md`: the next message to NASA. Not sent: it waits for the answer to the first one.
- `raw/` and `cache/` hold downloads. Git ignores both.

## Sources

- NASA Exoplanet Archive, table pscomppars, <https://exoplanetarchive.ipac.caltech.edu/docs/pscp_about.html>, credited as they ask in <https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html>. This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program. DOI of the service: <https://doi.org/10.26133/NEA45>. Paper: Christiansen et al. 2025, <https://doi.org/10.3847/PSJ/ade3c2>.
- ExoFOP, list of TESS candidates, <https://exofop.ipac.caltech.edu/tess/>, credited as they ask in <https://exofop.ipac.caltech.edu/tess/pcp.php>. This research has made use of the Exoplanet Follow-up Observation Program (ExoFOP; DOI: 10.26134/ExoFOP5) website, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program.
- Scott et al. 2025, the discovery of TOI-6478 b, <https://arxiv.org/abs/2504.06848>
- Pagés Navarrete 2026, preprint on wrong periods in the TESS list, <https://arxiv.org/abs/2611.03019>
- Open Exoplanet Catalogue, MIT licence, <https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue>
- Exoplanet.eu, csv of the whole catalog, CC BY 4.0, <https://exoplanet.eu/catalog/>, credited as they ask in <https://exoplanet.eu/catalog_new/legal_notice/>. This research has made use of data obtained from or tools provided by the portal exoplanet.eu of The Extrasolar Planets Encyclopaedia.
- TESS Input Catalog v8, at MAST, <https://doi.org/10.17909/fwdt-2x66>. Paper: Stassun et al. 2019, <https://doi.org/10.3847/1538-3881/ab3467>. Corrections of versions 8.1 and 8.2: Paegert et al. 2021, <https://arxiv.org/abs/2108.04778>
- Gaia DR2, <https://gea.esac.esa.int/archive/>. This work has made use of data from the European Space Agency (ESA) mission Gaia (https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis Consortium (DPAC, https://www.cosmos.esa.int/web/gaia/dpac/consortium). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement.
- Papers behind each row of the hunt: listed with their addresses in [hunts/01-slips.csv](hunts/01-slips.csv) and [hunts/01-other-quantity.csv](hunts/01-other-quantity.csv) and [hunts/01-sample.csv](hunts/01-sample.csv)
