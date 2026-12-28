# Hunt 4: distances that the source corrected later

Rule written on 28 December 2026, before the distances of the table were asked for and before the comparison. The program is `planets/distances.py`.

## The question

NASA copied the distance of thousands of stars from the TESS Input Catalog (TIC), version 8. The makers of the TIC corrected some of their stars later. Does NASA still show the old distance?

The idea came from one star, [Gl 725 B](01-other-columns.md#an-old-distance-at-nasa), listed at 6.84 parsecs. Today the TIC has 3.52.

## What is compared

1. **NASA:** the table `pscomppars`, every star whose distance has the TICv8 label (`sy_dist_reflink`) and a `tic_id`. One line for each star, not for each planet. The stars with another source, or with no TIC number, are counted and left out.
2. **TIC of today:** the service of MAST, by TIC number, with the distance `d`, its error, the parallax, the brightness and the mark of duplicate.
3. **Gaia DR3:** the parallax, by the `gaia_dr3_id` that NASA gives. Only for the stars that pass the cut, and only when the parallax is at least 10 times its error.

## The cut

Three groups, by the difference between NASA and the TIC of today:

- **Same:** 0.1% or less.
- **Small:** more than 0.1% and up to 10%.
- **Large:** more than 10%, and more than 3 times the larger of the two errors shown. A row with no error passes this second part.

**It counts as a find** when all of these are true:

1. The difference is large.
2. It is the same star: the place on the sky within 30 arcseconds after the motion of the star, and the TESS brightness within 0.5 magnitude.
3. Gaia DR3 gives a distance within 5% of the TIC of today and more than 10% from the one of NASA.
4. The number of NASA is in an older version of the TIC, so we know what it is. If we cannot find it there, the row is "source not found".

All the finds are one claim, `planets-nasa-old-distance`, because the cause is the same.

**It does not count:**

- **What we had seen before this rule.** Gl 725 B, which is the answer key: the program has to find it again. The other 17 stars of hunt 1 whose distance does not fit the parallax have the same number in NASA and in the TIC, and we know that. Today we also saw the distances of the stars in 61 rows of hunt 1.
- **A distance that is wrong in the TIC too,** as the one of GJ 411. The slip is there and not at NASA, and it is known.
- **What somebody has already noticed:** the notes on the pages of NASA, its list of errors in papers, and ADS.

Hunt 1 already compared each distance with the parallax of its own row, with a cut of 25%. So what is new here is the difference between 10% and 25%, and the rows that have no parallax.

## False alarm

- **Shuffled:** each NASA distance is compared with the TIC distance of another star, 1,000 times. How many are "same" by chance? If the real ones are not far above that, the comparison is not seeing the same stars.
- **Planted:** 50 stars drawn from the "same" group, with a fixed seed, get their distance multiplied by 1.15 or divided by it. How many does the cut find? Those with a large error may pass, and we will say how many.
- **Wrong star:** how many large differences fall in point 2 of the list above.

## Twice

The two tables are downloaded twice, at different times, to different files, and the count is made from each pair. If the two do not give the same list, no number is valid.

## The scoreboard

It counts planets. These were all counted by hunt 1, so it does not change.

## Result, 28 December 2026: three stars in 4,480

The rule did not change after the commit. `04-distances.csv.gz` has the whole table, and `04-gaia.csv` has the stars that passed the cut.

| Group | Stars |
| --- | ---: |
| Same, 0.1% or less | 4,469 |
| Small, up to 10% | 3 |
| Large, inside the errors | 4 |
| **Large** | **4** |
| **Compared** | **4,480** |

Left out: 367 stars whose distance has another source, 22 with no distance in one of the two tables, 6 with no distance or source at NASA and 2 with no TIC number.

| Star | NASA, parsecs | TIC today | Gaia DR3 | Counts? |
| --- | ---: | ---: | ---: | --- |
| Gl 725 B | 6.84 | 3.52 | 3.52 | the answer key, found again |
| Kepler-636 | 310.3 | 497.5 | 475.1 | **yes** |
| Kepler-633 | 680.5 | 933.4 | 936.3 | **yes** |
| HD 41004 A | 36.7 | 41.6 | 39.0 | no. Gaia is 6% from the TIC and 6% from NASA, so it does not say who is right. The 36.7 is also not shown to be an old number: it is exactly 1,000 over the parallax that NASA lists |

- **What happened to the two.** An older survey saw one star where Gaia sees two. The makers of the TIC marked the entry as split and gave it the numbers of the brighter star ([Paegert et al. 2021](https://arxiv.org/abs/2108.04778), section 3.1.3). The credit for the correction is theirs. The numbers of NASA are in version 7, read in the file of MAST, and in version 8, read in [VizieR](https://vizier.cds.unistra.fr/viz-bin/VizieR?-source=IV/38). Version 8.2 has the corrected ones. The file of version 8 at MAST was not read: the site gave the error 503, and we stopped the second try when VizieR answered.
- **Kepler-636 is a close call.** The TIC of today is 4.7% from Gaia, and the limit of the rule is 5%. The number of NASA is 35% away. The rule said "Gaia DR3 gives a distance", and we used the parallax as it is published. With the usual small correction, 0.02 to 0.04 mas, the TIC would be 5.7 to 6.7% away and the star would not pass. We saw this after the result, so the rule stays, and the claim says it. NASA stays about 34% away. Kepler-633 passes in both cases: 0.3% as published, 1.5 to 3.4% corrected.
- **The other seven:** Kepler-1031, Kepler-1063, Kepler-132 and Kepler-365 are inside the errors. GJ 3222, KOI-984 and Kepler-1079 changed by 3 to 9%. None counts.
- **False alarm.** By chance, 3 of the 4,480 stars would have the same distance, and 4,469 do. Of the 50 planted changes, 47 passed the cut and 3 stayed inside the errors. No large difference was a wrong star.
- **Twice.** The two copies of both tables were downloaded at different times and give the same list, star by star.
- **Did somebody see it before?** Not in the list of errors in papers of NASA, not on the pages of the two stars there, and not in ADS: 3 papers name Kepler-636 and none names Kepler-633. Two were searched in full on arXiv ([Ilin et al. 2024](https://arxiv.org/abs/2311.04316), [Jia et al. 2025](https://arxiv.org/abs/2407.21240)), and neither talks about its distance at NASA. The third, [Mugrauer 2019](https://doi.org/10.1093/mnras/stz2673), is closed. Its table at VizieR has the Gaia DR2 parallax of the star, 1.982 mas, or 505 parsecs, so a good distance was already in print. If its text speaks of NASA, we did not see it.
- **What it means.** NASA's copy of the TIC is good: more than 99.7% of the stars are equal to the source. The three belong to one claim, [planets-nasa-old-distance](../../../claims/planets-nasa-old-distance.yaml).

### What was asked by hand

`planets.distances` makes the comparison. These steps are not in it:

- **Gaia DR3**, at https://gea.esac.esa.int/tap-server/tap/sync: `select source_id, parallax, parallax_error from gaiadr3.gaia_source where source_id in (...)`, with the numbers in `04-gaia.csv`. The two finds were asked twice.
- **Versions 8 and 8.2 of the TIC**, at VizieR, catalogs `IV/38/tic` and `IV/39/tic82`, columns `TIC, Dist, e_Dist, Plx, GAIA, Tmag, Disp`, for TIC 138297607 and 138969239.
- **Version 7 of the TIC**, at MAST, the first 0.34 GB of https://archive.stsci.edu/missions/tess/catalogs/tic_v7/tic_dec40_00N__42_00N.csv.gz, read as it came and not kept.
