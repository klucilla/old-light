# Every day: the ZTF night that opened, and the supernovas that ZTF noticed only later

Rule written on 29 December 2026, before the collector opened the first photo. It runs by itself, on GitHub, once a day. The program is `witness/daily.py`.

ZTF opens each photo to the public 60 days after it was taken. By then we know which stars exploded in the meantime. **Was one of them already in a photo of the night that opened today?**

This search is only a source of leads. What it finds is called "automatic lead, not checked yet", and nothing more. It never writes in `claims/` and never counts on the scoreboard.

## What it looks at

- **The night:** the newest one that is open from the first photo to the last. Each night is searched once. If the dome stayed shut, or that night was already searched, it takes the newest of the last 7 nights that is still to be searched. If there is none, there is nothing new, and the collector says so (the 7 nights were added on 29 December, after the first real night turned out to be a shut one, and before any lead). A night only counts as shut when ZTF also sent no alert. A night that IRSA does not give today is not searched and not marked. It gets another chance only on a day when every newer night is shut, silent or already searched, and only for 7 nights, so some nights are never searched
- **The supernovas:** those of the [Bright Transient Survey](https://sites.astro.caltech.edu/ztf/bts/bts.php) with a peak from that night on, whose place is in a photo of that night, and whose first ZTF alert came after the last photo of that night, by 30 days at most. The first alert is the `firstmjd` of ALeRCE
- **The photos:** every public one of that night with the place in it, at most 6 for each supernova and 60 for the day. Supernovas with the earliest first alert go first. What is left out is counted and said

## How it measures

With the same program as hunts 1 and 3, `witness/hunt.py`: the difference image, the shape of a star of that photo, and the noise from 20 empty spots around the place. **The cut is 5.0 times the noise**, the same as in those hunts, and at most 1.5" from the place.

1. **First step.** The night passes with two different photos at 5.0 or more, or with one at 10 or more
2. **The same place a year before.** For those that pass, up to 12 photos of the same field, CCD and quadrant, from 365 to 395 days before the night. They give the zero level and how restless the place is, as in the hunts. The night has to pass the first step again, and to be stronger than every one of those photos. With fewer than 3 usable photos there is no answer, and so no lead. A photo only counts with 3 of them in its own filter, or it would have no zero level (added on 29 December, see below)
3. **An asteroid?** If only one photo is left, SkyBoT must know no asteroid within 10"
4. **Is it public already?** The ZTF alerts carry measurements of the 30 days before each one. If one of them, from that night, has 5 times the noise or more, the ZTF team already has it in public, and it is not a lead

What passes the four is a **lead**. We did not look at other telescopes, at the TNS or at papers, and the story says so.

**Not there:** every usable photo of the night is below 3 times the noise. Only then may a story say that the star does not show. From 3 to 5, or if a lead falls in steps 2 to 4, the supernova is not used in a story that day.

## The false alarm, measured before

The same steps 1 and 2 on the photos of hunts 1 and 3 that were taken from 10 to 14 months before each supernova, windows B, C and D, where there can be no star. Window A plays the year before.

| | Nights of one place | Pass step 1 | Pass step 2 |
| --- | ---: | ---: | ---: |
| Where there is no star: 167 supernovas, 6,645 photos | 2,937 | 15 | **0** |
| The 30 days before the first record, in the same hunts | 1,180 | 53 | 15 |

Zero in 2,937 means less than 1 in 980, at 95%. With about 20 places a night, that is one false lead in 49 days at the worst, or 0.6 a month.

The 15 are nights of 12 supernovas, all of them already "seen" in hunts 1 and 3. So the rule finds what it has to find. It misses the weak ones: SN 2024jz does not pass, and neither does SN 2023ywa. That is the price of a rule that nobody watches.

**One change, still before the first photo.** The first version of this file did not ask for a zero level in the filter of each photo. A test with invented photos showed that a place which is bright every night could pass in the other filter. Now it cannot. The false alarm was already 0 and stays 0, and the nights that pass went from 19 to 15. Choosing the photos of the year before one filter at a time was also measured: it gave 1 false alarm, so it is not used.

These photos were already known to us, so this is a measurement of a rule that was already fixed, with the cut of the other hunts, and not a choice of a new cut.

## What happens with a lead

- The story of the day is about it, with the label `lead`
- The numbers go to `leads.json`, in the folder of the state of this collector, in the branch `daily`
- It also goes to `search.json`, for the daily search of the robot, with the name of the night and of the star. The same star is never a lead twice
- `--again <lead>` is the first step of the check: the list, the night, the photos and the year before are asked again, and the same rule is applied. No number of the first time is used
- Someone from the project then checks it by the rule of hunt 3: a second measurement, from the disk, the TNS, the papers, the other lists. Only that can make it a candidate, in a file of `claims/`

**Out of the stories by decision of the owner:** SN 2024jz, until the photometry service of ZTF confirms it. Its name is in the code, in `KEEP_OUT`.

## The story when there is no lead

A known supernova, told as a story and not as a search: the place on the night that opened today, with no star, then the star at its strongest, then the newest photo. The two last ones come from the public alerts, through ALeRCE. The same supernova is never told twice. Of the three brightest with good photos, it tells the one that is best to look at. A first photo that shows mostly noise is refused. This choice changes only the story, and never what was measured.
