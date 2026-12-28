# Choosing the photo of the day

The rule is in [`worlds/photo.py`](../worlds/photo.py). It uses no AI.

## The rule

1. **The words that come with the photo.** A full-size photo, from the left colour camera (`ZL0`) looking at the horizon, or from the left wide camera (`NLF`) looking to the sides, where neither the arm nor the deck shows. The family of sequences that photographs the arm (`ZCAM05`) stays out.
2. **The picture.** At most 3% nearly black and 2% burnt white. Then one of these:
   - a horizon: sky at the top, 6% to 62% of the height, with an even edge. More rocks and a horizon near one third of the height give a higher score;
   - no sky, colour camera, but big rocks.
3. The best score wins. Below 0.35 no photo is shown, and the story comes from the archive.

## First test (rule of commit b9037cf)

Tuned on 20 practice days, drawn with seed 20261228 from sols 15 to 2069. Then the next 60 days of the same draw.
It chose a photo on 20 of the 60 days. I looked at the 20: all passed. But a photo on one day in three is too few, so the wide camera and the big rocks came in. The arm also turned up in days that the first version left out, and `ZCAM05` was enough to remove it.

## Second test, written before looking

- The rule above, tuned on the 80 days already open.
- Test on the 60 days after those in the same draw, sols nobody opened. Each day uses the photos of three sols, up to 24 of them, spread in time.
- I look at every winner. It passes if it is the landscape of Mars, sharp, with no piece of the rover in the part we show, nothing black or burnt, and it makes you want to know where that is.
- The rule does not change after this test. If it does, the test starts again on other days.

### Result

Run twice, in separate processes, with the same answer both times. The 45 photos are in [`choice.csv`](choice.csv).

| | Days |
| --- | --- |
| Days in the test | 60 |
| Days with a photo above the limit | 45 (35 from the colour camera, 10 from the wide one) |
| Of those, passed when looked at | 44 |
| Failed | 1: sol 293, a piece of the rover at the bottom |
| Days with no photo, left to the archive | 15 |

About 37 of the 44 are striking. The other 7 are plain slopes, such as sols 1408 and 1836: they pass, and they are not memorable. One person looked, the same one who wrote the rule, so read 44 of 45 as kind.

The rule stays as it was. We did not patch it for sol 293, because then this would no longer be a test.
