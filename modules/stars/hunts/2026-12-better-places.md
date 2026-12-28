# Hunt 4: the supernovae that could not be tested, with better places

**Where it stands, 28 December 2026: no new point and no candidate.** On the 8 supernovae with a better place, no plate from before the discovery passes. SN 1917A moves out of "not tested", to "not there yet", with [a warning](#sn-1917a-the-only-one-that-moved). The other 7 stay not tested. A better place was not enough for them. [The results](#what-we-found) come after the rule, which is as it was before we looked.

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

## What we found

Written on 28 December 2026, after the two measurements. [Every supernova](2026-12-better-places/verdicts.csv), [every plate](2026-12-better-places/plates.csv), [the planted stars](2026-12-better-places/limits.csv).

| Verdict | Supernovae |
| --- | --- |
| Point | None |
| Undecided | None |
| Not there yet | 1917A, with a warning |
| Not tested, again | 1983E, 1945A, 1980L, 1970J, 1971R, 1975G, 1968E |

14 plates of the window could be tested. That makes 18 tests, because the 4 plates of SN 1971R were tested at two places. None passes.

### SN 1917A: the only one that moved

![The place of SN 1917A on four plates. A dot at the left edge of the circle on 31 July 1917 and 5 August 1917, a weak mark at the same spot on 26 June, and nothing there in 1922](2026-12-better-places/1917A.png)

G. W. Ritchey found it on 19 July 1917. By the table of the rule it is **not there yet: nothing brighter than 15.2 on 26 June 1917**, 22.7 days before. The plate of that day, mc12979, does not pass. A later one, mc13074, of 31 July, does: 6.1 times the noise, a true peak, with 3 of 400 other places as high. Real stars planted there pass down to 15.2.

**The warning: this does not say that there was nothing there.** Two things we have to tell:

- **There is a weak mark on the plate of 26 June, at the same spot.** It is a true peak, 3.9 times the noise, 2.0 arcseconds from the dot of 31 July. The cut is 5, and 10 of 400 other places of that plate are as high, when the rule allows 4. So it does not pass, and it is not a point, not even an undecided one. We do not measure it again with another cut: that would be choosing the rule after seeing the picture.
- **The test of 31 July was easier than the others.** The plate of 26 June is the first one that this camera, mc, has of the place. The rule compares with older plates of the same camera, so the step "higher than all the older plates" had nothing to check. Another camera, i, has five plates from 12 to 15 years before that reach 15.2 to 15.5. The rule leaves them out, and we did not measure them: adding them now would be changing the rule after seeing the picture.

No other Harvard plate can settle it. In the 13 months before the discovery, mc12979 is the only measured one that goes deeper than 13.2.

**What was already known.** [Ritchey](https://ui.adsabs.harvard.edu/abs/1917PASP...29..210R) looked at the earlier photos of Mount Wilson, from 1910 to 30 June 1916, and there was no star there. We found nobody who mentions a photo of June 1917. But Harvard did look at its old plates in those weeks: [Bulletin 642](https://ui.adsabs.harvard.edu/abs/1917BHarO.642....1P) does it for two other stars. The bulletin about this one, number 641, we could not read. If the mark ever matters, that is the first thing to read.

The contrast of each square of the picture is set on its own, so do not compare how dark the marks are from one to another. The numbers above do that.

### The 7 that stay not tested

| | Plates of the window | Why | Faintest planted star that passes |
| --- | --- | --- | --- |
| 1983E | 3, none passes | None of the 4 later plates shows it. On them the method only goes down to 13.1 to 13.7 at that place, so they cannot say if the place is right | 13.1, 13.9 and 14.0 |
| 1980L | 1, does not pass | The later plate does not show it. The mark that we knew is still there, 4.1 where the cut is 5 | None. The bright ones fail |
| 1945A | 1 of 4, does not pass | The method is blind there, beside the bright NGC 5195. Plate i59037, with 5.1 at the old place, can no longer be tied to the stars when the cutout has the new centre: 5 stars where 6 are needed | None |
| 1970J | 1, does not pass | No later plate, and the method is blind | None |
| 1971R | 4 of 5 at each place, none passes | No later plate | 14.0 to 14.7, and none on three of the tests |
| 1975G | 1, does not pass | No later plate. The plate is also too noisy: 8 empty places pass | 13.7 |
| 1968E | 2, none passes | No later plate | 12.7 on one, none on the other |

### The false alarm

| Test | Plates | Pass |
| --- | --- | --- |
| Empty places, the whole test, plates of the window | 18 tests | 23 of 7,200 (0.3%) |
| Empty places, later plates | 11 | 11 of 4,400 (0.3%) |
| Empty places, older plates | 45 tests on 37 plates | 78 of 18,000 (0.4%) |
| Same place, older plates | 45 tests on 37 plates | **1 of 45** |

In all, 112 of 29,600 empty places pass, 0.4%. The one older plate that passes is dsb00137, from a year before SN 1971R, by "grew", at the place to the south. The picture shows a plate with double images and nothing new. At the other place of SN 1971R the same plate passes too, and only the new limit of 4 empty places throws it out. That limit was passed on 8 tests, one of them in the window: dnb01042, of SN 1975G. The older ones are dsb00677, dnb01476, dnb02178, dsb00132, dsb00137, dsb00075 and dnb00413.

### The checks

- **Answer key:** SN 1895B gives the same answers and the same numbers as in hunt 2, on its 19 plates.
- **Measured twice:** two separate runs, each reading 323 files from the disk. 101 tests and 29 sets of planted stars, all equal, and every file with the same sum.
- **Downloaded twice:** mc13074 and the 5 plates it was compared with came again from Harvard, and are the same, pixel by pixel.
- After the two runs, the part of `stars/api.py` that downloads was split in two, for this second download. The answer key ran again from zero with the final code, with the same result.

### What this teaches

Better places changed 1 of 61. The two real walls are others. Most of these supernovae have no plate that can be compared, and the ones that do have no later plate that shows them. Another try with the same plates would not change that.

### What was not read

- **SN 1917A:** Harvard Bulletin 641, of 1917 (ADS refuses it). D. Hoffleit's notebook *Observations of supernovae*, of 1936, a scan without text that we did not open. We also asked Gaia for faint stars at the place, and got no valid answer, so that is not checked.
- **SN 1971R and SN 1968E:** circulars 2359 and 2061, not on the net.
