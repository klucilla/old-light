# The search of every day on Mars: new dark spots

**State: failed. The search is off.** None of the three rounds of tuning reached 60 of 120. The best official count was 43. The closed part was never opened. [The result](#round-three-failed).

**Written on 30 December 2026, before any photo of its two tests was opened.** This is the last try of Worlds at a search of every day. If it fails, the search stays off for good, with the reason written here. The two rules for the Moon, [the first](daily-pairs.md) and [the second](daily-pairs-2.md), failed and stay as they are.

**Corrected on the same day, before any piece of the closed part was opened:** the first lists had a mistake of ours, and the places were drawn again. See [What changed](#what-changed).

Em português simples: todo dia o robô olha 12 pedaços de Marte, cada um fotografado em dois dias diferentes, e avisa se apareceu uma mancha escura que não estava lá.

## What we look for

When a small rock hits Mars, it blows the bright dust away and leaves a dark spot, often much larger than the crater. The spot can be seen by the CTX camera of the Mars Reconnaissance Orbiter, at about 6 metres per pixel, even when the crater cannot.

A **lead** is a dark spot that is in the later photo, is not in the earlier one, and agrees with a third photo. It is a lead, never a crater: CTX cannot show that there is a hole.

## Does it fit?

Measured on 30 December 2026, on the owner's PC, with one pair that is in neither test: P12_005636_1757_XI_04S060W and W13_094184_1767_XN_03S060W.

| Step | Measured |
| --- | --- |
| A whole photo | 35 to 264 MB, not compressed. **The archive sends only the lines we ask for** |
| One piece: 4,096 lines of the later photo, and the same ground with a margin in the earlier one | about 47 MB, not kept |
| Download, 10 photos picked by lot | 6 to 25 seconds for 21 MB, half of them in 11 or less. One pair took over two minutes |
| Lining up and laying on the ground, 4,640 by 4,905 pixels | 12 seconds. The error is 0.7 pixel, 4 metres |
| Ground shared by the two photos in that piece | 394 km2 |
| Index of all the photos, 167,479 lines | 93 MB, 22 seconds. It changes a few times a year, so a small copy is enough |
| New programs to install | none |

So 12 pieces a day take about 15 minutes, and up to one hour on a slow day. **It fits** in the separate job of up to 2 hours, with one connection.

**From a computer of GitHub**, the archive answers too, and sends only the lines we ask for. Three blocks of 4,096 lines, 21 MB each, one at a time: 4, 7 and 3 seconds, [in this run](https://github.com/klucilla/old-light/actions/runs/52766656226). At the same hour, the owner's PC needed 84, 57 and 50 seconds. The lining up was only timed on the PC.

**Photos already laid on a map:** the USGS gives [some CTX photos in this form](https://stac.astrogeology.usgs.gov/docs/data/mars/ctxdtms), open and free. They are pairs made to measure heights, and only a part of the archive. The [mosaic of the whole planet](https://astrogeology.usgs.gov/search/map/mars-mro-ctx-global-mosaic-murray-lab-v1) has one layer, so it has no before and after. We use the original photos.

## Who did this before

- [Daubar and others, 2022](https://doi.org/10.1029/2021JE007145): 1,203 new impacts with dates, most of them noticed by eye in CTX photos. [The table](https://doi.org/10.5281/zenodo.6604912) is CC BY 4.0. It is our answer key.
- [Wagstaff and others, 2022](https://arxiv.org/abs/2207.05679): a neural network looked at the 112,207 CTX photos taken until 1 December 2019, one at a time, in a week of a supercomputer. People then looked at its best 1,000 places: 169 were impacts that could be dated, 70 of them new. HiRISE looked at those 70, and one was not an impact: a dark spot that came and went in less than two years.
- [Bickel and others, 2025](https://doi.org/10.1029/2024GL109133): one more network, and a list of new impacts linked to the quakes that InSight felt.

We do not use a network. We compare the two photos of a place with each other, which the network of Wagstaff did not do. The third photo is there because of the spot that came and went.

## Where it looks

The same code, `choose` in `worlds/mars_lots.py`, picks the photos for both tests and for every day. Nobody picks a photo by hand.

- Within **40 degrees** of the equator. Farther away, frost comes and goes every winter.
- Photos with good quality in the index, full width and full resolution, the Sun at least 15 degrees high, and the camera less than 30 degrees from straight down.
- No photo from the two dust storms that covered the planet: 20 June to 20 October 2007, and 29 May to 27 September 2018.
- **The pair:** at least 300 days apart. The height of the Sun differs by 10 degrees at most, and its side by 20. If there are many, the pair with the most similar light.
- **The third photo:** any date, with up to 20 and 40 degrees of difference from the later one.
- **Every day: 12 pieces**, drawn by lot among places whose later photo is from 1 December 2019 or after, because the network of Wagstaff never saw those. Of the places tried in the draw, about one in four has everything.

## How a lead is called

These parts do not change:

1. The two photos are lined up. Where they do not line up, the ground was not searched.
2. The later photo is divided by the earlier one. A spot is a lead only if it is **darker**, **compact**, and stands out from the noise of ground as rough as its own.
3. **The third photo has to agree.** If it is newer than the pair, the spot is there. If it is older, the spot is not there. If it is from between the two, it has to look like one of them. No third photo of the spot, no lead: it goes to `left_out`.
4. A lead within 2 km of an impact in the table of Daubar, in the table of Wagstaff, or in a HiRISE photo whose title speaks of an impact, is **known**. It is neither a lead nor a false one.

These numbers are chosen in the tuning part: how dark, how much above the noise, the smallest and largest size, how round, how rough the ground can be, and how close the third photo has to be. They can be joined in one simple score made from the tuning part. **They go into this file with a commit before the closed part is opened.**

## The words

Whoever looks gets three small pictures, before, after and third, without the name, the place, or which test they come from. The leads of both tests are mixed by lot. The words are written and committed before the key is opened. The one who looks is an AI, the same that wrote the program.

| Word | When | Counts as |
| --- | --- | --- |
| `new spot` | The ground is seen in the earlier photo without the spot. The later one has a dark patch with a clear middle, at most 3 times longer than wide without counting thin rays, and the third photo agrees | a good lead |
| `other change` | The ground did change, but it is a streak down a slope, the track of a dust devil, a dune, frost, a border that moved, or a wide area that got darker | **false** |
| `no change` | The spot is in both photos, or the difference comes from the Sun, haze, the camera or the lining up | **false** |
| `cannot tell` | Anything else. **Any doubt goes here**, also when the reason for another word has a doubt in it | **false** |

So a doubt counts against the search. In the tables, the words stay separate, and we say how many of the false ones are doubts. **Every lead of the random places goes in the pull request as a picture**, with its word, so that anyone can disagree. Before the search is turned on, luz-0-maestro looks at all of them without seeing our word. If it disagrees with any, that one becomes `cannot tell`, and counts as false. It is another session of the same kind of AI, not a person.

## The two tests

The places were drawn by `worlds/mars_lots.py`, with the seed 20261230. It read tables only and opened no photo. The lists are [mars-known.csv](mars-known.csv) and [mars-random.csv](mars-random.csv). This is the second draw: see [What changed](#what-changed).

| | Tuning part, to choose the numbers | Closed part, opened once |
| --- | --- | --- |
| Known impacts, from Daubar | 120 | **120** |
| Random places, with no known impact within 40 km | 168 pieces, two weeks of search | **336 pieces, four weeks of search** |

**To turn the search on, the closed part needs both:**

| Test | It passes with |
| --- | --- |
| Known impacts | **60 or more of 120** are leads within 1 km of the place in the table, with the word `new spot`. It is the same half that we asked for on the Moon |
| False alarm | **2 or fewer** false leads in the 336 random pieces |

- **Why 2 in four weeks, and not 4:** the order allows one false lead a week, adding what Worlds already has, which is none. With exactly one a week, luck alone would give 2 or fewer only once in four tries. With two a week, once in seventy.
- The index rounds the corners of a photo to 0.01 degree, almost 600 metres. That is why a lead may be 1 km from the place in the table.
- A known impact whose photos do not line up counts as **not found**. A random piece that does not line up, or shares less than 100 km2, is not counted as searched, and the next one of the list takes its place, in order. For that, the list has half as many places again.
- A new spot in a random place that is in no list is a real lead, and not a false one. It gets the same care as any other.
- **Before the closed part:** the tuning part has to pass too, with 60 of 120, and 1 false or fewer in 168 pieces. We have **three rounds** of changes for that. If it does not pass, the closed part stays closed and the search stays off.
- **Without all the 336 random pieces and an answer for all the 120 known places, the test is not valid.** If the archive goes down, we wait and go on from where we stopped. If the spare places run out, the search stays off. It is never turned on with fewer.
- **The result is for 12 pieces a day.** To look at more in a day, the false alarm has to be measured again, with a new test.
- After the closed part is opened, nothing changes: no number, no place, and no word of ours, except by the look of luz-0-maestro described above.

## What this choice favours

- **The answer key was found in CTX, by people who noticed dark spots.** It has the spots that are easy to see, on bright and dusty ground. Our result with it will be better than with all the impacts that really happen. On dark or rocky ground, we may find none.
- **Only 340 of the 1,203 can be used.** Of the others, 532 have no photo before that shows the place and follows our limits, 127 have no pair with the same light, 118 are too far from the equator, 43 have no dark soil around them, 36 have no third photo, and 7 have no photo after. Of the 340, 100 were left over by the draw.
- **They are not as fresh as a new one.** Half of the pairs are more than nine years apart, and these spots fade. This works against us.
- The false alarm is measured on random places of every kind, also the ones with streaks, dunes and dust devils. This is the honest number, and it is harder than on calm ground.
- Known impacts closer than 60 km went to the same part. No two pieces of different parts share ground: their middles are at least 45 km apart, and a piece is about 28 by 25 km. But 50 long photos are in both parts, at different places.
- The daily places have a later photo from December 2019 or after. The known impacts can be older: we need them all to have enough.

## What to expect if it is turned on

A year of search covers about 1.7 million km2. The ground that has everything the search needs is about 26 million km2, so a year is 7 per cent of it. On ground like this there is one known impact in about 94,000 km2, so the robot would pass over one or two known ones a month, and see half of them if it just passes the test. People and networks have already searched most of these photos. **So a lead that nobody knows would be rare. We cannot say how rare: a year with none is possible.**

## What we had seen before writing this

The pair of the table above, which is in neither test, and what is in [What changed](#what-changed). We read the text of the paper of Wagstaff, not its figures. The columns of the table of Daubar and the index of CTX were read to count and to draw. No other CTX photo was opened before the first draw.

## What changed

On 30 December 2026, after the first draw and before the first round of tuning.

- **The mistake:** the index of CTX gives planetographic latitudes, and we read them as planetocentric ones, as in the table of Daubar. The two are up to 20 km apart at 40 degrees. So most pieces of the known impacts did not show the impact.
- **How we noticed:** the program found none of the first five known impacts of the tuning part. We opened their pictures, and there was no spot in any. The label of the index says which latitude it uses. The trial with one pair could not show this, because both photos were wrong by the same amount.
- **How we checked the correction:** a CTX photo that the USGS laid on the map (B01_009840_1654) agrees with our place for it within 350 metres. Then we looked at five more known impacts of the tuning part, in pieces that held both answers. In three, a new dark spot is at the corrected place. At the other place, one has new dark streaks, and none has a spot. One of the five is now a test of the program: its black spot is 0.6 km from where the reader says, and the old reader was wrong by more than 1,000 lines.
- **What was drawn again:** both lists, with the same seed and the corrected reader. The first ones are in commit 66dadc1. Many places changed part.
- **What had been seen or downloaded:** the ten known impacts above, six random pieces that the program measured, and other blocks that were only downloaded. All of this ground is in [mars-opened.csv](mars-opened.csv), and it can only be in the tuning part. No piece of the closed part is less than 65 km from it. The ten blocks of the speed test at the top are not in the list: they were not kept, and nobody looked at them.
- **A sentence that was too strong:** 40 km between two places did not promise that their pieces share no ground. Now the distance is between the middles of the pieces.
- **What did not change:** the numbers to pass, the words, the 12 pieces a day, the way to pick the photos, and the three rounds. None of the three was used.

## The tuning rounds

Only the tuning part. The closed part was not downloaded.

**How a round is counted**, decided after round one and before round two: the score of each place is computed by a fit that did not see it. The places are split in ten groups, and each group is scored by the other nine. This is stricter than the rule asked for: a score that already saw the places always looks better than it is.

### Round one: failed

- 120 known places and 168 random pieces were measured. Two known places and one random piece did not line up.
- We looked at the 120 known places to learn which spot is the right one. The program had the right spot in its list in **77** of them. In about 12 more the spot can be seen, but the list was already full, with 60 stronger things in the same piece. In the others we see no new spot.
- The six ways we tried to join the measures in one score, with at most one false lead in the random pieces, reach from 26 to **38 of 120**. We needed 60. With so few, the blind words were not needed.
- What fools it: corners where the two photos are up to 200 metres apart, so an old crater looks new; a later photo full of dust; a dust devil with its shadow; and slopes. For round two, each spot is lined up again on its own ground, and the list is longer.

### Round two: failed

- The same 120 known places, and 168 random pieces: number 156 did not line up, so number 169 took its place, as the rule says.
- The right spot is now in the list in **84** of the 120 known places. One of them has no third photo that lines up.
- Counted with one recipe, written before this count (`worlds/mars_score.py`, with limits that each drop 3 per cent of the known impacts), and with every spot of a random place called false: **42 of 120** with at most one false lead. The strongest spot in the random places looks like a real new spot. If it is one, the number is **58**. Both are below 60, and the words can only lower it. So the words were not needed.
- **How many ways we tried:** about 75, to learn what works. With at most one false lead they go from 23 to 60. Two of them touch 60. We do not count them: they are the best of many, and their limits were set by hand on the same places. That is why the recipe is now fixed.
- What fools it now: dark streaks that slid down a slope, dark patches of dust, a dust devil, and photos more than 300 metres apart on the ground.
- Six known impacts can be seen in the photo and were not in the list. The list kept the 150 strongest spots, and in rough ground that is not enough.

### Round three: written before the measurement

It is the last one. One measurement, one count.

1. **The list.** The program measures up to 800 small and 200 large spots in each piece, and keeps the 150 that stand out most from their own ground. Each spot may be lined up again by up to 80 pixels, and not 45.
2. **The right spots** in the known places are marked by eye before any score is computed.
3. **The score** is `worlds/mars_score.py`, as it is in the commit of this text. Four limits drop the spots weaker than 99 per cent of the known impacts, one limit at a time. A straight line through 21 measures scores the others. The limits and the line are learned again in each of the ten groups, from the other nine. The score is the mean of five ways to split.
4. **The words.** Every marked spot in a known place, and the 20 strongest spots in the random places, go in one shuffled sheet, with no name, place, part or score. The words are committed before the key is opened.
5. **The count.** The cut is the lowest score with at most one spot in the random places that did not get the word `new spot`. A known place is found when its marked spot is above the cut and got the word `new spot`. It needs 60 of 120.
6. **A limit of this step:** we saw about 25 of the random spots with their number on them, in rounds one and two. A spot in a random place that gets the word `new spot` only counts as one if luz-0-maestro says the same, without knowing where it comes from. If not, it is false.
7. If it fails, the search stays off and the closed part stays closed.

The recipe changed once after the count of round two: each limit now drops 1 per cent, and not 3. We tried six settings on the measurements of round two and kept this one. With it, round two gives 57 with at most one false lead, and 60 with at most two, before any word. We do not count that as a pass: the setting was chosen after the count, and one lost word would undo it.

#### Notes added while the measurement ran, before any score

- **The text of this round was made again once.** It gave the number of one random place, and the public table links that number to its photos. Only that number was taken out. The original is commit `64063753867ab7f511558a21aee44b072ab5f146`, of 20:05 on 30 December 2026. luz-0-maestro read it at 22:06, with the measurement still running, and keeps it. The programs are the same, byte for byte.
- **A doubt about steps 5 and 6, solved before any score.** For a while, the plan was to call every spot in a random place false, even one that both of us call `new spot`. That is harder than what is written above. A rule written before does not change in the middle, not even to become harder. So steps 5 and 6 stay as they are and give the official result. The harder count goes beside it, only as information.
- **A limit of the blind look:** luz-0-maestro had already been told what the spot of one random place looks like. To make up for it, the sheet is shuffled, says nothing about where a picture comes from, and nobody tells how many come from random places. The words of luz-0-maestro are committed before the key is opened.
- **One picture is kept out for now.** The rule says that every lead in a random place goes in the pull request as a picture. One of them may be a real new spot, so its picture and its number wait until the owner of the project has seen it.

#### The marks, written after the measurement and before any score

- All 120 known places and 168 random pieces were measured. Known places 2 and 34 and random piece 156 did not line up, so number 169 took the place of 156, as in round two.
- We looked at the known places and marked the right spot in **93** of them. The table is `mars-round3-marks.csv`: the number of the spot in the list, and how far it is from the published place, in pixels of 6 metres.
- One mark for each place. The program now looks for small and large spots in two lists, so the same spot can be there twice. When two are within 5 pixels, the mark is the one that comes first in the list. We chose this now, before any score.
- 82 marks come from round two, by position. 11 are new. In place 116 the spot is weak in the later photo and clear only in the third. In place 108 the mark is one point inside a large dark area.

#### The words, written before the key was opened

- The sheet had 113 pictures: the 93 marks and the 20 strongest spots of the random places, shuffled, with only a number. Each picture has the earlier, the later and the third photo. The program that made it did not show the scores or the count.
- The words are in `mars-round3-words.csv`, by picture. The key is a file with the SHA-256 `db4755ddcfb6fad2e9edda618353472581843753a7e4353769130a2e3ba02eb0`. When this was committed, it had not been opened.

### Round three: failed

**43 of 120**, and it needed 60. By steps 5 and 6, as they were written before the measurement.

| How we count | Cut | Known places above it | Of them, with the word `new spot` |
| --- | ---: | ---: | ---: |
| **Official:** a random spot that both of us called `new spot`, blind, is not false. Its second mark is false, because luz-0-maestro never saw it | 0.910 | 53 | **43** |
| Only as information: the two marks count as one spot | 0.735 | 54 | 44 |
| Harder, only as information: every random spot is false | 1.188 | 47 | 39 |
| Only as information: the 44, with the words of luz-0-maestro in the known pictures where we differ | 0.735 | 54 | 46 |

- **No word could change the result.** If every known spot had the word `new spot`, the count would be 53, or 54 with the two marks as one.
- **Where the 120 are lost:** 2 places did not line up, and 25 have no right spot in the list. Of the 93 marks, 1 has no third photo, 10 are outside the limits, and 29 are not above the cut. Of the 53 above it, 10 did not get the word.
- **One spot of a random place may be real.** Both of us called it `new spot`, each without the other's word. The program listed it twice, small and large, 2 pixels apart, and luz-0-maestro was only shown one of the two. By the letter of step 6, the other one is false, and that gives 43. We first wrote 44 here. The two marks are the same spot, in two sizes, and we only thought of that after the scores. So the letter of the rule stands. What this spot is comes in [After the end](#after-the-end).
- **What still fools the program:** dark streaks on slopes, wide patches of dust, and shadows in old craters and dunes.

**The words of two sessions.** luz-0-maestro looked at 24 of the pictures: 12 known places and 12 random ones. Its words are in `mars-words-maestro.csv`, in a commit made before it opened the key. They differ from ours in **7 of 24**: pictures 2, 3, 5, 13, 15, 21 and 23. In 2, 5 and 13, which are known impacts, it said `new spot` and we said `cannot tell`. Two of the three are above the cut, so its words would give 45, or 46 with the two marks as one. In the other four, all random, both words mean false. Both are sessions of the same kind of AI, and not people.

**A mistake of ours in the sheet.** It did not show the date of the third photo. When that photo had no spot, we said `cannot tell`, also when it was older than the impact and so agreed. That took the word from some of the known places. We did not change any word afterwards. As said above, it does not change the result.

**In picture 9** of the 24, the spot is only in the third photo. The panels are in the right order. The earlier photo is from 2007, the later one from 2025 and the third from 2018: the spot had almost faded by 2025. So a pair of photos very far apart in time can miss an impact that came and faded between them.

**How it was measured.** All 289 pieces were measured once, 120 known places and 169 random ones. Eight of them, chosen by us, were measured again in a separate run, and every number and picture came out the same. The count was made twice, in two runs, with the same result. Then luz-0-maestro made it again with a program of its own, written before it read ours, and got the same 43, 44 and 39. It also ran `mars_score.py` again: all 30,968 lines of scores were the same. The scores and words are in `mars-round3-scores.csv`. There, `known` is the order of the place in the tuning part of `mars-known.csv`, from 0, and the 20 random spots have no number.

**What happens now.** By step 7, the search stays off and the closed part stays closed. There is no fourth round. Worlds ends its tries at a search of every day.

Em português simples: a busca diária em Marte não passou no teste. Ela achou 43 de 120 impactos já conhecidos, e precisava de 60. Fica desligada.

### After the end

Written on 30 December 2026, after the result. Nothing here changes a count.

- **One of our false leads is in a catalogue that was already public:** Paata Ivanisvili, [A catalogue of 166 candidate new impact sites on Mars from repeat Context Camera imaging](https://paatai.github.io/papers/mars-new-impacts-catalogue.pdf), November 2026, with [a page](https://paatai.github.io/vibe-projects/mars/) and a table of all the places. It uses the same photos and the same idea: compare photos of one place from different years. The credit for this spot goes to that catalogue.
- **Which one:** the spot of random place 35 that both of us called `new spot` is its candidate 150. The two positions are 0.3 km apart. It uses the same five photos, and gives the same window, from 13 March 2021 to 31 December 2022. It gives the spot 85 per cent of being a new impact. No HiRISE photo covers it.
- **Why its number is here now:** the notes above say that it waits for the owner of the project. The place is already public in that catalogue, so luz-0-maestro said that it may be written.
- **It is a candidate, not a confirmed impact.** The catalogue says so of all its 166 places, and it does not say that it was reviewed by other scientists.
- **So not every false lead was false.** The result is still the one that the rule gives, 43 of 120. A rule written before does not change because of what we learned later.
- **None of our other strongest spots in the random places is there.** We compared the 20 with its 166 candidates and its 339 rejected or known places. Apart from the two marks of place 35, the nearest is 34 km away.
- **Our mistake:** we should have looked for this catalogue before we started. The rules of this project ask for that, and the catalogue is dated November 2026.

**For whoever comes back to Mars, ask these lists too, before the first photo:**

- the catalogue of Ivanisvili above, and its table, which also has what was rejected and why;
- Podobnaya, E. and others (2026), An extended catalog of recent impact sites on Mars, version 1.5, 1,335 impacts, [10.5281/zenodo.18728234](https://doi.org/10.5281/zenodo.18728234), CC BY 4.0. Our key, the table of Daubar, has 1,203. None of our 20 spots is within 13 km of one of them.

## What was not read

- **The list of Bickel and others:** [the site that keeps it](https://doi.org/10.48620/417) stops robots, and we do not go around that. Until a person downloads it, a lead has to be checked in it by hand.
  By the catalogue of Ivanisvili, that list only goes up to 50 degrees from InSight, so it cannot have the spot of place 35.
- The lists that the teams of CTX and HiRISE keep and do not publish.
- **The catalogue of Ivanisvili:** we read its summary, its data and checks, the page of candidate 150 and its table of places. We did not read the pages of the other 165 candidates.
- **The catalogue of Podobnaya and others:** we read the table of places. We did not open the file with the data of each impact.

## Sources and terms

- **CTX photos:** Malin, M. C. (2007), MRO Context Camera Experiment Data Record Level 0 V1.0, NASA Planetary Data System, [10.17189/1520266](https://doi.org/10.17189/1520266), from [planetarydata.jpl.nasa.gov](https://planetarydata.jpl.nasa.gov/img/data/mro/ctx/). No account and no cost. [The terms](https://pds-geosciences.wustl.edu/jplcopyright.html): data given by JPL to this archive "may be used by any person for any purpose without prior permission". They ask for a credit line. Ours is **NASA/JPL-Caltech/MSSS**.
- **Known impacts:** Daubar, I. J. and others (2022), [10.5281/zenodo.6604912](https://doi.org/10.5281/zenodo.6604912), CC BY 4.0. We copied the name, place, tone and size of each one, and added the photos and the part.
- **HiRISE titles:** the [Orbital Data Explorer](https://ode.rsl.wustl.edu/mars/) of the NASA archive, one question for each lead.
- One connection to each site, with a pause of one second.
