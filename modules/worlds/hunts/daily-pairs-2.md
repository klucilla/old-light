# The search of every day on the Moon: the second rule

**State: it failed the test of the craters, so the search of every day stays off.** See [What came out](#what-came-out).

**Written on 29 December 2026, with a commit before any of its strips was opened.** The [first rule](daily-pairs.md) failed one of its tests and stays as it is. Nothing here changes it or its result.

## What is new

One more cut, and nothing else. A **lead** is a lead of the first rule whose middle also stands out:

> The change of brightness in the 5 m around the lead is at least **20 times** larger than the usual change of the ground around it, brighter or darker.

`worlds.close` already measured this number for the leads of the first rule, in the column `middle_noise` of [daily-words.csv](daily-words.csv). `worlds/second.py` uses the same code. The usual change comes from circles of the same size on 600 m of ground around the lead. If the number cannot be measured, the place is not a lead, and we count how many times that happened.

**Where the 20 comes from:** the 19 leads we had already looked at. The false ones have at most 16.1, and 10 of the 13 real changes have 20 or more. We chose it after seeing them, so **they prove nothing**. That is why the tests below use strips that nobody opened.

## The strips

- The first **40** of [daily-pairs.csv](daily-pairs.csv), in the order of the draw: 2,463 km2 in the table of the archive. The list was drawn by lot for the first rule, before that rule was tested.
- Nobody opened them. We checked their names against every table of the hunts, the saved results and the record of the sessions. None is less than 1.5 degrees from a strip that was opened.
- A pair that is not in the archive or does not line up anywhere counts with zero km2, and no other one takes its place.
- Three of the other 234 pairs, M125257399R-M1300751270R, M1345968488L-M1491406999R and M1177755728R-M1517104548L, are less than 1.5 degrees from the extra strips of the first rule. They leave the list if the search is turned on.

## The two tests, each one run once

| Test | What | It passes with |
| --- | --- | --- |
| Practice | The 40 strips. Each lead is looked at and gets the word `mark`, `crater` or `false`, as in the first rule | **1 `false` or fewer** in all |
| Craters | The same 22 published craters of the first rule, now with the new cut | **11 or more of 22** are leads |

- **Both have to pass.** If one fails, the search stays off, and nobody makes the cut tighter on these strips.
- **Why 1:** the limit of the project is one false alarm a week, and a week is about 420 km2. With 1 in about 2,400 km2, the true rate is under 0.85 a week with 95 per cent of confidence. With 2 it could be 1.1.
- **The craters are not a closed test.** The first rule opened them. But we have not measured this number on any of them, and we did not choose the cut with them.
- **The quiet ground is not run again.** It passed with the first rule, with 1 lead, and the new cut can only remove leads.
- **The words:** `false` is a lead where the ground did not change. **In doubt, it counts as `false`.** `crater` asks for the hole of the [first hunts](lro-pairs.md), as written there. Everything else that really changed is `mark`. Each lead is looked at in the two photos, close up in the later one divided by the earlier one, and in the other photos of the place when they exist.
- An AI gives the words, and it knows the number of each lead. No person checks them. This is the weak side of the test.
- A `mark` is real, but the LROC team knows over 47,000, so it is not news.

## How we checked the program before the test

Only on ground already seen: the 19 old leads, to see that the numbers are the ones already written, and the 3 craters used to build the program, to see that the test of the craters runs.

Both were done on 29 December 2026, before this file was committed. The 19 numbers are the same, digit by digit. Of the 3 craters, the first rule finds 3 and the new cut keeps 2 (16.9, 107.2 and 42.3 times). So we already expect to lose craters that the first rule finds.

---

## What came out

*Written on 29 December 2026, after both tests ran once. The tables were [committed](checked-daily-second.csv) before we opened a picture of any lead. Nothing above this line changed after the test, except the state at the top.*

| Test | What it needed | What it got |
| --- | --- | --- |
| Craters | 11 or more of 22 | **9 of 22: fails** |
| Practice | 1 `false` or fewer | **2 `false`** in 6 leads and 2,427 km2, both doubts that count as false. The other 4 are `mark`: **fails** |

**Both had to pass, and both failed, so the search stays off.** Em português simples: a busca diária da Lua fica desligada porque, no teste, ela deixou passar 13 de 22 crateras que já conhecíamos, e só podia deixar passar 11.

- **The new cut throws away real craters.** The first rule finds 17 of the 22. The new cut loses 8 of those 17, and their middle stands out 11.4 to 19.7 times. Three of them are between 18 and 20, just under the cut.
- **It does remove leads:** 6 in 2,427 km2, where the first rule alone gives 12.
- **We do not move the cut.** A lower one would pass this test only because we have seen it.
- **The words** came after the result, when the other photos of each place had arrived, and we knew that they could not change it. We first wrote `mark` for 30-1, with a reason that was a doubt, and corrected it to `false` by the rule before this was merged. That one word takes the practice test from passed to failed. They are in [daily-second-words.csv](daily-second-words.csv).
- **One lead, 13-1, stands out: a bright spot with rays at 1.84 S, 101.17 E.** It is missing on 13 October 2010 and present on 2 February and 29 July 2017. Its middle changed 352 times more than the ground around, and no other lead passes 40. **It is a `mark`, not a crater and not a candidate:** the Sun is high in the three photos, so nobody can see a hole, and [our rule for a hole](lro-pairs.md) asks for a dark and a bright side in the later photo of the pair. The closest of the [222 published craters](https://doi.org/10.1038/nature19829) is 246 km away. That list ends in April 2015, so this says little. We read no other list for it yet, only the [cold spots and 21 large new craters](https://zenodo.org/records/19472800), the closest 15 km away.
- **What could be checked in 13-1:** the archive has three photos with a lower Sun, M1205351169L of 21 December 2015, M1230062070L of 2 October 2016 and M1235944895R of 9 December 2016. By their outlines, all three show the place. They could narrow the date and show whether there is a hole. **We did not open them:** a check like the one of [8-1](change-8-1.md) needs its rule written first.
- **Numbers that could not be measured:** none in the 12 leads of the strips. No piece of ground was refused.
- **Time:** about one hour for the 40 strips, and 25 minutes for the 22 craters, with 4 processes and 2 connections.
- **To turn it on, somebody has to write a third rule**, with its own file and its own commit, and test it on strips and craters that did not help to choose it. The other 234 pairs of the list have not been opened by this search.

Tables: [the 40 strips](checked-daily-second.csv), [the 12 leads](daily-second-leads.csv), [the words of the 6 leads](daily-second-words.csv) and [the 22 craters](checked-daily-second-craters.csv).
