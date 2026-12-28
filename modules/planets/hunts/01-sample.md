# Hunt 1, a test of the 302 verdicts that nobody read

Written on 28 December 2026, before the draw. No row of the draw was known when this was committed.

## The question

302 flags of hunt 1 got their verdict from a program, `planets/verdicts.py`, and not from a paper. The program can call a real slip "mixed" or "explained". How many slips are hidden there?

## The draw

- **From:** the rows of `01-sources-rest.csv` with `numbers` in the column `read`. 302 rows, as they are in commit d82dee6.
- **How:** sort by catalog, check and planet, then shuffle with the seed **20261228** (`random.Random(20261228).shuffle`). The program is `planets/sample.py`.
- **How many:** the first 30 rows of that order that can be read. A row that cannot be read is marked "not read", with the reason, and the next one in the order takes its place. All of them are in the table.

## How a row is read

- **Which numbers:** all the ones that the check used in that row. For an orbit in star radii, they are that ratio, the radius of the star, its mass and the period.
- **Where:** in the paper that the catalog cites for that number. A copy of the paper in another catalog does not count. When the source is a table and not a paper (the Kepler table of NASA, the TESS Input Catalog, Gaia), we read that table where it is published.
- **Exoplanet.eu** has no paper for each number. There we look in the papers that the page of the planet lists, and in the ones where NASA has the same number.
- **Equal** means equal after rounding to the digits that are listed.
- **Read** means that the flagged number and every other number of the check were found, or shown to be different. If one paper is closed, the row is "not read".

## The result of a row

| Result | When |
| --- | --- |
| fits | Every number is the one of its source |
| **slip** | A number is not the one of its source, and we know what it is: another quantity, another planet, a digit or a decimal point. Or the source contradicts itself, and no definition explains it |
| **unknown** | A number is not the one of its source, and we do not know where it came from |
| not read | The source is closed, or does not print the number |

A newer or an older version of the same paper, with another number, counts as "fits" if the listed number is in one of them. The version goes in the notes.

## What the result means

- **Up to 1 slip or unknown in 30:** the program did its job, and the 302 verdicts stay, with the measured share beside them.
- **2 or more:** we stop, tell the main session, and do not trust the 302 until the plan is changed.
- The share goes with its 95% range (Clopper and Pearson). Even 0 in 30 leaves up to 11.6% possible, about 35 of the 302. So this test can show that the program fails, but it cannot show that nothing is hidden.
- A slip that is found follows the usual path: twice from the disk, the catalog of the day, ADS, and then a claim.

## What we knew before

The person who draws is the same who wrote `verdicts.py`, and knows the counts by check and by verdict. The names of the drawn planets are not known.

## Result: no slip in 30 rows

Read on 28 December 2026, after the commit of the rule (fdaef82). [`01-sample.csv`](01-sample.csv) has one line for each number: the listed one, the source, where in the source, and what is there.

| Result | Rows |
| --- | ---: |
| fits | 30 |
| slip | 0 |
| unknown | 0 |
| not read, and replaced by the next one | 1 |

- **What it says:** the 302 verdicts stay. The share of hidden slips is between 0 and 11.6% (95%), so up to about 35 rows of the 302 could still have one.
- **117 numbers** were compared in the 30 rows. The program that compares ran twice, and the two tables are equal.
- **Not read:** CoRoT-2 Ab, number 29 of the draw. Its flag is the angle in Exoplanet.eu, 0.000094 arcseconds. The page cites no paper for it. With the orbit of the row, that angle needs a star at 299 parsecs, and the row says 213. None of the 8 papers that we opened prints a distance near 300, but the page lists about 127, and we did not open the others. Kepler-60 c, number 31, took its place.
- **If that row were "unknown",** the result would be 1 in 30. That is exactly the most that the rule allows, and the range would go up to 17.2%.

## The draw did find a mistake of ours

The program said that all the distances in the flags come from the TESS Input Catalog (TIC). For two of the three in the draw, Kepler-345 b and Kepler-1512 b, that was wrong. NASA cites Morton et al. 2016, and the number is there. It is a distance from a model of the star, and Gaia later gave another. There is no slip in the row, but **the cause that we wrote was wrong in 2 of the 30.**

So we looked at the 22 stars of this group, one by one, in the TIC and in NASA's own references:

- **17 have the distance of the TIC.**
- **Gl 725 B** cites the TIC, but the TIC now has 3.52 parsecs and not 6.84. Explained later the same day: it is the number of an older version of the TIC, and now a [possible error](01-other-columns.md#an-old-distance-at-nasa).
- **Four have another source:** Kepler-345, Kepler-1512 and Kepler-756 (Morton et al. 2016) and TCP J05074264+2447555 (Fukui et al. 2019, 505 ± 47 parsecs, from microlensing).

These 5 planets went from "already known" to "mixed" in the two tables of the hunt.

## Choices that the rule did not foresee

- **Digits.** Morton et al. 2016 print the periods with 3 decimals, and NASA lists up to 11. We compare with the digits of whichever has fewer.
- **One number cut and not rounded.** The star of Kepler-1729 b has a radius of 0.796785 in the TIC, and 0.796 in Exoplanet.eu. We count it as "fits".
- **The orbit of Kepler-159 b is not in the table,** because the check of the temperature uses the period and the mass of the star, and not the listed orbit.
- **Orbits in star radii.** In most rows, the number of the Kepler table does not agree with the size of the orbit and of the star in the same table. The [definition of the column](https://exoplanetarchive.ipac.caltech.edu/docs/API_kepcandidate_columns.html) explains it: it is a free number of the fit of the transit. So it is not a slip.
- **The masses of Fulton and Petigura 2018** were read in the full table that the authors keep on [GitHub](https://github.com/California-Planet-Search/cksgaia), because VizieR was off the air and arXiv has only the first lines.

## To repeat the draw

`planets/sample.py` gives the order. The 302 rows are frozen in [`01-sample-list.csv`](01-sample-list.csv), because the rows that were read changed from `numbers` to `sample` in `01-sources-rest.csv`.
