# Hunt 2: planets that are too dense or too light to exist

Rule written on 27 December 2026, before the check was run. The program is `planets/density.py` and its answer key is `tests/test_density.py`.

## The question

A mass and a size together give a density. Nothing is denser than a ball of iron with the same mass, squeezed by its own weight. Almost nothing is fluffier than the lightest planets we know. Hunt 1 made this check only at NASA, because only NASA lists a density to compare. Here the limit comes from physics, so it works for any catalog.

## Where

- **Exoplanet.eu** and the **Open Exoplanet Catalogue**, in the same files of 27 December 2026 as hunt 1. Confirmed planets with a mass and a size. At Exoplanet.eu that is the column `mass` and not `mass_sini`. In the Open Exoplanet Catalogue it is the mass of planets that transit and is not marked as a minimum. Values marked as limits stay out in the Open Exoplanet Catalogue and at NASA. Exoplanet.eu has no such mark in the file, so a limit there can only show as a very wide error, or not at all.
- **NASA** goes through the same check only as a ruler, to see how many flags a catalog makes when its density was already checked. Nothing from NASA counts here.

## The checks

- **too-dense:** more than 2 times the density of cold iron of the same mass, and more than 3 sigma away. The size of the iron ball is equation 8 of [Fortney et al. 2007](https://arxiv.org/abs/astro-ph/0612671), with the numbers corrected by its [erratum](https://doi.org/10.1086/521435).
- **too-light:** less than half of 0.03 g/cm3, and more than 3 sigma away. The fluffiest planets we know of have a little more than 0.03.

The 2 times and the 3 sigma are the same as in hunt 1. Sigma comes from the published errors in the same way, with the typical error of the catalog where a row has none.

Two limits of the formula. It was made for 0.01 to 100 Earth masses. Below that nothing is checked. Above that we go on with the same curve, where iron would be 2.2 to 5 Earths wide. A planet that heavy and that small would be strange anyway, because hydrogen makes heavy planets the size of Jupiter.

## What we have already seen, and does not count

On 27 December 2026, before writing this rule, we looked at three groups of rows:

- **The planets of the stars TOI-261, Kepler-125, HD 40503, HD 164604, 2M0437, USco1621 and HD 187129,** read one by one in the same search.
- **K2-123 b, K2-153 b, K2-174 b, K2-321 b and K2-166 c,** and every planet in `01-slips.csv` and `01-other-quantity.csv`. Also HD 110113 b, which somebody else noticed first.
- **Everything in Exoplanet.eu with more than 100 g/cm3 and less than 0.7 Jupiter radii,** about 47 rows, with the minimum mass where there was no mass. That was a mistake in the order of the work: the list was opened to look for the source of the K2 rows. The program repeats that same filter to know which planets were on the screen.

A planet that we saw counts as seen in every catalog, not only at Exoplanet.eu. So the check is blind for all the other planets of the Open Exoplanet Catalogue, for the too-light side of Exoplanet.eu, and for what is left of its too-dense side. The program marks each flag as seen or new. A seen row may join a claim if its paper confirms it, but it is never counted as found by this check.

Of the rows that we know, K2-123 b, K2-153 b, K2-174 b, K2-166 c and HD 110113 b should have a flag. K2-321 b should not, because its error is as large as its mass. TOI-1411 b should not either, for the reason below.

## What this check cannot see

- **A mass and a size that are both in Earths.** The two slips almost cancel, and the density comes out only 4.4 times too low. TOI-1411 b is like that.
- **A row with a very wide error.** It forgives anything.
- **A planet with no mass or no size.**

## What we read

Every new flag in the source that the catalog cites, up to 40. If there are more, the 20 largest of each catalog and all where a swap of Earths and Jupiters would give an ordinary density. The seen flags too, up to 20 more, the largest first.

## What counts as a find

A number that is not the one in the paper, or is in another unit, or belongs to another object. **The cause is the unit.** A row with the cause of a claim that exists joins that claim. A new cause makes a new claim. These are not finds: an upper limit or a prediction that the catalog copied faithfully, a white dwarf or a pulsar companion, a paper that is itself uncertain.

## Is it already known

Before a find goes to `claims/`: the erratum of the paper, also searched by title, because Crossref does not always link it. NASA's copy of the same paper. The proposals of the Open Exoplanet Catalogue on GitHub. NASA's list of errors in papers. ADS.

## False alarm

1. **Only the errors.** The planets without a flag, moved at random inside their errors, 50 times. How many flags appear. Then the same with every planet right on the limit, which is the worst case.
2. **Planted slips.** 500 quiet rows for each of five swaps of Earths and Jupiters. The fifth is both at once, which we expect to miss. The share that is caught.
3. **NASA as a ruler.** Its share of flags with the same rule.

## The scoreboard

Only planets that hunt 1 did not check are added to "searched". A planet that is in more than one catalog counts once, joined by name and place in the sky as in hunt 1. Nothing found also goes to the scoreboard.

## Results, 27 December 2026

**Nothing found by the rule.** Three new flags, and all three are upper limits or estimates that the catalog copied faithfully, which the rule does not count. They led to one possible error outside the rule, below.

Run once, with the rule above and no change. The table is `02-density.csv.gz` and the verdicts are in `02-sources.csv`.

| Catalog | Checked | Too dense | Never seen before | Too light | Errors alone, as listed | Errors alone, worst case |
| --- | --- | --- | --- | --- | --- | --- |
| Exoplanet.eu | 2,589 | 16 | 1 | 0 | 2.1 + 0.5 | 3.1 + 16.5 |
| Open Exoplanet Catalogue | 1,355 | 4 | 2 | 0 | 1.3 + 0.0 | 2.8 + 2.9 |
| NASA, only a ruler | 2,282 | 1 | 1 | 0 | 0.6 + 0.1 | 3.4 + 11.8 |

The last two columns are for too dense + too light. In the two catalogs together there are 20 flags, against 3.9 from errors alone.

**One mistake in the marks, not in the rule.** The first run marked EPIC 22881391 b as never seen. It is K2-137 b, which was in the list that we had opened, but the Open Exoplanet Catalogue writes its name with digits missing and the program did not join them. It is now marked as seen. We compared the other 19 by hand with that list, and they are right.

Planted slips that were caught:

| Slip | Exoplanet.eu | Open Exoplanet Catalogue | NASA |
| --- | --- | --- | --- |
| Mass in Earths | 18% | 30% | 21% |
| Radius in Earths | 72% | 92% | 82% |
| Mass divided twice | 52% | 73% | 59% |
| Radius divided twice | 90% | 96% | 91% |
| Both in Earths | 0% | 0% | 0% |

**So the check is weak where hunt 1 found most: it misses about four of five masses written in the wrong unit.** Most planets with a mass and a size are giants, and a giant 318 times heavier still passes. The five known rows that should have a flag have one, and the two that should not do not.

### The verdicts

| Verdict | New | Seen before |
| --- | --- | --- |
| Possible error | 0 | 7 |
| Explained by an upper limit, an estimate, or two objects in one entry | 3 | 6 |
| Already known | 0 | 1 |
| Source of the number not found | 0 | 1 |
| Not read | 0 | 2 |

### Outside the rule: the labels that the copy lost

[planets-oec-nasa-labels](../../../claims/planets-oec-nasa-labels.yaml). Kepler-1984 b has 0.117 Jupiter masses in the Open Exoplanet Catalogue. The paper that it cites gives no mass. The number is an estimate that NASA makes from the size alone, and from another size of the same planet. K2-416 b has 5.2, which in the paper is an upper limit.

NASA labels both kinds. The [program that imports the planets](https://github.com/OpenExoplanetCatalogue/oec_continuity/blob/b0337fc54924d0200ff2d156afae16b17a79a7df/generate_exoplanetarchive_systems.py#L237) reads the mass and not the label. We then compared every planet imported from NASA with NASA's table: **318 estimates and 25 upper limits** are listed as ordinary masses. They are in `02-oec-labels.csv`. We went after it because two of the new flags had this cause. By the rule a faithful copy is not a find, so this is a possible error of the module and not of this hunt. What is wrong is the missing label, not the number.

### Rows that we had seen before

HIP 41378 b (0.054 Jupiter radii, 0.2315 in the paper) and V1298 Tau c (0.0428, 0.44 to 0.50 in the papers) join [planets-single-cells](../../../claims/planets-single-cells.yaml). They are not a find of this check.

### Is it known?

- No erratum in Crossref, by title, for the papers behind the rows: Howard et al. 2025, Feinstein et al. 2022, Incha et al. 2023 and Valizadegan et al. 2023.
- The proposed corrections of the Open Exoplanet Catalogue: six since 2021 are not in the catalog yet, and none touches these 343 planets. No issue or proposal in the other repositories of the project is about it.
- ADS: 14 results for papers that name the catalog together with estimated masses, upper limits or inconsistencies. We read only the titles, and the text of [Exo-MerCat 2](https://arxiv.org/abs/2502.08473), which merges the same catalogs and does not mention it.
- NASA explains its [estimated values](https://exoplanetarchive.ipac.caltech.edu/docs/pscp_calc.html). The problem is in the copy.

### What was not read

- **The two companions of neutron stars** in Exoplanet.eu, ZTF J1406+1222 A b and 4U 1543-62 b.
- **The papers behind the other 341 planets** in `02-oec-labels.csv`. There the label comes from NASA.
- **Estimated masses that changed at NASA after the import.** They would not match today, so they are not counted.
- **The one flag at NASA,** Kepler-450 d. NASA is only the ruler here.

### The scoreboard

8,200 planets in [hunt 1](01-other-columns.md) and 3,099 here, 8,626 different ones together.
