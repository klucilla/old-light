# Hunt 3: nearby supernovas that another telescope recorded first, in the ZTF photos

**Question.** The same as in [hunt 1](nearby-supernovas.md): is there a public ZTF photo that shows the supernova before the first detection written in the Transient Name Server (TNS)?

Written on 28 December 2026, before the list was made and before any photo of it was asked for.

## Why this group, and when we chose it

**We chose the group after seeing the result of hunt 1.** There, 29 supernovas had a first record from another telescope, and 7 of them were in an older ZTF photo. All 3 candidates came from there. The other 21 had a first record from ZTF, and only 2 were in an older photo.

So the 50 of hunt 1 can't test this idea, and they stay out. The new list has other supernovas. If the idea is wrong, this hunt will find less than hunt 1 did, and we will say so.

## The list

Only columns decide, in this order:

1. The names come from the public list of the ZTF Bright Transient Survey (BTS), as read on 28 December 2026 (1,625,597 bytes, SHA-256 starting with `df2891059cd2`).
2. Classified as a supernova. "SN impostor" and other types stay out.
3. A redshift above zero. The list writes 0.0 when the number is missing.
4. Declination of -28 degrees or more.
5. Brightest day, in the same list, from 15 June 2019 to 30 June 2025. ZTF needs a year of photos before it, and its last private photos of that period became public 18 months later.
6. None of the 50 of hunt 1, not SN 2021ok or SN 2023bry (their control photos were measured there), and not SN 2023ixf, the answer key.
7. Sort by redshift, lowest first, then by name. **Take the first 250.**

Then the TNS page of each of the 250 is read, and it decides the rest:

- **T0** is the earliest detection of any kind on the page, exactly as in hunt 1.
- **ZTF was first** if any record within one minute of T0 names ZTF. Those supernovas are listed and not searched.
- Discovered before 1 June 2019 or after 30 June 2025: listed and not searched.
- **All the others are searched, however many they are.** Nobody leaves and nobody enters after this. We expect about 120.

The TNS is read as a guest, one page at a time, with 12 seconds between pages, and no page twice. Its search sits behind a reCAPTCHA and its file of everything asks guests for a full name, so we use neither. We don't use its API.

## The photos and the measurement

The same program as in hunt 1, with its final formula, unchanged: difference images from ZTF at IRSA, the same position, point shape, noise, zero level, restless spots, fake stars and definition of a hit. No formula is adjusted in this hunt. No more than 60 photos per window.

| Window | When | What for |
| --- | --- | --- |
| A | 395 to 365 days before T0 | zero level of the spot |
| B | 425 to 395 days before T0 | which spots can't be searched |
| C | 365 to 335 days before T0 | false alarms. This one decides |
| Hunt | 30 days before T0, up to 1 hour before it | the search |

## False alarms, measured first

1. A, B and C are measured before the hunt window.
2. **B says which spots can't be searched.** In hunt 1 a single spot beside a bright core pushed the cut from 5 to 59. So a supernova with a hit in B at the cut of 5 leaves the search. It goes in the table as "restless spot" and does not count as searched. This uses B alone.
3. **C judges, and has no say in item 2.** The hits in C, among the supernovas that are left, scaled to the number of photos in the hunt, are the expected false hits. If they are 1 or more, the cut of 5 goes up in steps of 0.5 until they are below 1. We keep whatever cut comes out, even if it leaves the search nearly blind.
4. The empty spots and the fake stars of hunt 1 are measured again here.
5. The cut gets its own commit before the hunt window is opened. The program refuses to open it before that.

## Every number that decides is measured twice

On 28 December 2026 two files came back from the memory of this computer with one wrong bit each. So:

- The program keeps a checksum of every image it measured.
- These are downloaded and measured again, from zero: every photo, of any window, with a signal of 4 or more, and every photo of windows A and hunt of any supernova with a hit.
- If the two measurements differ, both are thrown away and the photo is measured a third and a fourth time. If those differ too, the supernova is "not checked".
- **What this does not cover:** a wrong bit that hides a star. A hidden star would look like an ordinary empty photo, and we don't measure all of those twice.

## What counts

The same as in hunt 1:

- **Seen before T0:** hits in two different exposures, or one hit with a signal of 10 times the noise or more. For a single hit, no known asteroid within 10 arcseconds, from SkyBoT.
- With fewer than 3 usable photos in window A, any hit is only a lead. One weaker hit alone is a lead.
- Every "seen" and every lead is then looked at. The eye can only take a hit away, and the table says why.
- **Already known** if any of these has the supernova at that time or before: its TNS page, the public ZTF alerts, papers in ADS, data that surveys publish, and projects on GitHub, with proposed fixes included. The papers we lean on get an erratum check in Crossref. Whoever saw it first gets the credit, with the link.
- **Not settled** if a paper used those photos and its numbers are not public.
- **Candidate** only if none of that has it. Whatever we could not read goes in this file.

## What counts as searched

The same as in hunt 1, minus the restless spots: the archive answered for every photo of all four windows. The table also says how many had a photo in the hunt window.

## Answer key

SN 2023ixf, as in hunt 1, with the same program: exposure 20230519322986 and nothing in window B.

## Two loose ends of the TESS films

Hunt 2 left [two signals not settled](tess-films.md). Both have a first record from ZTF, so they are not in the list above and never count in its numbers. They get the same windows, formula and cut, and this says beforehand what would settle each.

**SN 2021wlw.** The film has new light from 18 August 2021 at 13:45 UTC until it ends on 20 August at 01:45. T0 is five hours later. We never saw its ZTF photos, because the archive did not answer.

| What the ZTF photos from between those two times show | What we write |
| --- | --- |
| A hit | The light in the film is real. The ZTF photo goes through "What counts", like any other |
| No hit, in a photo that could see magnitude 20.1 at 5 times the noise | The light in the film is not the supernova. The film says 19.1 or brighter in those hours |
| No photo, or only weaker ones | It stays not settled, and we close it |

**SN 2020cyj.** This test is not clean: we already saw its photos of 15 and 16 February 2020, and the strongest signal was 4.2.

| Result by the formula of this hunt | What we write |
| --- | --- |
| "Seen before T0" | The ZTF photo goes through "What counts", and the table says that we had seen part of the photos before |
| Anything else | It stays not settled, and we close it |

In neither case can the film alone make a candidate: that of SN 2021wlw is blind, and the light of SN 2020cyj does not have the shape of a star.

## If the computer stops

Every photo is one line in the table, written as soon as it is measured. The program starts again where it stopped, throws away a line cut in the middle, and never takes a half-written file for a whole one.

## Changes

1. **28 December 2026: first records from long before the discovery.** luz-0-maestro noticed this while reviewing the list. **The list was already known, and no photo of it had been opened.**

   In 9 of the 132 supernovas to search, T0 is 258 to 1,153 days before the discovery date on the same TNS page. The 30 days before such a T0 say nothing about the explosion. For some of them ZTF did not exist yet, or has no photos from a year before. The search would find nothing by construction, and the 9 would still count as searched.

   So one more line decides the group: **if T0 is more than 100 days before the discovery date of the same page, the supernova stays in the table as "first record long before the discovery". It is not searched and does not count.** This replaces "nobody leaves" for these 9 only. 123 are left to search.

   | Supernova | T0 | Discovery | Days between |
   | --- | --- | --- | ---: |
   | SN 2019wqq | 2019-03-28 | 2019-12-11 | 258 |
   | SN 2022oqm | 2021-05-22 | 2022-07-11 | 415 |
   | SN 2020avf | 2018-06-13 | 2020-01-25 | 591 |
   | SN 2022ngb | 2020-06-20 | 2022-06-21 | 731 |
   | SN 2021do | 2018-12-14 | 2021-01-02 | 750 |
   | SN 2023ldh | 2021-04-29 | 2023-05-28 | 759 |
   | SN 2020aaxs | 2018-06-13 | 2020-11-25 | 896 |
   | SN 2021krf | 2018-06-07 | 2021-04-30 | 1,058 |
   | SN 2021dsz | 2017-12-27 | 2021-02-22 | 1,153 |

   **We chose the 100 days after seeing these numbers.** The next longest gap in the list is 43 days (SN 2021aess), so any limit between 43 and 258 days gives the same groups. SN 2021aess and SN 2023fyq (23 days) stay in the search. In hunt 1 the longest gap was 10 days.

   We do not move the T0 of the 9 to their second record: that would be another rule. And we do not say that the old records are wrong. One could be an earlier outburst of the same star. We did not look into it.

2. **28 December 2026: the second measurement moves to a separate run, and reads from the disk.** The owner of the project asked for this in every module, after the wrong bits of that day. **No photo of the list had been opened.**

   Until now the same run measured the first and the second time, from what it had in memory. Now:

   - **Each repeated measurement is a separate run of the program.** The run that measured a photo once never measures it again. That goes for the third and the fourth time too.
   - A repeated measurement downloads the photo and its point shape again, writes them to the disk, and reads them back from the disk itself, with Windows told not to hand over the copy it keeps in memory. The file is deleted once it is read.
   - The tables are read from the disk in the same way. The cut and the final table are also worked out twice, in separate runs, and have to come out equal.

   Only the way of repeating changes. The formula, the windows, the cut, the list, what gets measured twice and what happens when two measurements differ stay as they were.

## While it runs

- **28 December 2026: the photo archive stopped answering.** IRSA gave error 502 from about 13:17 UTC, in the middle of the control. All 375 photo lists of windows A, B and C had arrived before that, the last one at 12:47 UTC.
  - A photo without an answer gets no line in the table, so it is asked for again. The cut can't be chosen while one is missing. This was already in the program.
  - "No difference image" is different: the archive did answer, saying that the file does not exist, and the program does not ask again. An archive in trouble could say that by mistake. So, before the cut, we ask once more whether each of those files exists. If one does, its line leaves the table and the photo is measured like any other. The same check comes after the hunt window.
  - By order of the owner, the program stopped at 13:59 UTC with 1,486 photos in the table, and got more patient: no more than two connections, and when the archive goes down, one light question after 1, 2, 5, 10, 20, 30 and 60 minutes, and then every hour. It starts again where it stopped. The rule, the formula and the cuts stay as they were.
- **28 December 2026: the power went out**, at about 15:06 UTC, while the program was measuring. The table came back whole. By order of the owner, every photo measured by the run that was cut (it began at 14:56 UTC) is downloaded and measured again from the disk, in a separate run, before the cut is chosen: 163 lines. If the two measurements differ, the line does not count, and the photo goes through the turns written above. How many changed: none of the 163.

## The cut, before the hunt window is opened

Chosen on 29 December 2026, at about 08:28 UTC, by two separate runs that gave the same answer: [nearby-supernovas-2-cut.json](nearby-supernovas-2-cut.json). **The cut stays at 5.** No photo of the hunt window had been opened, only the lists that say which photos exist.

| What | Result |
| --- | ---: |
| Supernovas | 123 |
| Usable photos in windows A, B and C | 5,484 |
| Restless spots (a hit in B) | 0 |
| Usable photos in C | 2,130 |
| Hits in C | 1 |
| Photos in the hunt window | 1,719 |
| **False hits expected in the search** | **0.81** |
| Empty spots that pass the cut | 45 of 109,680 |

- **The cut only just stays at 5.** The rule raises it when 1 or more false hits are expected. One hit is also a small number to measure with: up to about 4 false hits would still fit. So a single weak hit in the search will mean little.
- The one hit in C is in a photo of SN 2025fpz, 338 days before T0, with a signal of 8.8. It was measured twice, with the same result. It counts as a false alarm, as the rule says, and we did not look into what it is.
- **How faint the search can see.** Fake stars that pass the cut in the photos of C: 97% at magnitude 18, 94% at 19, 73% at 20 and 23% at 21.
- **Measured twice:** 185 photos, the 163 of the power cut and 22 more. No pair was different.
- **Files that the archive said it does not have:** all 164 of the control were asked for again. None was there after all.
- **34 of the 123 have no photo in the hunt window**, so nothing can be found in them. In 26 of the 34 the Sun was less than 75 degrees away, 15 days before T0. They will be counted apart in the result.
- 11 others have photos to search and fewer than 3 usable ones in window A. There, any hit is only a lead.
- The archive kept failing through the night. The last photo list arrived on 29 December, at about 08:28 UTC.

## Result

**123 searched. 34 of them have no photo at all in the 30 days. 17 have a point of light at the right place in a photo from before T0. 5 candidates.** The full table is in [nearby-supernovas-2-results.csv](nearby-supernovas-2-results.csv), every photo is in [nearby-supernovas-2-photos.csv](nearby-supernovas-2-photos.csv), and the check of the ones with a hit is in [nearby-supernovas-2-known.csv](nearby-supernovas-2-known.csv).

| What the program found | Supernovas |
| --- | ---: |
| Nothing | 71 |
| No photo in the 30 days, so nothing could be found | 34 |
| "Seen" by the rule | 10 |
| Only a lead: a single weak hit, or fewer than 3 older photos of the spot | 8 |
| **All** | **123** |

11 supernovas have photos to search but fewer than 3 usable ones in window A. By the rule, none of them could become a candidate. 4 of the 8 leads are among them.

The 18 with a hit were then looked at one by one, and looked for in the lists:

- **Taken away by eye: 1.** SN 2025fpz. The core of its galaxy leaves the same white and black marks in older photos.
- **Already known: 5.** SN 2020uxz, SN 2020aatb, SN 2021ass, SN 2019uat and SN 2023fyq. The credit goes to whoever published them, with the link in the table.
- **Not settled: 2.** SN 2023abim and SN 2023ywa. [Das et al. 2026](https://doi.org/10.1088/1538-3873/ae7daf) used their ZTF light curves, and the numbers are not public. We claim nothing.
- **Leads that stay leads: 5.** They are in none of the lists we checked. SN 2019spk, SN 2019upv and SN 2023jo are strong and clear stars, in 15, 12 and 2 photos, but there are too few older photos to say that the spot was empty before. SN 2021aevx and SN 2023yzv have one weak hit each, and this search expects about one false hit.
- **Candidates: 5.**

| Supernova | First photo with the star, UTC | Before T0 | Brightness | Signal over noise |
| --- | --- | --- | --- | --- |
| SN 2022ubg | 2022-09-01 10:05 | 12.1 days | 20.9 (g) | 6.8, in the first of five photos. The best has 28.8 |
| SN 2021bhd | 2021-01-17 11:29 | 11.1 days | 19.9 (r) | 12.6, in the first of two photos. The other has 18.5 |
| SN 2024jz, the weak one | 2024-01-02 13:25 | 3.1 days | 19.6 (r) | 5.1 and 5.4, in two of five photos taken in 15 minutes |
| SN 2020xqj | 2020-10-17 12:28 | 28.1 hours | 16.9 (r) | 90.6, in the first of three photos |
| SN 2022acfz | 2022-11-30 09:25 | 2.0 hours | 18.1 (i) | 16.0, in one photo |

A candidate here means a photo that we found in no list. The supernovas themselves were found and reported by other people.

**Two candidates have a record older than T0, on another page.** T0 is the earliest detection on the TNS page of the supernova, and that does not change. But ATLAS wrote an earlier time in the notes it sends to the same TNS. Measured from there, the lead is shorter:

| Supernova | T0 | First record of ATLAS | Our first photo is earlier than it by |
| --- | --- | --- | --- |
| SN 2022ubg | 2022-09-13 12:55 | MJD 59832.54, [AstroNote 2022-190](https://www.wis-tns.org/astronotes/astronote/2022-190) | 9.1 days |
| SN 2024jz | 2024-01-05 15:23 | MJD 60312.65, [AstroNote 2024-7](https://www.wis-tns.org/astronotes/astronote/2024-7) | 26 hours |

**What speaks against them.**

- **The alert robot of ZTF did not see two of them.** The public alerts, and the TNS pages that copy them, list the first photo of SN 2021bhd and all five of SN 2022ubg as photos without a detection, although in five of those six photos the star is brighter than the limit written there. In the first one of SN 2022ubg it is a little fainter. We opened the photos: the star is in the difference image, at the right place, and it is not in the photo from days before. The limit in an alert is [an estimate for the whole image](https://zwickytransientfacility.github.io/ztf-avro-alert/schema.html), and a photo gets it when the robot made no alert at that spot. We don't know why it made none.
- **SN 2021bhd is weak in the green photo of the same night.** It was taken 1.2 hours before our first hit and has only 3.5 times the noise, so it is not a hit. In red the star has 12.6. A very red star would do that, and it would also explain why ATLAS saw nothing on 24 January in its cyan filter. That is our reading, not a measurement.
- **SN 2024jz shows nothing clear in one photo alone.** After opening the photos we added the five of that night together. This step was not in the rule. The sum has a point at the right place, 7.5 times the noise, and the next strongest point in it has 4.7. The same sum with five photos of the same spot, a year before, gives 0.3 there. All five photos are from the same 15 minutes, so a flaw of that night could be in all of them.
- **The photos of SN 2024jz have diagonal stripes.** Our limit that night, 5 times the noise, is magnitude 19.5 to 19.7. The alerts give 18.0 to 18.3 for the same photos. In the other candidates the two are only 0.3 to 0.6 apart. So we checked whether our noise is too small there, after the result, on the image cutouts we already had:
  - In these five photos, and in no other photo of the candidates that we checked, single pixels are twice as noisy as the noise at the size of a star would suggest. That is the stripes. They mostly cancel out over the size of a star, and that is where we measure. That can explain most of the gap.
  - Our noise holds up: of the 100 random spots around the star in these photos, the highest has 2.3. In three of the five, one other point passes 4, always beside the same bright star, 17 to 20 arcseconds away, which does not subtract well. The fake stars of magnitude 19 come out at 8.8 to 10.3 times the noise.
  - But part of the noise repeats from one photo to another. In some pairs the match is up to 0.45, against 0.11 at most in six older photos of the same spot. **So the five photos are not five separate proofs.** The code of this check and of the sum is not in this repository.
- **The ZTF team has its own number for one of the photos of SN 2024jz, and it is weaker.** We found it on 29 December 2026, after the result. The [public alert of 5 January 2024](https://api.alerce.online/v2/lightcurve/forced-photometry/ZTF24aaarwvd?survey_id=ztf) carries a measurement of our photo 20240102564572: 171 ± 66, on our scale. We have 152 ± 27. The brightness agrees, but with their error it is only 2.6 times the noise, which is not a detection. That error follows how noisy the single pixels are, which the stripes make twice as large. Ours comes from empty spots of the size of a star. We don't know which one is right, and theirs is the safer one. The same alerts have nothing about our photos of the other four, nor about the three candidates of hunt 1.
- **SN 2022acfz is one single photo.** SkyBoT knows no asteroid there.

**What another telescope says about two of them.** Somebody asked ATLAS for its measurements of SN 2022ubg and SN 2024jz and published them in [MSF-91bg](https://github.com/mekhi-woods/MSF-91bg), on GitHub. We averaged them night by night. In microjansky:

| Supernova | Nights of ATLAS, and our photos between them |
| --- | --- |
| SN 2024jz | 1 ± 11 on 1 January 2024. **Ours: 54 on 2 January.** 88 ± 13 on 3 January. 281 ± 10 on 5 January |

For SN 2022ubg, every night from the first one in that file until ATLAS reported it. The c filter is cyan and the o filter is orange:

| Night, 2022 | ATLAS | Times the noise | Ours |
| --- | --- | ---: | --- |
| 26 August | -2.3 ± 8.9 (o) | -0.3 | no hit |
| 28 August | -15.7 ± 5.6 (c) | -2.8 | no hit |
| 30 August | 13.3 ± 5.6 (c) | 2.4 | |
| 30 August | 16.9 ± 9.0 (o) | 1.9 | |
| 1 September | 10.2 ± 6.0 (c) | 1.7 | **15 (g), 33 (r)** |
| 3 September | 37.0 ± 7.6 (o) | 4.9 | **25 (g)** |
| 5 September | | | **28 (g), 64 (r)** |
| 7 September | 41.9 ± 14.8 (o) | 2.8 | |
| 10 September | 126.2 ± 15.0 (o) | 8.4 | |

A night with no star in it reaches -2.8 times the noise, so the real noise of ATLAS there is larger than the errors say, and the 4.9 of 3 September is worth less than it looks. The filters are not the same either, so only the rise can be compared. For both supernovas this **suggests that the star was already there, and does not prove it**. It is a comparison made by us, and does not count as confirmed by other people.

**Did the idea hold? Not in this list.** In hunt 1, 7 of the 29 supernovas that another telescope recorded first were in an older ZTF photo, 24%. Here it is 17 of 123, 14%, and only 10, 8%, without the leads. Of the 21 that ZTF itself recorded first, in hunt 1, it was 2, 10%. We wrote before looking that finding less than hunt 1 would mean the idea is wrong, and we found less. The numbers of hunt 1 are small, so a weaker version of the idea could still be true.

**False alarms.** 0.81 false hits were expected in the search, measured before opening it. The eye found one hit that is not a star, SN 2025fpz, the same supernova that gave the only false hit of the control. SN 2021aevx and SN 2023yzv could be others.

**Measured twice.** All 73 hits, 72 of the 123 supernovas and 1 of the loose end SN 2021wlw, were measured again from the disk in a separate run, with 424 more photos of the search. None changed. The verdicts were also worked out in two separate runs, and are the same.

**A trap in an old catalog.** The Open Supernova Catalog, in its files [2020 to 2024](https://github.com/astrocatalogs/sne-2020-2024), has a point for SN 2020xqj at MJD 59139.5, magnitude 17.1, half an hour before our first photo. It has no filter and no telescope. We read it as the day of the discovery written half a day early, not as an earlier measurement: SN 2021bhd, SN 2019spk and SN 2019upv have the same kind of point, and in all four it is exactly the day of the discovery minus 0.5, with the magnitude of the first report. The measurements of Gaia in the same file start at 59140.69.

**Where that point comes from** (29 December 2026). The file of the catalog names its sources: the alerts of Gaia, and the list [Latest Supernovae](https://www.rochesterastronomy.org/snimages/snredshiftall.html). In the list, SN 2020xqj has the discovery at JD 2459141.192, the "Max mag date (JD)" 2459140 and the magnitude 17.1. JD 2459140 is MJD 59139.5. The [program of the catalog](https://github.com/astrocatalogs/supernovae/blob/master/tasks/rochester.py) turns that column into a point, with no filter and no telescope. The column has only whole days, in all 217,218 rows with dates, so it can't say an hour. The other three supernovas come from it in the same way. The point is the day of the discovery by Gaia, and not an older record.

**The empty photo of Gaia, too.** The TNS has an empty photo of Gaia on 18 October 2020 at 12:21, four hours before its detection. [Gaia's own table](http://gsaweb.ast.cam.ac.uk/alerts/alert/Gaia20evm/lightcurve.csv) marks that pass, and one at 10:37, as "untrusted". [Gaia explains](http://gsaweb.ast.cam.ac.uk/alerts/tableinfo) that it recorded a source there, but the brightness can't be used. So it is not an empty photo. The earliest of the two is 22 hours after our first photo.

## The two loose ends, closed

Both stay **not settled**, and we close them. The photos are in [nearby-supernovas-2-loose-ends.csv](nearby-supernovas-2-loose-ends.csv).

- **SN 2021wlw.** There is no ZTF photo between 18 August 2021 at 13:45 UTC and the end of the film, so nothing can test the light in the film. The last photo is from 08:00 that same day. It has one hit, of 5.3, before the film shows anything. A single weak hit is only a lead.
- **SN 2020cyj.** 60 photos and no hit. The strongest signal is 3.9.

## What was not read

- **SN 2021bhd in two papers.** [Ma et al. 2025](https://doi.org/10.1051/0004-6361/202452684) have it in their sample. They took the brightness of 3 of their 34 supernovas of this kind from ZTF, and we could not find out whether it is one of the three. [Jin et al. 2026](https://doi.org/10.1051/0004-6361/202660743) asked ZTF for the measurements of 338 supernovas of this kind and left 213 out without naming them. It is not among the 125 that stayed. If one of them measured our photos, this candidate becomes not settled.
- **Photos that the ZTF team saw first.** Some of our photos are not in the public alerts: those of SN 2020xqj, SN 2022acfz, SN 2019spk and SN 2019upv, and the second one of SN 2021bhd, among others. The team may have seen the star there and not said so in public.
- The ZTF light curves of Das et al. 2026 (SN 2023abim and SN 2023ywa).
- WISeREP, where people leave spectra and light curves, and measurements that surveys make on request, such as those of ATLAS for the other supernovas.
- Papers in ADS that name a supernova but are not on arXiv. We saw their titles, not their text.
- We checked the main papers for an erratum in Crossref, and found none.
