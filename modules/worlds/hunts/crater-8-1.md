# The place 8-1, at 15.93 S, 73.07 E: size, date and what could be wrong

Asked by the owner of the project on 29 December 2026. This part was written and committed **before** the size was measured and before the last lists were read.

## What we already knew when we wrote this

- We had seen all the photos of the place, and measured how dark the middle is and how wide the dark part is ([new-crater.md](new-crater.md)). So this is not a blind rule. What it fixes in advance is the size, the lists and what makes the place fall.
- [Our rule for a hole](lro-pairs.md), written before we saw the place, **does not accept it**: the later photo of the pair has a high Sun, and an old small crater was there before. This check does not replace that rule and does not hide the result. If the place passes here, the owner decides knowing both.

## The size

- **The edge** is the bright ring around the dark middle, in photos with the Sun 32 degrees from overhead or less. The size is the distance between the brightest points of the ring on two opposite sides, in 18 directions, and the median of them. `worlds/rim.py` does it, with no hand on it.
- We chose the ring, and the cuts of the program, on 11 published craters of the groups `develop` and `develop2`. On the four that the program could measure, it gave 0.75 to 0.93 of the published size. It is not the width of the dark part, which is much smaller than the crater.
- **The answer key** is the 20 or so published craters of `blind` and `blind2` that the hunt found, 5 to 13 m, never used for this. The size of 8-1 is what the program gives divided by the median of measured over published in this key. The error is the spread of the key, or the spread of 8-1 between photos if that is larger.
- **If the key gives fewer than 6 craters, or a spread above 0.20,** we give no size, only a range.

## The second measurement

1. The same program again, in a separate run, with every photo downloaded again and read from the disk itself. It has to give the same numbers.
2. **Eyes that did not see the first one.** `worlds.rim blind` makes pictures with no names: the later photos of 8-1 with a high Sun, mixed with the published craters of the key, turned, mirrored and zoomed at random. Another session draws a circle on the edge of the crater in each one and writes its size in pixels, or `cannot tell`. It does not read this file, `new-crater.md`, `daily-words.csv` or the answers. Its error comes from the published craters of the same pile.

## The date

The last photo without it and the first photo with it, from every photo of the archive that shows the place, in any light. For each photo between the two, the distance from the place to the edge of the photo.

## The lists

For each list: what ground and what dates it covers. **Not being in a list only counts if the list covers this place and these dates.** What we cannot read is said. If somebody published it, it becomes `already known`, with the name and the link.

## What makes it fall

1. The program finds the ring in the photo of 3 March 2012, within 3 m of the same place.
2. It finds it in fewer than 3 of the 5 later photos with a high Sun, or the sizes differ from their median by more than 25 per cent.
3. **Shadow:** the dark and the bright side do not change places when the Sun comes from the other side.
4. **Light:** the bright soil is only there in photos with one kind of light.
5. **Defect of the photo:** the later photos show it at the same column of the same camera. A real thing falls in other pixels each time.
6. The other session, on the pictures of 8-1, says `cannot tell` in more than half, or its size is more than 30 per cent away from ours after both are corrected by the published craters.
7. Somebody published it.
