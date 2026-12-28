# planets: is this number wrong?

## What we found

NASA's composite table says how much energy each planet gets from its star (`pl_insol`, Earth = 1). We compared that with the energy that the star and the orbital period give.

| Where the listed energy comes from | Planets | More than 2x off | More than 5x off |
| --- | --- | --- | --- |
| ExoFOP | 811 | 150 (18.5%) | 40 (4.9%) |
| Every other source | 3,810 | 233 (6.1%) | 20 (0.5%) |

Our own calculation, on the live table of 27 December 2026, transiting planets only.

**Two thirds of the worst rows share one source.** [ExoFOP](https://exofop.ipac.caltech.edu/tess/) is the site where teams follow up planet candidates.

**The papers agree with us.** For 28 of those 40 planets, NASA lists a temperature taken from a paper. All 28 temperatures, from 26 papers, fit the star. The energy does not.

**Two likely reasons.** ExoFOP's list has two sources, and each one misses in its own way. This is our reading of the numbers, from `planets.cause`. Nobody at ExoFOP confirmed it.

- **SPOC:** the energy normally fits the star, typically within 0.6%. It goes wrong when somebody corrects the period and the energy stays. In all 5 SPOC rows whose comment gives the factor, the energy still fits the first period, within about 1%.
- **QLP:** 45% of the energies are more than 2x off the star, also when the period is right. They seem to come from the shape of the shadow, which says little about distance.

An outdated period does not explain everything. For TOI-1136 d (QLP) and TOI-178 f (SPOC) ExoFOP has the right period. For TOI-6478 b it has 1,462 days, the gap between two shadows, but that would give about 0.0023 and not 0.0003.

[Pagés Navarrete 2026](https://arxiv.org/abs/2611.03019), a preprint, already describes energies kept from an earlier period, and says that QLP energies presumably come from the QLP fit.

## Answer key

The check has to flag these three without help. We read each one on NASA's own page. All three energies come from ExoFOP.

| Planet | Energy listed | Energy expected | Temperature listed |
| --- | --- | --- | --- |
| [TOI-6478 b](https://exoplanetarchive.ipac.caltech.edu/overview/TOI-6478%20b) | 0.0003 | 0.34 | 204.4 K, Scott et al. 2025 |
| [TOI-178 f](https://exoplanetarchive.ipac.caltech.edu/overview/TOI-178%20f) | 0.607 | 12.7 | 521 K, Leleu et al. 2021 |
| [TOI-1136 d](https://exoplanetarchive.ipac.caltech.edu/overview/TOI-1136%20d) | 626 | 82.8 | 843 K, Beard et al. 2024 |

For TOI-6478 b, the numbers in [Scott et al. 2025](https://doi.org/10.1093/mnras/staf684) give between 0.29 and 0.44, depending on the route. The [brief](../briefs/luz-1-planetas.md) has the table.

**An extra for the scene:** TOI-4600 c is the opposite case. Listed 48, expected about 0.3: a cold world shown as a hot one.

## The three rules

1. **Energy against temperature.** `Teq / (278.3 * S**0.25)` is normal between 0.7 and 1.4. Outside: 104 of 4,622. In 79 of those 104 the temperature fits the star, so the energy is the odd one.
2. **Energy against the star.** `S = R**2 * (T / 5772)**4 / a**2`, with `a` from Kepler's third law. This is the table at the top.
3. **Transit depth against the two sizes.** More than 2x off: 82 of 4,614. More than 5x: 11.

**Use rule 2 as well as rule 1.** When both values come from ExoFOP they always agree with each other (none of 224 flagged), even though 40 of those energies are more than 2x off the star.

The brief says 60 of 3,129. That was a [copy from April](https://github.com/nktkt/nasa-exoplanet-research), with small planets only.

## One query gives the source of every value

`pscomppars` has a reference column for each value, such as `pl_insol_reflink` and `pl_eqt_reflink` ([list of columns](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html)). The ready query is at the top of [planets_check.py](planets_check.py).

## Traps

- **Different is not wrong.** NASA itself says that a row can mix sources and is "not necessarily self-consistent" ([about the table](https://exoplanetarchive.ipac.caltech.edu/docs/pscp_about.html)). Always write "possible error".
- **Two lists of stars.** 40 flagged Kepler planets pair an energy from Berger et al. 2018 with a temperature from NASA's older Kepler list. Likely cause, not checked: two different sizes for the star.
- **A paper's own definition.** All four planets from Jofré et al. 2020 are flagged, and their temperatures are all about 0.65 times the simple value. The same factor each time points to a definition, not to a mistake.
- **Stretched orbits.** Rule 2 assumes a circle. At eccentricity 0.87 the average energy is double.
- **White dwarfs.** A planet can be bigger than its star there, so rule 3 breaks.
- **Planets that glow on their own.** Young giants are hot from their birth, not from starlight. The query keeps transiting planets only.

- **Units slip when a number is copied.** Seven of the nine finds of hunt 1 are a right number in the wrong column: Earths for Jupiters, km/s for m/s, the star's temperature for the planet's, radii of the Sun for radii of the star, the wobble of the star for the orbit. Look for exact factors: 317.83, 11.209 and 1,000. Then look for the listed number in the other lines of the same table.
- **Look for the erratum before the paper.** `updated-by` in Crossref and the copy at NASA show it in a minute. When `updated-by` is empty, search for "Erratum" and the title too: Fortney et al. 2007 has one that is not linked. TOI-2076 had one since 2022.
- **A number can lose its label on the way.** 343 masses in the Open Exoplanet Catalogue are estimates or upper limits at NASA. Read the program that makes the copy, not only the copy.
- **The same digits do not prove the unit.** Four masses in Exoplanet.eu looked like Earths in a column of Jupiters. They were Jupiters, of another companion of the star.
- **A table read by a program can lie.** Text taken from a PDF shuffles the lines of a table. Look at the picture of the page before trusting a number.

## The time strip

The [Open Exoplanet Catalogue](https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue) (MIT licence, [Rein 2012](https://arxiv.org/abs/1211.7121) (not read in full)) keeps its whole history in git, since January 2011. The numbers below are our own calculation.

- 952 planets had a mass or radius on 1 January 2014 and still have one. 29% changed by more than 1%, 11% by more than 1.2x, 3% by more than 2x.
- The five biggest changes are all masses, 10 to 27 times. They look like first estimates that better measurements replaced. Don't call them mistakes.
- The planet files stopped changing on 15 October 2023. Later commits only update statistics. From there on, use NASA's table.
- It has odd rows too: 12 of 2,519 orbits are more than 2x off Kepler's third law. The worst is HD 39392 b, listed at 0.11 au, expected at 1.08 au. Already known: [proposed](https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue/commit/8e4d24c145e1fc5c21c385065b7c9beac4e5e2c8) by hirokisnd on 24 December 2026.

## Later: a diary for other lists

NASA's public list of fireballs changes with no log of what changed. One study compared copies from 2019 and 2026: 175 of 691 events had a new energy ([Duran and Loeb 2026](https://arxiv.org/abs/2609.06745)). Old copies of a page can come from the Wayback Machine, as [done here](https://michaelaye.github.io/posts/2026-05-14_nssdc-factsheets-archive/) for NASA's planet fact sheets.

## What to tell NASA

One cause with a few checked examples helps them more than a long list. The draft can say three things: energies taken from ExoFOP often do not match the published orbit, here are three examples, and here is the query that finds the rest. The project owner sends it.
