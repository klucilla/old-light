# The place 8-1, at 15.93 S, 73.07 E: size, date and what could be wrong

Asked by the owner of the project on 29 December 2026. This part was written and committed **before** the size was measured and before the last lists were read. Since then only the names of files in it changed.

## What we already knew when we wrote this

- We had seen all the photos of the place, and measured how dark the middle is and how wide the dark part is ([change-8-1-first.md](change-8-1-first.md)). So this is not a blind rule. What it fixes in advance is the size, the lists and what makes the place fall.
- [Our rule for a hole](lro-pairs.md), written before we saw the place, **does not accept it**: the later photo of the pair has a high Sun, and an old small crater was there before. This check does not replace that rule and does not hide the result. If the place passes here, the owner decides knowing both.

## The size

- **The edge** is the bright ring around the dark middle, in photos with the Sun 32 degrees from overhead or less. The size is the distance between the brightest points of the ring on two opposite sides, in 18 directions, and the median of them. `worlds/rim.py` does it, with no hand on it.
- We chose the ring, and the cuts of the program, on 11 published craters of the groups `develop` and `develop2`. On the four that the program could measure, it gave 0.75 to 0.93 of the published size. It is not the width of the dark part, which is much smaller than the crater.
- **The answer key** is the 20 or so published craters of `blind` and `blind2` that the hunt found, 5 to 13 m, never used for this. The size of 8-1 is what the program gives divided by the median of measured over published in this key. The error is the spread of the key, or the spread of 8-1 between photos if that is larger.
- **If the key gives fewer than 6 craters, or a spread above 0.20,** we give no size, only a range.

## The second measurement

1. The same program again, in a separate run, with every photo downloaded again and read from the disk itself. It has to give the same numbers.
2. **Eyes that did not see the first one.** `worlds.rim blind` makes pictures with no names: the later photos of 8-1 with a high Sun, mixed with the published craters of the key, turned, mirrored and zoomed at random. Another session draws a circle on the edge of the crater in each one and writes its size in pixels, or `cannot tell`. It does not read this file, `change-8-1-first.md`, `daily-words.csv` or the answers. Its error comes from the published craters of the same pile.

## The date

The last photo without it and the first photo with it, from every photo of the archive that shows the place, in any light. For each photo between the two, the distance from the place to the edge of the photo.

## The lists

For each list: what ground and what dates it covers. **Not being in a list only counts if the list covers this place and these dates.** What we cannot read is said. If somebody published it, it becomes `already known`, with the name and the link.

## What makes it fall

1. The program finds the ring in the photo of 3 March 2012, within 3 m of the same place.
2. It finds it in fewer than 3 of the 5 later photos with a high Sun, or the sizes differ from their median by more than 25 per cent.
3. **Shadow:** the dark and the bright side do not change places when the Sun comes from the other side.
4. **Light:** the bright soil is only there in photos with one kind of light.
5. **Defect of the photo:** the later photos show it at the same column of the same camera. A real thing falls in other pixels each time.
6. The other session, on the pictures of 8-1, says `cannot tell` in more than half, or its size is more than 30 per cent away from ours after both are corrected by the published craters.
7. Somebody published it.

---

# What came out, 29 December 2026

**The word is change.** The ground here changed between 24 January 2013 and 19 January 2016. Later photos show a dark middle in a bright ring 6.4 to 7.4 m across, with bright rays. Earlier photos do not.

**We do not call it a crater, and it is not a candidate**, because [our rule for a hole](lro-pairs.md), written before we saw the place, does not accept it. The owner decided on the same day that the rule stays as it is:

| What the rule asks | Here |
| --- | --- |
| A dark side towards the Sun and a bright side away from it, in the later photo of the pair | **Fails.** On 15 July 2016 the Sun is high, and both sides are equally bright |
| The same in one more later photo, at least 3 pixels wide | Holds, in August 2018 |
| Flat ground in the earlier photos | **Fails.** An old small crater was already there |

**The position, more exactly, is 15.924 S, 73.067 E.** It is the median of what the corners of the 12 photos give, and the farthest one is 154 m from it. The 15.93 and 73.07 of the title come from one photo, rounded. We corrected the message, and kept the title.

There is no file in `claims/` and no page on the site. An AI found this change and made the measurements. The owner of the project compared the before and after images and sees the same change. He is not a lunar scientist, and no specialist has checked it yet. Every number is in [change-8-1.txt](change-8-1.txt).

## Before and after

![Six panels. Top: the same ground on 3 March 2012 and on 19 January 2016, with a high Sun. Middle: on 17 November 2012 and on 16 August 2018, with a low Sun. Bottom: the photo of January 2016 at twice the zoom, with the two measured rings](change-8-1.webp)

*The same 60 m of ground in each of the four photos above, with north up, to within 5 degrees, and the same scale of brightness in each pair. The white line points to the Sun, which is at the side of the dot. **Top:** the pair with nearly the same light, 24 and 25 degrees from overhead. The later photo has a dark spot in a bright ring, with bright rays. **Middle:** a low Sun from the east, 28 and 40 degrees above the ground, so this light is close and not the same. **Bottom:** the photo of January 2016 at twice the zoom, 30 m wide, with the ring as our program measured it and as another session of this project drew it by eye. The big number is the ring in this photo. The small one is the size from all five photos, corrected by published craters. It is not the size of a crater: see [the size](#the-size-1).*

**What the owner compared, on 29 December 2026:** 2012 with 2016, and 2012 with 2018, which are the two pairs above. The spot with rays is only in the later photos, the small craters around it are the same, and "change" is a good word for it. He did not check the measurements.

Images: NASA/GSFC/Intuitive Machines. We cut them, laid them over the same ground and changed the brightness. `python -m worlds.show_spot` draws them.

## The 12 images

The images we used, and where the place falls in the CDR file of each one. One more image of the archive has the place inside its outline, M177156531L, taken together with the first one of the table. Columns and lines count from zero, and are good to a few pixels. The incidence is the angle of the Sun from overhead, in degrees.

| Image | Day | Incidence | Column | Line | The change |
| --- | --- | --- | --- | --- | --- |
| M177156531R | 2011-11-28 | 66 | 336 | 24733 | not there |
| M185404625R | 2012-03-03 | 24 | 1723 | 32201 | not there |
| M1107803953L | 2012-11-17 | 62 | 1858 | 51264 | not there |
| M1113687364L | 2013-01-24 | 50 | 1586 | 36145 | not there |
| M1207882665R | 2016-01-19 | 25 | 2234 | 36910 | there |
| M1223190979L | 2016-07-15 | 24 | 1318 | 39565 | there |
| M1240825400R | 2017-02-04 | 21 | 2938 | 20650 | there |
| M1289046522L | 2018-08-16 | 50 | 334 | 2248 | there |
| M1386527935L | 2021-09-17 | 32 | 3685 | 44413 | there |
| M1455743028L | 2023-11-27 | 72 | 602 | 35806 | there |
| M1523660034R | 2026-01-21 | 67 | 2344 | 1895 | there |
| M1531825002L | 2026-04-26 | 18 | 2955 | 47245 | there |

## The size

| Photo | Day | Bright ring, side to side |
| --- | --- | --- |
| M1207882665R | 19 Jan 2016 | 7.0 m |
| M1223190979L | 15 Jul 2016 | 6.4 m |
| M1240825400R | 4 Feb 2017 | 7.4 m |
| M1386527935L | 17 Sep 2021 | 6.6 m |
| M1531825002L | 26 Apr 2026 | 6.9 m |

- The median is 6.9 m, and the five photos agree within 8 per cent.
- **The answer key failed its own limit.** The program measured 6 of 21 published craters, from 0.71 to 1.61 of the published size, with a spread of 0.28. The limit was 0.20. So we give no size for a crater. If it is one, 6.9 divided by 1.61 and by 0.71 says it has **4 to 10 m**, and no better than that.
- **Measured twice** by the program, in two separate runs, with every photo downloaded again and read from the disk itself. The outputs are the same.
- **Measured again by other eyes,** which did not see ours: 6.5 m against our 7.0 m, both corrected. See the next part.
- The 3 to 4 m of [change-8-1-first.md](change-8-1-first.md) is only the dark part in the middle.

### The other eyes

Another session of this project, luz-3, drew circles by eye on the 26 shuffled pictures, five of them of this place. Its table was [committed as it came](change-8-1-blind.csv), before we compared it. The key is [change-8-1-blind-key.csv](change-8-1-blind-key.csv), and `python -m worlds.rim compare` does the sum.

| | The other eyes | The program |
| --- | --- | --- |
| Pictures of the place where it found a ring | 5 of 5 | 5 of 5 |
| Size as drawn | 5.3 to 6.0 m, median 5.4 | 6.4 to 7.4 m, median 6.9 |
| Measured over published, median of the key | 0.82, 18 craters | 0.99, 6 craters |
| **Size after the correction** | **6.5 m** | **7.0 m** |

- **The rule holds.** It allowed `cannot tell` in two of the five and a difference of 30 per cent. There was none, and the difference is 6 per cent.
- **It is the same ring.** In all five photos the two centres are less than 1 m apart.
- **It does not give a size either.** The spread of the key is 0.27, also above our limit of 0.20. The smallest and the largest ratio give 4 to 10 m again.
- **Many circles of the key are not on the published crater.** We only saw this afterwards: 10 of the 18 are more than 8 m from the point we have for the crater, which is as far as our program looks. The rule said nothing about it, so the sum above keeps them all. With only the other 8, the place has 6.7 m, and the spread is 0.21.

**What these eyes had seen before.** The first request told luz-3 to stop if it had ever opened `claims/`. It had, so it stopped before it opened any picture, and told us this:

- In `claims/` it had read four files and part of another, listed the folder, and searched every file there for one word.
- It had read `docs/status.md` and parts of the two READMEs.
- In `modules/worlds/` it had listed a folder of `daily/archive`, and looked for a file of another kind inside `hunts/`. So it may have seen names of files there. It opened none.
- No command of it opened the outbox or PRs 175 and 179, but their numbers may have appeared in lists.
- The word "crater" was in some answers it had received. It did not read them again, so **it could not promise that none was about this place**.

We looked in the files it named, and none has a size, a photo or a measurement of this place. `docs/many-people.md`, which every session reads, gives its position and calls it a crater, with no size. The stop for `claims/` was ours and was not in the rule above. **We, luz-5, decided to take it back** and let it measure, before any picture was measured. It is also the same kind of AI as ours, not a person.

## The date

- Last photo without it: **24 January 2013**. First with it: **19 January 2016**. The owner asked us to narrow March 2012 to January 2016, and the first end moved by ten months.
- **No photo of the archive narrows it more.** We compared the place with the outline of 81 of the 83 photos around it. The other two are from 2017 and have no record of their outline. Between the two dates, the closest photo passes about 3 km away, and the largest error we saw in those outlines is 180 m. We asked again on the same day for the raw photos (EDR) and the calibrated ones (CDR): the same 13 have the place inside their outline. We used 12. The other one, M177156531L, is from 28 November 2011, taken together with one that we used.
- **NASA's list of flashes does not narrow it.** Its [443 candidates](https://www3.nasa.gov/sites/default/files/atoms/files/alamo_lunar_impact_observations443.pdf), 2005 to 2020, have 97 between our dates. The closest is number 304, of 29 November 2013, 173 km away, or about 160 km with the [corrected position](https://ntrs.nasa.gov/citations/20150021386). We do not link the two.

## Where it could already be published

| List | What it covers | Could this change be in it? | Is it? |
| --- | --- | --- | --- |
| [222 craters of the camera's team](https://doi.org/10.1038/nature19829), 1 to 16 m | Pairs of photos up to April 2015 | **No.** No photo up to that date shows it | No, closest 289 km |
| [Sokolowska et al. 2025](https://doi.org/10.5281/zenodo.15755155), 77 craters and 7 marks | Impacts before 2016, rebuilt from the list above and two older papers | Hardly, for the same reason | No, closest 289 km |
| [Powell et al. 2026](https://zenodo.org/records/19472800), 21 new craters and 10,590 cold spots | New craters larger than 20 m, the whole mission | **No**, it is too small | No, closest new crater 553 km |
| [Speyerer et al. 2026](https://doi.org/10.3847/PSJ/ae4a06) and [its companion](https://doi.org/10.1029/2026GL123977) | A few new craters, the first paper 18 to 70 m | **No**, too small for the first | No |
| [The 28 pages of the camera's team](https://lroc.im-ldi.com/image_tags/New%20Craters) with the mark "New Craters" | Places chosen to be shown | Yes, if they had chosen it | No |
| NASA's list of flashes | The night side, only in the hours somebody watched | Yes, but most impacts are not seen | No |
| Flashes seen from Spain, [Perseids](https://arxiv.org/abs/1503.05227) and [Geminids](https://arxiv.org/abs/1511.07153) | A few nights of 2012 to 2014 | Yes, only on those nights | No |
| ADS, the full text of papers, by the names of the 12 photos | What ADS holds in full text | Yes | No |

**So this is what "in no list" is worth here: little.** The lists that cover the place either stop before the first photo that shows it, or hold only larger craters. The one that could have it is the team's own list of [more than 600](https://www.hou.usra.edu/meetings/lpsc2026/pdf/1944.pdf), which is not public.

### What we could not read

- The team's list of more than 600 craters. **It is the one that matters.**
- The positions of the flashes seen from Morocco ([Ait Moulay Larbi et al. 2015](https://doi.org/10.1007/s11038-015-9462-1)), a few between 2013 and 2015.
- The papers of Sheward et al. on craters from flashes, and the pages of the camera's team without that mark, which we only searched.

## What makes it fall, one by one

| Rule | Result |
| --- | --- |
| 1. The ring is there in March 2012, within 3 m | **Holds, but close.** The program finds a weak ring 5 m away, 1.06 of the brightness of the ground against 1.34 to 1.39 later. It is the old crater |
| 2. Three later photos, sizes within 25 per cent | Holds: 5 of 5, within 8 per cent |
| 3. Shadow | Holds: dark on the east side with the Sun in the east (2018, 2026) and on the west side with the Sun in the west (2023) |
| 4. Light | Holds: the soil is brighter with a high Sun and with a low Sun from both sides. In each pair the light is close, not the same: the Sun differs by 1, 12 and 22 degrees of height |
| 5. Defect of the photo | Holds: 8 photos from two cameras, in columns from 334 to 3685 |
| 6. Other eyes | Holds: a ring in 5 of 5, and a size 6 per cent from ours. The limits were half and 30 per cent |
| 7. Somebody published it | Not that we could read |

## What could still be wrong

- **It may already be known** to the team of the camera, in the list we cannot read. This is the most likely one.
- **It may not be a crater at all.** Our own rule does not accept it as a hole, for the two reasons at the top.
- **If it is a crater, it may not be a direct hit.** A stone thrown by a larger impact far away makes one too.
- **The size is loose**, for the reason above. The old crater under it also bends the ring.
- **The measurement by other eyes is not fully blind.** Five of the 26 pictures are this place, and its rays look alike. Both measurements use the same five photos, so an error that is in the photos is in both.
