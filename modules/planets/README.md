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
uv run python -m planets.findings        # draws the pairs of the page of findings. The words are in site/src/scenes/planets/findings/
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

## The daily search

Every day a robot takes the rows that are new or changed in the three catalogs, and puts them through the checks of hunts 1 and 2 with a much harder cut. What comes out is a lead for a person to read, and never a finding. The rule, the false alarm and what it cannot see are in [hunts/daily-rows.md](hunts/daily-rows.md). The contract is [docs/daily-search.md](../../docs/daily-search.md).

```
uv run --locked python -X utf8 -m planets.search --day 2026-12-30 --state <folder> --out <empty folder>
uv run --locked python -X utf8 -m planets.search --day 2026-12-30 --state <folder> --out <empty folder> --again <id>   # one lead, measured again
uv run --locked python -X utf8 -m planets.search_alarm   # the false alarm. First: python -m planets.catalogs
```

## The daily story

A robot asks every project for one story a day, with three pictures: before, after and now. The contract is [docs/daily.md](../../docs/daily.md).

```powershell
uv run --locked python -X utf8 -m planets.daily --day 2026-12-29 --state <folder> --out <empty folder>
```

It tells the first of these that has not been told yet:

1. A number of our own findings that a catalog has corrected.
2. A new planet at NASA: a real plate of its star from the 1950s, or later in the far south, the planet beside the Earth, and its orbit beside the Earth's.
3. A number that changed enough to be seen in a picture. Limits, and numbers that NASA calculates from others, are left out.
4. One of our possible errors: what the paper says, what the catalog wrote, and what the catalog has today. There are 42, one for each planet that can be drawn. When they are over it ends with code 3, and the robot takes a story from the archive.

It downloads no catalog. The changes and today's values come from the branch `catalogs`, which the catalog diary keeps. If the diary stops for more than two days, the collector says so and tells nothing.

The planets, their stars and the lines are drawings, marked `drawn`, with the sizes to scale. The sky behind them is a real photo of the star of that planet.

`daily/archive/` has the stories for the days without news. Forty-six of them show planets, or the dust where planets are born, in photos of telescopes and spacecraft. `daily/gallery.json` says where each photo comes from, which piece we show and which letters we covered, and `uv run --locked python -X utf8 -m planets.gallery` builds the photos. [daily/ideas.md](daily/ideas.md) has the list of the next ones.

The other 8 are stars with planets that moved across the sky in 70 years, with three real photos of each. They are not finds of ours. `uv run --with astropy python -X utf8 -m planets.moving` builds them on the PC. It uses no photo from a night that is in the closed queue of "Adopt an asteroid". The plates show only the month.

## What is where

- `planets/daily.py`: the daily story. `scenes.py`: its drawings. `moving.py`, `gallery.py` and `corrected.py`: the archive. `places.py`: where the star of each possible error is, and since when the catalog has the number (`daily/places.csv`).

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
- Digitized Sky Survey, <https://archive.stsci.edu/dss/>, credited as they ask in <https://archive.stsci.edu/dss/acknowledging.html>. The Digitized Sky Surveys were produced at the Space Telescope Science Institute under U.S. Government grant NAG W-2166. The images of these surveys are based on photographic data obtained using the Oschin Schmidt Telescope on Palomar Mountain and the UK Schmidt Telescope. The plates were processed into the present compressed digital form with the permission of these institutions. The National Geographic Society - Palomar Observatory Sky Atlas (POSS-I) was made by the California Institute of Technology with grants from the National Geographic Society. The Second Palomar Observatory Sky Survey (POSS-II) was made by the California Institute of Technology with funds from the National Science Foundation, the National Geographic Society, the Sloan Foundation, the Samuel Oschin Foundation, and the Eastman Kodak Corporation. The Oschin Schmidt Telescope is operated by the California Institute of Technology and Palomar Observatory. The UK Schmidt Telescope was operated by the Royal Observatory Edinburgh, with funding from the UK Science and Engineering Research Council (later the UK Particle Physics and Astronomy Research Council), until 1988 June, and thereafter by the Anglo-Australian Observatory. The blue plates of the southern Sky Atlas and its Equatorial Extension (together known as the SERC-J), as well as the Equatorial Red (ER), and the Second Epoch [red] Survey (SES) were all taken with the UK Schmidt. Supplemental funding for sky-survey work at the ST ScI is provided by the European Southern Observatory.
- The colour version of the Digitized Sky Survey (DSS2) made by CDS, ODbL licence, cut with hips2fits, <https://alasky.cds.unistra.fr/hips-image-services/hips2fits>. This research made use of hips2fits, a service provided by CDS.
- Zwicky Transient Facility, public photos at IRSA, <https://irsa.ipac.caltech.edu/Missions/ztf.html>. Based on observations obtained with the Samuel Oschin Telescope 48-inch and the 60-inch Telescope at the Palomar Observatory as part of the Zwicky Transient Facility project. ZTF is supported by the National Science Foundation under Grants No. AST-1440341 and AST-2034437 and a collaboration including current partners Caltech, IPAC, the Oskar Klein Center at Stockholm University, the University of Maryland, University of California, Berkeley , the University of Wisconsin at Milwaukee, University of Warwick, Ruhr University, Cornell University, Northwestern University and Drexel University. Operations are conducted by COO, IPAC, and UW.
- Photos of the stories in `daily/archive/`, with the credit of each one in its `story.json`:
  - NASA, <https://images.nasa.gov/>, free to use with credit: <https://www.nasa.gov/nasa-brand-center/images-and-media/>
  - NASA Photojournal, for the photos of Voyager, Mariner 10, Magellan, Galileo, Cassini, Juno and MESSENGER: <https://photojournal.jpl.nasa.gov/>, with the credit of each page, under the same rules of NASA. The south pole of Jupiter was enhanced by Roman Tkachenko, CC BY
  - ESA/Hubble and ESA/Webb, CC BY 4.0: <https://esahubble.org/copyright/> and <https://esawebb.org/copyright/>
  - Venus in 2018: Akatsuki, JAXA/ISAS/DARTS/Kevin M. Gill, CC BY 2.0: <https://commons.wikimedia.org/wiki/File:Venus_-_November_27_2018_-_50495187752.png>
  - ESO, and ALMA by way of ESO, CC BY 4.0: <https://www.eso.org/public/copyright/>
  - STScI, by way of Wikimedia Commons, public domain, with credit: <https://www.stsci.edu/copyright>. Two photos of Jupiter: [1995](https://commons.wikimedia.org/wiki/File:A_Jupiter_Storm_(1995-18-284).jpg) and [2009](https://commons.wikimedia.org/wiki/File:Jupiter_impact_closeup_Hs-2009-23-b-full_tif.png)
  - The transit of Venus of 1882, U.S. Naval Observatory, public domain: <https://commons.wikimedia.org/wiki/File:1882_transit_of_venus.jpg>
- The map of the Earth in `daily/earth.webp`: Blue Marble 2002, public domain, <https://commons.wikimedia.org/wiki/File:Blue_Marble_2002.png>. NASA Goddard Space Flight Center Image by Reto Stöckli (land surface, shallow water, clouds). Enhancements by Robert Simmon (ocean color, compositing, 3D globes, animation).
