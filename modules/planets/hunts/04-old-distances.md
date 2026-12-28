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
