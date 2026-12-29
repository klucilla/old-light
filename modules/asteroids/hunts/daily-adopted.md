# The daily search: asteroids of "Adopt" with five answers

Written on 29 December 2026, before the program measured anything. The date that counts is the one of the commit. Nothing above "What came out" changes after that. If it has to, we say so here.

**The question.** Each piece of "Adopt an asteroid" is one asteroid that already has a name, in photos older than its first report. When five people have looked at a piece, it leaves the page. Then, and only then, the program measures it: does the
asteroid show up?

**Nobody looks at the photos of the queue.** No person, no picture, no test and no log. The program is tried only on the ten asteroids of `adopt-10.md`, which are already public.

## Where it looks

- `GET https://old-light-adopt.old-light.workers.dev/done`, the public list of the pieces with five answers. It never says what people answered, and the program does not know it either. Nothing changes in the server.
- The photos the page already shows, in `site/public/data/adopt/`. They are in the repository, so the search of the day asks nothing of the archive of the photos.
- At most **5 pieces a day**, in the order of the queue. The others wait. A piece is measured once.

## The measure

Each file has squares of 97 by 97 arcseconds, with the place NASA/JPL gives in the middle, and one weight a photo. The code is the one of `asteroids/stack.py`.

1. The place may be wrong by a few arcseconds. The program tries every place, and every slow and steady drift, that stays within **3.5 arcseconds** of the middle from the first photo to the last: the 3 of `adopt-10.md`, and half a pixel. The drift goes in steps of 0.7.
2. A photo with a hole at a place does not count there.
3. **A lead** is a sum with a signal **above 7**, and **above 3 in each half** of the photos, in order of time. These are `THRESHOLD` and `HALF` of `stack.py`, fixed for another search and not changed here. So one bad photo is not enough.

## Control

All on the ten asteroids of `adopt-10.md`, with the same cut:

- **Answer key:** how many of the ten come back. With other code and a lower cut (5) all ten showed up, and the weakest had 8.1. We expect most, and not always all.
- **Empty places:** the same measure at places 8 arcseconds apart in the same squares, 16 or more from the middle.
- **Photos in negative:** the same places, with light and dark exchanged.
- **Photos slid at random:** each photo moved by its own amount, up to 30 arcseconds each way, 100 times for each asteroid. This stands for the shuffled order. The squares already follow the asteroid, so to shuffle the order alone changes almost nothing and would measure nothing.
- **Fakes:** a dot with the brightness JPL predicts, at some of the empty places. The share that comes back says what the search can see.

**The limit:** one false lead a week. With 5 pieces a day that is 35 pieces a week, so the false alarm has to be below 1 in 35 pieces, in each of the three controls. If it is not, the cut goes up, in a commit of its own.

## What it says, and what it does not

- **What a lead means:** an asteroid that already has a name is probably in photos older than its first report. It is not a new asteroid. We expect most pieces to give one, because all ten did.
- **The search file** has how many pieces were measured, how many leads, and the signal of each one as a whole number. The name of the piece, the number of photos and the place are not there. The number at the end of a lead goes by the strength of the signal, not by the order of the queue.
- **The place we measure is written nowhere.** The branch `daily` and the logs of GitHub are public, so the program does not print it, does not keep it and does not put it in an error message. Who checks the lead runs the program with `--tell` on their own computer, and
  it says the piece and the place on the screen. On GitHub `--tell` refuses to run.
- **What stays public anyway:** its memory lists the pieces already measured, by day. The server already says which ones have five answers, the photos are on the site and this code is open. So with some work anybody can repeat the measure and find which piece a lead is.
  We do not say it. We cannot hide it.
- An asteroid that does not pass may just be fainter than predicted. The program does not say that it is not there.

## Measuring again

`--again <lead>` downloads all the photos of the piece again from the archive, makes the squares again and measures with the same cut. The list of photos is `hunts/adopt-queue-photos.csv`: names, times and predicted places, from lists. The lead stands only if it passes again.
The whole number may change by one, because the files of the site are rounded.
