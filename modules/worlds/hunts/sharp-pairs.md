# Hunt 2: fifty strips of the Moon, in sharper photos

**State: done on 28 December 2026. 50 strips searched, 2,732 km2, no candidate.** The rule below was written on 27 December 2026, before the lists were made and before any photo was opened. The results are at the end.

The [first hunt](lro-pairs.md) searched ten strips. It found 19 places where the ground changed and could not tell whether any of them has a hole: the photos were too coarse, and one place had a single earlier photo. This hunt changes the photos, not the rule.

## What stays the same

- What the program calls an event: `score` of 8 or more and `halo` of 5 or more, on a grid of 1.5 m, with matching light. The code of the rule (`change.py`, `align.py`, `pairs.py`, `same_light`) is the one frozen in `822909b`. The only changes in those files since then are about downloads: they wait when the server asks for fewer requests, and keep the label of each photo.
- The three words, `crater`, `mark` and `false`, and what counts as a hole, as written in the [first file](lro-pairs.md): a dark side towards the Sun and a bright side away from it, at least 3 pixels wide in all.
- Marks are not candidates.

## What is new: the photos

Each strip needs four photos, all of at most **1.00 m per pixel** in both directions. In the first hunt every pair had one photo above that, up to 1.65 m.

| Photo | Rule |
| --- | --- |
| Earlier | taken before the pair |
| Before and after, the pair that is searched | the light rule of the first hunt, at least 3 years apart, at least 30 km2 in common |
| Later | taken after the pair |

- The earlier and the later photo have light at most 30 degrees away from the "after" photo, and show at least 70 per cent of the ground of the pair.
- So every strip has at least two photos from before the change and two from after it, and what we find can be confirmed or dropped. The exception is an event in the part of the strip that an extra photo does not show.
- Places are drawn by lot between 50 S and 50 N (`python -m worlds.choose hunt2 50`), at least 1.5 degrees from each other and from the first ten. At each place, the pair with most ground times years.
- Photos this sharp are more common in the south, so the south will have more strips.

## A second blind test, before the hunt

The rule is the same, but it was hardly tested on photos this sharp. In the first blind test only one crater had both photos under 1.00 m, and the rule missed it. So the rule has to pass again, on craters and ground nobody has opened.

| Part | What | Number that decides |
| --- | --- | --- |
| Craters | the first 12 of the 33 craters kept closed that have a pair of sharp photos, one from before and one from after (`known2.csv`) | **found 9 or more of 12**, an event within 700 m |
| Quiet ground | the middle piece of 12 sharp pairs taken at most 200 days apart (`still2.csv`) | **2 events or fewer**, and at most 2 pieces refused |

- **Changed before any crater was looked at.** The first list of 12 (commit `deb6935`) was wrong: in 9 of its pairs at least one photo does not show the place for sure, and in one the photo ends before it. The run stopped on that photo while downloading, before the search opened any of them. Now both photos must show the published place at least 300 m from their edges, by the archive's tables. That leaves **11 craters**, not 12. The number to reach stays at 9, so the test got harder, not easier. No sharp crater is left closed for a third test.
- It runs once. `worlds.hunt` checks the two tables and does not start if one of them fails.
- Reported, and does not decide: in how many of the craters found we can see the hole. That says how often a real crater would get the word `crater`.

## The hunt

- **Order:** one pair at a time. Download, search, save the pictures of each event in the four photos, erase the downloads, go on. If it stops, it goes on from the next pair.
- **One strip searched** = one pair with all of its pieces. A strip that cannot be downloaded is not counted.
- **A candidate** is a `crater` that is missing in both earlier photos, present in both later ones, and in no list, paper or proposed correction we can search. Until then it is `not confirmed`.
- **False alarms** are counted as in the first hunt: quiet ground above, and the events we call `false` for each 100 km2 searched.

## What we expect

Again close to zero new craters of 5 m or more, and many marks. The [team's list](https://data.lroc.im-ldi.com/lroc/view_rdr/SHAPEFILE_GLOBAL_NEW_CRATERS) has 222 craters, and the team says it knows [more than 600](https://www.hou.usra.edu/meetings/lpsc2026/pdf/1944.pdf). Not on the list does not mean new.

---

# Results

## The blind test: it passed

| Part | Needed | Got |
| --- | --- | --- |
| Craters | 9 or more of 11 | **11 of 11**, events 28 to 160 m from the published places ([checked-blind2.csv](checked-blind2.csv)) |
| Quiet ground | 2 events or fewer, at most 2 pieces refused | **0 events** in 119 km2, 1 of 12 pieces refused ([checked-still2.csv](checked-still2.csv)) |

- Reported only: in all 11 craters, of 5.0 to 13.1 m, the later photo shows a dark and a bright side. So in photos this sharp we would see the hole of a new crater of 5 m or more.
- One more event showed up in 79 km2 of crater pieces, away from the crater (pair M1102531531R and M1148470057R). We did not look at it.

## The strips: no candidate

**We searched all 50 strips, 2,732 km2 in 440 pieces. No piece was refused.** The two photos of a pair are 3.2 to 11.8 years apart. 48 of the 50 strips are in the south.

| | Events |
| --- | --- |
| `crater` | **0** |
| `mark`, the ground changed and we cannot show a hole | 46 |
| `false` | 23 |
| All | 69, in 26 of the 50 strips |

- Every event has a line in [hunt2-seen.csv](hunt2-seen.csv), with the dates and what we saw. The pieces are in [hunt2-pieces.csv](hunt2-pieces.csv) and the numbers of each event in [hunt2-events.csv](hunt2-events.csv).
- **False alarms: 0.8 per 100 km2**, the same as in the first hunt. All but one follow slopes, shadows or old craters.
- 21 of the 46 marks also show in another photo taken after the change. The other 25 rest on the pair alone: the other photos we opened miss the place or are not clear enough.
- With the first hunt: 60 strips, 3,998 km2, 65 marks, 33 false alarms, no candidate.
- The words come from one look at each picture by Claude, the AI that ran this hunt. **No person has checked them yet.**

## The one that came closest: 2-1

At 11.66 S, 60.11 W (299.89 E), a bright spot of about 3 m in a dark splash. It is missing in July 2014, October 2014 and December 2016. It is there in October 2021, February 2022, and May, August and September 2023.

The photo of 4 May 2023 (M1437855769L, 0.67 m per pixel) has a low Sun, 68 degrees from overhead. There the spot is a **dark pit about 2 m wide, 27 per cent darker than the ground around it**, about 6 times the noise. On the side away from the Sun the ground is 4 per cent brighter, about as much as the noise. In October 2014, with the Sun on the same side, the same point is flat to 3 per cent. `python -m worlds.pit` repeats these numbers.

**It is not a candidate by our rule.** The hole has to show in the later photo of the pair and in one more. In the later photo of the pair, with a high Sun, there is a bright side and no dark side. So the hole rests on one photo, and its bright side is weak. There is no other sharp photo with a low Sun after 2016.

- A small dent, 1.8 m from the pit, was already there in 2014 and 2016. It is not the pit: the photos line up to a few tenths of a meter. We no longer see it in 2023.
- What would settle it: one more photo of 0.8 m per pixel or better with the Sun 55 to 75 degrees from overhead.

## Six more bright spots

New bright spots, 2 to 8 m wide. They look like small fresh impacts. None shows a dark side towards the Sun, so all are `mark`.

| Event | Place | Last photo without it | First photo with it |
| --- | --- | --- | --- |
| 6-1 | 24.74 S, 63.06 W | 13 May 2020 | 23 March 2022 |
| 17-2 | 9.11 N, 32.48 E | 21 May 2021 | 14 August 2024 |
| 20-5 | 12.69 S, 175.95 W | 6 June 2021 | 24 January 2023 |
| 49-1 | 10.65 S, 4.17 W | 2 September 2017 | 3 August 2023 |
| 49-2 | 10.78 S, 4.12 W | 16 February 2014 | 17 December 2016 |
| 49-6 | 10.70 S, 4.11 W | 17 December 2016 | 3 August 2023 |

For 17-2 we also opened three photos with a very low Sun, of 2025 and 2026. They have 1.3 to 1.7 m per pixel, too coarse for a hole of this size.

The places are good to a few hundred meters.

## Is any of them known?

- **Public list of 222 craters:** the nearest one to any event is 44 km away. That proves little. The list stops in 2015, and the team knows more than 600 craters and tens of thousands of marks.
- **ADS:** [23 papers](https://github.com/klucilla/old-light/actions/runs/52218044609) on new craters in LROC photos, titles only. A [search for the photos](https://github.com/klucilla/old-light/actions/runs/52221462233) that show seven of the best spots found none.
- **McGetchin crater**, 222 m, spring 2024: [its paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13580579/) finds changes out to a little more than 1,000 times its radius, about 110 km. Our nearest event is hundreds of kilometers away.
- **Flashes seen from Earth**, NELIOTA, [2017 to 2019](https://www.aanda.org/articles/aa/full_html/2020/01/aa36709-19/T4.html) and [2019 to 2023](https://arxiv.org/abs/2403.19613). None matches within their error of 0.5 degrees, about 15 km. The nearest with a fitting date are 27 km from 29-1 (22 October 2022) and 48 km from 2-1 (4 March 2017). With this many flashes and marks, one that near is expected by chance.

## What we expected, and what came

The LROC team [quotes](https://www.hou.usra.edu/meetings/lpsc2026/pdf/1944.pdf) about 140 new craters above 10 m a year on the whole Moon. For our ground and years that is about 0.06. If small craters grow in number with the cube of the size, it is about 0.5 above 5 m. Finding none is normal.

## What was not read

- **The papers behind the 23 titles.** We read the abstract of LPSC 2026 number 1944 and parts of the two McGetchin papers. We did not open the others.
- **21 flashes** of the second NELIOTA table (numbers 176 to 196, July 2021 to June 2022): the file we read splits their dates from their places. We compared the places we could read, without dates, and found none within 50 km. Flashes seen by other programs were not checked.
- **The team's own list** of more than 600 craters.
- **Corrections:** Crossref shows none for the paper of the 222 craters or for the two McGetchin papers. We did not look for proposed corrections anywhere else.
- **More photos** of the 39 marks that are not bright spots: only the four photos chosen before the hunt.

## What was erased

All the photos of the 50 strips, pair by pair, as soon as each was searched, and the ones downloaded for the closer looks. The archive keeps the originals.
