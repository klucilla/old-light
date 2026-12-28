# Hunt: LRO photos against later LRO photos

**State: done on 27 December 2026. The rule passed the blind test, and we searched ten strips, 1,266 km2. No candidate.** The program raised 29 events. In 19 the ground did change, but none shows a hole by the definition below. The other 10 were false alarms.

The rule below was frozen in commit `822909b`, before any blind photo was downloaded. The code of the rule has not changed since.

## The question

Did the ground change between two photos that the same orbiter took years apart, under the same light?

## The frozen rule

Code: `change.py`, `align.py`, `pairs.py`, and `is_event` in `change.py`.

1. **Pairs with matching light** (`same_light` in `known.py`): Sun at most 55 degrees from overhead in both photos, at most 5 degrees apart in height, at most 15 degrees turned, camera at most 5 degrees off straight down.
2. Both photos go to a grid of 1.5 m. One is laid over the other and subtracted.
3. **An event** needs a `score` of 8 or more (a strong change, brighter or darker) and a `halo` of 5 or more (a wide splash around it).
4. Events closer than 300 m count as one.

## The blind test

| Part | What | Number that decides |
| --- | --- | --- |
| Craters | 12 published craters, 5 to 11 m, drawn by lot (`python -m worlds.known plan`, part `blind`) | **found 9 or more of 12**: an event within 700 m of the published place (the distance is reported too) |
| Quiet ground | 16 pieces from pairs taken about 6 months apart, in `still.csv`, part `still-blind` | **2 events or fewer** in all, and at most 2 pieces refused |

- Both have to pass. A refused crater piece counts as not found.
- Events far from the crater in the 12 crater pieces are reported but do not decide, because they may be real changes.
- It runs once. If it fails, this rule does not search any strip. A new rule needs new craters, and 33 are kept closed for that.

Same light does not come back in less than 148 days, so the quiet pairs are half a year apart. A real change may be among them. That makes the false alarm count too high, never too low.

### Result: it passed

| Part | Needed | Got |
| --- | --- | --- |
| Craters | 9 of 12 | **10 of 12**, all within 240 m of the published place |
| Quiet ground | 2 events or fewer, 2 refused or fewer | **0 events** in 176 km2, 0 refused |

- Tables: `checked-blind.csv` and `checked-still-blind.csv`.
- Missed: an 11.2 m crater (strong change, `halo` 4.8 where the cut is 5) and an 8.7 m crater (`halo` 4.8). Both just under the cut.
- In one crater piece (M1098309025L and M1113630818R) there were 2 more events, away from the crater. We looked later: both are false, on slopes in shadow.
- With 10 of 12, the true share could be anywhere from about 52 to 98 per cent. With 0 events in 176 km2, the true rate of false alarms could still be up to about 1.7 per 100 km2 (95 per cent limits).

## The hunt, only if the blind test passes

- **Ten pairs**, chosen by `python -m worlds.choose hunt 10` from the archive's tables alone: places drawn by lot between 50 S and 50 N, first photo before 2015, second from 2020 on, at least 60 km2 in common. At each place, the pair with most ground times years. The list is committed before any download.
- **One strip searched** = one pair, all of its pieces.
- **Every event is looked at** and gets one of these words in the table: `crater` (a hole that was not there, with soil thrown around it), `mark` (the soil changed, no hole seen), `false` (light, camera or alignment).
- **A candidate** is a `crater` that is missing in a second earlier photo and present in a second later one, and that is in no list or paper we can search. Without those extra photos it is not a candidate. The table then says `not confirmed`.
- **Marks are not candidates.** They go in the table only. The LROC team counted over 47,000 of them.

### Result: no candidate

| Strip | Photos | km2 | Events | Ground changed | False |
| --- | --- | --- | --- | --- | --- |
| 1 | M189979410R, M1406357460L | 90 | 6 | 3 | 3 |
| 2 | M1130420747R, M1444269734L | 105 | 1 | 1 | 0 |
| 3 | M185240780L, M1358200638R | 144 | 0 | 0 | 0 |
| 4 | M187227985L, M1418859021L | 127 | 11 | 5 | 6 |
| 5 | M105880315L, M1500908520R | 255 | 10 | 9 | 1 |
| 6 | M190680653R, M1407030586L | 119 | 1 | 1 | 0 |
| 7 | M1146422310R, M1429645299R | 122 | 0 | 0 | 0 |
| 8 | M106396344L, M1445217848R | 134 | 0 | 0 | 0 |
| 9 | M1160845551L, M1428803112R | 89 | 0 | 0 | 0 |
| 10 | M1165543353R, M1520175026L | 82 | 0 | 0 | 0 |
| All | | **1,266** | **29** | **19** | **10** |

- **Tables:** `hunt-seen.csv` has the word for each event and the dates, `hunt-events.csv` the numbers, `hunt-pieces.csv` all 124 pieces. No piece was refused.
- **False alarms: 10 in 1,266 km2, or 0.8 per 100 km2.** All of them follow slopes, shadows or old craters. The quiet pairs of the blind test gave 0 in 176 km2, so they made the rule look better than it is on rough ground.
- **15 of the 19 changes have a third photo that narrows the dates.** The other four (4-8, 5-7, 5-8, 5-9) rest on the two photos of the pair only, and 5-7 and 5-9 are faint.
- **Two look like small impacts, and we cannot confirm either.**
  - 5-6, at 11.18 N, 151.79 E: a bright dot of about 3 m in a dark halo with rays. It is missing in 2009, 2010 and 2018, and present in May 2025 and March 2026. A photo of 6 April 2025 with a low Sun does not settle it: at the dot there is a dark and a bright side, but less than 3 pixels wide in all, next to stripes of the same size that come from the image compression. We cannot tell from it whether there is a hole, or whether the dot was there yet.
  - 5-4, at 11.11 N, 151.80 E: the same look. Missing in August 2009, present since September 2010. There is only one earlier photo, so the rule could not make it a candidate anyway.
- No event is less than 112 km from a crater of the public list. That proves nothing: the list stops in 2015 and the team knows far more changes than it lists.
- The places are good to a few hundred metres.
- The words `mark` and `false` come from one look at each picture by Claude, the AI that ran this hunt. No person has checked them yet.

### What was not read

- **Papers and ADS:** no search for any of the 19 places, because marks are not candidates. That includes 5-4 and 5-6. If a sharper photo ever shows a hole there, this search comes first.
- **Corrections:** we did not look for errata of the papers behind the public list of craters.
- **The team's own list:** more than 600 craters and 47,000 marks, of which only 222 craters are public. Any of the 19 may already be in it.
- **Other photos of 4-8, 5-7, 5-8 and 5-9:** nothing beyond the pair tells more about 4-8, and we did not open other dates for the other three.

### What counts as a hole, written while the hunt ran

The frozen rule says "a hole that was not there" and does not say how we tell. We wrote this after looking closely at 1-1, 1-2, 1-3, 2-1, 4-1 and 4-2, and before looking closely at any event of strips 5 to 10. Of strip 5 we had already seen the small pictures. It does not change what the program calls an event.

- A **hole** has a dark side towards the Sun and a bright side away from it, at least 3 pixels wide in all, in the later photo of the pair and in one more photo taken after the change. The earlier photos show flat ground there.
- A dark or bright patch without those two sides is a `mark`, however strong it is.
- `false` is ground that did not change: the difference follows a slope, a shadow or the edge of an old crater.
- `worlds.third` lays every photo with similar light over the later one. The last photo without the change and the first one with it give the dates.

## What we expect

- Close to zero. From the published counts, about 0.2 new craters of 5 m or more in ten pairs, and less than one of any size. We expect some marks.
- Not on the public list does not mean new. The [public list](https://data.lroc.im-ldi.com/lroc/view_rdr/SHAPEFILE_GLOBAL_NEW_CRATERS) has 222 craters and stops at photos of April 2015. The team says it has [more than 600](https://www.hou.usra.edu/meetings/lpsc2026/pdf/1944.pdf).

## What the rule cannot see

- Holes without a wide splash, and changes under about 5 m.
- Steep slopes, ground in shadow, places outside 50 S to 50 N.
- Which photo came first: the subtraction sees the same change both ways.

## How the rule was made

- The rule for the 1971 film (`detect.py`) looks for bright spots only. It found 1 of 3 published craters, because the other two threw out dark soil. We dropped it for this hunt.
- Pasted copies of a bright crater all came up, 108 of 108. Real craters are harder, so we do not use that number.
- `change.py` was written while looking at 12 published craters (`develop`, `develop2`) and 8 quiet pieces (`still-develop`). With the frozen cuts: 11 of 12 found, 1 event away from a crater in 132 km2, 0 events in 89 km2 of quiet ground. **These are not test results**, because the cuts were chosen on them.
- The one missed is 9.8 m wide, on rough ground. It scored 7.5, just under the cut.
- We moved 9 craters from the reserve to development after the first rule failed.
