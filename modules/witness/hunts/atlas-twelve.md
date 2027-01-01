# Twelve places, in the photos of another telescope

Rule written on 31 December 2026, before the first request to ATLAS for these places.

It is the rule of [atlas-eight.md](atlas-eight.md) with other places and other days. The cuts, the visits, the zero, the real noise, "saw it", "should have seen it, and did not" and "can't tell" are the same, word by word. Only what is different is written here.

**What it is worth.** The same as there: another telescope, with other photos, but we choose the places and the cut. It is not a confirmation by other people, and no scoreboard changes.

## Twelve labels

The places come from hunt 4, which looked for older photos of bright supernovas. Each one has a label and nothing more. **In some of them our photos have the star before the first known record, and in others they have nothing.** Another session is measuring the same twelve places again, without knowing which is which. So this file does not say it, and does not say how many there are of each.

What would give it away is in a closed file, out of the repository: our photos of the star with their brightness, what ATLAS had already published about each place, and everything that we knew of ATLAS before asking, so that it is clear which answers are not blind. It was finished before this rule. Its SHA-256 is

`ed85ac06ecfce491fa9538a084163d7622b02db54624eecc336f812667910894`

The program refuses any other file. It is opened when the owner decides.

**Added on 31 December 2026, still before the first request:** after the seal we found in our files one more table of ATLAS numbers about one of the places, all from days that we do not ask for, and it is described in an addendum, closed too, with the SHA-256

`c2807a274701a42711308c9c67306c32fff7a4243f27d25b1cefb815af4dc2b4`

| Label | RA | Dec | First known record, MJD |
| --- | --- | --- | --- |
| P01 | 248.055458 | 44.402861 | 60683.63795 |
| P02 | 253.490000 | -9.702833 | 59650.61169 |
| P03 | 55.391042 | -2.780556 | 60295.35742 |
| P04 | 146.395500 | 7.172306 | 60284.57185 |
| P05 | 251.215875 | 52.767056 | 60309.63751 |
| P06 | 119.383417 | 59.085528 | 60561.21454 |
| P07 | 28.186958 | -3.398917 | 60259.87605 |
| P08 | 146.583833 | 3.071250 | 60302.84800 |
| P09 | 10.884375 | 14.342750 | 59509.41600 |
| P10 | 30.490542 | 44.808917 | 58816.33399 |
| P11 | 67.358042 | 16.570639 | 59063.60600 |
| P12 | 349.662875 | 15.959194 | 60504.53104 |

## What we ask

Two requests for each place, 24 in all, on the difference images: from **60 days before the record to 30 days after it**, and the same 90 days one year (365 days) earlier, which is the control. The eight had 30 days to each side of our first photo. Here our first photo is closed, so the days are counted from the record, in the same way for all.

What follows from the longer days:

- "Later", to check that ATLAS shows the star after the record, goes up to 30 days after the record
- "Before our photo" goes back to 60 days before the record
- The zero still comes from 30 to 10 days before our first photo

**Where we have no photo of the star**, the 30 days that we searched take its place: the first of those days stands for the day of our first photo. Without a brightness of ours, "should have seen it, and did not" is not possible there. If ATLAS saw the star there, it is not a false alarm: it can be the supernova itself, in days or hours without a photo of ours.

**The days since our last photo** (added on 31 December 2026, still before the first request). "Should have seen it, and did not" assumes that the star did not fade since our last night, and here more days can pass than in the eight. So, for all twelve, each visit that is compared with a photo of ours is told with two numbers more: how many days passed since our last photo before it, and how many magnitudes a day the star would have to lose to be below the limit of that visit, which is 5 times its noise. The count starts from what we expect there, already half a magnitude or 1 magnitude fainter because of the color. This is only information next to the answer. No cut changes, and the answer of the program stays the same.

**The reference photos.** ATLAS changed them near MJD 58417 and near MJD 58882, by its own [page of questions](https://fallingstar-data.com/forcedphot/faq/). The rule of the eight named only the second, because only that one fell in a control. The general form, for both: when a change falls in a control, only the longer side of it stays. For the eight this gives the same as before. Here it happens in P10. The control of P11 is from before the second change and its other days are from after it, the limit already described for two of the eight.

## When ATLAS wrote that it saw nothing

For many supernovas the page in the Transient Name Server also has the last time that ATLAS looked and saw nothing, with a limit. An AstroNote can have it too. For every such "nothing" in the 30 days before the record, we look at **the same visit** in what we asked for: the same telescope, the same filter, and less than 0.15 days between that time and the photos. The list is in the closed file. The possible answers, in the order in which they are tried:

| Answer | When | What it means |
| --- | --- | --- |
| **No good photo there** | The visit has fewer than three good photos, or none | The "nothing" says little, for us or against us |
| **Can't tell** | The visit is in a filter without a zero, or the control of the place sees something | |
| **The light is there** | The visit sees the star, with the same cut of 5 | If it is brighter than their limit, the "nothing" came from their program and not from the sky. If it is fainter, both are right |
| **Good photo, deep enough, and the light is not there** | The visit misses the star, as defined for the eight | It weighs against our photo |
| **Nothing there, and we have no photo of the star before it** | There is no photo of ours from before that visit to compare with | It says nothing about our photos |
| **Can't tell** | Anything else. The visit was not deep enough | |

- "No good photo there" comes with the number of photos and how many were good
- This question does not need the 10 visits in the control, because it is one visit against a brightness that we know. The answer says how many there were
- When the star is there or is missed, we write its brightness next to ours and say which filter each one is. ATLAS orange and our r or i are not the same. The rule already allows for that, with half a magnitude
- The answer for the place, above, does not change because of this one

## False alarms

The controls of the twelve, with the same cut. We expect some 200 visits that count. The limit is the same: **if the controls of two places or more see something, no "saw it" counts**, in any of the twelve, and neither does "the light is there".

## How it is done

- `witness.atlas twelve --out <folder>` runs only on GitHub, by hand, **twice, as two separate sets of requests**. The comment of each request has the label and no name
- `witness.atlas table <folder 1> <folder 2> --twelve <file>` compares the two. `witness.atlas judge --twelve <file> --sealed <closed file>` applies the rule
- **Added on 1 January 2027, after the first round was complete and before anybody looked at a number of it:** the line of ATLAS was slow, and the second round did not fit in one run. `witness.atlas collect --out <folder>` brings what is already in the line, once a day, and never makes a request. It says how many of the 24 it found and when they were asked. If one is gone, or if they were not all asked within one hour, it stops, and the second round is made again, whole. Nobody looks at the numbers of a round before both are complete
- The program was written and tested with invented places and numbers before the first request
- The answers go first to the owner, and not to this file. They are written here after the closed file is opened, whatever they are. If the rule has to change after we see a number, the change and its reason are written here, and the first answer stays

## Sources

The same as in [atlas-eight.md](atlas-eight.md), with the words of thanks that ATLAS asks for.
