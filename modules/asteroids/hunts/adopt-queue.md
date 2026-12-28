# Adopt: how many asteroids could a visitor adopt?

Written on 27 December 2026. The owner asked for this count after all 10 of `hunts/adopt-10.md` showed up. **It reads only lists. No photo is opened,** because the first to look should be the visitor.

## The rule

The one of `hunts/adopt-10.md`, with nothing changed: first reported from September 2018 on, orbit code 0 to 4, in no risk list of NASA or ESA, 5 photos or more from before the first report, and a predicted signal of 10 or
more in the sum.

1. **Near-Earth asteroids:** all of the 2,309 in that draw, not a sample.
2. **Main belt, only if the first count gives fewer than 100:** 500 drawn by lot (seed 1803) from the 41,348 that meet the same conditions. The share that fits, times 41,348, says how many there are. We give the range too.
   This point was written while the first count was running, at 69 fits in 1,500, and before any asteroid of the main belt was asked.

"Fits" is a forecast from the orbit and the brightness of NASA/JPL. It does not say that the asteroid shows up. In `hunts/adopt-10.md`, 10 of 10 did.

## What came out

**103 of the 2,309 near-Earth asteroids fit the rule.** 397 have at least one photo that counts. The ten of `hunts/adopt-10.md` are among the 103, as they should be. We have looked at those ten, so **93 are left for visitors**.
They have 5 to 60 photos each, 18 in the middle, and a predicted signal of 10 to 56.

**Main belt.** By point 2 this count is not needed, because 103 is not fewer than 100. We decided to do it anyway after seeing that only 93 are left, and nothing else in the rule changed.
Of 500 drawn by lot from a list of 41,348, **42 fit the rule**, or 8.4%. For the whole list that means about 3,500, with a 95% range of 2,600 to 4,600. This part is an estimate from the draw, not a count.

The whole table, also with the asteroids that do not fit, is in `hunts/adopt-queue.csv`.

## How the queue is packed, without anybody looking

Written on 28 December 2026, before any photo of the 93, or of the 42 of the main belt, was downloaded. The owner asked for the real queue, and that the first to look be the visitor.

**Who enters.** The 93, in one group. The 42 of the main belt go in a second group of the same file. The page shows them only when all 93 have five answers. An asteroid that is in a risk list of NASA or ESA on the day of packing stays out.

**Who comes first.** On 28 December 2026, with the packing already running and no picture opened, the owner asked for these 13 in front, in this order: 2021 RJ2, 2019 OA5, 2018 VN3, 2020 DM4, 2021 CN4, 2018 XC2, 2024 MR,
2025 MA90, 2024 PJ2, 2018 XT2, 2020 NA, 2019 JL3 and 2026 BX4. They are the ones among the 93 with a forecast of 5 or more for the signal of an average photo and an orbit code of 3 or 4, so an older photo is more likely to be of use to the
official list. The choice used only the lists. The page offers its three rocks from these 13 while any of them has fewer than five answers. A visitor who has already answered all the 13 that are open goes on to the others.

**Which photos.** The ones the rule above allows. A photo is left out when:

- the archive has no such photo, or more than half of the square has no measurement;
- the middle of the square is a hole, because then it says nothing about the asteroid;
- its noise, measured outside a circle of 10 arcseconds around the place, is not between 0.6 and 1.5 times the noise the program gives it.

**When an asteroid cannot be packed.** With fewer than 5 photos left it stays out of the queue. We say which ones and why, and put no other in their place.

**What the program checks, with no picture opened:** the number of photos, the size of the file (under 1.5 MB), that every value is valid, the share of the square that was measured, the noise of each photo, and the noise of the sum outside
the circle (between 0.6 and 1.5). The table is `hunts/adopt-packed.csv`.

**What nobody looks at:** no capture, no sum and no number that says how bright the circle is. The program prints none, and leaves the circle out of every number it gives. The photos of the queue were not used to adjust anything. The program was tried only on the ten
already looked at.

## What was packed

28 December 2026. **89 of the 93** near Earth and **42 of the 42** of the main belt are in the queue, and the 13 in front are all there, in the order asked. With five answers each, that is 445 answers for the first group and 210 for the second.

**Four stayed out.** Nobody was put in their place.

| asteroid | photos asked | photos left | why |
| --- | --- | --- | --- |
| 2024 BR4 | 6 | 4 | the archive has no usable square for 2 of the photos, and fewer than 5 were left |
| 2021 GU4 | 53 | 46 | the noise of the sum, outside the circle, is 2.18, and our limit is 1.5 |
| 2019 OD | 60 | 59 | the same: 2.56 |
| 2024 NN3 | 60 | 60 | the same: 2.23 |

The rule above gave the limits for the noise of the sum, but did not say in so many words that a sum outside them leaves the queue. We took it that way, and only after seeing these three names. All the photos of 2019 OD and 2024 NN3 are from a single night,
so what the archive leaves of the stars probably adds up too. We did not check that in the pictures.

**What the program checked, with no picture opened:** 131 files of 46 to 551 kilobytes, 5 to 60 photos each, 29 MB in all with the example. Every value is valid, every photo is older than the first report, and the middle of every square was measured. The noise of the
sums, outside the circle, goes from 0.83 to 1.43. Of the 3,467 photos asked, 3,238 went in: 209 had no usable square and 20 had a hole in the middle. The number of photos was the same as in `hunts/adopt-queue.csv` for all. On the day of packing none was in the risk
lists of NASA or ESA.

**What nobody looked at:** the circle of any of them. There is no capture, no sum and no number about it, and we do not know if any has a dot.

The table is `hunts/adopt-packed.csv`.
