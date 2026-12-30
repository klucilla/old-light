# The eight supernovas, in the photos of another telescope

Rule written on 30 December 2026, before the first request to ATLAS.

ATLAS photographs the whole sky every night or two, with four telescopes of its own. Its [forced photometry server](https://fallingstar-data.com/forcedphot/) measures any place in all its photos. We ask it for the eight supernovas for which we found an older ZTF photo. The question for each one: **between our first photo and the first known record, did ATLAS see the star?**

**What it is worth.** ATLAS is another telescope, with other photos. But we choose the place, the cut and the days, so the answer is ours. It is not a confirmation by other people, and the scoreboard does not change. Whatever the answer is, the claim, the page and the message do not change without the owner's yes.

## What we already knew

This is not a blind test for all of them.

- **SN 2022ubg and SN 2024jz: not blind at all.** Somebody else's ATLAS numbers for both are in our own files, night by night, from [MSF-91bg](https://github.com/mekhi-woods/MSF-91bg). For SN 2022ubg they give 4.9 times the noise two days after our photo, and 8.4 on the night of the first record. For SN 2024jz, 88 ± 13 on the night of the first record. Their answers are marked "not blind". SN 2024jz stays a weak candidate with any answer
- **SN 2021bhd: not blind for one night.** ATLAS wrote that it saw nothing on 24 January 2021 (MJD 59238.61), with a limit of 19.85 in cyan. We knew this when we chose how much the color of the star may hide, below
- **SN 2021smj and SN 2022acfz:** ATLAS wrote that it saw nothing at MJD 59400.28 and 59909.54, both before our photo
- **SN 2021qvv, SN 2021bhd, SN 2022ubg, SN 2022acfz and SN 2024jz:** the first record is of ATLAS itself. So ATLAS sees them later, and that is no news
- **SN 2024ahv and SN 2020xqj:** we have seen no number of ATLAS

What the numbers we know give under this rule, worked out before the first request:

| Supernova | What we know | Under this rule |
| --- | --- | --- |
| SN 2022ubg | 4.9 times the noise on 3 September and 2.8 on 7 September | Both are below 5, so not "saw it". Most likely "can't tell" |
| SN 2024jz | Nothing between our photos and the night of the first record | "Can't tell", if the server has no other visit |
| SN 2021bhd | Nothing on 24 January, with a limit of 19.85 in cyan | We would expect 20.15 there, fainter than the limit, so not a miss. **The 1 magnitude of the color decides this:** with half a magnitude it would be a miss |

## What we ask

The places are those of [zfps-eight.md](zfps-eight.md). Two requests for each: from 30 days before our first photo to 30 days after it, and the same 60 days one year (365 days) earlier, which is the control. Sixteen requests, on the difference images.

| Supernova | Our first photo, MJD | First record, MJD | Between them | From |
| --- | --- | --- | --- | --- |
| SN 2024ahv | 60323.52515 | 60325.85154 | 55.8 hours | TNS page, Hidehiko Okoshi |
| SN 2021qvv | 59387.19260 | 59388.25699 | 25.5 hours | TNS page, ATLAS |
| SN 2021smj | 59402.20612 | 59402.28600 | 1.9 hours | TNS page, Pan-STARRS |
| SN 2022ubg | 59823.42068 | 59832.54 | 9.1 days | AstroNote 2022-190, ATLAS. The TNS page says 59835.53825 |
| SN 2021bhd | 59231.47882 | 59242.58800 | 11.1 days | TNS page, ATLAS |
| SN 2020xqj | 59139.51993 | 59140.69100 | 28.1 hours | TNS page, Gaia |
| SN 2022acfz | 59913.39294 | 59913.47551 | 2.0 hours | TNS page, ATLAS |
| SN 2024jz | 60311.55956 | 60312.65 | 26 hours | AstroNote 2024-7, ATLAS. The TNS page says 60314.64131 |

When a record in the TNS and one in an AstroNote differ, the older one counts.

## Which photos of ATLAS count

The cuts are those that the service itself [suggests](https://fallingstar-data.com/forcedphot/faq/), with nothing added or taken away: `duJy` below 10000, `err` equal to 0, `x` and `y` between 100 and 10460, `maj` and `min` between 1.6 and 5, `apfit` between -1 and -0.1, `mag5sig` above 17 and `Sky` above 17. Only the filters c (cyan) and o (orange).

**A visit** is a run of photos of one telescope in one filter, with less than 0.15 days between one and the next. The first three characters of `Obs` say which telescope it was. ATLAS usually takes four in about an hour. A visit counts with **three good photos or more**. The others stay in the table and decide nothing.

- The brightness of a visit is the average, weighted by the errors, without a photo that is more than 3 of its errors away from the middle one
- The error is the larger of two: the one that the errors of the photos give, and the one that their spread gives

## The zero and the real noise

- **The zero** of each filter is the middle value of the visits from 30 to 10 days before our first photo. It is taken away. In the control, it is the middle value of all its visits
- With fewer than 4 such visits, nothing is taken away. The error grows instead by the size of the zero of the control. If the control has fewer than 4 too, the visits in that filter decide nothing
- **The real noise.** In the visits of the control and in those from 30 to 10 days before, there is no star. If they spread more than their errors say, all errors of that place grow by the same factor. Each of those visits, in both filters together, gives its distance from the zero of its own group divided by its error. The factor is 1.4826 times the middle value of those distances, without the sign, and never below 1. The middle value keeps one wild night visible
- ATLAS changed its reference photos near MJD 58882. That falls in the control of SN 2021bhd, so there the visits from that day on are left out
- **A limit of two controls.** For SN 2020xqj and SN 2021bhd, the control then uses the older reference photos and the supernova the newer ones. It still tests the place and the program, but not the same reference. Only the 20 days before each supernova do that
- A star already there 10 days before our photo would be partly hidden by the zero. We say this and do not correct it

## "Seen", in numbers

A visit **sees** the star when both are true:

1. The signal is **5 times the noise or more**, after the zero and the real noise. It is the same cut that we use on ZTF
2. Without its brightest photo, the rest of the visit still has 3 or more. One spoiled photo is not a star

One visit is enough, because in most of the eight there is time for only one or two. That is why the control uses the same count.

## "Should have seen it, and did not", in numbers

The star was already in our photo, so an equally deep ATLAS photo after it should have it. A visit **misses** the star when all are true:

1. Its signal is below 3
2. The star we expect there would have 5 times the noise or more
3. What ATLAS measured is below what we expect by 3 times the noise or more

**What we expect** is our brightness in the last night of ours that began before the visit ended, in the closest filter: r, i, g for orange, and g, r, i for cyan. If there are several photos in it, the faintest one, less its error. Then it is made fainter because the colour of the star is not known: **0.5 magnitude**, and **1 magnitude** from r or i to cyan. Our numbers are on the scale where the magnitude is 25, and ATLAS uses microjansky, so ours are multiplied by 10^-0.44. All this assumes that the star did not fade in those days. Most supernovas are getting brighter then, but a few drop for some days after a first flash.

The filters are not the same, so the opposite can also happen: a star bright in our filter and really faint in theirs. That is why a miss is written as "should have seen it", and never as proof that our photo is wrong.

## The answer for each supernova

Only the visits between our photo and the record. Their last photo is after our first photo, so a visit that was going on at that moment counts here. And their last photo is more than 0.05 days (72 minutes) before the first record, because the visit that made the record is not news. The first line that is true decides:

| Answer | When |
| --- | --- |
| **Can't tell** | The control "sees" something: a visit with 5 or more, or with -5 or less. This place invents stars |
| **Can't tell** | The control has fewer than 10 visits that count |
| **Can't tell** | From the end of that time to 30 days after our photo, fewer than two visits see the star. Then the measurement itself is in doubt |
| **Can't tell** | There is no visit that counts between our photo and the first record |
| **Can't tell** | One visit sees it and another one misses it |
| **Saw it** | A visit sees it |
| **Should have seen it, and did not** | A visit misses it |
| **Can't tell** | Anything else. ATLAS was not deep enough |

For SN 2022ubg and SN 2024jz we also write what the rule gives up to the time on the TNS page, which is later than the AstroNote. That is already known and is no news.

For SN 2021smj and SN 2022acfz, with two hours between our photo and the record, "can't tell" is what we expect.

**Before our photo.** With the same cut, we also look at every visit whose last photo is before our first one. If one sees the star, ATLAS has an older photo than ours. We tell the owner on the same day. The claim says "the first detection in the Transient Name Server", so it would not be wrong, but the owner decides what to do with it.

## False alarms

The control is the false alarm of this rule, measured with the same cut: some 200 visits, we expect, in eight places where there was no star. We write how many visits see something, and in how many places. If it happens in two or more of the eight places, however many visits it was in each, the cut is too weak. Then no answer "saw it" counts, for any of the eight.

## How it is done

- `python -X utf8 -m witness.atlas ask --out <folder>` runs only on GitHub, by hand, with the key in a secret. It brings the sixteen answers, and then deletes the requests from the server, as the service asks. If it stops halfway, the next run finds its own requests in the line and does not repeat them
- It runs **twice, as two separate sets of requests**. The numbers of the requests are kept, to prove that the two sets are different. The two must bring the same photos and the same numbers. A place where they differ has no answer, and we say so
- `witness.atlas table <folder 1> <folder 2>` compares the two and writes everything that ATLAS answered in `atlas-eight.csv`. `witness.atlas judge` applies the rule to that file, read from the disk
- The program was written and tested with invented numbers before the first request
- The answers are written here, whatever they are. If the rule has to change after we see a number, the change and its reason are written here, and the first answer stays

## Answers, 30 December 2026

**All eight are "can't tell".** We asked for the 30 days before each of our photos. For six of the eight ATLAS has photos there, and it saw none of them. For SN 2024ahv and SN 2020xqj it has none, so there it did not look. It does not say that any of our photos is wrong. The rule was not changed. No claim, page or message changes.

| Supernova | Answer | Why | Control: visits that count, and how many see something |
| --- | --- | --- | --- |
| SN 2024ahv | Can't tell | The control has too few visits. ATLAS has no photo from 30 days before ours to 4 days after it | 0 |
| SN 2021qvv | Can't tell | No visit between our photo and the first record | 26, none |
| SN 2021smj | Can't tell | No visit between our photo and the first record | 18, none |
| SN 2022ubg | Can't tell, **not blind** | Three visits in between, and none deep enough: 1.1, 1.1 and 1.3 times the noise | 24, none |
| SN 2021bhd | Can't tell, **not blind for 24 January 2021** | The control has too few visits | 4, none |
| SN 2020xqj | Can't tell | The control has too few visits, and ATLAS has no photo in the 60 days around ours | 0 |
| SN 2022acfz | Can't tell | No visit between our photo and the first record | 17, none |
| SN 2024jz | Can't tell, **not blind** | The control has too few visits | 0 |

- **Up to the time of the TNS page.** SN 2022ubg: saw it, at 6.6 times the noise, in the visit that starts at MJD 59833.5445. That is one day after the ATLAS note that we already count as the first record, so it is no news. SN 2024jz: can't tell
- **Before our photo**, in the 30 days that we asked for. In the visits that count, nothing passes 5. The strongest is 2.0, for SN 2021qvv, on the night before our photo
- **False alarms.** 89 visits count in the controls, in five places, and none sees anything. The strongest has 2.9, either up or down. We expected some 200 visits in eight places, so the false alarm was measured with less than half of what we wanted
- **SN 2022ubg.** The numbers of MSF-91bg gave 4.9 on 3 September 2022. Here the same night gives 1.1, and 3.6 without its brightest photo: one of the five photos of that visit is far from the other four, and the rule makes the error grow with the spread. Both are below 5
- **Two rounds.** 16 requests each, with different numbers (5619675 to 5619690, and 5619745 to 5619760). They brought the same photos and the same values. All 32 requests were deleted from the server

**What this test can and cannot say.** For most of the eight it had little chance from the start: in three there was no visit in the hours between our photo and the record, and in four the control was too short. In three of those, ATLAS had almost no photo of the place one year before. In SN 2021bhd, the change of the reference photos and the few visits in cyan left 4 of 9. "Can't tell" is not a point against our photos, nor in their favour.

### Outside the rule, only to be sure that nothing older was missed

The rule leaves out the visits in a filter without enough visits to set the zero. If one of them had the star before our photo, the owner had to know. So we looked at their numbers as they came, without the zero and the real noise. This was decided after the answers and changes none of them.

There are 17 such visits before our photos: 5 for SN 2021bhd, 3 for SN 2021smj, 7 for SN 2022acfz and 2 for SN 2024jz. **The strongest has 1.4 times its error upwards**, and the star would be upwards. Downwards, the strongest has 3.4, for SN 2022acfz in cyan. SN 2024ahv and SN 2020xqj have no visit before our photo.

## Sources

- ATLAS: [Tonry et al. 2018](https://doi.org/10.1088/1538-3873/aabadf), [Smith et al. 2020](https://doi.org/10.1088/1538-3873/ab936e) and, for the server, [Shingles et al. 2021](https://www.wis-tns.org/astronotes/astronote/2021-7)

This work has made use of data from the Asteroid Terrestrial-impact Last Alert System (ATLAS) project. The Asteroid Terrestrial-impact Last Alert System (ATLAS) project is primarily funded to search for near earth asteroids through NASA grants NN12AR55G, 80NSSC18K0284, and 80NSSC18K1575; byproducts of the NEO search include images and catalogs from the survey area. This work was partially funded by Kepler/K2 grant J1944/80NSSC19K0112 and HST GO-15889, and STFC grants ST/T000198/1 and ST/S006109/1. The ATLAS science products have been made possible through the contributions of the University of Hawaii Institute for Astronomy, the Queen’s University Belfast, the Space Telescope Science Institute, the South African Astronomical Observatory, and The Millennium Institute of Astrophysics (MAS), Chile.
