# asteroids: is one hiding in this noise?

## Why we add photos and don't link dots

The first idea was to ask visitors to link lost detections into orbits. Computers already do that well:

- One program tests 10 million short tracks in half an hour, on a single processor core ([Tonry 2023](https://doi.org/10.1088/1538-3873/acff89)).
- The public list of leftover detections (the Isolated Tracklet File) has been mined at least twice: about 41,000 new asteroids ([Holman et al. 2018](https://arxiv.org/abs/1805.02638) (not read in full)), then tens of thousands of new objects ([Rodríguez et al. 2024](https://arxiv.org/abs/2401.01202) (not read in full)).

**What is still hard:** an asteroid too faint for any single photo. You guess a direction and a speed, shift the photos to follow it, and add them up. At the right guess, it lights up.

That takes a lot of computing. One team used the machines of a national laboratory ([Golovich et al. 2025](https://doi.org/10.1016/j.ascom.2025.100987) (not read in full)). Here, each visitor can try some of the guesses.

## Start from KBMOD

- [KBMOD](https://github.com/dirac-institute/kbmod) was made for this. BSD-2 licence. It needs an NVIDIA card (CUDA).
- It works: one search found 75 unknown objects and got back 24 known ones ([Smotherman et al. 2021](https://doi.org/10.3847/1538-3881/ac22ff) (not read in full)). The method is in [Whidden et al. 2019](https://doi.org/10.3847/1538-3881/aafd2d) (not read in full).
- Its folder `data/small` has 10 fake images with one fake moving object. Enough for a first scene.
- We found no version that runs in a browser. That is the new part.

## Answer key

1. Plant fake asteroids in the images and get them back.
2. Get back one real, known asteroid that is too faint for a single photo.
3. Put the same photos in the wrong order. Whatever lights up now is a false alarm. Count them.

## Size of one piece of work

25 images of 512 x 512 pixels, 2 bytes each, make 13 MB. Not checked: the time on a visitor's graphics card. Measure it before you promise anything on screen.

## Reporting to the Minor Planet Center

Since 11 December 2026 the MPC only processes finds in public archives [from people it has verified](https://docs.minorplanetcenter.net/mpc-ops-docs/archival-submissions/how-to-submit-archival-observations/). Read on 27 December 2026.

- MPC staff do the verification. Review by its committee for archival observations (SARC) is no longer required.
- They ask for finds of scientific interest first, with a short reason. Others may wait for months, and requests can be declined.
- The page lists the accepted archives with their observatory codes. DECam (W84), ZTF (I41), Pan-STARRS (F51, F52), Rubin (X05) and TESS (C57) are there.

## Traps

- **Stars win.** Subtract a reference image first, or every bright star looks like a find.
- **One night is a candidate.** A real asteroid shows up again on another night.
- **It is the visitor's computer.** Start only after a click on "help", with a stop button in sight.
- **Reports.** Nothing goes to the Minor Planet Center without the project owner's yes.
