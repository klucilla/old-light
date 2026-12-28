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
