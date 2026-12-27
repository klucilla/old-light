# Hunt: LRO photos against later LRO photos

**State: the rule below is frozen by the commit that adds this line, 27 December 2026. The blind photos had not been downloaded or opened at that moment.**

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
| Craters | 12 published craters, 5 to 11 m, drawn by lot (`python -m worlds.known plan`, part `blind`) | **found 9 or more of 12**: an event within 700 m of the published place |
| Quiet ground | 16 pieces from pairs taken about 6 months apart, in `still.csv`, part `still-blind` | **2 events or fewer** in all, and at most 2 pieces refused |

- Both have to pass. A refused crater piece counts as not found.
- Events far from the crater in the 12 crater pieces are reported but do not decide, because they may be real changes.
- It runs once. If it fails, this rule does not search any strip. A new rule needs new craters, and 33 are kept closed for that.

Same light does not come back in less than 148 days, so the quiet pairs are half a year apart. A real change may be among them. That makes the false alarm count too high, never too low.

## The hunt, only if the blind test passes

- **Ten pairs**, chosen by `python -m worlds.choose hunt 10` from the archive's tables alone: places drawn by lot between 50 S and 50 N, first photo before 2015, second from 2020 on, at least 60 km2 in common. At each place, the pair with most ground times years. The list is committed before any download.
- **One strip searched** = one pair, all of its pieces.
- **Every event is looked at** and gets one of these words in the table: `crater` (a hole that was not there, with soil thrown around it), `mark` (the soil changed, no hole seen), `false` (light, camera or alignment).
- **A candidate** is a `crater` that is missing in a second earlier photo and present in a second later one, and that is in no list or paper we can search. Without those extra photos it is not a candidate. The table then says `not confirmed`.
- **Marks are not candidates.** They go in the table only. The LROC team counted over 47,000 of them.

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
- The one missed is 9.8 m wide, on rough ground: score 8 but `halo` too far from the peak, and another change scored higher.
- We moved 9 craters from the reserve to development after the first rule failed.
