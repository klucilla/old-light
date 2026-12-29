# A new hole on the Moon at 15.93 S, 73.07 E

**State on 29 December 2026: not a candidate yet.** It passes three of the four tests of the project. The one left is a count made from scratch by a session that has not seen this one. Until then it has no file in `claims/`. Everything here was done by an AI, and no person has checked it.

## What we see

Between **24 January 2013 and 19 January 2016** a small crater appeared, with bright rays that reach about 15 m. The dark part of the hole is **3 to 4 m wide**, which is 4 to 6 pixels in the four sharpest later photos. Four photos from before show only small old craters there. Eight photos from after show the hole, the rays, or both, with the light coming from four sides.

It came from [the tests of the daily search](daily-pairs.md), which is not turned on. It is lead 8-1 of the extra strips, pair M185404625R and M1223190979L.

| Light | Photo | Day | Middle of the hole | Soil 3 to 6 m away |
| --- | --- | --- | --- | --- |
| High Sun, from the west | M185404625R | 3 Mar 2012 | 1.00 | 1.04 |
| | M1207882665R | **19 Jan 2016** | 1.07 | **1.34** |
| | M1223190979L | **15 Jul 2016** | 1.09 | **1.33** |
| | M1386527935L | **17 Sep 2021** | 1.04 | **1.31** |
| Low Sun, from the east | M177156531R | 28 Nov 2011 | 0.71 | 0.98 |
| | M1107803953L | 17 Nov 2012 | 0.83 | 0.99 |
| | M1289046522L | **16 Aug 2018** | **0.63** | **1.17** |
| | M1523660034R | **21 Jan 2026** | **0.44** | **1.13** |
| Low Sun, from the west | M1113687364L | 24 Jan 2013 | 0.95 | 1.03 |
| | M1455743028L | **27 Nov 2023** | **0.51** | **1.13** |

1.00 is the usual brightness of the ground 20 to 35 m away. In bold, the photos with the hole. Two more later photos, of 4 February 2017 and 26 April 2026, show the same hole and rays, with the light from the northeast and the north. We only looked at those two.

- **It is a hole by the rule of the first hunt:** dark on the side of the Sun and bright on the other side, at least 3 pixels wide, in more than one later photo. In August 2018 it goes from 0.60 to 1.51 along the light, and in January 2026 from 0.40 to 1.73. In November 2023, with the Sun on the other side, it goes from 0.46 to 1.72, so the shadow changed sides with the light. The width of 3 pixels holds in four later photos: January 2016, July 2016, August 2018 and September 2021.
- **One part of that rule does not hold as written:** it asks for flat ground before. With a high Sun the ground was flat. With a low Sun it was not, because of the old crater of the next line.
- **It fell on the edge of an old small crater**, about 6 m wide. That is why the middle is already 0.71 and 0.83 with a low Sun before: it is the edge of the old shadow. What is new there is the bright soil with rays, and a round hole with a much darker shadow. With a high Sun, when the old crater gives no shadow, the place goes from nothing to a dark hole in a bright splash.
- **No photo between the two dates shows the place.** The archive has others from 2014 and 2015 that come close, and all of them end before it. We compared the outline of every photo in the table of the archive with the place, in any light, and opened the ones that could show it. The outlines are good to a few hundred metres.
- **The position** is the one the archive gives for M1223190979L. Photos of the archive disagree by up to 180 m here, so take it as good to about 200 m.

## The four tests

| Test | Result |
| --- | --- |
| 1. The answer key of the module | The same program found 17 of 22 published craters that no test had opened. The answer key of the module still passes |
| 2. A count from scratch, by a session that has not seen this one | **Not done** |
| 3. Is it already known? | In no list we could read. See below |
| 4. False alarm, measured | In 3,959 km2 with the same cut, 19 leads, and this is the only one with a hole. In the last photos with a low Sun, none of the ground around is as dark as the hole (less than 0.1 per cent) |

**Measured twice,** in two separate runs. Each run downloaded every photo again and read it from the disk itself, not from the memory of Windows. The two outputs are the same, digit by digit. `python -m worlds.new_crater`, about 4 minutes and 200 MB.

## Is it already known?

| Where we looked | Closest |
| --- | --- |
| [Public list of the camera's team](https://data.lroc.im-ldi.com/lroc/view_rdr/SHAPEFILE_GLOBAL_NEW_CRATERS), 222 craters, photos up to April 2015 | 289 km |
| [Sokolowska et al. 2025](https://doi.org/10.5281/zenodo.15755155), 77 craters, 7 splotches, and 26 craters they did not find | 289 km |
| New craters named in [Speyerer et al. 2026](https://doi.org/10.3847/PSJ/ae4a06) and [its companion](https://doi.org/10.1029/2026GL123977) | None here |
| [Flashes of impacts seen by NASA](https://ntrs.nasa.gov/citations/20150021386), 2005 to January 2014 | None within its error |
| ADS, the names of 11 of the 12 photos (not M1455743028L), and new craters by the regions around | No paper |
| Corrections, in Crossref, of [Speyerer et al. 2016](https://doi.org/10.1038/nature19829), the two papers of 2026 above and [Powell et al. 2026](https://doi.org/10.1126/sciadv.aeh9568) | None |

**The team of the camera may well know it.** In 2026 it wrote that it has [more than 600 new craters](https://www.hou.usra.edu/meetings/lpsc2026/pdf/1944.pdf), and only 222 are public. The two photos of our pair have the same light, which is what the team looks for. So, if it ever becomes a candidate, the honest sentence is "in no public list".

### What was not read

- The team's own list of more than 600.
- Table S1 of [Powell et al. 2026](https://doi.org/10.1126/sciadv.aeh9568), the 21 new craters larger than 20 m. This one is about five times smaller.
- The papers of Sheward et al. on craters from flashes ([2022](https://ui.adsabs.harvard.edu/abs/2022MNRAS.514.4320S), [2024](https://ui.adsabs.harvard.edu/abs/2024EPSC...17..782S)), and the lists of flashes after January 2014.
- Corrections of the list of Sokolowska et al.: Crossref does not hold it.
- The posts of the camera's team, one by one. We only searched them.

## How it could be wrong

- The old crater next to it makes the numbers of the low Sun harder to read. The photos with a high Sun do not have this problem.
- The program measures where we told it to: we picked the place of the hole by eye, one for each light, after seeing the photos. We also changed how the width is measured after the first two runs, because the first way gave zero with a high Sun. The brightness did not change.
- The hole is only 4 to 6 pixels wide at best. The rays and the bright soil are much larger than that, and are the stronger proof that something happened.
- It may be the scar of a stone thrown by a larger impact far away, and not a direct hit. We cannot tell them apart.
- The dates rest on two photos. They show the place well, but nothing closer exists.
