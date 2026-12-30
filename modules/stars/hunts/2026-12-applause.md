# The same stars on the plates of other observatories: APPLAUSE

Written on 30 December 2026. **No brightness of any star was asked for yet.** The database of APPLAUSE had no free connection all day, so three lines of the first table are still open. `stars/applause.py account` fills them, on GitHub, and it only counts plates. The limits below do not wait for it, and the one number that does has its recipe written here. No curve is opened before those lines are filled and committed.

If the database does not come back until the end of 5 January 2027, the source stays as "tried", and the work goes on without it.

[APPLAUSE](https://www.plate-archive.org/) keeps the plates of Hamburg, Bamberg, Potsdam, Tautenburg, Tartu and the Vatican, with every star on them already measured. Hunt 1 looked at 477 stars on the plates of Harvard. **Did one of them flare up or vanish on a plate that Harvard does not have?**

A lead is a **clue found by a robot, not checked by anybody**. It touches neither `claims/` nor the scoreboard.

## Can it be done? The short account

| Question | Answer |
| --- | --- |
| What the service gives | Ready measurements, one line for each star on each plate, 4.0 billion in all. Also which plates cover a place, and how faint each plate goes, so a missing star can be told from a plate that never looked. No photo is needed for the curve |
| Account, cost | The questions work with no account. The project uses a free one, whose key is a secret of the repository. No cost. The data are released under [CC0](https://www.plate-archive.org/cms/project/disclaimer/) |
| How many of the 477 have measurements | Open |
| Which years, which observatories | Open |
| Weight and time for each star | Open |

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
4. **Colour.** Each plate sees colours its own way. We use the difference between the measured brightness and the one that Gaia predicts for that plate (`natmag` less `cat_natmag`). [A paper of 2026](https://arxiv.org/abs/2601.06859) says that some colour terms of this release are wrong, so a plate whose term is unusual is out. **How the range is made, from the plates and with no star:** count the usable plates in steps of 0.05 of the term, take the step with most plates, and go to each side while a step still has a tenth of them. The range goes here before any curve: open
5. **Different observatories.** Each telescope is moved to agree with the others on what is usual for this star, as hunt 1 does with each camera. A telescope with fewer than 5 good points of the star is not used.
6. **A close neighbour.** Hunt 1 already left out stars with another one within 90 arcseconds, unless 2 magnitudes fainter. The same here.
7. **A missing star** only counts when the plate covers the place, is not in its outer ring there, nothing at all was measured within 10 arcseconds of where the star was in that year, and the plate goes 1 magnitude deeper than the fade that is claimed. Hunt 1 asked for half a magnitude. Here the limit is one number for the whole plate, so it asks for more. A star that moves more than 0.1 arcsecond a year cannot be missing here: a small error in its motion would look like a disappearance.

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

## What turns it on

All of these: the answer key passes, the false alarm is inside the limit, two separate runs with the files read again from the disk give the same leads, and the service answers to GitHub. If one fails, the source stays off, with the reason in `sources.csv`.

The questions go out from GitHub only, with the key of the project, which is in no file and no log. One connection, small questions, and a pause between them. When the database has no free connection the program stops, and the next try is 30 minutes later or more.

## Sources

- Funding for APPLAUSE has been provided by DFG (German Research Foundation, Grant), Leibniz Institute for Astrophysics Potsdam (AIP), Dr. Remeis Sternwarte Bamberg (University Nuernberg/Erlangen), the Hamburger Sternwarte (University of Hamburg) and Tartu Observatory. Plate material also has been made available from Thüringer Landessternwarte Tautenburg, and from the archives of the Vatican Observatory.
- Release 4: [doi.org/10.17876/plate/dr.4](https://doi.org/10.17876/plate/dr.4/6). The method: [Enke and others, 2024](https://doi.org/10.1051/0004-6361/202348793).
