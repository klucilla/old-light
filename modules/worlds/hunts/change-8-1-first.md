# The change at 15.93 S, 73.07 E: the first check

**State on 29 December 2026: not a candidate.** The change is real, but [our own rule for a hole](lro-pairs.md), as written, does not hold here. So its word is `mark`, and it has no file in `claims/`. Everything here was done by an AI. What a person has compared since then is in [change-8-1.md](change-8-1.md).

**Later on the same day** the owner asked for the size, the date and the lists to be checked again, and decided that the word is change: [change-8-1.md](change-8-1.md). That file is newer, and where the two differ it is the one that counts. This one says "hole" for the dark spot. It also read the table of Powell et al. 2026, which this one had not.

## Why the rule does not hold

The rule was written on 27 December, before we saw this place: a hole has a dark side towards the Sun and a bright side away from it, at least 3 pixels wide in all, in the later photo of the pair and in one more later photo, and the earlier photos show flat ground.

| Part of the rule | Here |
| --- | --- |
| In the later photo of the pair | **No.** On 15 July 2016 the Sun is high. There is a dark spot in the middle of bright soil, and the two sides of it are equally bright, 1.47 and 1.49 |
| In one more later photo | Yes. August 2018 shows both sides, 3.2 m wide or 4 pixels. January 2026 and November 2023 show them too, under 3 pixels |
| Flat ground before | **Not with a low Sun.** An old small crater was already there |

We first wrote `crater`, and corrected it on the same day, when we read the rule again. The spot 2-1 of the [second hunt](sharp-pairs.md) was refused for the first of these reasons, so this one is too. Making the rule softer after seeing the photo would not be fair. A new rule may let any two later photos show the hole, but it has to be written first and used on ground that nobody has opened.

## What we see

Between **24 January 2013 and 19 January 2016** a dark spot appeared, with bright rays that reach about 15 m. The dark part is **3 to 4 m wide**, which is 4 to 6 pixels in the four sharpest later photos. Four photos from before show only small old craters there. Eight photos from after show the hole, the rays, or both, with the light coming from four sides.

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

- **It behaves like a hole.** With a low Sun it is dark on the side of the Sun and bright on the other side: from 0.63 to 1.51 in August 2018 and from 0.44 to 1.73 in January 2026. In November 2023, with the Sun on the other side, the shadow changed sides too, from 0.51 to 1.72. The dark part is at least 3 pixels wide in January 2016, July 2016, August 2018 and September 2021.
- **It fell on the edge of an old small crater**, about 6 m wide. That is why the middle is already 0.71 and 0.83 with a low Sun before: it is the edge of the old shadow. The light and dark sides alone do not tell before from after: in 2011 they already went from 0.69 to 1.34. What is new, with the Sun at the same height, is how dark the middle is, 0.44 in 2026 against 0.71 in 2011, and the bright soil around it, 1.13 against 0.98. With a high Sun, when the old crater gives no shadow, the place goes from nothing to a dark hole in a bright splash.
- **No photo between the two dates shows the place.** The archive has others from 2014 and 2015 that come close, and all of them end before it. We compared the outline of every photo in the table of the archive with the place, in any light, and opened the ones that could show it. The outlines are good to a few hundred metres.
- **The position** is the one the archive gives for M1223190979L. Photos of the archive disagree by up to 180 m here, so take it as good to about 200 m.

## The four tests

| Test | Result |
| --- | --- |
| 1. The answer key of the module | The same program found 17 of 22 published craters that no test had opened. The answer key of the module still passes |
| 2. A count from scratch, by a session that has not seen this one | **Not done.** It would only make sense if this could be a candidate |
| 3. Is it already known? | In no list we could read. See below |
| 4. False alarm, measured | In 3,959 km2 with the same cut, 19 leads, and this is the only one that looks like a hole. With a low Sun, less than 0.1 per cent of the ground around is as dark as the hole. Before, at the same place, it was 0.4 per cent from the east and 13 per cent from the west |

**Measured twice,** in two separate runs. Each run downloaded every photo again and read it from the disk itself, not from the memory of Windows. The two outputs are the same, digit by digit, and are in [change-8-1-first.txt](change-8-1-first.txt). `python -m worlds.spot`, about 4 minutes and 200 MB.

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
- The width only means something where the dark part is real: the same measure gives 3 to 7 m in the photos from before.
- The hole is only 4 to 6 pixels wide at best. The rays and the bright soil are much larger than that, and are the stronger proof that something happened.
- It may be the scar of a stone thrown by a larger impact far away, and not a direct hit. We cannot tell them apart.
- The dates rest on two photos. They show the place well, but nothing closer exists.
