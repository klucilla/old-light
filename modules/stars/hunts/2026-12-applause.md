# The same stars on the plates of other observatories: APPLAUSE

**Result, 2 January 2027: the source stays off.** The answer key had too few stars to say anything, so the search was never tested. See [the result](#result).

Written on 30 December 2026. **No brightness of any star had been asked for then.** The database of APPLAUSE had no free connection that day, so three lines of the first table and the range of the colour term stayed open. They were filled on 2 January 2027, from a count of plates (`stars/applause.py account`, [run 53243129538](https://github.com/klucilla/old-light/actions/runs/53243129538)). The limits did not wait for it and did not change. What the program still had to settle is in [its own section](#what-the-program-had-to-settle), also written before any curve.

[APPLAUSE](https://www.plate-archive.org/) keeps the plates of Hamburg, Bamberg, Potsdam, Tautenburg, Tartu and the Vatican, with every star on them already measured. Hunt 1 looked at 477 stars on the plates of Harvard. **Did one of them flare up or vanish on a plate that Harvard does not have?**

A lead is a **clue found by a robot, not checked by anybody**. It touches neither `claims/` nor the scoreboard.

## Can it be done? The short account

| Question | Answer |
| --- | --- |
| What the service gives | Ready measurements, one line for each star on each plate, 4.0 billion in all. Also which plates cover a place, and how faint each plate goes, so a missing star can be told from a plate that never looked. No photo is needed for the curve |
| Account, cost | The questions work with no account. The project uses a free one, whose key is a secret of the repository. No cost. The data are released under [CC0](https://www.plate-archive.org/cms/project/disclaimer/) |
| How many of the 477 have measurements | 475 were measured at least once. With the range of the colour term, below, 473 have a plate that counts and **340 have 20 or more**. Half of the 477 have 40 or more. This is the most it can be: the cuts that need a brightness were not applied yet |
| Which years, which observatories | 1909 to 1997, half of the plates from the 1960s. Bamberg has 73 in 100 of them, with its southern station, then Hamburg with 16. Few from Boyden, Tartu, the Vatican, Tautenburg and Potsdam |
| Weight and time for each star | Each question takes 10 to 14 seconds with the pause, however few lines come back, and the service stops it after about 10 seconds of work. Two stars fit in one question. The whole count was 865 answers in 2 hours and 45 minutes, 3.7 MB compressed |

## What the known answer favours

These stars were already looked at on the plates of Harvard, and we know what came out: 48 had something, and no candidate was left. That bends this search in three ways, written here before looking.

- **It makes a find less likely.** Harvard covers 1885 to 1989, with many more plates. What is left is a change short enough to fall between two of its plates
- **It tempts us to explain things away, or to believe them.** So the program does not read the events of hunt 1. They are compared only after the leads are written down
- **The list is not a fair sample of the sky.** Most are Be stars and young stars, which do change. A number from here says nothing about ordinary stars

## What counts as a find

An explosion or a disappearance, on **more than one plate**, that the plates of Harvard do not show. If Harvard has good plates in the same days and the star is normal on them, the lead falls. If Harvard shows the same event, it is the known one again: it helps the answer key, and it is not a lead.

## Which measurements count

1. **One exposure only.** Plates with more than one, with a prism or a grating, or without a solved position and brightness are out.
2. **One plate, one point.** Several scans or several runs of the same plate count once, with the median.
3. The measurement is matched to this star: within 3 arcseconds of where the star was in the year of the plate, with the motion that Gaia gives. Our list has the numbers of Gaia DR4 and APPLAUSE those of EDR3, and they are not the same, so the match is made by the place. `model_prediction` is 0.8 or more, it is not in the outer ring of the plate (`annular_bin` 9), and SExtractor does not say that it is blended, cut or damaged. A measurement below the limit of its own plate (`phot_range_flags` 2) does not count.
4. **Colour.** Each plate sees colours its own way. We use the difference between the measured brightness and the one that Gaia predicts for that plate (`natmag` less `cat_natmag`). [A paper of 2026](https://arxiv.org/abs/2601.06859) says that some colour terms of this release are wrong, so a plate whose term is unusual is out. **How the range is made, from the plates and with no star:** count the usable plates in steps of 0.05 of the term, take the step with most plates, and go to each side while a step still has a tenth of them. The range, filled on 2 January 2027 and before any curve: **1.375 or more, and below 2.225**. The step with most plates is 1.90, with 3,396
5. **Different observatories.** Each telescope is moved to agree with the others on what is usual for this star, as hunt 1 does with each camera. A telescope with fewer than 5 good points of the star is not used.
6. **A close neighbour.** Hunt 1 already left out stars with another one within 90 arcseconds, unless 2 magnitudes fainter. The same here.
7. **A missing star** only counts when the plate covers the place, is not in its outer ring there, nothing at all was measured within 10 arcseconds of where the star was in that year, and the plate goes 1 magnitude deeper than the fade that is claimed. Hunt 1 asked for half a magnitude. Here the limit is one number for the whole plate, so it asks for more. A star that moves more than 0.1 arcsecond a year cannot be missing here: a small error in its motion would look like a disappearance.

## How many plates are left

Counted twice, in separate runs, from the raw answers and with a program of its own (`2026-12-applause/recount.py`, which uses nothing of `stars/applause.py`). One line for each star is in `2026-12-applause/stars.csv`.

| | Plates | Of these, measured one of the stars | Stars with 20 or more |
| --- | --- | --- | --- |
| Cover one of the 477 | 37,464 | | |
| One exposure, no prism or grating, with a date and a solved brightness | 33,599 | 15,059 | 360 |
| **And the colour term in the range** | **29,077** | **13,484** | **340** |

- The range takes out 4,522 plates and leaves 87 in 100. 20 stars lose the 20 points with it, and 137 of the 477 cannot be searched here. The recipe was not touched
- **Against the summary of the run:** every number is the same, but for two plates of the last days of 1969, which the summary puts in the 1970s because it rounds the year first. The time of the slowest question is not in the files, so it was not checked
- Of the plates inside the range, 1,938 were taken with telescopes of Harvard in South Africa, from 1963 to 1972. We did not check if the archive of Harvard has them too

## What the program had to settle

Written on 2 January 2027, before any curve. No limit got looser, and the last point makes one tighter. These are the points that the text above left open.

- **The colour term of a plate** is the median of its solutions, as in the count that made the range
- **The brightness that Gaia predicts** is made from the colours of this star and the colour term of the measurement: RP + term x (BP - RP), from Gaia DR3. It is the recipe of `cat_natmag`. We make it ourselves, because the service may have paired the measurement with a neighbour
- **Where the star was** is counted from 2016, the year of Gaia DR3. The question asks for everything within 10 arcseconds of the place in 1950, plus what the star moves in 60 years, with no cut of quality. The cuts are made afterwards, here. Otherwise "nothing was measured" could not be told from "what was measured is bad"
- **A burnt star** (SExtractor says saturated, or `phot_range_flags` is 1) is at least that bright, as in hunt 1. It can make a plate brighter, and it is not a good point. Blended, cut and damaged are the values 2, 8 and above 8
- **A plate says nothing** when something was measured within 10 arcseconds and none of it counts
- **The ring, where the star is missing:** the three nearest stars measured on that plate tell it. If one of them is in the ring, or the nearest is more than 10 arcminutes away, the plate says nothing. This comes with the field, so a disappearance only passes when four nights were checked like this, or measured the star
- **Telescope:** the names of the observatory and of the telescope, as the service writes them
- **Night:** from noon to noon at the place of the telescope. With universal time, one night in New Zealand would be two
- **An explosion** needs two plates of two nights, and one telescope is enough, as the text above says. Hunt 1 called this "weak"
- **The field:** the brightness of the star is the one on that plate. Where it is missing, it is the usual one. What is usual for the other stars is what Gaia predicts, because asking for the curve of each one would take a question for each. "At least 2 times farther, by at least 1 magnitude" means twice the median distance of the others, and the median plus 1 magnitude. At most six odd plates of an event are opened, of different nights, the deepest first
- **None of the 477 is opened by accident.** The field around an ordinary star can have one of them. Its lines are thrown away before anything is saved. The program refuses a list with any of the 477, and there is no way yet to ask for them
- **The change has to be there without Gaia too.** A plate only passes when the brightness as it was measured, with the telescopes moved to agree, is also away from its own usual by the step, to the same side. Most stars of the key are very red, with BP - RP of 5 or more. There the colour term multiplies the colour into several magnitudes, and its small differences between plates could look like a change. Without this, the key could come back for the wrong reason. It makes the cut tighter for every star, and it was added before any curve

**The ordinary stars.** From Gaia DR3, never from APPLAUSE: within 30 arcminutes of one of the 477 and within 1 magnitude of it, in the brightness of a plate with the colour term 1.9. Nobody within 90 arcseconds, unless 2 magnitudes fainter. Not in VSX within 5 arcseconds. Up to eight for each of the 477, drawn with the seed 20270102: the first of each, in a drawn order, then the second of each, and so on. The list is `2026-12-applause/ordinary.csv`, with 2,905 stars. If 7 in 10 have 20 good points, as the 477 do, it is enough for the first cut and two tighter ones. If it ends before the rule can answer, the source stays off.

- They are looked at in that order until 600 have 20 good points. With no false lead there, it passes. With one, it goes on to 950, and passes if there is no other. With two or more, it fails
- A tighter cut starts from the first star that no cut has used

**The answer key.** The list of VSX is the edition of 18 October 2026 or a newer one, and a column of the file says which. The order of the name is the plain order of the characters. Nobody close is checked in Gaia DR3, against the maximum that VSX gives, and with the BP of the neighbours. With the brightness made from the colours, as for the ordinary stars, only 4 of the first 150 names were alone: the stars are so red that it comes out as faint as 22. This was changed after seeing that count, and before any curve. **The stars of the 477 are out:** RS Ophiuchi, VW Hydri, R Coronae Borealis, AG Pegasi and others are in both lists, and the key would open their curves too early. The list is `2026-12-applause/key.csv`.

- They are looked at in that order until 30 have 20 good points, and not more than 200 are asked. If fewer than 15 are found, the key cannot say anything, and the source stays off. Between 15 and 29, at least one in three has to come back

## What makes a lead: two steps, and both have to pass

**The curve**, with the limits of [hunt 1](2026-12-500-stars.md), in `stars/hunt.py`. The step is three times the usual scatter, from 1 to 2 magnitudes. At least 20 good points in all.

- **An explosion:** a run of brighter plates with no normal one in between, on at least two plates of two different nights.
- **A disappearance:** fainter or missing on at least four nights, on at least two telescopes.

**The field.** For at least two of the odd plates, of different nights, the star is put beside every star of its brightness, within 1 magnitude and 30 arcminutes, on the same plate. It passes when at least 10 such stars are there, the star is at least 2 times farther from its usual brightness than the typical one of them, by at least 1 magnitude, and farther than any other.

## False alarm, and its limit

The same two steps on ordinary stars **drawn from the same plates**: near the 477, within 1 magnitude, not in VSX, nobody close, 20 good points or more. The draw uses a fixed seed and is saved before the first curve.

The owner's limit is one false lead a week, **with what Stars already has**. The daily search was measured at 0 in 667, which is fewer than 1 in 222 at 95%. With 25 stars a day, the most it can look at, that takes up to 0.79 a week. **What is left for APPLAUSE is 0.21 a week.**

So it looks at 6 stars a day at most, and the false alarm has to be below 1 in 200 at 95%. That means 0 in at least 600 ordinary stars, or 1 in at least 950. The 477 would then take 80 days.

If it fails, the cut gets tighter in this order, each time on ordinary stars that nobody has seen, and never looser:

1. an explosion also needs two telescopes;
2. the field step asks for 3 times, and not 2;
3. three plates instead of two.

If the third does not get there, the source stays off.

## The answer key

It has to be on plates of APPLAUSE, and not of Harvard. Stars of VSX of the kinds UG, RCB, ZAND, N and M, with 3 magnitudes or more between their extremes, a maximum of 13 or brighter, 20 good points or more, and nobody close. The first 30, in the order of the name in VSX. **At least one in three has to come back**, as in the daily search.

The same cuts are also tested with events planted in the ordinary stars, to say how much the search misses. That number is reported and decides nothing.

## What the trial showed, and what changed after it

Written on 2 January 2027, after a trial with one star and before any result of the two proofs. [The trial](https://github.com/klucilla/old-light/actions/runs/53255924155) did not end in 100 minutes.

- **The archive came whole:** 94,090 plates and 139,539 exposures, the same numbers that [APPLAUSE gives](https://www.plate-archive.org/cms/documentation/dr4/). 69,670 plates have a solved brightness in our answers, and the page says 66,328. We do not know why ours are more. With the cuts of this rule, 52,368 plates count
- **The curve makes sense.** The star is AN Lyrae, a Mira that VSX puts between 9.3 and 15.8, with a period of 223.8 days. It has 91 good points, measured from 10.9 to 14.3. The two best periods are 112.5 days, which is half, and 225.1. They explain 40 and 32 in 100 of the changes. Shuffled 200 times, the same curve never gave more than 23
- **The field works.** On five plates of 1952 and 1953 the star is missing, at least 3.4 magnitudes down, and 60 to 72 stars like it on the same plate are normal: the one farthest from its usual is away by 0.75
- **Only 1 of the first 20 stars of the key has 20 good points.** Most measurements of the others are below the limit of the plate, blended, or have no brightness. At that pace 200 names give about 10, and the key needs 15 to say anything. One star is too few to know the pace. **No list and no number was changed for this**

Where the 100 minutes went: about 68 were rests of 60 seconds after a question that was too slow. 34 questions about fields failed twice, because each one began with the whole plate.

**How a field is asked now.** A plate is numbered in strips, from one side to the other. In the five plates that were read whole the field is one piece, from 9 to 11 in 100 of the numbers, and no star is outside it. So the first question is for 240 single measurements spread over the plate, which tell where the piece is. Then only the piece is read, with 6 arcminutes to spare on each side, at most 15,000 numbers at a time. Pieces of up to 15,000 passed 10 times in 10 on the plates with more than 180,000 numbers. On the smallest plate, with 58,337, they passed 9 times and failed 5. The service had just tried larger pieces of the same plates, which may have helped. If a star is close to the end of what was read, it reads further. A plate with no such order is read whole. This changes the questions and not the stars: tried on those five plates, with the marks outside the field invented, none is lost. **The five are of one telescope, and the question for single measurements was not tried on the service yet.**

**Which plates are opened now.** No limit got looser.

- A plate is opened only if its field can still change the answer. One where the brightness as it was measured did not change cannot pass, so its field is not asked
- An event that would not pass even if every plate left to open passed is not opened at all. A disappearance needs four nights and two telescopes **among the six plates that are opened**, the deepest of different nights. The program already asked for the two telescopes, and this text did not say it. For AN Lyrae, the six deepest plates of the longest fade are all of one telescope: it could never pass, and its fields took most of the trial. This can only take leads away, never add one. It also means that the search misses long fades that one deep telescope followed, and we leave it so, because we saw it on a star of the key
- The key asks for all its curves first. If fewer than 15 stars have 20 good points, it ends there, and no field is opened

## What the two proofs cost

Estimated again on 2 January 2027, after the trial. A question takes about 11 seconds with the pause, and a slow one costs a rest of 60 seconds more. A field is now 2 to 4 questions, about 1 minute. **The number of fields is still a guess:** in hunt 1, 7 in 100 ordinary stars had an event on the curve, and here one telescope is enough for an explosion, so we took 5 to 15 in 100, with 4 fields each. For the key we took 15 to 30 stars with 4 to 8 fields each.

| Part | Questions | Time |
| --- | --- | --- |
| The three small tables of the archive | 0, they came with the trial | |
| The curves of the key. They say if the key can speak | 90 | 20 minutes |
| The fields of the key, if it can | 120 to 960 | 1 to 4 hours |
| The false alarm: about 860 curves and the plates that cover them | 520 | 1 and a half hours |
| Its fields | 240 to 1,440 | 2 to 6 hours |
| **Together** | **about 1,000 to 3,000** | **5 to 12 hours: 3 to 7 runs of 100 minutes** |
| If one false lead shows up, up to 950 stars | 450 to 1,150 more | 1 to 3 runs more |

The first run is the key. When a run stops for lack of time, it says how many stars and fields are ready, so the guess above can be made again with real numbers. A field that does not come at all counts as a plate that does not pass.

## Result

2 January 2027, [run 53269254741](https://github.com/klucilla/old-light/actions/runs/53269254741). **The key could not say anything, and by the rule the source stays off.**

All the 200 known stars of the key were asked. **12 have 20 good points, and the rule needs 15:** BG Cyg, CI Cyg, AN Lyr, FZ Cyg, AX Per, KM Cyg, BS Cyg, AZ And, LX Cyg, AT Cyg, DU Cas and KN Cam. The program stopped there, as it was written to do, and no field was opened.

This is not "the search looked and found nothing":

- **The search was not tested.** We do not know if it finds known explosions and fades on these plates
- **The false alarm was not measured.** No ordinary star was asked
- **No brightness of the 477 was asked.** Of them we only know on which plates they were measured, from the count. Nothing here says if one of them changed
- The new way to ask for a field, in "What the trial showed", was never tried on the service

**Why so few.** 47 of the 200 were measured on 20 plates that count, within 3 arcseconds, before any cut of quality. These are the 7,358 measurements of all the 200 on those plates. Each one is counted once, at the first reason in this order:

| | Measurements |
| --- | --- |
| Serve | 2,419 |
| `model_prediction` below 0.8 | 1,042 |
| In the outer ring of the plate | 551 |
| No brightness | 1,889 |
| Below the limit of the plate | 903 |
| Blended or damaged | 554 |

**Checked three times.** The run on GitHub, the same program on the files read straight from the disk, in two separate runs, and a program of its own that uses nothing of it (`2026-12-applause/key_count.py`), also in two runs. The same 12, and the same number of good points for each of the 200. luz-0-maestro counted too, with a third program, and got the same 12. One line for each star is in `2026-12-applause/key-result.csv`, with no brightness.

**We did not make the list longer, and did not lower the 15.** Both would be looser limits after seeing the answer.

**What would make somebody come back:**

- A new release of APPLAUSE, with more plates that have a solved brightness
- Or a new rule, with a new key, written before looking. It could count first on how many plates each known star was measured, with no brightness, and take only those with enough. This one took them by name, and three in four did not have the plates. The 200 of this key are used, and would be out. It would be another hunt, with its own false alarm, and not a repair of this one

## What turns it on

All of these: the answer key passes, the false alarm is inside the limit, two separate runs with the files read again from the disk give the same leads, and the service answers to GitHub. If one fails, the source stays off, with the reason in `sources.csv`.

The questions go out from GitHub only, with the key of the project, which is in no file and no log. One connection, small questions, and a pause between them. When the database has no free connection the program stops, and the next try is 30 minutes later or more.

## Sources

- Funding for APPLAUSE has been provided by DFG (German Research Foundation, Grant), Leibniz Institute for Astrophysics Potsdam (AIP), Dr. Remeis Sternwarte Bamberg (University Nuernberg/Erlangen), the Hamburger Sternwarte (University of Hamburg) and Tartu Observatory. Plate material also has been made available from Thüringer Landessternwarte Tautenburg, and from the archives of the Vatican Observatory.
- Release 4: [doi.org/10.17876/plate/dr.4](https://doi.org/10.17876/plate/dr.4/6). The method: [Enke and others, 2024](https://doi.org/10.1051/0004-6361/202348793).
