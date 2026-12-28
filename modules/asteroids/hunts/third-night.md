# A third night for the candidate

Written on 27 December 2026, before any photo of 18 December 2019 or of 30 January 2020 was downloaded. The date that counts is the one GitHub shows for the
first commit of this file in the pull request. Nothing above "What came out" changes after that.

**Why.** On 19 December 2019 the search of `hunts/second-night.md` found one dot that passes its rule, at RA 100.8615, Dec +22.1389, moving 30.16 arcseconds an
hour west and 1.24 north, with a signal of 12.8. That search has not finished: 6 of its 21 squares are missing while we write this. And its controls are noisy: shuffled
photos and photos in negative pass the same rule too. So December alone settles nothing, and this test is needed.

**One orbit explains both nights** (chi squared 0.1, for 2 degrees of freedom): size 3.10 au (2.58 to 3.16), eccentricity 0.19 (0.04 to 0.28), tilt 0.9 degrees (0.6 to 1.3). That is a common
orbit of the outer asteroid belt. If the two dots were two different things, nothing would force the orbit to be a common one. It proves nothing alone:
the search only accepted dots that some orbit of the belt could explain. A second solution, much closer to us (1.55 au), fits worse (chi squared 2.9) but is not
excluded. It is left out here.

## The strong test: 30 January 2020, from Chile

The Dark Energy Camera, on a 4 meter telescope, took two photos of 150 seconds there, at 03:00:28 and 03:03:26 UT, 178 seconds apart, for someone else's project
(2018B-0122). They are public. From the numbers in the file headers alone (sky 980 counts, zero point 31.03, 1.67 air masses) and a guess of 1.3 arcseconds for the seeing, a dot of
magnitude 23.1 should have a signal near 12 in each photo, and the limit of 5 is near magnitude 24. So the dot should be visible in each photo alone.

- **Where:** the orbit puts it at RA 92.814, Dec +22.379. Two nights do not fix the distance well, so the possible places are a line, almost east to west: from 0.36 degrees west to 1.27 east,
  and about 20 arcseconds wide. 97% of the orbits fall inside the photo.
- **How it moves:** 0.40 to 0.91 arcseconds west between the two photos, depending on the place on the line. Stars do not move. That is what tells them apart.
- **How bright:** about magnitude 23.1 in red.

**A dot counts as ours** when all of these hold:

1. It is in both photos with a signal of 5 or more in each.
2. In the first photo it is within 12 arcseconds of the place of one of 3,000 orbits drawn from the errors of the two nights.
3. Between the two photos it moves as that same orbit says, within 0.3 arcseconds on each axis, after the stars around it are lined up. The motion is at least 4 times its own error.
   (At a signal of 12 we expect an error of about 0.07 arcseconds in the motion.)
4. Its brightness is within 0.7 magnitude of what that orbit says, and agrees between the two photos within 0.5.
5. It is not a known asteroid (SkyBoT, within 5 arcseconds, or three times the error SkyBoT gives).

**Test of the forecast.** For known asteroids with places in January and December blurred by errors like ours, NASA/JPL's place on 30 January is
0.7 to 11.0 arcseconds (2014 OW52, 2015 BX73, 2013 JB82, 2014 UE234 and 2005 YH78)
from the nearest of the 3,000 orbits, and the motion between the photos agrees to 0.01. We first wrote 4 arcseconds in point 2, and this test, done without any photo,
showed that it was too narrow. The orbits of the search of December, which are not drawn with this fit, fall along the same line.

**Controls**

- **Gate:** known asteroids of magnitude 18 to 22.5 in the same photos, with a place known to 1 arcsecond, go through the same motion test. At least 80% have to pass.
- **Fakes:** 60 on the line, with the motion and the brightness the orbit gives there. We say how many come back.
- **Wrong lines:** the same line moved 30 to 330 arcseconds north and south, 20 times. What passes there is chance, or an asteroid that has nothing to do with ours.
- **Wrong way:** the same line with the motion turned to the east. Nothing real passes there.

The program is tried out on the known asteroids, at 60 arcseconds or more from the line. The line itself is looked at once.

**What we will say**

- **One dot passes,** and the wrong lines give less than 0.2 dots a line: "seen on a third night". We fit one orbit to the three nights and say how well it fits.
- **One or more, but the wrong lines give 0.2 or more a line:** we list them all and say that we cannot tell yet. Each one then gives a sharp orbit, which other nights can test.
- **More than one:** the same.
- **None:** "not found on 30 January 2020", with the share of the orbits inside the photo times the share of the fakes that came back. If that share is high, it counts against the candidate, and the
  claim says so.

## The weak test: 18 December 2019, from Palomar

This one was promised in `hunts/second-night.md`. ZTF took 39 usable photos of the place on that night (field 564, CCD 15, quadrant 2). They are shallow, of magnitude 19.7. There we wrote "a signal near 5";
worked out again from the depth of each photo, it is about 2 to 3. So this test can neither confirm nor kill. We add up the 39 photos along 300 of the drawn orbits,
as in `hunts/adopt-10.md`, compare with 48 empty places 20 to 250 arcseconds north and south, and report the number.

## What comes next if it is there

The loose reports of the Minor Planet Center and the orbits of all known asteroids are searched again, now with a much narrower orbit. Nothing is sent to anyone.

## Added after the look at the first line, before the second

The search of December ended after this rule was public, and it left **two** dots, not one. Everything above was built on the first. The second is at RA 100.6505, Dec +22.1351, moves 29.65
arcseconds an hour west and 1.27 north, magnitude 23.0. We now test it in the same two photos with the same program, the same limits and the same controls, and with nothing else changed. Its line crosses
sky that the first test partly saw, so this is not a fresh look. The words for the result are the same.

The result is in "What came out".

## What came out

**30 January 2020, from Chile, first dot: not confirmed.** Three readings, in this order:

1. *By the rule as it was published,* nothing passes. The only dot on the line was taken for the known asteroid 2015 RJ230, by a mistake of ours in point 5. We took "three times the error SkyBoT gives" without
   a ceiling, and the error of 2015 RJ230 is 85 degrees. It was 1.8 degrees away.
2. *With a ceiling of 60 arcseconds,* added after the look, one dot passes: RA 92.9366, Dec +22.3885, magnitude 23.2, signals 8.6 and 7.8. The wrong lines give 5 such dots in 20, or 0.25 a line. That is
   above the 0.2 of the rule, so the words are "we cannot tell yet".
3. *Outside the rule,* we looked at the place. It is a wide smudge beside a star, and it is in the same place in the photos of Pan-STARRS from years before (r, i and z filters). Something that was already there years before is
   not our asteroid. Against that, the test measured a motion of 4.5 times its error there; on something wide beside a star that number is not worth much. It also misses the motion of the orbit by 0.28
   arcseconds, more than three times its error.

So by the rule we cannot tell, and we do not take that dot for the candidate. 85% of the orbits fall on a chip and 35 of the 53 fakes there came back (66%), so this look had a 56% chance of seeing it. Around the brightness we expected
(22.5 to 23.4) 20 of 24 fakes came back. This counts against the candidate, or against the December dot being the same thing. It does not settle it.

- **Gate:** 168 of the 187 known asteroids came back (90%, the gate was 80%), down to magnitude 22.5.
- **The wrong way:** 1 dot passes there, where we wrote that nothing would.

**30 January 2020, from Chile, second dot: not found.** Nothing passes on its line, known or unknown. 78% of its orbits fall on a chip and 46 of the 47 fakes there came back, so this look had a 76% chance
of seeing it. Nothing unknown passes on the 20 wrong lines or the wrong way. One common orbit fits this dot and the one of January too (chi squared 1.0, for 2 degrees of freedom).

**18 December 2019, from Palomar: this says nothing.** The 39 photos add up to a signal of 3.8, where 4.1 was expected from their noise. But 29 of the 48 empty places shine more than that, up to 77: the
line runs close to the bright stars that ruined part of the search of December. The same number would come out with no asteroid at all.

**So the candidate stays what it was:** a dot seen well on one night, 14 January 2020, and not confirmed on any other. There is no package for the Minor Planet Center.
