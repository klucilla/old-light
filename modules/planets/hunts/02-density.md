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
