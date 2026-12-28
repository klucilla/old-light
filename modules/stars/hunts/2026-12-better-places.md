# Hunt 4: the supernovae that could not be tested, with better places

**The rule. Written on 28 December 2026, before opening any plate at the new places.** The owner allowed one more try at the 61 supernovae that [hunt 2](2026-12-before-discovery.md) could not test, "with better positions and a new rule written first".

These plates are not new to us. Hunt 2 opened all of them once, at the old places, and we know what came out. [What we already knew](#what-we-already-knew) is written below, one by one.

## Why each of the 61 could not be tested

The table with all 61 is [places.csv](2026-12-better-places/places.csv): the old place, the new one, its source, its error, and why it enters or not. It is made by `stars/places.py`, from paper only.

| | Supernovae | |
| --- | --- | --- |
| No plate of the window could be compared | 31 | Not tied to the stars, or fewer than 2 plates to compare with. No place fixes that. Out |
| The place was already measured on a photo | 8 | 1984L, 1985G, 1985A, 1984M, 1983R, 1989M, 1986L, 1923A. We checked each one in its circular or paper: ours agrees within 1 arcsecond. The place was not the problem. Out |
| Better place, but inside what we already searched | 12 | 1983P, 1937F, 1950M, 1939A, 1976C, 1940E, 1936A, 1934A, 1981C, 1974G, 1969C, 1937E. A new test would be a second look at the same spot. Out |
| Special cases | 2 | 1981A had [a test of its own](2026-12-sn-1981a.md), and luz-0-maestro asked not to repeat it with the plates already seen. 1987A: the place is right, its image is too big for the method. Out |
| **Part of the new circle was never looked at** | **8** | **1983E, 1970J, 1945A, 1980L, 1971R, 1975G, 1968E, 1917A. In** |

So the place was the problem, or part of it, for 8 of the 61.

## Where the better places come from

- **Measured on a photo.** Only 1983E: J. E. Sinclair measured it at Herstmonceux, in [IAUC 3789](https://www.cbat.eps.harvard.edu/iauc/03700/03789.html). The Central Bureau list had it, and we had put the place of the Asiago catalogue over it. That moved it by 13.6 arcseconds. The mistake was ours.
- **Centre of the galaxy plus the published offset.** The other 7. The Asiago catalogue rounds the centre of many galaxies to 1 second of time, up to 7 arcseconds, and two of them, 1945A and 1975G, are off by more than 20. We took the centres from [NED](https://ned.ipac.caltech.edu/) and kept the offset. [Lennarz et al. 2012](https://arxiv.org/abs/1112.3592) did the same and got the same places. That is not a second witness: it is the same offset.

**How wrong can "centre plus offset" be?** We asked this of supernovae that somebody measured later. [Porter 1993](https://ui.adsabs.harvard.edu/abs/1993PASP..105.1250P) measured 89 supernovae of 1954 to 1965 on the old plates. For 35 of them we have the centre and the offset too ([offsets.csv](2026-12-better-places/offsets.csv)). In 34, the place is off by 1.9 arcseconds (median) and never by more than 7.4. In the other one, SN 1961K, the galaxy of the list does not fit the measured place, and it is off by 132. [Van Dyk 1992](https://ui.adsabs.harvard.edu/abs/1992AJ....103.1788V) takes 10 arcseconds as the total error of an offset without an error of its own, and suspects more for the first decades of the century. In hunt 3 the place of SN 1981A was off by 8.

So we use a circle of **10 arcseconds** for these 7, and 8 for the measured one, as in hunt 2. For SN 1917A that is wider than before: hunt 2 took its place as measured, and it comes from an offset of 1917.

| | New place (J2000) | Circle | Moved by | Source of the offset |
| --- | --- | --- | --- | --- |
| 1983E | 148.42851 +1.57623 | 8 | 13.6 | measured, IAUC 3789 |
| 1945A | 202.49563 +47.26506 | 10 | 23.4 | Asiago |
| 1975G | 210.32351 +54.41818 | 10 | 27.9 | Asiago. IAUC 2789 says 17 to the east: 4 arcseconds away, inside the circle |
| 1968E | 134.33718 +2.91751 | 10 | 8.2 | Asiago |
| 1970J | 350.05295 +8.19793 | 10 | 7.0 | IAUC 2279 |
| 1980L | 345.00705 +15.98152 | 10 | 6.3 | IAUC 3547 |
| 1971R | 284.59209 -62.12076 | 10 | 7.2 | Asiago: 12 to the south-east |
| 1971R b | 284.58704 -62.12173 | 10 | 15.8 | Central Bureau: 12 to the south |
| 1917A | 308.69736 +60.12474 | 10 | 3.5 | Curtis 1917, by way of Van Dyk 1992 |

SN 1971R has two published offsets that disagree, and its circular, IAUC 2359, is not on the net. Both places are tested and both count in the false alarm.

For the places made of a galaxy plus an offset, and for 1983E, the line between in and out is one: a supernova enters if the new circle does not fit whole inside the old one. The 8 that were already measured are outside that line. Our conversion moves them by 0.1 to 0.6 arcseconds, so their new circle also passes a little over the old one, but it is the same measured place, and that is why they stay out. We did not use the old scores to choose. But we had seen them.

## What counts as seen

The plates: the same as in hunt 2. The window is the 30 days before the date in the list, on plates that reach the magnitude in the list. After it, up to 5 plates of the next 120 days. Before it, up to 10 plates from 1 to 15 years earlier.

A plate passes at the new place by the same rule of hunt 2, unchanged: tied to the stars, compared with at least 2 other plates, and then "new" (5 times the noise, a true peak, at most 1% of 400 other places as high, higher than all the older plates) or "grew" (5 times the usual scatter of at least 5 older plates, a true peak, higher than all of them). Two things are stricter now:

1. **The empty places take the whole test.** Hunt 2 only asked how often an empty place reaches 5 times the noise. Now 400 empty places of each plate, at least 1 arcminute away, take all the steps, each against the same spot of the sky on the older plates. If more than 4 of the 400 pass, that plate is too noisy and its pass does not count.
2. **The point must stay put.** Two plates only count together if the two peaks are within 6 arcseconds of each other.

The circle does not move after we look. A point outside it does not count, however nice.

## What each supernova can become

| Verdict | When |
| --- | --- |
| **Point** | Two plates of the window pass at the same spot. Or one plate of the window and one later plate do. The eye must agree: an image like that of a star, not a scratch, the edge of the galaxy or a double exposure |
| **Undecided** | One plate of the window passes and nothing else does |
| **Not there yet** | No plate of the window passes, a later plate does, and planted stars give a limit |
| **Not tested, again** | All the rest: no plate can be compared, or no later plate passes. If the planted stars do pass, we write how faint, but the supernova stays in this line |

1970J, 1971R, 1975G and 1968E have no later plate. They can give a point, or stay not tested. We know that before starting.

A **point** is not a candidate yet. It must also pass, in this order:

1. **Measured twice.** Two separate runs, each reading every file from the disk and not from the memory of Windows (`stars/disk.py`, written by luz-4 for the asteroids). Every number of the two must be equal. If one is not, we stop and tell luz-0-maestro.
2. **Downloaded twice.** The plate comes again from Harvard, and the picture must be the same, pixel by pixel.
3. **Not an asteroid.** The known asteroids near the place on that night.
4. **Not known.** The circulars after the discovery, read for "prediscovery", "patrol", "Damon", "Agassiz", "Oak Ridge", "Shao", "Tokarz" and "Schwartz". Then the papers, by ADS. An old plate that somebody checked at the time makes the supernova **known**, with the credit. This is the step that failed us [with SN 1985L](#a-correction-to-hunt-2).

## The answer key and the false alarm

- **Answer key:** SN 1895B must give the same answers as in [key.csv](2026-12-before-discovery/key.csv), on all its plates, with the new code. If not, nothing else is opened.
- **Empty places:** 400 on each plate, with the whole test. We report how many pass, on the plates of the window and on the older ones.
- **Same place, older plates:** each older plate takes its turn as if it were the plate of the window.
- **Something false, planted:** real stars of the same plate, put at the new place. We report the faintest one that passes.

With about 20 plates in the window and 1 false pass in 100, we expect 0.2 false passes in the whole hunt.

## What we already knew

What hunt 2 measured on these same plates, at the old places. No plate of the window passed on any of the 8.

| | Plates of the window | What we had seen |
| --- | --- | --- |
| 1983E | 3 tested, 20.4 and 1.5 days before | Scores 1.8, 1.2, 2.1. Four later plates, none passes, the best 1.3. Planted stars pass down to 14.3 |
| 1945A | 1 of 4 tested, 29.7 days before | Score 0.7. A later plate, i59037, has 5.1 at 10.3 arcseconds from the old place, and does not pass because 13 of 400 places are as high. No planted star passes: the place was blind |
| 1975G | 1 tested, 24.8 days before | Score 1.4. Planted stars pass down to 13.7 |
| 1968E | 2 tested, 27.8 days before | Scores 0.3 and 1.4. Almost blind: only one planted star of magnitude 12.5 passes, on one plate |
| 1970J | 1 tested, 1.1 days before | Score 1.2. No planted star passes |
| 1980L | 1 of 3 tested, 6.9 days before | Score 4.3 at 9.7 arcseconds from the old place, a true peak, below the cut of 5. The later plate has 1.2. The bright planted stars do not pass |
| 1971R | 4 of 5 tested, 9.2 and 8.2 days before | Scores 0.7 to 1.6. Planted stars pass down to 13.5 and 14.0 |
| 1917A | 1 tested, 22.7 days before | Score 2.7. Five later plates, none passes, the best 3.5. Planted stars pass down to 14.9 |

The one to doubt most, if it passes, is 1980L: we already knew there was something there, just below the cut.

## A correction to hunt 2

While reading the circulars for this list we found a line we had missed. [IAUC 4080](https://www.cbat.eps.harvard.edu/iauc/04000/04080.html), of July 1985: C.-Y. Shao gives the magnitude of **SN 1985L** on a Damon plate of 11.12 June 1985, before the discovery. That is our plate dnb04736, of 11 June. Hunt 2 left SN 1985L undecided. It is **known**, and the credit is of C.-Y. Shao. Hunt 2 is corrected in the pull request with the results.

## Not asked

Nothing was asked from Edinburgh or any other archive. SN 1986G stays a weak candidate, and nothing about it is sent.

## Changes after the first commit

**28 December 2026, 11:48 UTC: two changes of text, asked by luz-0-maestro.** Who asked not to repeat SN 1981A: it was luz-0-maestro, not the owner. And the line between in and out, which did not hold as written for the 8 places already measured. Neither changes who enters, nor any place, circle or cut. At that time no plate had been opened at the new places. The first run had started, but it was still asking for the lists of plates. Only the plates of the answer key, SN 1895B, had been opened with the new code.
