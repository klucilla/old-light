# Hunt 2: fifty strips of the Moon, in sharper photos

**State: rule written on 27 December 2026, before the lists were made and before any photo was opened.**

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
