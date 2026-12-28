# Hunt 2: what the TESS satellite filmed before the first record

**Question.** The film of a TESS sector ended up to 5 days before a supernova was first recorded. Do its last hours already show the star?

Written on 28 December 2026, **before any film was opened**. Only lists had been read: names, positions, dates and which sector covers each place. The owner's instruction is in [docs/next-phase.md](../../../docs/next-phase.md), item 5.

## The list

[tess-films-list.csv](tess-films-list.csv), frozen with this rule: 113 supernovas. `witness/tess_list.py` makes it and names its sources.

1. Classified as a supernova in the public list of the ZTF Bright Transient Survey (BTS), read on 27 December 2026.
2. T0 is the earliest detection of any kind on its page in the Transient Name Server (TNS), as in [hunt 1](nearby-supernovas.md). Pages were read as a guest, one at a time, with a pause.
3. The position falls on a TESS detector, and the last orbit of that sector ends 0 to 5 days before T0.
4. Order: **SN 2020cxd alone, first.** Then the 45 others that peaked at magnitude 18 or brighter. Then the rest.

**The owner's count was 82, and 28 up to magnitude 18. Ours is 113 and 46.** We do not know the owner's recipe. Two things move the number: the day of the count, since 11 of the 113 are from 2026, and which date is used. With the first public ZTF alert in place of T0, 96 of these 113 stay.

For 26 of them the film of the next sector also starts more than 1 hour before T0, and goes on past it. The column `next_film_starts_hours_before_t0` marks them. We search only the film that ended. The next one covers the moment of the discovery itself, so the known check has to look there with extra care.

T0 is taken to the letter. On three pages (SN 2021ara, SN 2023vjh and SN 2023znl) the first number comes from forced photometry and is fainter than the limit of its own photo, so the true first sight may be later. We keep the earlier date, which is the harder one for us.

Pages were read only for supernovas whose first ZTF alert came up to 12 days after the end of a film. One whose alert came later, although T0 is inside the 5 days, is missing here.

## The film

TESScut at MAST, calibrated full-frame images of the mission (SPOC). Only a square of 35 by 35 pixels around each place (12 arcminutes), never the whole image. The file is deleted once measured.

Frames with a quality flag stay out. Flags for stray or scattered light do not count: those are the very hours we want. Nothing later than 1 hour before T0 is used.

## The measurement

1. **Bins** of 6 hours, counted backwards from the last good frame. A bin needs half of its frames.
2. **Reference:** for each pixel, the median of the bins that are more than 6 days before the end of the film, leaving out the last 2 days before the pause that the "first orbit" control uses (see below).
3. **Difference:** the bin minus the reference. From it we take a smooth sky (a surface of second order), the effect of small shifts of the satellite (two terms, the slopes of the reference image) and the median of each column, because the metal straps under the detector glow when the sky is bright. The fit uses the whole square and drops outliers. The place of the supernova gets no special treatment.
4. **Light at a spot:** sum of 3 by 3 pixels.
5. **Restless spots:** the light of a spot, minus its median in the reference bins, divided by its own spread in those bins.
6. **The same hours, next door:** from that number we take the median of the control spots of the same square in the same bin, and divide by their spread, never by less than 1. The result is `z`.
7. **Score:** the larger of the sum of `z` in the last 2 bins divided by the square root of 2, and the sum in the last 4 bins divided by 2.

**Hit:** the score reaches the cut, the last bin alone has `z` of 3 or more, in the mean difference of those bins the brightest pixel of the 5 by 5 around the spot is within 1 pixel of it, and the light is there, with the same place and above zero by 2 times its noise, in both halves of the last bin. An asteroid leaves 3 by 3 pixels in a few hours.

**In magnitudes.** The TESS band, with the zero point of 20.44 for 1 electron per second from the TESS Instrument Handbook. The share of light inside 3 by 3 pixels comes from the pixel response function (PRF) that the mission publishes for that detector.

## False alarms, measured in the same hours

The trap is scattered light from the Earth and the Moon, which grows at the end of an orbit. So the controls come from ends of orbits:

- **Neighbors:** a grid of spots every 3 pixels in the same square, 5 pixels or more from the supernova, in the same last hours.
- **First orbit:** the place of the supernova itself, with the film cut at the end of the first orbit, about two weeks earlier. Newer sectors have more pauses, so the rule is: the last pause that starts at least 9 days before the end of the film. There the galaxy is the real one and the star is not there yet.
- **For SN 2020cxd alone:** eight more squares on the same detector, up to 1 degree away, because one square has too few neighbors.

**No looking at the center.** The practice uses the same squares and the same hours as the hunt. So until the cut is committed, the program blanks the 5 by 5 pixels around the supernova in every number, picture and message about the last 6 days of the film.

**Half to practice, half to judge.** The controls are split before they are measured: supernovas and squares in odd places of the list are for practice, those in even places are for judging. The method may still change while we look at the practice half. Each change goes under "Changes". The judging half is measured once, after the last change, and it alone sets the cut:

- The cut starts at 5 and goes up in steps of 0.5 until the judging half gives less than 1 expected false hit in the whole list. Neighbors and first orbit are counted apart, and the worse one decides.
- For SN 2020cxd, less than 1 in 100 judging spots may pass.
- The cut gets its own commit before the last hours of any supernova of the list are looked at. Until then the program measures the place of the supernova only in the first orbit.
- SN 2020cxd gets its cut from its own squares. The list then gets its own cut, never below that one.

**Planted stars.** Fake stars of known brightness, with the shape of the published PRF, are added to the frames of the last day at control spots, before the difference is made, to learn what each film could have shown.

## Answer key

SN 2023bee, in sector 61, which papers already show in TESS from its first hours. With the film cut 1 hour before its T0 or, if nothing can be seen there, 1 day after the first light that the papers give, the program has to find it, and has to find nothing at the end of the first orbit. We say which of the two it was.

## What counts

- **Seen before T0:** a hit that also passes these checks.
  1. The first orbit at the same place gives a score below the cut. A galaxy core that does not subtract well can fake a star, as SN 2024muv showed in hunt 1, and the neighbors are mostly empty sky. If the score there reaches the cut, or cannot be measured, the hit is only a lead. This holds for SN 2020cxd too.
  1. No known asteroid within 2 pixels, from SkyBoT, in the middle of each bin, **as seen from TESS**. Seen from the Earth the place would be wrong by several pixels.
  1. No photo that denies it. A TESS pixel is 21 arcseconds wide, so any neighbor can light it up. If a public ZTF photo, or a non-detection on the TNS page, is from the same hours or later and goes at least 1 magnitude deeper than the brightness we measure, the light is not from the supernova. The extra room is for the difference between the colors of ZTF and TESS. ZTF photos become public about 18 months late, so for the 14 supernovas after the middle of 2025 there are only the non-detections on the TNS page. If there is none of those either, a hit is only a lead.
  1. No known variable star or active galaxy inside the 3 by 3 pixels, in the VSX and Gaia lists. If there is one, it is only a lead.
- **Already known** if one of these shows it at that time or before: the TNS page, the public ZTF alerts, the TESS Transients page at MIT, papers in ADS and on arXiv, with the large samples first ([Fausnaugh et al. 2021](https://ui.adsabs.harvard.edu/abs/2021ApJ...908...51F/abstract) and [2023](https://arxiv.org/abs/2307.11815)), catalogs on GitHub with their proposed fixes. Whoever noticed first gets the credit, with the link.
- **Candidate** only if none of them does. We also check for errata, and list what we could not read.

## The cut for SN 2020cxd

The practice half (5 squares, 563 spots) had no false hit in the last hours at a cut of 5, and the method did not change. The judging half was then measured once: 2 of 451 spots pass, 0.4%. The rule asks for less than 1%, so **the cut is 5** ([tess-films-first-cut.json](tess-films-first-cut.json)). At the place of the supernova itself, the first orbit gives 0.2.

One warning from the practice half: at the end of the *first* orbit, 10 of the 563 spots pass. We did not look into them. Real variable stars would do that, and so would stray light. It is one more reason to check the neighbors of any hit.

## The cut for the list

**The cut is 5** ([tess-films-cut.json](tess-films-cut.json)), written before the last hours of any of the 112 were opened. [One line per film](tess-films-controls.csv).

| | Practice | Judging |
| --- | --- | --- |
| Films | 56 | 56 |
| Neighbors that pass | 42 of 6184 | 38 of 6292 |
| First orbits that pass | 0 of 50 | 0 of 50 |
| False hits expected in the whole list | 0.76 | 0.68 |
| Films that show half of the planted stars of magnitude 17.5 | 35 | 40 |
| The same, magnitude 18.5: these count as searched | 12 | 16 |

**The list is mostly blind.** Scattered light and bright stars nearby hide a star of magnitude 18.5 in most films. The method did not change after the practice half: softer tests would find more planted stars, and also more false ones.

About one false hit in the whole list is not a surprise, so a hit alone proves nothing. It has to pass every check of "What counts".

Every control was measured twice, with the same result to the last digit. We did this because two stored films came back from the memory of the computer with one wrong bit each. The copies on the disk were right, and the check sum of the file caught both.

## Result for SN 2020cxd

**The film shows the explosion, more than two days before the first record. It is already known.**

The cut was committed first (71020f1). Then the last hours were opened, once.

- **Hit.** Score 11.5 for a cut of 5. In the same hours, 0 of 112 neighbors pass. In the first orbit the place gives 0.2.
- **What the light does.** Quiet until 16 February 2020, then up in less than a day and steady near magnitude 17.7 until the film ends, on 18 February at 06:15 UTC. T0 is 19 February at 12:44 UTC. In steps of 6 hours ([table](tess-films-2020cxd-light.csv)), the light leaves its quiet level around 03:00 UTC on 17 February, 57 hours before T0. That last number was read after opening. The rule only asked about the last day of the film.
- **Where.** With the quiet days subtracted, the new light sits 3 arcseconds from the supernova, a seventh of a pixel, and in the same spot in all four steps of 6 hours. The map of the square was checked against 172 Gaia stars and is good to a tenth of a pixel.
- **No asteroid** within 10 arcminutes, as seen from TESS.
- **No photo denies it.** ZTF saw nothing on 16 February at 12:42 UTC (g above 20.4), before the light goes up. Its next photo of the place is the one of T0.
- **No known variable star.** Gaia marks none of the stars in those pixels as variable, and VSX, asked through VizieR, lists none within 3 arcminutes.

**Who saw it first.** The public project [skydex](https://github.com/macrogrants/skydex) has it, in a table published on 26 December 2026, two days before us: sector 21, 17 February 2020 at 09:17 UTC, "jumps between ZTF's last empty image and the discovery". The credit goes to Josh Ludan, who works with AI agents. We found it by a different road, with our rule committed first, and only then met theirs. The TESS page at MIT has only sector 22, after T0. Yang et al. 2021 and Valerin et al. 2022 do not mention TESS, as the owner had said.

**A small use for it.** The search for gravitational waves from nearby supernovas ([Szczepanczyk et al. 2024](https://arxiv.org/abs/2305.16146)) had to look at 6 days for SN 2020cxd, from 16.53 to 22.53 February, because nobody knew when it exploded. The film shows when the first light came out, so a much shorter window should be possible. How much earlier the core collapsed is for them to say.

SN 2020cxd is also one of the 50 of hunt 1, so it does not add to the scoreboard.

**To keep the rest of the list honest**, we read only this one line of the skydex table. The other names in it stay unread until the cut of the list is committed.

### What was not read

- The erratum check at Crossref shows none for the two papers on SN 2020cxd.
- The VSX site itself did not answer. We used its copy at VizieR.
- About 30 papers in ADS name SN 2020cxd. We searched them for "TESS" and read the one that has both words ([Pearson et al. 2023](https://ui.adsabs.harvard.edu/abs/2023ApJ...945..107P/abstract)). It does not use the film of SN 2020cxd.

## Result for the other 112

**No candidate. The films show five more supernovas before their first record, and all five were already published.**

The cut was committed first (4f6d057). Then the 45 up to magnitude 18 were opened, and then the other 67. Each was measured twice, with the same result. [One line per supernova](tess-films-results.csv).

| | |
| --- | --- |
| Opened | 112 |
| Searched, by the rule | 28 |
| Blind | 84 |
| Hits | 8, when chance would give about 0.7 |
| Already known | 5 |
| Not the supernova | 1 |
| Not settled | 2 |
| Candidates | 0 |

| Supernova | Film ends before the first record | Brightness at the end | Standing |
| --- | --- | --- | --- |
| SN 2019cew | 6 hours | 18.7 | Known: [Fausnaugh et al. 2023](https://doi.org/10.3847/1538-4357/aceaef), in the table of light curves |
| SN 2020hgw | 1 hour | 18.1 | Known: [TESS Transients page at MIT](https://tess.mit.edu/public/tesstransients/light_curves/lc_2020hgw_cleaned) |
| SN 2023zjz | 2.3 days | 18.0 | Known: [the same page](https://tess.mit.edu/public/tesstransients/light_curves/lc_2023zjz_cleaned). Blind film |
| SN 2024afns | 1.2 days | 19.1 | Known: [the same page](https://tess.mit.edu/public/tesstransients/light_curves/lc_2024afns_cleaned). Blind film |
| SN 2024ox | 3.4 days | 18.2 | Known: [the same page](https://tess.mit.edu/public/tesstransients/light_curves/lc_2024ox_cleaned), and [skydex](https://github.com/macrogrants/skydex/blob/1947ae0e7b/findings/seven-supernovae-rising-in-tess.md) says that TESS saw it before the discovery. Blind film |
| SN 2022tmz | 3.5 days | 14.6 | **Not the supernova.** ZTF saw nothing there 10 hours before the end of the film (g above 21.0). A star that Gaia marks as variable is 9 arcseconds away |
| SN 2021wlw | 5 hours | 18.6 | **Not settled.** ZTF saw it at 18.9 five hours after the film, so some of this light must be real. But the film is blind, the light goes up just when the scattered light goes down, and it falls 1 pixel to the side |
| SN 2020cyj | 1.0 day | 20.4 | **Not settled.** See below |

**The method agrees with the published curves.** In the last nine days before the first record, our steps of 6 hours follow the published curves of SN 2019cew, SN 2020hgw, SN 2023zjz and SN 2024ox, with correlations from 0.97 to 0.99, after one scale and one level for each. Both come from the same photos, so this checks the measurement and not the sky.

**SN 2020cyj passes the letter of the rule and we still do not call it a candidate.** Its score is 5.1 for a cut of 5, and one hit of that kind is expected by chance. After opening we made one more test, which can only take a hit away: does the light have the shape of a star at that place? It does not, clearly: 3 times the noise at the place, and a better fit 0.8 pixel to the side. ZTF photos of 16 February 2020 have a weak signal there, 4 times the noise in each of two colors. That is worth a look with better photos, and nothing more.

**What a "blind" film means.** We could not have seen a star of magnitude 18.5 in most of it. Five of the eight hits come from blind films: a light that is strong enough, or that builds up for days, can still show. A blind film without a hit says nothing.

### What was not read

- The VSX site did not answer. We asked its copies at VizieR for SN 2021wlw and SN 2020cyj: nothing inside the 3 by 3 pixels. For the other hits VSX was not asked again, because they were already known or already denied.
- The ZTF photo archive did not answer for SN 2021wlw. For it we used the non-detections of the public alerts and of the TNS.
- Papers were searched in ADS by name together with "TESS", with no result for the seven names left. Papers that use another name for the same supernova could be missing.

## What counts as searched

The film arrived, at least 2 of the last 4 bins are usable, the reference has at least 5 days, and **half of the planted stars of magnitude 18.5 are found.** If not, the sky was too bright or the film too short: that supernova goes in the table as "blind" and does not count. A place whose 5 by 5 pixels leave the detector is blind too. The limit of 18.5 does not move, whatever the practice shows. "Mostly blind" is a possible result, and we would say so.

## Changes

All made before the last hours of any supernova of the list were opened.

1. **The answer key does not pass to the letter, on 28 December 2026.** The rule asked for SN 2023bee 1 hour before its T0 or 1 day after its first light. The papers put the first light between MJD 59975.0 and 59975.3 ([Wang et al. 2024](https://arxiv.org/abs/2305.03779), [Hosseinzadeh et al. 2023](https://arxiv.org/abs/2305.03071)). With the film cut at 59976.12, 59976.18 or 59976.30, the program finds nothing. At 59976.40 it finds the star, with a score of 5.3, then 9.5 at 59976.50 and 17.4 at 59976.60. Nothing shows at the end of the first orbit (0.5). Wang et al. say why: scattered light spoils these films from 59974.5 to 59976.3. So the method finds a real supernova as soon as the sky clears, and **is blind while the scattered light is strong**. That is the trap of this hunt, and it is what the planted stars measure in each film. We keep the method and go on, with this written down.
1. **Two repairs, on 28 December 2026, before the controls of the list were measured.** One of the 16 folders of star shapes also holds files of another kind, and the program could pick one of them for the planted stars. Now it only takes the usual kind. And control spots that fall off the detector are no longer used. Neither changes the measurement of a spot, and SN 2020cxd was not affected.
1. **The order of opening.** After the cut of the list is committed, the 45 supernovas up to magnitude 18 are opened first, then the other 67. The program refuses to open any if the cut is not in a commit.
