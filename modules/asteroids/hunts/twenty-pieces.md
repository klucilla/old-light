# Twenty new pieces of sky, on two nights in a row

Written on 27 December 2026, before any photo of these twenty pieces was downloaded. The date that counts is the one GitHub shows for the
first commit of this file in the pull request. Nothing above "What came out" changes after that.

**The question.** Is there an asteroid in these photos that nobody has on a list? Each photo is too shallow to show it. The sum of a night may not be.
One night is not enough either, as our first candidate taught us, so here every find has to come back the next night, where its own path says it should be.

## Where

The Zwicky Transient Facility pointed at the same fields for about four hours on 9 February 2019 and again on 10 February (universal time), close to the point
opposite to the Sun, where asteroids are brightest, and far from the crowd of the Milky Way. We take the red photos.

Four fields qualify: 467, 519, 570 and 619. By lot (seed 1802), among the squares of the camera with 45 usable photos or more on both nights: one square a field,
and a fifth from any of them.

| Pieces | Field | Square of the camera | Middle (RA, Dec) | Photos on night A | Photos on night B |
| --- | --- | --- | --- | --- | --- |
| 1 to 4 | 467 | CCD 15, quadrant 4 | 143.85, +7.00 | 48 | 56 |
| 5 to 8 | 519 | CCD 10, quadrant 3 | 143.62, +12.29 | 53 | 56 |
| 9 to 12 | 570 | CCD 12, quadrant 1 | 142.55, +20.33 | 51 | 57 |
| 13 to 16 | 619 | CCD 3, quadrant 2 | 142.14, +23.71 | 52 | 57 |
| 17 to 20 | 619 | CCD 5, quadrant 1 | 147.18, +25.60 | 51 | 56 |

A piece is 1,920 by 640 pixels (32 by 11 arcminutes) of night A: three tiles of 640 pixels in a row, from pixel 100 across and pixel 420 up. On night B we search the whole
square, because everything has moved by about a quarter of a degree. The list of the photos is in `hunts/twenty-pieces-photos.csv`.

## How we look

1. The archive's difference photos, with the stars already taken out. What still does not move is taken out too.
   - **No photo counts for more than 4** (in units of its own noise) in one place. A reflection or a satellite cannot make a track alone.
   - **Flawed places go out.** A place that shines above 3 in more than 15% of the photos of the night is a flaw of the picture, usually light around a very bright star. It goes out,
     with 6 pixels around it. The table says how much of each tile was lost.
2. Every path from 18 to 48 pixels an hour to the west and from 28 to the north to 8 to the south, in steps of 0.45. One pixel is 1.01 arcseconds.
3. A track counts with a signal of 7 or more in the whole night and 3 or more in each half of it. These are the limits of our answer key.
4. **Known or not:** a track is a known asteroid when one from SkyBoT or from NASA/JPL (Small-Body Identification) is within 10 arcseconds and 1.5 arcseconds an hour. When SkyBoT gives a
   larger error for its place, we use three times that error, up to 60 arcseconds. We ask both because SkyBoT is behind: in the rehearsal, NASA/JPL knew asteroids that SkyBoT did not.
5. **A pair:** a track of night A and one of night B, neither of them known, that one and the same orbit explains. We take thousands of orbits that fit night A and are typical of the main belt
   (size 1.8 to 4.1 au, eccentricity under 0.4, tilt under 35 degrees). One of them has to pass within 10 arcseconds and 0.8 arcseconds an hour of the track of night B, on each axis, and
   the two brightnesses have to agree within 0.8 magnitude. An asteroid on a stranger orbit does not make a pair here.

A track that shows up on one night only is not a candidate. It stays in the table.

## Controls

- **Photos out of order:** 4 shuffles of every tile, with the same limits. We say how many tracks appear.
- **Chance pairs:** the dots of night B, all slid together by a random step, 20 times. That is how many pairs we expect by accident.
- **Answer key for the pairs:** known asteroids seen on both nights go through the same rule, without the names. At least 80% have to be joined. Under that, "no pairs" means nothing
  and we say so.
- **Answer key for the search:** of the known asteroids brighter than magnitude 21.5, well inside the picture and at a speed we try, at least 90% have to come back on each night.
- **Fakes:** 60 in each square, magnitude 21.5 to 23.3, the same ones on both nights. We say how many come back on both, by brightness.

## What happens to a pair

Decided now, before there is one. The program asks two more questions about **every** pair:

1. **Is it a known asteroid with a poor orbit?** Yes, when one from the lists is off by up to 120 arcseconds on both nights, by the same amount within 15 arcseconds, and moves alike within 0.6
   arcseconds an hour.
2. **Has somebody reported it already?** Yes, when a report in the Minor Planet Center's file of loose reports, within 15 days, is within 30 arcseconds of an orbit that fits the pair, and
   moves alike.

What passes both is **"in no list"**. It is not a candidate yet. The ten with the highest signal, or all of them if they are fewer, go on:

3. a look at the sums of both nights, and at the first and the second half of each. A smudge, a streak or a dot beside a flaw goes out, and we say which;
4. every asteroid of SkyBoT within half a degree whose place is uncertain by more than 20 arcseconds, with its orbit from NASA/JPL.

What survives the four is a **candidate**: a file in `claims/`, never "a discovery". The others stay in the table as "in no list, not checked further". The pieces count as searched either way, also with
zero pairs.

## Who else has looked

We asked ADS on 27 December 2026, before starting: three questions about ZTF, faint asteroids, adding up photos, and these two dates. We read titles and some abstracts, not the papers. Others add up ZTF photos to find
asteroids. Zhai et al. (arXiv:1907.11299) did it on 13 July 2018 and found more than a thousand. Golovich et al. (arXiv:2503.08854) and Geringer-Sameth et al. (arXiv:2509.25428) work on methods for the whole archive.
We did not see a public list for these two nights. Somebody may have found the same dots without publishing them, so "in no list" means only that: in none of the lists we ask.

## The code

`asteroids/pieces.py`, with the limits at the top. The sums run on the graphics card, with the same shader as the site. The large photos of a square are deleted once it is searched.

```powershell
uv run --group build --group gpu python -m asteroids.pieces plan
uv run --group build --group gpu python -m asteroids.pieces run
uv run --group build --group gpu python -m asteroids.pieces report
```

## The rehearsal

The whole path ran first on a square that was not drawn: field 570, CCD 6, quadrant 1, the same two nights. We changed the program while looking at it, so **it counts for nothing** in the
score. What it taught us:

- Light around very bright stars filled three tiles with 6,291, 84,789 and 56,654 false tracks in shuffled photos. The limit of 4 for each photo and the removal of flawed places, in point 1, come from
  there. After them, the 4 shuffles of the whole square give 0 false tracks on night A and 3 on night B.
- **Answer keys:** 15 of 15 known asteroids brighter than 21.5 came back. The rule joined 26 of 26 known asteroids seen on both nights. Fakes back on both nights: 38 of 38 up to magnitude 22.85, and
  16 of 22 from there to 23.3.
- **19 pairs that are not on the lists at first sight,** with none expected by chance. One is 2015 JR35, a known asteroid with a poor orbit. One fits a loose report of Pan-STARRS from the same month
  (P10M7iD), so somebody else saw it too. The other 17 are in no list. We expect a few dozen like these in the twenty pieces.

## What came out

Nothing yet.
