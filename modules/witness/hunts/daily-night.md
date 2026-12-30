# Every day: the ZTF night that opened, and the supernovas that ZTF noticed only later

Rule written on 29 December 2026, before the collector opened the first photo. It runs by itself, on GitHub, once a day. The program is `witness/daily.py`.

ZTF opens each photo to the public 60 days after it was taken. By then we know which stars exploded in the meantime. **Was one of them already in a photo of the night that opened today?**

This search is only a source of leads. What it finds is called "automatic lead, not checked yet", and nothing more. It never writes in `claims/` and never counts on the scoreboard.

## What it looks at

- **The night:** the newest one that is open from the first photo to the last. Each night is searched once. If the dome stayed shut, or that night was already searched, it takes the newest of the last 7 nights that is still to be searched. If there is none, there is nothing new, and the collector says so (the 7 nights were added on 29 December, after the first real night turned out to be a shut one, and before any lead). A night only counts as shut when ZTF also sent no alert. A night that IRSA does not give today is not searched and not marked. It gets another chance only on a day when every newer night is shut, silent or already searched, and only for 7 nights. Since 30 December 2026, what stays behind goes to [the queue](#the-queue-what-stayed-behind-comes-back)
- **The supernovas:** those of the [Bright Transient Survey](https://sites.astro.caltech.edu/ztf/bts/bts.php) with a peak from that night on, whose place is in a photo of that night, and whose first ZTF alert came after the last photo of that night, by 30 days at most. The first alert is the `firstmjd` of ALeRCE
- **The photos:** every public one of that night with the place in it, at most 6 for each supernova and 60 for the day. Supernovas with the earliest first alert go first. What is left out is counted and said, and goes to the queue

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

Zero in 2,937 means less than 1 in 980, at 95%. With about 20 places a night, that is one false lead in 49 days at the worst, or 0.6 a month. With the queue there are more places, and the new account is [below](#the-false-alarm-with-more-places).

The 15 are nights of 12 supernovas, all of them already "seen" in hunts 1 and 3. So the rule finds what it has to find. It misses the weak ones: SN 2024jz does not pass, and neither does SN 2023ywa. That is the price of a rule that nobody watches.

**One change, still before the first photo.** The first version of this file did not ask for a zero level in the filter of each photo. A test with invented photos showed that a place which is bright every night could pass in the other filter. Now it cannot. The false alarm was already 0 and stays 0, and the nights that pass went from 19 to 15. Choosing the photos of the year before one filter at a time was also measured: it gave 1 false alarm, so it is not used.

These photos were already known to us, so this is a measurement of a rule that was already fixed, with the cut of the other hunts, and not a choice of a new cut.

## The queue: what stayed behind comes back

Written on 30 December 2026, by order of the owner, before any photo of the queue was asked for. The program is `witness/search.py`. It runs in the separate job of [docs/daily-search.md](../../../docs/daily-search.md), after the collector, and only reads the tables of the collector.

On the night of 28 October, 34 places had no room and 3 got no answer, and the rule above never went back to them. From now on, **each of these places comes back until it is looked at, or until a reason is written.** A place here is one supernova on one night.

**What enters:**

1. The places that the collector wrote down as `not searched`
2. The places that it wrote down as `no answer`
3. The whole nights that left its window of 7 nights without being searched and without being shut. Without this, a night that IRSA gives late would be lost in silence. The first one that counts is 24 October 2026, the oldest night that the collector could have taken on its first day. A night enters only when the collector can no longer take it, on any hour of that day, so the two never search the same night

A place that was already looked at never comes back, whatever the answer was: `not there`, `unclear` or `no usable photo`. A second chance at the same cut would be another rule.

**The order**, which depends on nothing measured: first the places with fewer days without an answer (the day of the collector counts). Then the ones that entered the queue first. Then the oldest night. Then the earliest first alert. So the 34 of 28 October are the first, and then the 3.

**The measurement is the one above,** the same function of the program, with the same cut of 5.0, the same steps and the same limit of 6 photos for a place. Three things are different, and none of them is about what passes:

- **At most 80 places a day**, and no new place after 105 minutes. At 115 the program stops where it is and keeps what it has: a place in the middle was not looked at, and stays in the queue. The false alarm below is the reason of the 80
- **More patience:** up to 90 seconds for each file, three times. The collector waits 30, twice, and that is how the 3 got no answer
- When three places in a row of one night get no answer, the night is left for another day, and every place of it that was still waiting counts one day without an answer. The same goes for a night whose lists do not answer. When that happens with three nights, something is down, and the day ends there

**What closes a place for good:**

- It was looked at: `not there`, `unclear` or `lead`
- No photo of that night can be used there, or IRSA says that those photos do not exist
- The first alert came more than 30 days after the night
- On two different days, the lists no longer give it as a supernova that ZTF photographed on that night and noticed only later. One day is not enough, because a list can come incomplete

**What closes a whole night:** it has no photo and ZTF sent no alert, so the dome was shut. Or, on two different days, no supernova was noticed after it. Or it was opened: then each of its places follows the rules above.

**No answer never closes anything.** After 10 days without an answer, a place is asked only once a week, and its line says so: how many days, and since when. It stays in the queue, and it is counted there.

**The list of supernovas is not made again.** The Bright Transient Survey still grows after a night was searched, when a star gets its class late. The queue looks only at the names that were written down on the day of the night, and for a whole night, at the names on the day when it is opened. If the list were made again, no night would ever end, and the number of places, which is what the false alarm depends on, would have no limit. So a supernova that got its class more than two months after the night is not searched here. This is a limit of the search, and not an answer about that star.

**Leads:** a day ends at the fifth lead. The places after it stay in the queue for the next day, so there is never a sixth one to lose. Five in one day would be strange, and the last line of the program says it, so that somebody looks at the program too. The same star is not a lead twice: if it was already one on another night, in the collector or here, the place is closed with that written in its line, and whoever checks the first lead looks at both nights. The collector does not read the memory of the queue. So a star that was first a lead here can still be a lead of the collector, with the name of another night.

**A day in which nothing answers** also counts: zero places looked at, and how many stayed without an answer. It is not tried again until the next day, to leave IRSA alone.

**It does not touch** the story of the day, `claims/` or the scoreboard.

## What came out of the proof of the queue, on 30 December 2026

After the commit of this rule, the program ran on the 37 places of 28 October, on the computer of the project, with one connection. It took 4 minutes and 41 seconds. All 37 got an answer, also the 3 that had none the day before: 32 `not there`, 3 `unclear`, 2 with no usable photo, and no lead. Nothing in the rule changed after it. This run only shows that the queue works. The robot has a memory of its own, starts from zero, and its numbers are the ones that count.

## The false alarm with more places

The cut does not change, so the measured number is the same: 0 in 2,937 nights of one place, or less than 1 in 980 at 95%. What changes is how many places are looked at in a day. The estimate of 0.6 a month was for 20.

| | Places | False leads, at the worst |
| --- | ---: | ---: |
| The 37 of 28 October, once | 37 | 0.04 |
| Every place of every night, if all nights were as full as 28 October (46 places within 30 days) | 1,380 a month | 1.4 a month |
| The most that the two can look at in one day: 80 here, and 60 in the collector | 140 a day | 1 a week |
| After one year of full nights, added up | 16,800 | 17 |

The limit of the project is one a week, and it holds even on the fullest days. The night of 29 October, with 54 photos, had only 16 places, so the real number is lower. "At the worst" is the 95% limit. What we measured is zero.

The same star is looked at on many nights. If something is wrong at one place, it can be wrong on all of them, so these places are not independent. That is one more reason for not counting the same star twice.

## What happens with a lead

- The story of the day is about it, with the label `lead`
- The numbers go to `leads.json`, in the folder of the state of this collector, in the branch `daily`
- It also goes to `search.json`, for the daily search of the robot, with the name of the night and of the star. The same star is never a lead twice
- `--again <lead>` is the first step of the check: the list, the night, the photos and the year before are asked again, and the same rule is applied. No number of the first time is used
- Someone from the project then checks it by the rule of hunt 3: a second measurement, from the disk, the TNS, the papers, the other lists. Only that can make it a candidate, in a file of `claims/`

**Out of the stories by decision of the owner:** SN 2024jz, until the photometry service of ZTF confirms it. Its name is in the code, in `KEEP_OUT`.

## The story when there is no lead

A known supernova, told as a story and not as a search: the place on the night that opened today, with no star, then the star at its strongest, then the newest photo. The two last ones come from the public alerts, through ALeRCE. The same supernova is never told twice. Of the three brightest with good photos, it tells the one that is best to look at. A first photo that shows mostly noise is refused. This choice changes only the story, and never what was measured.
