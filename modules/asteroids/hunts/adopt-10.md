# Adopt: do 10 named asteroids show up in old photos?

Written on 27 December 2026, before any photo of these ten asteroids was opened. The date that counts is the one GitHub gave to the
pull request. Nothing above "What came out" changes after that.

**The question.** The owner wants a page where a visitor adopts a near-Earth asteroid and looks for it in a photo older than its first
report. That only works if the asteroids do show up. So: of 10 drawn by lot, how many do?

## Who is in the draw

- Near-Earth asteroids in JPL's database first reported from September 2018 on, with a condition code of 0 to 4 (JPL's scale goes from 0, the best orbit, to 9).
- Out: every name in NASA's Sentry and in ESA's risk list on the day of the draw. Those belong to the people whose job they are.
- Out: names older than the first observation in JPL's orbit, such as Didymos. There, JPL leaves the older reports out, and "before the first
  report" would be wrong.
- That leaves 2,309 asteroids. We put them in random order (seed 1801) and go down the list until 10 have enough photos.

## Which photos count

We read only the archive's list (place, time, depth), never a photo. A photo counts when:

- it was taken at least one day before the first report, and the archive does not mark it as bad;
- the asteroid falls inside the picture, 100 arcseconds or more from the edge of the square;
- JPL's 3 sigma ellipse is at most 3 arcseconds long on that date (half axis), so there is only one place to look;
- the asteroid moves at most 120 arcseconds per hour, so it stays a dot;
- the brightness JPL predicts would give a signal of 2 or more in that single photo.

An asteroid enters with 5 photos or more and a predicted signal of 10 or more in the sum. At most the 60 best photos are used.

## The ten

| Asteroid | Size on the magnitude scale (H) | First report | Photos | Nights | Photos from | Brightness predicted | Signal predicted |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 RR2 | 24.9 | 2020-09-10 | 16 | 7 | 2020-08-23 to 2020-09-06 | 20.9 to 21.8 | 12 |
| 2019 BJ5 | 18.1 | 2019-01-17 | 17 | 9 | 2018-12-13 to 2019-01-11 | 20.7 to 21.6 | 27 |
| 2022 MA1 | 22.5 | 2022-06-05 | 11 | 3 | 2022-05-31 to 2022-06-03 | 21.6 to 21.8 | 11 |
| 2024 TB22 | 19.2 | 2020-11-03 | 32 | 17 | 2020-09-16 to 2020-10-29 | 21.6 to 21.8 | 16 |
| 2019 CE5 | 23.4 | 2019-02-11 | 18 | 11 | 2018-11-10 to 2019-01-11 | 21.2 to 21.5 | 13 |
| 2020 WA5 | 21.8 | 2020-11-25 | 13 | 9 | 2020-10-21 to 2020-11-19 | 20.2 to 21.9 | 23 |
| 2019 PJ | 23.8 | 2019-08-05 | 5 | 4 | 2019-07-26 to 2019-08-01 | 20.3 to 21.2 | 14 |
| 2025 DD1 | 19.3 | 2025-02-18 | 14 | 10 | 2024-12-04 to 2025-01-16 | 19.5 to 21.1 | 23 |
| 2018 RM2 | 21.6 | 2018-09-06 | 36 | 15 | 2018-08-15 to 2018-09-04 | 20.7 to 21.8 | 26 |
| 2021 PR2 | 22.5 | 2021-08-06 | 14 | 8 | 2021-07-07 to 2021-08-02 | 20.1 to 21.4 | 22 |

It took 288 names to fill the ten; 45 of them had at least one photo that counts.

## How we look

1. Squares of 120 arcseconds around the predicted place, from the archive's difference photos (the stars are already taken out).
2. 300 orbits drawn from JPL's own errors, each followed through all the photos with the pull of the planets (JPL Horizons). For each orbit we
   add up the light at its places, giving more weight to the photos where the asteroid should stand out more. The best orbit counts.
3. **An asteroid shows up** when the sum has a signal of 5 or more, and still 4 or more after we take its strongest photo out.

## Controls

- **Empty places:** the same search at 48 places around each asteroid, 15 to 64 arcseconds away: 480 in all. We say how many "show up".
- **Fakes:** at 24 of those places, a fake with exactly the brightness JPL predicts. The share we get back says what we could have seen.
- **Answer key:** 2021 DG1, found in these photos by Li, Geringer-Sameth and Golovich (arXiv 2510.07588), whose place was off by more than half a degree. The same code follows
  the one direction in which its orbit is badly known. Control: the same photos slid at random along that line, 20 times.

## What we will say

- The number, whatever it is: "N of 10 show up", next to the false alarms and the share of fakes recovered.
- JPL's brightness can be off by half a magnitude or more, and an asteroid that turns changes too. One that does not show up may just be fainter.
- These are asteroids that already have a name and an owner of the discovery. Showing up in an older photo is not a discovery of a new asteroid. It makes
  its known history longer. Each one that shows up is checked against the reports kept by the Minor Planet Center before we call it unreported.

## The code

`asteroids/adopt.py` for all of it, with the limits at the top, and `asteroids/exposures.py` for the archive's list. The place, time and expected
brightness of every photo are in `hunts/adopt-10-photos.csv`.

```powershell
uv run --group build python -m asteroids.exposures    # the archive's list, about 25 minutes, no photo
uv run --group build python -m asteroids.adopt choose
uv run --group build python -m asteroids.adopt look
uv run --group build python -m asteroids.adopt key
```

Before this was committed we tried the code on 2020 HO8, which is not one of the ten, in 14 photos taken after its first report. It shows up with
a signal of 10.2, where 9.3 was predicted, and the 48 empty places stay below 2. The answer key was already running on 2021 DG1. The photos of the ten
were not opened.

## What came out

**Changed on 27 December 2026, after the rule was public.** The limits, the photos drawn, the count and the controls are the same.

- A cut counts only when more than half of its pixels hold a measurement. In a second try outside the ten (2019 EM1) some cuts were empty, and one
  of them spoiled the whole sum. When this changed, one of the ten had already printed its result: 2020 RR2, with a signal of 9.33. It runs again.
- The archive was refusing requests (error 503), so the program now waits and tries again, and keeps each finished asteroid.
- Written before the other nine: an asteroid that loses photos this way stays in the ten, even with fewer than 5 left. We judge it with the photos it has and
  give their number.

The result is still running.
