# The three candidates, measured by the program of ZTF

**Note of 29 December 2026, before anything was sent:** the request now holds eight places, by decision of the owner, and is described in [zfps-eight.md](zfps-eight.md). The rule below did not change. It decides for these three, and for four of the five new ones.

Rule written on 28 December 2026, before the request was sent. Nobody on this project has seen a number from this service for these three supernovas.

The ZTF Forced Photometry Service measures any place in the sky in every ZTF photo, with the program of the team that runs the telescope. We ask it for our three candidates: SN 2024ahv, SN 2021qvv and SN 2021smj. The guide is [Masci et al. 2023](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_zfps_userguide.pdf).

**What it is worth.** The photos are the same ones. So the result goes into each claim as "checked with the program of ZTF, on the same photos". It is not a confirmation by other people, and the scoreboard does not change.

## What we ask

One request, sent only by the owner. The guide asks not to repeat a position within 90 days, so it has to be right the first time.

| Supernova | RA | Dec | From the position in the TNS |
| --- | --- | --- | --- |
| SN 2024ahv | 244.6929770 | 7.4124595 | 0.09" |
| SN 2021qvv | 187.0121521 | 9.8028668 | 0.10" |
| SN 2021smj | 186.6940138 | 8.8826864 | 0.06" |

These are the positions that we measured, from the public ZTF alerts. In the seven photos of the claims, the light peaks at most 0.4" away from them.

**Period: from 23 March 2018 (JD 2458200.5) to 1 December 2026 (JD 2461375.5), the same for the three.**

- Our photos of the three go from 24 April 2020 (JD 2458963.77) to 14 January 2024 (JD 2460324.03). There are 266, and all of them are inside
- The survey began on 17 March 2018. The service refuses an earlier start, so we begin six days later
- The end is almost three years after the last of the three explosions. By then the light is gone, and those photos show the zero level of each place. The guide asks for at least 30 of them
- The service stops at 10,000 photos for one place. In our lists the busiest of the three has 144 photos in 150 days, which gives about 3,000 for the whole period

The positions and the period were computed twice, by two separate pieces of code.

## The photos that decide

| Supernova | Photo | MJD | Filter | Our brightness | Our error |
| --- | --- | --- | --- | --- | --- |
| SN 2024ahv | **20240114525150** | 60323.52515 | i | 825.659 | 63.569 |
| SN 2021qvv | **20210622192593** | 59387.19260 | r | 1090.321 | 22.666 |
| SN 2021qvv | 20210622250104 | 59387.25022 | r | 1103.739 | 26.173 |
| SN 2021qvv | 20210622279155 | 59387.27916 | g | 512.740 | 53.701 |
| SN 2021qvv | 20210622280093 | 59387.28010 | g | 550.307 | 49.034 |
| SN 2021smj | **20210707206111** | 59402.20612 | g | 195.484 | 17.026 |
| SN 2021smj | 20210707215405 | 59402.21541 | r | 242.346 | 17.810 |

Brightness is on the scale where the magnitude is 25 - 2.5 log10(brightness). The photo in bold is the first of each claim, the one that gives the hours.

A line of the service is the same photo as ours when field, CCD, quadrant and filter are equal and the times are less than 25 seconds apart.

## Is the photo usable

A photo is **not usable** if any of these is true. The first three are the limits of the guide, section 6.1.

- `infobitssci` is 33554432 or more, `scisigpix` is above 25, or `sciinpseeing` is above 4
- `procstatus` is anything but 0, 57 or 58. Codes 57 and 58 speak only of the catalog of old stars, not of the photo
- the brightness, its error or `zpdiff` is missing or -99999, or the error is not above zero

A photo that is not usable, or that the service does not bring, is **not checked**. It counts neither for us nor against us, and we say so in the claim.

## What counts as "it matches"

Two questions for each usable photo, in this order.

**1. Is the star there?** Yes, if the signal is 5 times the error or more.

- The zero level is the median of the usable photos of the same field, CCD, quadrant and filter taken more than 30 days before the first record of the supernova. If there are fewer than 30, those of more than 400 days after it join. If there are still fewer than 10, nothing is taken away, and we say so
- The error of the service is multiplied by the square root of the mean `forcediffimchisq` of those same photos, and then by how much their signals spread. Neither step may make an error smaller. With fewer than 10 photos, we use the largest factor found in the other filters of the same place
- A signal from 3 to 5 is "weak". Below 3 the service only gives a limit

**2. Is it equally bright?** Yes, if the two numbers differ by at most **3 errors**. The error is √(ours² + theirs² + (5% of our brightness)²). Here we compare the numbers before the zero level is taken away, since both come from the same subtracted photo, and put theirs on our scale with `zpdiff`.

The 5% covers what differs between the two programs: how the shape of a star is drawn on the pixels, and where each one measures the background. The noise is the same in both, since the photo is the same, so 3 errors is generous. That is why we also write down the difference of each photo, and not only yes or no.

## What each answer does

| In the photo | We say | What we do |
| --- | --- | --- |
| Star there, equally bright | matches | |
| Star there, another brightness | **seen, brightness differs** | The hours of the claim stand, since they need only the star. The magnitude leaves the claim and the draft until we know why |
| Signal from 3 to 5 | **weak** | Counts as a failure of the photo |
| Below 3, and the limit of 5 errors is fainter than our magnitude | **not there** | Counts as a failure of the photo |
| Below 3, and the limit of 5 errors is brighter than our magnitude | not checked | The service could not have seen it in that photo |
| Not usable, or missing | not checked | |

**Only a difference of scale.** If a supernova has two photos or more, all with the star there, and their brightness divided by ours is the same number within 3 errors, the difference is one of scale. We write that number down, and the claim stands. We do not change our numbers to fit. SN 2024ahv has a single photo, so it cannot pass by this door: it stays as "seen, brightness differs".

For each supernova:

- **Matches:** the first photo matches, and no other photo fails. A photo that was not checked is named in the claim
- **The first photo holds and another fails:** the claim stays, without the photo that failed. That photo is measured a third time and goes to `could_be_wrong`
- **The first photo fails:** the claim comes out of the draft for the TNS on the same day. We open the photo and measure it a third time. If the third agrees with the service, the hours are recomputed from the next photo that holds. If none holds, the claim is withdrawn, and we say so
- **The first photo was not checked:** the claim stays as it is today, and the result is "not checked". It never becomes "matches"
- **SN 2024ahv between 5 and 10:** the star is there, but our own rule asks for 10 when there is a single photo. The claim stays as a candidate, says this in `could_be_wrong`, and comes out of the draft for the TNS

## The days before

We also look at every photo of the 30 days before the first one of each claim, and expect no signal of 5 or more. If there is one, it is only a lead. It does not change the claim or its hours, and needs a rule of its own.

One is known: in the photo 20210621233229 of SN 2021qvv, in the i filter, we measured a signal of 4.5, just below our cut of 5. The service may put it on either side. In both cases we write its number here, and the claim does not change.

## How the comparison is done

- `witness/zfps.py compare` applies this rule and writes one line per photo in `zfps-three.csv`. It was written and tested with invented numbers before the request
- It runs twice, in separate runs, reading the files from the disk. Each file is downloaded twice and the copies must be equal
- The raw files may carry the e-mail of who asked, so they stay in `raw/`, out of the repository
- The three results are written here whatever they are. If this rule has to change after we see a number, the change and its reason are written here, and the first result stays

## Before sending

The service runs on the computers of IPAC, the same house as IRSA. The request waits until luz-2 says that hunt 3 is paused.
