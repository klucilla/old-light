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
