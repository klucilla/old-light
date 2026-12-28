# The plan for a second night

Written on 27 December 2026, before any photo of 19 December 2019 was downloaded. The date that counts is the one GitHub gave to the
pull request, not the one inside the commit. Nothing below changes after that. What we find goes under "What came out", at the end.

**The question.** `claims/asteroids-20200114.yaml` is a dot seen on one night, 14 January 2020. Is it there on another night?

## Which night

We listed the archive's photos along the path of the dot, from 20 days before to 25 days after, reading only the list: dates, depth and quality marks.

| Night | Photos on the path | Depth of one photo (magnitude) | Verdict |
| --- | --- | --- | --- |
| 17 December 2019 | about 35 | 19.2 | too shallow |
| 18 December 2019 | about 50 | 19.7 | too shallow for a search |
| **19 December 2019** | **60 in 4.24 hours** | **20.7** | **the one we search** |
| 22 December 2019 | about 33 | 17 | clouds |
| 3 January 2020 | 144 | 18.6, all marked bad | clouds |
| 14 January 2020 | 144 in 2.95 hours | 20.5 | the night of the dot |
| after 14 January 2020 | 1 or 2 a night | 21 at best | too few to add up |

## Where the dot may be

One night gives a place and a speed, but not a distance. So `asteroids/orbit.py` tries every distance, keeps the orbits an asteroid can
have, and follows each one back 26 days.

- **What goes in:** RA 95.17905, Dec +22.32150, 28.08 arcseconds per hour west and 0.74 north, at JD 2458862.791921, with errors of 0.5
  arcseconds and 0.3 arcseconds per hour. These errors come from measuring the eight known asteroids of that night the same way: they
  landed within 0.5 arcseconds and 0.4 arcseconds per hour of where NASA/JPL puts them.
- **What we assume:** a main belt orbit. Size 1.8 to 4.1 au, eccentricity below 0.4, tilt below 35 degrees, never closer to the Sun than
  1.5 au. Only the Sun pulls. If the dot is something else, this plan misses it.
- **What comes out:** 308,283 orbits. In the middle of the night they are at RA 100.36 to 102.12, Dec +21.89 to +22.37, moving 25.1 to
  41.6 arcseconds per hour west and -0.2 to 2.9 north. They are 0.45 magnitudes brighter to 0.36 fainter than on 14 January.
- **Test of the forecast:** started from NASA/JPL's January places, the orbits of 2014 OW52, 2015 BX73 and 2013 JB82 pass within 10
  arcseconds and 0.15 arcseconds per hour of NASA/JPL's December places.
- **Test of the whole rule below:** started from our own January measurements of the eight known asteroids, the rule accepts NASA/JPL's
  December place and speed for 8 of 8. The errors above were set with the same eight, so this is a check, not a proof.

## What we search

- **Photos:** ZTF field 564, r band, 60 exposures of 30 seconds, difference photos of CCD 16 quadrant 1 and CCD 15 quadrant 2.
- **Area:** RA 100.335 to 101.745, Dec +21.86 to +22.36. **66.6% of the orbits** stay inside from the first photo to the last. Most of the
  rest fall in the gap between the two chips, at RA 100.68 to 100.81. A few go east of RA 101.74, where we do not look.
- **Speeds:** 22 to 45 pixels per hour west and -15 to 15 south (one pixel is 1.0125 arcseconds), in steps of 0.49. That is much wider
  than we need, so that the known asteroids of the area can be found too. The controls use 24 to 42 west and -3.6 to 0.6 south.
- **Limits:** the same as on 14 January. Signal 7 in the whole night and 3 in each half.
- **Expected signal:** about 12. In 60 of the 144 January photos, picked at random, this same code finds the dot with 9.6, and these photos are 0.2 magnitudes deeper.

## When a dot counts as ours

All of these together:

1. One single orbit of the family gives its place within 30 arcseconds and its speed within 0.5 arcseconds per hour, in each direction.
2. Its magnitude is between 21.7 and 23.3. It was about 22.5.
3. It is not a known asteroid.

**Chance of a wrong match.** None of the 42 known asteroids of the area with a good orbit would pass. An asteroid with the speed of a real
one, put at a random place, passes 1.4% of the time. We will say how many unknown dots the search finds, so anyone can multiply.

## Controls

- **Gate:** at least 90% of the known asteroids brighter than magnitude 22 that cross the area are found. If not, the search says nothing.
- **Planted:** 40 fakes on random orbits of the family, half at magnitude 22.5 and half at 23.0. The share we get back is our real reach.
- **False alarms:** ten shuffles of the times, and the photos in negative.

## What we will say

- **One dot passes:** "seen on a second night". It is still a candidate, and the claim gets both measurements. Next we look at that exact
  spot on 18 December, where a signal near 5 is expected, and report whatever is there.
- **None passes:** "not found on 19 December 2019", with the share of orbits covered times the share of fakes recovered. That does not
  show the dot is false.
- **More than one passes:** we list them all and say we cannot tell.

Everything is fixed at the top of `asteroids/second_night.py`, with the seed of the random numbers.

```powershell
uv run --group build python -m asteroids.second_night plan     # the numbers above, without any photo
uv run --group build python -m asteroids.second_night fetch
uv run --group build python -m asteroids.second_night search
```

## What came out

**We cannot tell.** On 27 December 2026 the search ended with two dots that pass the rule, and the rule says what to say then.

| | First | Second |
| --- | --- | --- |
| Place at JD 2458836.820909 | RA 100.8615, Dec +22.1389 | RA 100.6505, Dec +22.1351 |
| Motion, arcseconds an hour | 30.16 west, 1.24 north | 29.65 west, 1.27 north |
| Magnitude | 22.8 | 23.0 |
| Signal in the night, and in each half | 12.8 (9.9 and 8.0) | 12.8 (4.2 and 12.1) |
| Where it is | edge of CCD 15, a noisy place | beside a very bright star, a ruined place |

**The search itself worked.** It found 26 of the 27 known asteroids brighter than 22 that cross the area (96%, the gate was 90%; Kayor was missed), all 20 fakes at magnitude 22.5 and
19 of 20 at 23.0. (One at 22.5 sits on the border of two squares, and the program printed it twice, as 21 of 21.)

**Part of the area is ruined, and the controls say so.** Very bright stars leave light in six of the 21 squares. Everything that passes the rule:

| | Real photos | Ten shuffles | Negative |
| --- | --- | --- | --- |
| 12 clean squares | 0 | 1 (10.8) | 0 |
| The square of the first dot | 1 (12.8) | 3 (highest 7.1) | 5 (highest 8.5) |
| Its two neighbours, on the same edge | 0 | 15 (highest 10.6) | 3 (highest 8.7) |
| 6 ruined squares | 1 (12.8) | 3,343 (highest 29.0) | 1 (7.4) |

Shuffled tracks were not measured, so their brightness was not asked: these are upper limits. In all, 13,302 tracks, 147,155 false ones in the ten shuffles and 14,549 in the negative, nearly
all of them in the ruined squares.

**A real asteroid can also pass by accident.** In the 12 clean squares, 22 dots that are not on SkyBoT's list have a magnitude between 21.7 and 23.3. With the 1.4% written above, that alone gives 0.3 wrong matches.

**What we think, after the fact and outside the rule.** The first dot looks like an asteroid: the signal is in all six parts of the night (3.0, 5.4, 5.6, 4.4, 3.7 and 3.6) and in no single photo
above 3.6. The second sits where thousands of false tracks are. One orbit fits the first dot and the one of January. But an asteroid is not yet *our* asteroid, so we made a harder test on another
night, in `hunts/third-night.md`. It did not find it.

**What changed while it ran.** The search ran out of memory in a noisy square, so it went on with two processes instead of four. Later we wrote a faster way of grouping neighbouring hits, which gives
the same tracks. No limit changed. We read the first 15 squares, and wrote the rule of the third night, before the last six were done.

The tracks of the 15 squares that are not ruined, the known asteroids and the two dots are in `hunts/second-night-tracks.csv`.
