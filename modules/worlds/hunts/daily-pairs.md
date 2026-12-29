# The search of every day: two photos of the same ground of the Moon

**State: written on 29 December 2026, before any photo of these lists was opened. This first rule failed one of its tests, so it is not turned on.** See [What came out](#what-came-out).

A robot runs it each day, with code only. What it finds is a **lead**, and nothing more. The contract is [daily-search.md](../../../docs/daily-search.md), the code is `worlds/pair_search.py`. The robot only runs a file with the name `search.py`, so this one stays off.

## What it does each day

1. It takes one pair of photos of the same ground, taken at least 3 years apart.
2. It compares them with the program of the [60 strips](sharp-pairs.md). Nothing in that program changed.
3. It keeps the events that also pass a tighter cut, and erases the photos.

It counts **square kilometers** of ground where the two photos lined up. A person understands that better than pairs, and pairs have very different sizes.

## Which pair

- **Both photos:** at most 1.00 m per pixel, with the same light by the rule of the first two hunts (`same_light`), and between 30 and 100 km2 in common.
- **The list:** [daily-pairs.csv](daily-pairs.csv), 274 pairs in the order of the draw. The places are the first 800 drawn by lot with seed 4, between 50 S and 50 N. It is the draw of the second hunt: that hunt took 50 of them, and we already had the tables of the others. We keep the ones at least 1.5 degrees from each other and from every strip already opened, and take at each place the pair with most ground times years. The first 20 are for the practice test, and the rest for the days. `python -m worlds.trial draw` makes the lists from the tables of the archive, without opening a photo.
- **New photos go first.** Each day the robot asks the archive if there are photos newer than the last ones it knows (15 September 2026 today). For 30 days after a new release, the later photo of the pair comes from it. The order is a shuffle that depends only on the release and the day. If no pair is found in 5 minutes, it takes the next one of the list.
- A pair that is not in the archive, or does not line up anywhere, is left out, and the next one goes in. If the archive does not answer, nothing is counted and the pair waits for the next day.

## What is a lead

An event of the hunts (`score` of 8 or more, `halo` of 5 or more) that also has one of these:

| Kind | Cut |
| --- | --- |
| Wide splash | `halo` of 9 or more and `score` of 10 or more |
| Bright new soil | at least 5 per cent brighter, and `score` of 11 or more |

More than 5 leads in one day means that something broke, and the search ends with an error.

**A false alarm** is a lead where the ground did not change. A lead where it did change, and no hole can be shown, is a `mark`, as in the hunts. A mark is real, but the LROC team knows over 47,000, so it is not news. The two are counted apart.

## Why the cut is tighter

With the cut of the hunts, the 60 strips gave 0.8 false alarms and 1.6 marks for each 100 km2. A pair of the list has about 60 km2, so that is about 3 false alarms and 7 marks a week. Too many.

We chose the new cut while looking at everything we had already opened. **So these are not test results:**

| Already opened | Cut of the hunts | New cut |
| --- | --- | --- |
| False alarms in the 60 strips, 3,998 km2 | 33 | 0 |
| Marks in the 60 strips | 65 | 11 |
| Published craters in photos up to 1.7 m per pixel | 21 of 24 | 19 of 24 |
| Published craters in photos up to 1.0 m per pixel | 11 of 11 | **6 of 11** |

**The price:** a new crater of 5 m or more is rare, and in photos as sharp as the ones of every day, the new cut loses about half of the small craters. We take it because the robot runs every day with nobody looking.

## The three tests, each one run once

| Test | What | It passes with |
| --- | --- | --- |
| Quiet ground | 30 strips of sharp photos taken at most 200 days apart, 1,789 km2 in all, from the first 420 places of seed 1 ([daily-quiet.csv](daily-quiet.csv)) | **1 lead or fewer** in all |
| Practice | 20 strips like the ones of every day, 1,205 km2 ([daily-practice.csv](daily-practice.csv)). Each lead is looked at in other photos, and gets the word `crater`, `mark` or `false` | **1 `false` or fewer** in all |
| Craters | the 22 published craters of 5 m or more that no test had opened | **11 or more of 22** are leads, at most 700 m from the published place |

- All three have to pass. If one fails, the search is not turned on.
- **The craters are not a fair copy of the days.** Their photos have mostly 1.2 to 1.7 m per pixel, and no closed crater has two sharp photos. For sharp photos the only number is the 6 of 11 above.
- If no test finds a false alarm, the true rate can still be up to about 0.1 for each 100 km2 (95 per cent), or 0.4 a week.
- The leads of the practice strips count as any other lead: one that shows a hole goes through the four tests of the project.

### An accident, written before looking at any lead

The practice test ran on the wrong 20 strips. An earlier draw, with seed 5, was too slow and we stopped it, but it went on by itself and wrote its lists over the ones of this rule, 16 minutes after they were committed. The quiet ground and the craters were not touched by this.

- The wrong strips were chosen by the same rule, by lot, and nobody had opened them. They are in [daily-extra.csv](daily-extra.csv): 1,090 km2, **8 leads**. We keep them as an extra test.
- The practice test now runs on its own 20 strips.
- **To be turned on, the search needs 1 `false` or fewer in each of the two.** We wrote this knowing the number of leads of the extra strips, and before opening a picture of any of them.

## What came out

*Written on 29 December 2026, after every lead was looked at in the photos of the pair, close up in the later photo divided by the earlier one, and in the other photos of the place when they exist. The words were given by an AI, and no person has checked them.*

| Test | Ground | Leads | Result |
| --- | --- | --- | --- |
| Quiet ground | 1,676 km2 | 1 | **passes** (1 or fewer) |
| Craters | 22 published craters | 17 of 22 | **passes** (11 or more) |
| Practice | 1,193 km2 | 10: 7 `mark`, 3 `false` | **fails** (1 `false` or fewer). None of the three is in doubt |
| Extra strips | 1,090 km2 | 8: 5 `mark`, 3 `false` | **fails** (1 `false` or fewer), but two of the three are doubts that we count as false |

**So the search is not turned on with this cut.** The practice test alone decides it. The word of each lead, and why, is in [daily-words.csv](daily-words.csv). `middle` is the change of brightness in the 5 m around the lead, and `middle_noise` is how many times it is larger than the usual change around it (`python -m worlds.close`).

- **False alarms:** 4 sure ones and 2 doubts in 2,283 km2 of ordinary strips. With 60 km2 a day that is **between 0.7 and 1.1 a week**. The limit of the project is 1 a week, so this cut is at the limit, not under it.
- **Where they are:** on walls and rough slopes of old craters, on rough ground, or in a photo with camera stripes. The light is never exactly the same, so slopes change everywhere around, and the program picks one of many differences.
- **All leads:** 18 in 2,283 km2, about 3 a week. We had expected 1.2.
- **The lead of the quiet ground** is a real change: a new very bright point with two streaks at 21.52 S, 4.89 W, between 29 January and 26 July 2018. No hole can be shown, so by the rule of this test it counts as a false alarm, and it is not a finding.
- **The one that came closest** is 8-1 of the extra strips, at 15.93 S, 73.07 E: a dark hole with bright rays. We first wrote `crater`, and corrected it to `mark` on the same day, because our rule for a hole does not hold as written. It does not change the result of the test, which only counts `false`. The check is in [change-8-1-first.md](change-8-1-first.md).
- **Time:** one pair takes about 1 min 20 s on our computer, with 4 processes, 2 connections and about 630 MB. We did not run it on a GitHub machine. If everything there were five times slower, it would take 7 minutes of the 20. Up to 5 minutes more go to choosing a pair when there are new photos.

### Would a third photo help?

We looked at this in the leads above, so it is **not a test result**.

- A third photo is only useful to a program when its light is close to the light of the pair, at most about 10 degrees away. **Only 8 of the 18 leads have one that shows the place.**
- To ask for it would drop the four leads above that are false for lack of a photo, and with them 6 of the 12 real changes. The other two false ones have a third photo, so it would have to tell them apart.
- **Something cheaper separates them better:** how much the middle stands out from the ground around it, which needs no other photo. The false ones have 0.8 to 16.1 times the usual change. The new crater has 64.5, and 9 of the 11 marks have 20 or more. The other two marks, with 5.7 and 13.6, would be lost.
- That cut was seen in these leads, so it proves nothing yet. It would need a second rule, in its own file, with a commit before opening strips that nobody has opened. **That rule was written and tested on the same day, and it failed too:** [daily-pairs-2.md](daily-pairs-2.md).

## What it cannot see

The same as the hunts: holes without a splash, changes under about 5 m, steep slopes, shadows, and ground outside 50 S to 50 N. It also does not tell which photo came first.
