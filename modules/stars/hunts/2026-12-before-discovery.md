# Hunt 2: supernovae on a plate before anybody noticed

**Where it stands, 28 December 2026:** the 22 supernovae with a plate in the last 3 days are done. One weak candidate, SN 1986G: a faint smudge on a single plate. Nothing is sent to anybody until a second photo confirms it. We [looked for one](2026-12-second-photo-1986g.md) in ten archives and found none. The results are [below](#result-of-the-first-22). The 23 of the 10-day group are done too: no candidate, one undecided, SN 1982R ([results](#result-of-the-10-day-group)). The 30 of the last group are done as well: no candidate ([results](#result-of-the-30-day-group)). One of them, SN 1981A, was undecided and got [a test of its own](2026-12-sn-1981a.md), which it did not pass. It counts as not tested. That closes the list of 75.

**The rule. Written on 27 December 2026, before opening any plate.** What had been seen until then: the list of supernovae, the dates and depths of the plates, the first published measurements of eight of the supernovae (1895B, 1937C, 1939A, 1939B, 1939C, 1940B, 1941A, 1950B), and four rows of the Asiago catalogue. No picture.

## Where we look

The list of the [Central Bureau for Astronomical Telegrams](https://www.cbat.eps.harvard.edu/lists/Supernovae.html): supernovae found until 1989, at magnitude 15 or brighter. It may be linked but not copied, so the repository holds only our own results.

A supernova enters if a scanned and measured plate of Harvard covers its place in the 30 days before the date in the list, and if the plate reaches at least the magnitude in the list.

| | Supernovae | Plate in 30 days | in 10 days | in 3 days |
| --- | --- | --- | --- | --- |
| All with a day in the list | 199 | 75 | 45 | 22 |
| Same, plate half a magnitude deeper than the supernova | 199 | 60 | 35 | 19 |
| Same, and the galaxy has a name in the list | 181 | 58 | 34 | 19 |
| The owner's count | 180 | 57 | 34 | 18 |

Our count does not match the owner's. The second and third lines came from trying other ways to count until one came close, so they explain the difference but do not prove it. We look at the first line, in this order: 3 days, 10 days, 30 days. The first report covers the 22 of 3 days. Every plate of the window that is deep enough is opened, not only the best one.

A discovery date far from its circular can mean that the supernova was found later, on old plates. If those were the plates of Harvard, the plates of the window are the discovery itself. From the list alone, before looking:

- **Found at Harvard, or on its plates, as far as the list tells:** 1895B (Fleming), 1934A (Boyd), 1935C (Boyce), and 1945B (Liller, in a circular of 1990). These can only be known, never a find.
- **Circular much later than the date, by others:** 1985S (Keel). To read before anything else.

Place: the position in the [Asiago catalogue](https://cdsarc.cds.unistra.fr/viz-bin/cat/B/sn) if there is one, else the galaxy in that catalogue plus the offset. We search within 8 arcseconds of an exact position and 15 of the others.

## What counts as an image of the supernova

`stars/before.py` compares the plate with up to 5 older or newer plates of the same camera: more than a year before the date in the list or more than 3 years after it, not shallower by more than 0.3 magnitude, the nearest depth first. If the camera has fewer than 2, a camera of similar scale is used and we say so.

0. **The plate is tied to the sky.** The archive warns that a cutout can be off by hundreds of pixels. At least 6 stars of the APASS catalogue must fall on images of the plate, within 6 arcseconds (median), after one move of up to 86 arcseconds. The place of the supernova moves with them. If not, the plate is "not tested".
1. **The field fits.** At least 6 stars fall on each other within 6 arcseconds, on at least 2 of the old plates. If not, "not tested".
2. **Something new is there.** The median difference reaches 5 times the noise at that level of brightness, at the place of the supernova.
3. **It is rare on that plate.** At most 1% of 400 other places of the same plate reach the same difference.
4. **It is rare at that place.** It is higher than all the plates of the same camera, up to 10 of them, taken from 1 to 15 years before. This is what separates a supernova from a badly subtracted galaxy.
5. **The eye agrees.** The picture shows an image like that of a star, not a scratch, dust, the edge of the plate or a double exposure. Every plate that passes 2 is looked at, also the ones that fail 3 or 4.

A second plate of the window that also passes makes it **strong**. One alone is **weak**.

**Can we see this supernova at all?** For each one, the same test runs on up to 5 plates from the 120 days after the date in the list, with the same depth rule. If at least one passes, the place is right and the method works there. If none passes, or there is none:

- plates of the window without an image are "not tested", never "it was not there yet"
- an image in the window stays **undecided**, unless the position is exact and two plates show it

**What a "nothing there" means.** The depth in the archive is for clean sky, not for the middle of a galaxy. So we plant real stars of the same plate, with known magnitude, at the place of the supernova, and give the faintest magnitude that still passes. No planted star, no limit.

## What counts as a find

An image that passes, taken before the day in the list, **that no source we could read mentions**. The date in the list is not always the first record: sometimes the discoverer had older plates, and sometimes the list gives the date of the first plate and not of the notice. So, for each supernova with an image, before the word "candidate":

- the discovery circular and the ones after it (IAUC, Harvard Announcement Cards, Harvard Bulletin)
- the measurements collected in the [Open Supernova Catalog](https://github.com/astrocatalogs/supernovae), and the sources it names
- the papers on that supernova, by ADS
- the known searches of Harvard plates for supernovae

If any of them has an equal or earlier image, or says that this plate was looked at, it is **known**, with the credit. What could not be read goes to "What was not read". A candidate also needs that list to be short enough to be honest: if the discovery circular could not be read, the supernova stays **undecided**.

## The answer key

SN 1895B, found by Williamina Fleming on these same plates. The method must see it on b13965, b14018 and b14072 (8, 10 and 11 July 1895), and must not see it on b13482 and b13524 (2 and 4 June), b13298 and b13234 (12 and 10 May), i12756 (2 May) and i12577 (4 April). Plate i12972, of 15 June, has no measured depth and stays outside the key: a published atlas has a value of 11.07 around that day, and we have not read if it is a measurement or a limit. The picture must also show the supernova to the east and north of the middle of the galaxy. If it fails, we fix the method on this supernova only, write here what changed, and only then open the others.

## The false alarm

With the same limits:

- **Neighbours:** 400 places without a supernova on each plate.
- **Before:** the same place on plates taken from 1 to 15 years earlier, when there was no supernova. Each takes its turn as if it were the plate of the window.

We report how often both pass. A third check is the size of the hunt itself: an image on a plate from more than a month before the discovery would be as strange as one on an old plate, because these explosions rise in 2 to 3 weeks.

## Changes after the first commit

**On the answer key only, before opening any other supernova.** The first version saw SN 1895B on the three plates of July (39, 60 and 50 times the noise) and nothing on 2 and 4 June. But it also passed on b13298 (12 May 1895) and b11199 (1894), where the pictures show only the rim of the galaxy, a little wider on that plate. And in the middle of the galaxy the noise is so high that the test is blind. So:

- **A peak, not a slope.** The highest point must be a true peak, not the side of something outside the circle.
- **A second way to pass, "grew".** The difference is measured in units of a star with the magnitude of the list, using the stars of the same plate. The place must be higher than on every older plate of the same place, by at least 5 times their usual scatter. It needs at least 5 older plates.
- The first way is now called "new". A plate passes by either. Both have their false alarm measured on the older plates, each judged against the others.

After the change: 3 of 3 plates of July pass, 0 of the 4 earlier plates that could be tested, 0 of 8 older ones. i12756 and i12577 are too shallow to be tied to the catalogue, so they were not tested. This is the version used for all the others.

## Result of the first 22

There were 105 plates in the 30 days before the dates, and 36 of them could be tested. The others are too shallow or too crowded to be tied to the catalogue, or have fewer than 2 older plates that fit. [Every supernova](2026-12-before-discovery/verdicts-3.csv), [every plate](2026-12-before-discovery/plates-3.csv) and [the planted stars](2026-12-before-discovery/limits-3.csv) are in the tables.

| Verdict | Supernovae |
| --- | --- |
| Weak candidate | 1986G |
| Undecided | 1983U |
| Known | 1937D, 1939B, 1985L |
| Not tested, in the sense of the rule | The other 17 |

Only the first five count as searched. For the other 17 the rule does not let us say "it was not there yet": no later plate proves that the method sees that supernova, or no plate could be used.

### SN 1986G in Centaurus A: a weak candidate

**In plain words: it is a faint smudge on one plate.** The numbers below say it is in the right place and looks as it should, but one smudge can still be a flaw in the glass. So it is weak, and nothing is sent to anybody until a second photo confirms it. Until 29 December 2026 it was not shown on the site. Now it has a card on the page of findings, marked as a weak candidate, because that page has one card for each finding. The proof is the same as before.

![The same place on four plates: nothing on 15 April 1986, a faint smudge on 2 May, a stronger dot on 14 May, nothing in July](2026-12-before-discovery/1986G.png)

Plate dsb01964, middle of the exposure on 2 May 1986 at 11:09 UT, shows a faint smudge at the place of the supernova. Robert Evans found it on [3.5 May](https://www.cbat.eps.harvard.edu/iauc/04200/04208.html), 1.04 days later. The first measured photo we found is from 3.605 May, with the UK Schmidt, B = 13.23.

- **The method.** It passes by the second way, "grew": 7.5 times the usual scatter of 10 older plates, and higher than all of them. By the first way it stays just short, 4.5 where 5 is needed. No other place among 400 on the plate is as high.
- **Same place.** The image is 1.2 arcseconds from the supernova on plate dsb01975, of 14 May. Stars fit between the two plates within 1.9.
- **Same shape as a star.** Round, 3.7 by 4.0 pixels. The later one has 4.0 by 4.2.
- **It fits the light curve.** On our scale the later image stands as high as stars of B 13.5, when the published curve gives about 12.7: the dust lane and the colour push our scale by 0.8. With the same push, the image of 2 May is near 13.4, with an uncertainty of about half a magnitude. That is what a supernova on the rise to 13.23 should show. This is a check, not a measurement to use.
- **Not an asteroid.** SkyBoT has 11 known ones within a degree. The nearest is 18 arcminutes away and the brightest has magnitude 19.9.
- **The date is right.** Plate dsb01960, from the same night, shows four asteroids (Diana, Tercidina, Dejopeja and Sophrosyne) within 6 arcseconds of their places on 2 May, and not at their places of the day before or after. Two others that we tried, Boliviana and Hypatia, are not seen on any of the three days, probably too faint for the plate. The plate itself, dsb01964, has no asteroid to test: its date rests on being four numbers and two hours later in the same series, and on its paper envelope, where the observer wrote 2 May 1986, 10:54 to 11:24 UT.
- **Was it already there?** Nothing on 15 April, when the supernova would show down to about B 14.2 (stars show down to 15.0, moved by the same 0.8). Evans saw nothing brighter than 15.5 by eye on [24.55 April](https://www.cbat.eps.harvard.edu/iauc/04200/04254.html).

It is **weak** in the words of the rule: one plate of the window. We also asked the archive for any other plate of that place from 28 April to 3 May, measured or not. There is none.

**Read, with no earlier image in any:** every note on this supernova in IAUC 4207 to 4261, and 4421. Phillips et al. 1987. Cristiani et al. 1992, whose table collects the published magnitudes and starts on 3 May. Galletta 1986, di Serego Alighieri 1986 and the note in the JBAA of 1986. Phillips, Frogel, Hough and Schaefer were only searched for words, not read whole. The Open Supernova Catalog starts on 3.6 May. ADS has nothing that joins this supernova and the plates of Harvard, and Crossref lists no correction for Phillips et al.

### SN 1985L in NGC 5033: known

**Corrected on 28 December 2026.** We first left it undecided. Then, reading the circulars for [hunt 4](2026-12-better-places.md), we found the line we had missed. In [IAUC 4080](https://www.cbat.eps.harvard.edu/iauc/04000/04080.html), of July 1985, C.-Y. Shao gives magnitude 12.3 on a Harvard patrol plate of 11.12 June, before the discovery. That is our plate dnb04736. The credit is theirs. What follows is what we wrote before.

![The same place on four plates: nothing in March 1984, a dark dot on 11 June 1985, and again on 19 June and 9 July](2026-12-before-discovery/1985L.png)

Plate dnb04736, of 11 June 1985 at 02:53 UT, shows a clear image, 8.6 times the noise, 1 arcsecond from the place. The first magnitude in the [discovery circular](https://www.cbat.eps.harvard.edu/iauc/04000/04077.html), by N. Metlova, is from 13.90 June, 2.8 days later. The circular does not say if that was the first photo. The date of the night fits one asteroid, Olga, on the next plate.

To the eye there is no doubt: the plates of 19 June and 9 July show the same dot. But the method could not use those two plates, so the rule says "undecided", and we do not change the rule after seeing the picture. There is a better reason to wait. The Berkeley search photographed this galaxy with a robot in those same weeks, and a thesis of 1985 describes it. We could not read it. An earlier image may well be there.

### SN 1983U in NGC 3227: undecided

![The middle of the galaxy on four plates: round in April 1982, stretched to the west on 2 and 10 November 1983, round again on 30 November](2026-12-before-discovery/1983U.png)

Plate dnb03813, of 2 November 1983 at 09:15 UT, passes by "grew". V. Pronik's discovery gives a magnitude for [4.04 November](https://www.cbat.eps.harvard.edu/iauc/03800/03887.html), 1.7 days later. The supernova is 17 arcseconds west of the middle of the galaxy, so on these plates the two melt together. The middle is stretched towards the supernova on 2 and 10 November, with the extra light 1.0 arcsecond apart on the two plates, and not in 1982 or on 30 November. That is what a real supernova would do. But the rule asks the eye for an image like that of a star, and there is none on its own, so it stays undecided.

We first wrote this one off as a false alarm of the bright middle, and corrected it before publishing: the middle is outside the circle where we search.

### The known ones

- **1939B:** passes on 13 and 16 May 1939 (bm01318 and bm01328) and 17 May (rl02400). Harvard measured this supernova on its own plates in 1939, from 39 days before the date. Four other plates reach 5 times the noise and fail the rest of the rule. We looked at them: ac34905, i56914 and i56915 show something near the place, and rh08805 only the rim of the galaxy.
- **1937D:** passes on two plates, 2.7 days before. Harvard Bulletin 910, of 1939, has it from 9.5 days before.

## Result of the 10-day group

These are the 23 supernovae whose nearest plate is 3 to 10 days before the date. The rule and the cut are the ones above, unchanged. The measurements were committed before any picture was opened. There were 79 plates in the 30 days before the dates, and 36 could be tested. [Every supernova](2026-12-before-discovery/verdicts-10.csv), [every plate](2026-12-before-discovery/plates-10.csv) and [the planted stars](2026-12-before-discovery/limits-10.csv) are in the tables.

| Verdict | Supernovae |
| --- | --- |
| Candidate | None |
| Undecided | 1982R |
| Known | 1936B, 1939C |
| Not there yet, down to a limit | 1940B, 1945B, 1979B |
| Not tested, in the sense of the rule | The other 17 |

The first six count as searched.

### SN 1982R in NGC 1187: undecided

![The same place on four plates: nothing clear in 1979 and 1981, a small smudge on 19 October 1982, nothing in December](2026-12-before-discovery/1982R.png)

Plate dsb00973, of 19 October 1982 at 12:54 UT, passes by "new": 5.4 times the noise, and only one of 400 other places is as high. A. Muller and O. Pizarro reported the supernova on [24 October](https://www.cbat.eps.harvard.edu/iauc/03700/03739.html), and its spectrum said it was already some 20 days past its brightest. So it was in the sky that night. The numbers pass, but the rest is against it:

- **The eye sees no star.** On the picture the smudge is hard to tell from the texture around it.
- **We cannot promise the plate would show it.** Real stars planted at that place pass down to magnitude 14.0. The circulars give V 14.4 and a B near 14.9 on 24 and 25 October, so five days before it was perhaps near 14.5 in blue.
- **It looks too bright.** The smudge stands as high as stars of 13.2, about a magnitude more than expected, though the comparison stars disagree by 1.3.
- **The place is noisy.** It sits against the rim of the galaxy. Another plate, of 1979, reaches 4.6 at the same place with no supernova.
- **There is no control.** The only later plate is from 45 days after, when the supernova was too faint for it. The rule then asks for two plates in the window, and there is one.

The image is 4.7 arcseconds from the place and round (4.0 by 4.3 pixels), and SkyBoT has no known asteroid closer than 21 arcminutes. We did not check the date of the plate. So it stays undecided, as SN 1983U did, and nothing was drafted.

### The known ones of this group

- **1939C:** passes on two plates 13.7 days before the date and on one 5.7 days before (bm01365, bm01366 and rl02481). The image on bm01366 is stretched. Harvard Announcement Card 502, of 1939, has it from 15 days before.
- **1936B:** passes on a18893, 13.0 days before the date. Harvard Bulletin 910, of 1939, starts on that same day. The dot is also there on mf22397 and mf22470, where the method missed it because the plates it compared with have trails. It is gone three years later.

Both come from the Open Supernova Catalog, which quotes the card and the bulletin. We did not open the originals.

### Not there yet

The method sees these three on later plates, so an empty place means something:

- **1979B:** not there 6.8 days before, when a star of 14.4 would pass. This adds nothing: a photo from the day after, already published, has it at 18.5, far fainter than our plate can show.
- **1945B:** not there 11.2 days before, when a star of 14.1 would pass. The list gives it 14.2 at best, so this says little. The four plates that show it later are from a deeper camera, and the later plate of the same camera (am24944) does not. It was found in 1990 on plates of Harvard.
- **1940B:** not there 23.8 days before, when a star of 14.0 would pass. The other 12 plates of its window could not be used, and a compilation of 1965 has it from 2.6 days before. The plates that show it later are from other cameras.

**1934A stays "not tested".** One later plate, mf19941, has extra light at the place, as it should, but it melts into the galaxy and has no peak of its own, so the method does not pass it.

## Result of the 30-day group

These are the last 30 supernovae, whose nearest plate is 10 to 30 days before the date. Same rule, same cut, and the measurements were committed before any picture was opened. There were 60 plates in the window, and 25 could be tested. [Every supernova](2026-12-before-discovery/verdicts-30.csv), [every plate](2026-12-before-discovery/plates-30.csv) and [the planted stars](2026-12-before-discovery/limits-30.csv) are in the tables.

| Verdict | Supernovae |
| --- | --- |
| Candidate | None |
| Undecided | None. It was 1981A until [hunt 3](2026-12-sn-1981a.md) |
| Known | 1966B |
| Not there yet, down to a limit | 1980K, 1983N |
| Not tested, in the sense of the rule | The other 27, with 1981A |

The three named in the table as known or not there yet count as searched.

### SN 1981A in NGC 1532: undecided, outside our circle

**Later the same day:** [a new test](2026-12-sn-1981a.md), with a rule written first, compared the dot with a photo by other people. The dot did not pass, so this supernova went back to "not tested" and left the count. The text below is from before that test.

![The same place on four plates: nothing in 1972 and 1979, a dot on 8 February 1981, the same dot, fainter, on 28 February](2026-12-before-discovery/1981A.png)

Robert Evans found this supernova by eye on [24 February 1981](https://www.cbat.eps.harvard.edu/iauc/03500/03578.html). Harvard plate dsb00676, of 8 February at 10:21 UT, has a dot there 15.6 days earlier. **By our rule it does not pass, and we did not change the rule after looking.** So it is not a candidate.

**Why it fails.** The dot is 17 arcseconds from the place we searched, and the circle was 15. Both plates that show it, before and after the date, fail for this reason only.

**Why the place may be wrong, and not the dot.** The Asiago catalogue rounds the galaxy to a whole second of time, and that alone moves our place 8.6 arcseconds to the east. The rest comes from the circular, which puts the supernova 70 arcseconds east and 15 north of the middle of the galaxy, by eye. We measure the dot at 62 east and 14 north.

What speaks for it:

- **It is on two plates, 20 days apart, at the same point.** The two images are 1.4 arcseconds apart, by stars that fit within 2.7. No asteroid and no flaw in one glass does that.
- **It is on none of the 10 older plates**, from 1970 to 1979.
- **It is round like a star:** 4.0 by 4.3 pixels on the first plate and 4.0 by 4.2 on the second.
- **The later dot is the supernova, as far as brightness can tell.** It stands as high as stars of B 14.7 on 28 February. The [circular of 9 March](https://www.cbat.eps.harvard.edu/iauc/03500/03580.html) gives 13.4 in red and 1.07 of colour for 3 March, which is about 14.5 in blue.
- **It was brighter in blue on 8 February,** about 13.7. A supernova of this type fades in blue first, and on 9 March the [spectrum](https://www.cbat.eps.harvard.edu/iauc/03500/03585.html) said "a few weeks past maximum light".

What speaks against it, or is not settled:

- **By eye, it was getting brighter.** The first circular has Tom Cragg's estimates of 14.5 on 24 February and 13.0 on 28 February. A supernova on the rise at the end of February should not be brighter in blue on the 8th. The spectrum and the colour say it was already fading. We cannot reconcile the two.
- **The dot is west of every published place:** by 8 arcseconds of one, by 17 and 21 of the other two. The rounding explains only part of it.
- **We did not check the date of the plate,** and everything depends on it. Harvard's archive has a photo of the glass, with the number and no date, and none of the paper envelope.

What is missing: a better position of the supernova, from somebody else's photo, and a new test with a rule written before it. The sources we read have no earlier image, but the list of papers was not read. Nothing was drafted or sent.

### The known one: SN 1966B in NGC 4688

It passes on rh16196 and rh16197, of 25 and 26 January 1966, 17.6 and 16.6 days before the date in the list. The first discoverer had it by then: H. S. Gates found it on a film taken at Palomar on 25 January, took it for a possible asteroid, and waited for a second photo. In the meantime Yakimov found it too, and the list has his date ([Gates et al. 1967](https://ui.adsabs.harvard.edu/abs/1967AJ.....72..912G)). Harvard's first plate is 2.3 hours older than that film. We count the same night as known, and the credit is theirs. The place agrees with the paper within 3 arcseconds on the first plate and 5 on the second.

### Not there yet

- **1980K:** not there 17.9 days before, when a star of 14.2 would pass.
- **1983N:** not there 28.6 days before, when a star of 14.3 would pass. On the plate of 20.6 days before, the limit is only 11.6.

Both say little. These explosions take 2 to 3 weeks to rise, so nobody expected them there.

**1987A** is not tested, for an odd reason: on the later plates it is so bright that its image is bigger than the area the method compares.

### What this teaches about the method

The circle of 15 arcseconds is too small for a place that comes from a rounded galaxy and an offset measured by eye. Some of the 61 supernovae marked "not tested" may have failed for this reason. Better places, from other catalogues, need a new rule before anybody looks again. That was done in [hunt 4](2026-12-better-places.md): it moved 1 of the 61, SN 1917A.

## False alarm

| Test | First 22 | 10-day group | 30-day group |
| --- | --- | --- | --- |
| Same place, plates from 1 to 15 years before | 0 of 90 pass | 0 of 118 pass | **3 of 119 pass** |
| Neighbours on the tested plates (159, 202 and 185), only the first cut of 5 times the noise | 340 of 63,600 (0.5%) | 600 of 80,800 (0.7%) | 254 of 74,000 (0.3%) |
| Plates of the window that pass the numbers and fail the eye | 1 of 9: dnb04706 | 1 of 5: dsb00973, SN 1982R | 0 of 2 |

**The last group has the first false images on old plates:** dsb00535 (SN 1983N), dsb00582 (SN 1981C) and b50757 (SN 1923A). There was no supernova on any of them. The pictures show nothing new at the place. On dsb00582 there is a faint patch 13 arcseconds away, but it is part of the galaxy, and other plates have it too. In all, 3 of 327 old plates pass, about 1 in 100.

All three passed only by the second way, "grew", **the same way by which our candidate, SN 1986G, passes**. So passing by "grew" alone is weak proof. The three groups tested 97 plates in the window, and 3 pass by "grew" alone: SN 1986G, SN 1983U, and one plate of SN 1985L that the eye threw out. **At 1 in 100, about one of them should be false by chance.** SN 1986G differs in two things: no other place of its plate is as high, when 4, 17 and 66 are on these three, and the eye sees a smudge there. It stays weak.

Of the 9 plates of the first group that pass, the eye threw out one: dnb04706, 27.9 days before SN 1985L, where the picture shows nothing at the place. It is the alarm we expected from a plate a month early. It passed by the second way, "grew", the same way by which 1986G passes. So the later checks of 1986G matter more than the zero.

## What was not read

- **SN 1985L (known since the correction above):** M. S. Burns, *Development of a CCD Camera for an Automated Supernova Search and Observations of a Supernova in NGC 5033*, [LBL-20648](https://www.osti.gov/biblio/6103910), 1985 (eScholarship blocks programs, OSTI has only the summary). Kimeridze and Tsvetkov, [the light curve](https://doi.org/10.1007/bf01004386). Kimeridze 1991. Grzelczyk 1985, BAV Rundbrief 34, 107.
- **SN 1981A:** we read circulars 3578 to 3585, 3589 and 3594, and Evans's [own account](http://www.astrosurf.com/re/sn1.html). The papers came later, in [hunt 3](2026-12-sn-1981a.md). SkyBoT had not answered about asteroids then. In hunt 3 it did: none.
- **SN 1980K and SN 1983N:** we read the first circulars, not the papers.
- **SN 1982R:** we read circulars 3739, 3740 and 3749. Of the later papers that name it, we saw only the titles. The archive of ESO may hold earlier photos.
- **SN 1983U:** Barbon et al. 1989, Tsvetkov 1988, Pronik 1986 and De Robertis and Pinto 1985. We read the circulars 3886 to 3934: none has an earlier image.
- **SN 1986G:** the visual estimates of amateur groups (AAVSO, RASNZ), the logbook of the plate (its envelope was read: no note about the galaxy), and Leibundgut's thesis of 1988. Papers after 1995 were searched by their summary only.
- **Miller 2014, *The 100 year DASCH Transient Search*:** we know only the title and the summary's existence, not a list of what it found.
- Circulars 683, 737, 774, 789, 1018, 1161 and 1453 are not online. None is about the five above.

## Files

- `2026-12-before-discovery/key.csv`: the answer key. `plates-3.csv`, `limits-3.csv`, `verdicts-3.csv`: the first 22. The same names with `-10` and `-30`: the other two groups. `asteroids.csv`: how far the nearest image is from the place of each asteroid, on the date and a day earlier and later.
- `stars/early.py` counts, `stars/before.py` compares two plates, `stars/early_run.py` runs a group, `stars/early_check.py` checks one image, `stars/published.py` lists what was already measured.
