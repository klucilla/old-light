# Hunt 2: supernovae on a plate before anybody noticed

**The rule. Written on 27 December 2026, before opening any plate.** What had been seen until then: the list of supernovae, the dates and depths of the plates, the first published measurements of eight of the supernovae (1895B, 1937C, 1939A, 1939B, 1939C, 1940B, 1941A, 1950B), and four rows of the Asiago catalogue. No picture.

## Where we look

The list of the [Central Bureau for Astronomical Telegrams](https://www.cbat.eps.harvard.edu/lists/Supernovae.html): supernovae found until 1989, at magnitude 15 or brighter. It may be linked but not copied, so the repository holds only our own results.

A supernova enters if a scanned and measured plate of Harvard covers its place in the 30 days before the date in the list, and if the plate reaches at least the magnitude in the list.

| | Supernovae | Plate in 30 days | in 10 days | in 3 days |
| --- | --- | --- | --- | --- |
| All with a day in the list | 199 | 75 | 45 | 22 |
| Same, plate half a magnitude deeper than the supernova | 199 | 60 | 35 | 19 |
| Same, and the galaxy has a name in the list | 181 | 58 | 34 | 19 |
| The owner's count | 180 | 57 | 34 | 18 |

Our count does not match the owner's. The second and third lines came from trying other ways to count until one came close, so they explain the difference but do not prove it. We look at the first line, in this order: 3 days, 10 days, 30 days. The first report covers the 22 of 3 days. Every plate of the window that is deep enough is opened, not only the best one.

A discovery date far from its circular can mean that the supernova was found later, on old plates. If those were the plates of Harvard, the plates of the window are the discovery itself. From the list alone, before looking:

- **Found at Harvard, or on its plates, as far as the list tells:** 1895B (Fleming), 1934A (Boyd), 1935C (Boyce), and 1945B (Liller, in a circular of 1990). These can only be known, never a find.
- **Circular much later than the date, by others:** 1985S (Keel). To read before anything else.

Place: the position in the [Asiago catalogue](https://cdsarc.cds.unistra.fr/viz-bin/cat/B/sn) if there is one, else the galaxy in that catalogue plus the offset. We search within 8 arcseconds of an exact position and 15 of the others.

## What counts as an image of the supernova

`stars/before.py` compares the plate with up to 5 older or newer plates of the same camera: more than a year before the date in the list or more than 3 years after it, not shallower by more than 0.3 magnitude, the nearest depth first. If the camera has fewer than 2, a camera of similar scale is used and we say so.

0. **The plate is tied to the sky.** The archive warns that a cutout can be off by hundreds of pixels. At least 6 stars of the APASS catalogue must fall on images of the plate, within 6 arcseconds (median), after one move of up to 86 arcseconds. The place of the supernova moves with them. If not, the plate is "not tested".
1. **The field fits.** At least 6 stars fall on each other within 6 arcseconds, on at least 2 of the old plates. If not, "not tested".
2. **Something new is there.** The median difference reaches 5 times the noise at that level of brightness, at the place of the supernova.
3. **It is rare on that plate.** At most 1% of 400 other places of the same plate reach the same difference.
4. **It is rare at that place.** It is higher than all the plates of the same camera, up to 10 of them, taken from 1 to 15 years before. This is what separates a supernova from a badly subtracted galaxy.
5. **The eye agrees.** The picture shows an image like that of a star, not a scratch, dust, the edge of the plate or a double exposure. Every plate that passes 2 is looked at, also the ones that fail 3 or 4.

A second plate of the window that also passes makes it **strong**. One alone is **weak**.

**Can we see this supernova at all?** For each one, the same test runs on up to 5 plates from the 120 days after the date in the list, with the same depth rule. If at least one passes, the place is right and the method works there. If none passes, or there is none:

- plates of the window without an image are "not tested", never "it was not there yet"
- an image in the window stays **undecided**, unless the position is exact and two plates show it

**What a "nothing there" means.** The depth in the archive is for clean sky, not for the middle of a galaxy. So we plant real stars of the same plate, with known magnitude, at the place of the supernova, and give the faintest magnitude that still passes. No planted star, no limit.

## What counts as a find

An image that passes, taken before the day in the list, **that no source we could read mentions**. The date in the list is not always the first record: sometimes the discoverer had older plates, and sometimes the list gives the date of the first plate and not of the notice. So, for each supernova with an image, before the word "candidate":

- the discovery circular and the ones after it (IAUC, Harvard Announcement Cards, Harvard Bulletin)
- the measurements collected in the [Open Supernova Catalog](https://github.com/astrocatalogs/supernovae), and the sources it names
- the papers on that supernova, by ADS
- the known searches of Harvard plates for supernovae

If any of them has an equal or earlier image, or says that this plate was looked at, it is **known**, with the credit. What could not be read goes to "What was not read". A candidate also needs that list to be short enough to be honest: if the discovery circular could not be read, the supernova stays **undecided**.

## The answer key

SN 1895B, found by Williamina Fleming on these same plates. The method must see it on b13965, b14018 and b14072 (8, 10 and 11 July 1895), and must not see it on b13482 and b13524 (2 and 4 June), b13298 and b13234 (12 and 10 May), i12756 (2 May) and i12577 (4 April). Plate i12972, of 15 June, has no measured depth and stays outside the key: a published atlas has a value of 11.07 around that day, and we have not read if it is a measurement or a limit. The picture must also show the supernova to the east and north of the middle of the galaxy. If it fails, we fix the method on this supernova only, write here what changed, and only then open the others.

## The false alarm

With the same limits:

- **Neighbours:** 400 places without a supernova on each plate.
- **Before:** the same place on plates taken from 1 to 15 years earlier, when there was no supernova. Each takes its turn as if it were the plate of the window.

We report how often both pass. A third check is the size of the hunt itself: an image on a plate from more than a month before the discovery would be as strange as one on an old plate, because these explosions rise in 2 to 3 weeks.

## Changes after the first commit

**On the answer key only, before opening any other supernova.** The first version saw SN 1895B on the three plates of July (39, 60 and 50 times the noise) and nothing on 2 and 4 June. But it also passed on b13298 (12 May 1895) and b11199 (1894), where the pictures show only the rim of the galaxy, a little wider on that plate. And in the middle of the galaxy the noise is so high that the test is blind. So:

- **A peak, not a slope.** The highest point must be a true peak, not the side of something outside the circle.
- **A second way to pass, "grew".** The difference is measured in units of a star with the magnitude of the list, using the stars of the same plate. The place must be higher than on every older plate of the same place, by at least 5 times their usual scatter. It needs at least 5 older plates.
- The first way is now called "new". A plate passes by either. Both have their false alarm measured on the older plates, each judged against the others.

After the change: 3 of 3 plates of July pass, 0 of the 4 earlier plates that could be tested, 0 of 8 older ones. i12756 and i12577 are too shallow to be tied to the catalogue, so they were not tested. This is the version used for all the others.
