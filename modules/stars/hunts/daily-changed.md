# Daily search: a star that changed this week, is in no list, and did something on the old plates

Written and committed on 29 December 2026, before the curve or the picture of any plate of these stars was opened. The contract with the robot is [docs/daily-search.md](../../../docs/daily-search.md). The program is `stars/search.py`.

A lead of this search is a **clue found by a robot, not checked by anybody**. It touches neither `claims/` nor the scoreboard.

## Can it be done? What we saw before writing the rule

Tried on 29 December 2026, with open services, no key, and only catalogues and alerts. No plate was opened.

| Question | Answer |
| --- | --- |
| Where the list comes from | [Fink](https://api.ztf.fink-portal.org), which gives the alerts of ZTF with the brightness of the star under each one. The whole night of 28 December, 100,352 alerts, came in 96 seconds, 20,000 at a time. One question for 300,000 fails. ALeRCE answers too, but its list has no brightness, so it would take one question for each star |
| Does Fink say who is in VSX? | It has a field for it, but it said "Fail" in every alert that we read, of 20, 21 and 28 December. So we ask VSX ourselves |
| How to ask VSX without weight | The copy at VizieR of the CfA takes 300 places in one question, in about 27 seconds. The stars already found in the list are kept, and are not asked again |
| How many stars | On 28 December, 2,806 stars within reach of a plate were 0.3 magnitude or more away from their usual brightness. VSX has 2,659 of them, 147 are not there |
| How many have a history on the plates | Of these 147, 11 have at least 40 plates at Harvard and no close neighbour. 75 touch another star, 48 have too few plates, 7 are not in Harvard's catalogue and 6 are a wrong pair |
| Time | About 7 minutes for the night and VSX, the first time. Then a few seconds for each star |

**So it can be done, with about 10 stars on a good night at first, and fewer later:** a plate does not change, so each star is looked at once.

## Which stars

1. The alerts of the night before the day of the robot, in UTC, from Fink, of the classes "Unknown" and "Star".
2. On a star of the reference photo of ZTF, within 1.5 arcseconds. Score of a real change (`drb`) of 0.8 or more. The star, or its usual self, is brighter than 15.5.
3. Its light in the alert is 0.3 magnitude or more away from the reference. It has at least 5 alerts in its life.
4. **It changed this week, and it is not an accident of one photo.** In the last 8 days there is a second alert, on another night or in another colour, 0.2 magnitude or more away from the reference on the same side.
5. It is not in VSX: nothing within 5 arcseconds in the copy at VizieR. When the two copies we ask first are down, [the one of NASA](2026-12-vsx-nasa.md) is asked, and then one in South Africa. Those two only count with the edition of 18 October 2026 or a newer one. A lead that was asked only there says so, with the edition: whoever checks it has to look at the VSX of the day, at the AAVSO. If none answers, the search stops with an error (added on 30 December 2026, and no cut changed).
6. Harvard's catalogue has it within 3 arcseconds, with 40 plates or more where it was seen, a B magnitude that is not more than 1 brighter than ZTF sees (that would be another star), and nobody within 90 arcseconds unless 2 magnitudes fainter.
7. It was not looked at before. Those that change most go first, 25 a day at most. The others wait.

`looked` counts only the stars whose plates came and that have at least 20 good measurements. Every other one goes to `left_out`, with the reason.

## What counts as a lead

**Two steps, and both have to pass.**

**First, the curve.** The rule of [hunt 1](2026-12-500-stars.md), in `stars/hunt.py`, with the same limits: a run of odd plates, at least 1 magnitude and three times the usual scatter away from the usual brightness, with no normal plate in between.

- **A flash:** brighter on at least two nights.
- **A fade:** fainter, or missing on plates that go deep enough, on at least 4 nights and with two cameras.
- Out if at least half of up to four ordinary stars nearby did the same on the same plates.

**Then, the glass.** Up to four odd plates of the event, of different nights, the deepest first. Each is put beside a normal plate of the same camera, 20 arcminutes wide. A plate passes when:

- the two fields fit: at least 5 stars on both, and 60% of the clear images of one are on the other;
- the image is on the star, within 5 arcseconds or a quarter of its width, on the plate where the star is brighter;
- the star changed at least 2 times more than the typical star of the field, and more than any other clear star.

**A lead needs two plates, of two different nights, that pass.** One smudge on one plate is never enough: in our hunts about 1 in 100 old plates shows one by accident. A plate with more than one exposure does not count.

The rule was written with hunt 1 in hand. There, the curve alone called 7 of 416 ordinary stars a flash and 23 a fade, so the curve alone proves nothing. The second step exists for this.

## False alarm, and its limit

The same two steps on ordinary stars: neighbours of the stars of 21 and 28 December, in Harvard's catalogue, with 40 plates or more, nobody close, B within 1 magnitude, and not in VSX. At least 600 of them.

**The limit is one false lead a week.** With 25 stars a day, the most it can look at, that is 175 a week, so at most 1 in 175. If the number is above the limit, the cut gets tighter in this order, each time on neighbours that nobody has seen:

1. the flash also needs two cameras;
2. the star has to change 3 times more than the field, and not 2;
3. three plates instead of two.

If the third does not get there, the search is not turned on.

## The answer key

The same two steps on stars that **are** in VSX and changed on the same nights: kinds M, UG, RCB, ZAND and N, with 3 magnitudes or more between their extremes and a maximum of 13 or brighter. The first 30, in the order of the name in ZTF, that pass the same cuts of the list "Which stars", but for VSX. **At least 10 of the 30 have to come back.** Hunt 1 showed that the curve finds only 23% to 62% of the changes planted in it, so all 30 are not expected.

**Changed on 29 December 2026, before any plate.** The nights of 21 and 28 December have only 11 such stars, not 30. The nights of 22 to 27 December come in, one after the other, until there are 30, and each one adds its stars in the order of the name. The cut stays: at least 10 of 30, or one in three if the whole week has fewer. The 1,186 ordinary stars to measure are in `daily-changed/lists.json`, also written before any plate. The first 650 are measured, and the others wait for a tighter cut.

## What came out, on 29 December 2026

The cuts are the ones above. None was changed after the first plate.

| Measure | Result | The rule asked for |
| --- | --- | --- |
| **False alarm** | **0 leads in 667 ordinary stars** with good plates (820 tried). The curve alone called 5 of them, and the glass refused the five | At most 1 in 175 |
| **Answer key** | **14 of 17** known stars of the week came back | At least one in three |

- **How many false leads a month:** none was seen. With zero in 667, the true number is below 1 in 222, with 95% confidence. At 25 stars every day, the most that the program can look at, that is less than 4 a month and less than one a week. At the real pace, below, it is about one a month or less.
- **Only 667 of 820 count:** the others have fewer than 20 good measurements. The first 650 gave 527 with zero leads. After seeing that, 170 more were measured, to reach the 600 of the rule and not to tighten a cut. The other 366 of the list were never looked at.
- **The key has 17 stars, not 30.** The telescope took no photo on the nights of 22, 23, 25 and 26 December, and the other four nights have only these. The three that did not come back: V1159 Ori and KT Eri have no event on the curve, and ASAS J060617-0705.9 has only 5 good measurements.
- **All 14 are fades.** Mira stars disappear at their faintest, and the key has no star with a flash that Harvard saw. So we also tried six famous explosions, after the measure and outside the rule. U Gem and SS Cyg came back as flashes. T CrB (1946) and RS Oph (1933) are on the curve, but the photos are of small wide cameras, and a piece of 20 arcminutes has too few stars to compare. WZ Sge is seen only when it explodes, so its usual brightness comes out wrong. V2487 Oph has 9 good measurements.
- **What the zero says.** Only 5 of the ordinary stars had an event on the curve and went to the glass, so the number is mostly about the curve. The stars of the robot do change, and they will reach the glass more often. A lead can also be a real change that another list already has.
- Both measures were made twice, in separate runs, with the files read from the disk, and gave the same tables.

**The first real day.** The whole program ran for the night of 28 December, from an empty folder as on GitHub, in 10 minutes and 19 seconds, with 2 connections at most. A star with a lead takes about 1 minute more, and after 15 minutes no new star is opened: the others wait for the next day. It **looked at 7 stars and found no lead.** Left out: 75 that touch another star, 48 with too few plates, 20 that are not in Harvard's catalogue with a brightness, 3 with a brighter star at the place, 3 without a second alert, and 1 with too few good plates. The same day again gives the same file. The day after a night without photos ends with "nothing new". `--again` was tested on BX Tau, a star of the key, because there was no lead: from an empty folder, it gave the same numbers.

**Measured again, from nothing (changed later on 29 December 2026).** The first `--again` downloaded only the plates again. Now it also asks again for the alerts and for VSX, so a lead comes back only if it passes the whole rule. No cut changed. With the folder that the robot keeps and BX Tau put in it as if it had been a lead, it takes about 1 minute. It says that the star is in VSX, as it should, and gives the same numbers in two separate runs. In the second one we took the answer of VSX away, to see a lead that comes back: no real lead exists yet. `again.json` also has each number behind the lead, for the check that comes after it. If a service is down, the program ends with an error, and that does not knock a lead down.

**Fixed on 30 December 2026: a piece of every night was missing.** No cut changed. Two mistakes in how we asked Fink, and both took alerts away in silence:

- **The start.** We asked for a day from 00:00:00, and with that exact hour the service leaves out everything until 02:24 UTC, one tenth of a day. Now we ask from 00:00:01. Midnight is not alone: on 6 December, from 04:48:00 and from 12:00:00 nothing came, and one second later 5,226 and 7,977 alerts did, up to the same end. 02:24:00 does it too: for 28 December, up to 04:48, nothing came from 02:24:00, and 12,992 alerts from 02:24:01, asked twice, in separate sessions. These hours are round fractions of a day, so the program starts no question at one
  - **A likely cause, not tested:** the Julian day goes as text into the key of the search, and at these seconds it ends in an exact tenth, such as .5 or .6
  - **The end of a question** looks sound: up to 04:48:00 or 04:48:01, the same 12,992 came. What protects both ends is the count of Fink, [below](#did-the-whole-night-come)
  - **The owner told Fink** on 30 December 2026, in [issue 226](https://github.com/astrolabsoftware/fink-object-api/issues/226). Even if they correct it, the start stays at 00:00:01 until the test of that issue is made again: the night of 29 December 2026, class "Unknown", from 00:00:00 and from 00:00:01. The two numbers have to be the same
- **The slices.** The night comes in slices of 20,000 alerts. Each slice ended one second after the one before, and the rest of the photo where it was cut did not come. Now two slices share a minute

| Night | Alerts that Fink counts in "Unknown" | Now we get | Stars that changed, before and now |
| --- | --- | --- | --- |
| 28 December | 103,783 | 103,487 | 2,819 and 2,914 |
| 29 December | 1,891 | 1,890 | 0 and 46 |

- The last few alerts that do not come are not ours to find: see "Did the whole night come?", below
- **29 December:** ZTF took only 16 photos, all inside the hole of the start, so the program said that nothing was new, and that was wrong. Of the 46 stars, 11 we had already met and 30 are in VSX. The other 5 were left out by the rule, so no star was looked at and there is no lead
- **28 December:** of the 95 stars that were missing, 91 are in VSX. The other 4 were not looked at. They come back only if they change again
- **The false alarm and the key** were measured star by star, with stars of nights that had the same holes. The rate for each star does not depend on which minute it was photographed, and the limit of 25 stars a day is the same

**The four stars of 28 December that nobody looked at.** Written on 30 December 2026, before their catalogue entry, curve or plates were opened. They are the stars that changed that night, are not in VSX, and did not come to the older program.

- **How:** the program of today, with no cut changed, on this PC, from the folder that the robot keeps (`state/stars-search` of the branch `daily`, commit `99f44a1`). In a copy of it, every star that the older program did see that night counts as already met, so only the missing ones are new
- **Twice,** in separate runs, each from nothing: the alerts, VSX, Harvard's catalogue and the plates are downloaded again. If the two differ, neither counts
- **They do not enter the sum of the site,** whatever comes out: the robot counted that night on 29 December, and it does not count a night twice
- **A lead** goes first to luz-0-maestro, and is not written here or anywhere else before that

**What came out:** none of the four can be looked at, so no plate was opened and there is no lead. The two runs gave the same. The 91 others that were missing are in VSX, in the copy of NASA.

| Star | Change that night, below zero is brighter | Why it stops, in the rule |
| --- | --- | --- |
| ZTF18abvmpib | 0.49 | Touches another star on the plates |
| ZTF19aaevbms | 0.38 | Touches another star on the plates |
| ZTF20aabemyt | -0.43 | Too few plates show it |
| ZTF18acgrzhy | 0.31 | Too few plates show it |

They are not in the sum of the site.

**A third piece was missing, found by counting.** We measured how much is missing on twelve nights of December, chosen only for their size. On 6 December, the biggest, it was 4%. When an answer comes full, with 20,000 alerts, the service may leave photos out in the middle of it: that night it left out three, and part of a fourth, between 12:15 and 12:18 UTC. Now a full answer is never believed. That piece of the day is asked again in six parts, until each answer has room to spare. The nights of 28 and 29 December, the only two that the robot had read, come out the same with the new way. A big night now takes 3 to 4 minutes to arrive, and not 2 to 3.

## Did the whole night come?

Fink says how many alerts a night has in the class "Unknown". It has no count for the class "Star", which brought none on these twelve nights. In every run the program compares that count with what came:

- **More than 2% missing, and more than 20 alerts:** the search ends with an error that says the two numbers. Nothing is written down as looked at, and the next run of the day asks for the night again
- **Fink does not give the count:** the search goes on, and its last line says that nobody could check

**Why 2%.** The limit was written after seeing the twelve nights in [nights.csv](daily-changed/nights.csv). With the program of today, from 0.05% to 1.32% is missing. For 20 December, where most is missing, and 6 December, the biggest night, we also asked for the whole night in short pieces of 30 and 5 minutes, and got exactly as many alerts. So this small part is a difference between the count of Fink and its own list, and we do not know why.

| Fault | Missing | Would the limit have seen it? |
| --- | --- | --- |
| 29 December, from 00:00:00 | 100% | Yes |
| 28 December, as the first program read it | 3.3% | Yes |
| 6 December, the hole in a full answer | 4.0% | Yes |
| 28 December, only the cuts between slices | 1.8% | **No.** A limit that sees this one is too close to a normal night |

A night that stays short in every run of its day is not searched: the robot shows the error, and the next day it goes on to the next night.

When there is nothing to search, the last line now says why, with the photos that ZTF took. A night with no alert stays open, and the next run of the day asks again.

The tables are in `daily-changed/`: `key.csv`, `ordinary.csv`, and `lists.json`, with who was measured. `grew` 99 means that the star is on one plate and missing on the other. In that case the program also asks that the other plate shows 80% of the stars about as bright as this one, to know that it goes that deep.

## What this search cannot see

- **Bright explosions that only the small wide cameras saw**, such as T CrB in 1946. The second step does not have enough stars to compare there.
- A night without photos in California. There is nothing to search the day after, and the robot says so.
- Stars fainter than about B 15, and what happened between 1989 and 2018.
- Stars in crowded places, where images touch on a plate. That is half of them, and most of the Milky Way.
- The far south, below declination -30: ZTF is in California.
- A star of a class of Fink other than the two above. When its question to SIMBAD works, a star with another label there does not come.
- A star that VSX does not have but another list does, such as those of Gaia, ATLAS, ASAS-SN or ZTF itself. The robot does not look at them. The person who checks a lead has to.

## Sources

- Fink, [Möller et al. 2021](https://doi.org/10.1093/mnras/staa3602), and the alerts of ZTF
- VSX, the AAVSO's list of variable stars, in the copy B/vsx of VizieR
- DASCH Data Release 7, Harvard
