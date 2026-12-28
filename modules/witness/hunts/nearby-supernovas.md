# Hunt 1: 50 nearby supernovas, in the ZTF photos

**Question.** Is there a public photo that shows the supernova before the first detection written in the Transient Name Server (TNS)?

Written on 27 December 2026, before the list was made and before any photo was measured. Only SN 2023ixf, the answer key, had been looked at.

## The 50

The names come from the public list of the [ZTF Bright Transient Survey](https://sites.astro.caltech.edu/ztf/bts/bts.php) (BTS), which uses the classifications of the TNS. Only its columns decide (see Changes, 1).

1. Classified as a supernova. "SN impostor" and other non-supernova types stay out.
2. Discovery date from 2019-06-01 to 2025-06-30. ZTF needs a year of photos before it for the control, and its last private photos of that period became public 18 months later.
3. Declination of -28 degrees or more, the sky ZTF sees.
4. SN 2023ixf stays out.
5. Sort by the redshift in the BTS list, lowest first, then by name. Take the first 50. No redshift, no place in the list.

## The moment to beat: T0

T0 is the **earliest detection of any kind on the TNS page of the supernova**: every report and every photometry row with a magnitude, not only the "Discovery date" field. Rows marked as non-detections do not count. The page of SN 2023ixf has to give 2023-05-19 03:41:35, although its first report says 17:27:15 (see Changes, 2).

The TNS is read as a guest, one page at a time, with a pause, and kept in `cache/`.

## The photos

Archive: ZTF at IRSA, table `ztf.ztf_current_meta_sci`, all public photos and filters that cover the position. Windows of 30 days for each supernova:

| Window | When | What for |
| --- | --- | --- |
| A | 395 to 365 days before T0 | zero level of the spot |
| B | 425 to 395 days before T0 | false alarms: there is no supernova yet |
| C | 365 to 335 days before T0 | false alarms, once more, after the rule changed (see Changes, 6) |
| D | 335 to 305 days before T0 | false alarms, after the last change (see Changes, 7). This one decides |
| Hunt | 30 days before T0, up to 1 hour before it | the search |

No more than 60 photos per window. If there are more, the hunt keeps the ones closest to T0, and A and B keep 60 evenly spread.

## The measurement

- On the ZTF difference image, which is the photo minus an older reference. Cutout of 3 arcminutes.
- Position: median of the public ZTF alerts within 3 arcseconds, from ALeRCE. Without alerts, the TNS position. The script does not show the date of the alerts at this step.
- Brightness: fit of the point shape that ZTF publishes for that image, at the fixed position, minus the median of window A in the same field, chip, quadrant and filter. A median below zero counts as zero (see Changes, 7). With fewer than 3 photos in A, nothing is subtracted, and the table says so.
- Noise: spread of the same fit on empty spots 8 to 40 arcseconds away in the same cutout, so that the light of the galaxy counts.
- Restless spots: the signal is divided by the spread of the signals of window A at that spot (1.48 times the median distance from their median), never by less than 1. The same formula for all 50 (see Changes, 6).
- **Hit:** signal at least 5 times the noise, peak within 1.5 arcseconds of the position, and signal-to-noise higher than in every photo of window A of the same supernova.

## False alarms, measured first

1. Windows A to D are measured before the hunt window.
2. The number of hits in D (it was B, then C, see Changes, 6 and 7), scaled to the number of photos in the hunt, is the expected number of false hits. **If it is 1 or more, the cut of 5 goes up in steps of 0.5 until it is below 1.** The final cut gets its own commit before the hunt window is opened.
3. In the same cutouts, 20 empty spots go through the same cut.
4. Fake stars of known brightness are planted 8 to 40 arcseconds away, to learn how faint a star the search can see.

## What counts

- **Seen before T0:** two hits in different photos, or one hit with a signal of 10 times the noise or more. For a single hit, no known asteroid within 10 arcseconds, from SkyBoT.
- With fewer than 3 usable photos in window A, any hit is only a lead: old light at the spot could pass for the star.
- One weaker hit alone is a lead. It goes in the table, not in the count.
- **Already known** if any of these shows the supernova at that time or before, asked in this order: the TNS page, the public ZTF alerts (ALeRCE), papers in ADS.
- **Before the word "candidate"**, three more checks: whether a paper we lean on has an erratum ("updated-by" in Crossref); whether a list that lives on GitHub (such as the Open Supernova Catalog) already has the photo in a proposed fix, merged or not; and whatever we could not read goes under "What was not read" in this file. Whoever noticed first gets the credit, with the link.
- **Candidate** only if none of them does.

## What counts as searched

The archive answered for all the windows, even if it had no photo. The table also says how many supernovas had photos in the hunt window. If the archive did not answer, the supernova is "not checked" and does not count.

## Answer key

SN 2023ixf with T0 forced to the image that announced it, 2023-05-19 17:27:15. The search has to return ZTF exposure 20230519322986, and nothing in window B. The known check has to say "already known".

## Result

**50 searched. 9 have a star in the photos from before T0. 3 candidates.** The full table is in [nearby-supernovas-results.csv](nearby-supernovas-results.csv), every photo is in [nearby-supernovas-photos.csv](nearby-supernovas-photos.csv), and the check of the nine is in [nearby-supernovas-known.csv](nearby-supernovas-known.csv).

- The archive answered for all 50. For 9 of them it has no usable photo in the 30 days, so 41 had a chance.
- By the rule, 8 are "seen" and SN 2023wcr is a lead, because the spot has no older photos.
- The nine were then looked at one by one, after opening. All are clear stars at the right place, and none was thrown out.
- **Already known: 4.** SN 2024abfl, SN 2024iss, SN 2021gmj and SN 2023wcr are in papers. The credit is theirs.
- **Not settled: 2.** For SN 2025mvn and SN 2021hiz a paper used the ZTF photos but the numbers are not public, so we claim nothing.
- **Candidates: 3.**

| Supernova | First photo with the star, UTC | Before T0 | Brightness | Signal over noise |
| --- | --- | --- | --- | --- |
| SN 2024ahv | 2024-01-14 12:36 | 55.8 hours | 17.7 (i) | 10.6, in one photo |
| SN 2021qvv | 2021-06-22 04:37 | 25.5 hours | 17.4 (r) | 28.6, in the first of four photos |
| SN 2021smj | 2021-07-07 04:57 | 1.9 hours | 19.3 (g) | 11.4, in the first of two photos |

A candidate here means a photo that we found in no list. The supernovas themselves were found and reported by other people.

**Second measurement, recorded on 28 December 2026.** The project measured the three candidates again, separately, on the same photos in the ZTF archive. In all three the star is at the right place and is absent from a photo of days before. The code of this second measurement is not in this repository. The three remain candidates. Same photos and same project, so it does not count as "confirmed by other people", and the scoreboard stays at 0 confirmed.

| Supernova | Exposure | Signal over noise | Earlier exposure | Signal over noise there |
| --- | --- | --- | --- | --- |
| SN 2021qvv | 20210622192593 | 40.1 | 20210620214676 | -0.6 |
| SN 2021smj | 20210707215405 | 12.8 | 20210701187801 | 1.5 |
| SN 2024ahv | 20240114525150 | 12.7 | 20240110570961 | 1.3 |

Aperture with a radius equal to the seeing, and 300 empty spots in each photo. No empty spot is above the signal.

**False alarms.** 0 hits in 782 control photos of window D, the only one nobody had seen when the final rule was written. That does not prove zero: with 1,067 photos searched, up to about 4 false hits would still fit. At random empty spots, 83 of 74,960 pass the cut, about 1.2 for a search of this size. Those spots get no zero level and no comparison with window A, and some fall on real stars.

## What was not read

- The full photometry of Wang et al. 2026 (SN 2025mvn) and the ZTF light curves of Dhawan et al. 2022 (SN 2021hiz).
- Papers that name a supernova but are not on arXiv, and the long lists of Desai et al. 2026 (SN 2021qvv, SN 2021hiz and SN 2021smj). We saw their titles in ADS, not their text.
- The erratum check in Crossref got no answer for Yete et al. 2026. The other papers we checked there show none.
- Light curves that surveys measure on request, such as the forced photometry of ATLAS, and other telescopes' own archives.
- The Open Supernova Catalog stopped in 2022, so it can't say anything about 2024 and 2025. Its repository of 2020 to 2024 has no proposed fixes.

## Later

Other archives (NEOWISE, DECam, Las Cumbres, ObsTAP) are another piece, with its own rule, committed before looking.

## Changes

All made on 27 December 2026. The first two came before the list was opened and before any photo was measured.

1. **Where the 50 names come from.** The rule said the TNS. But its search sits behind a reCAPTCHA and gives a script nothing, and its full CSV asks guests for a full name. We go around neither. The page of each supernova is open to guests, so T0 still comes from the TNS. The price: BTS only lists supernovas that ZTF saw at some point and that reached magnitude 19, so this hunt can't say how often any supernova has a photo.
2. **The T0 of SN 2023ixf.** The first text expected 07:45:07, the ZTF row. The page has an older one, by Stephen Limeburner, at 03:41:35. What T0 means did not change.
3. **Two supernovas with redshift 0 left the list.** The rule says "no redshift, no place in the list". The BTS list writes 0.0 for SN 2021ok and SN 2023bry, and nothing is at distance zero: it is a missing number, not a near supernova. The next two in the same order took their places. This came after the list was seen and while the control windows were being measured, but **no photo from the 30 days before any T0 had been opened**. The control photos of the two that left are not counted.
4. **Three more checks before the word "candidate".** Added under "What counts" when the project's rule changed. It can only turn a candidate into "already known", never the other way. No photo from the 30 days before any T0 had been opened.
5. **Details of the count, written down before the hunt window was opened.** "Two hits in different photos" means two different exposures: where two ZTF fields overlap, the same exposure is in the archive twice. If even one photo of a supernova has no answer after several tries, that supernova is "not checked".
6. **Restless spots, and a new control window.** The first try followed the rule to the letter and gave a cut of 59 instead of 5. One spot did it alone: SN 2024muv, beside the bright core of its galaxy. The core does not subtract well there and leaves a white lobe and a black lobe, up to 65 times the noise measured 8 to 40 arcseconds away, a year before the star. The other supernovas together had no hit in B at the cut of 5. With 59 the search would be nearly blind, and "50 searched, nothing found" would mislead. So the signal is now divided by how restless the spot is, measured in window A alone, with one formula for every supernova. Window B had already been seen when this was decided, so it can't judge the new rule. **Window C, which nobody had looked at, sets the cut and the false alarm number.** This text was committed before C was measured, and before any photo from the 30 days before any T0 was opened.
7. **The zero level can't invent a star. This is the last change.** Window C had two hits, both at SN 2019yvr, and they pushed the cut to 23.5. Neither photo shows a star. The zero level of the green filter came from only three photos in A, all bad and very dark, so taking it away added light: one of the two "stars" has a brightness below zero. Now a zero level below zero counts as zero. The price: if the reference photo itself holds light of the supernova, a faint start could be missed. As in change 6, the window that showed the problem can't judge the fix, so **window D, which nobody had looked at, sets the cut and the false alarm number, and we keep whatever cut it gives.** Committed before D was measured and before any photo from the 30 days before any T0 was opened.
