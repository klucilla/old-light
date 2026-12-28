# Choosing the photo of the day

The rule is in [`worlds/photo.py`](../worlds/photo.py). It uses no AI.

## The rule

1. **The words that come with the photo.** Full-size photo from the left colour camera (Mastcam-Z, `ZL0`), at least 1600 by 1100 pixels, looking between 12 degrees below and 6 degrees above the rover's own level. The family of sequences that photographs the rover's arm (`ZCAM05`) stays out.
2. **The picture.** At most 3% nearly black, at most 2% burnt white. Sky at the top, taking 6% to 62% of the height, brighter than the ground, with an even edge. More rocks and a horizon near one third of the height give a higher score.
3. The best score of the last days wins. Below 0.35, no photo is shown and the story comes from the archive.

## The test, written before looking

- Tuned on 20 practice days, drawn with seed 20261228 from sols 15 to 2069.
- Test on the next 60 days of the same draw. Each one uses the photos of three sols. Up to 16 per day, spread in time.
- I look at every winner and say if it passes: the landscape of Mars, sharp, no rover in front, nothing black or burnt, and it makes you want to know where that is.
- The rule does not change after the test. If it does, the test starts again on other days.
