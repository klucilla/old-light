# Clean

Shows what could leave the folder of the project, and why the rest stays. Python only, nothing to install.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/cores.ps1 luz-5 python -X utf8 tools/clean/clean.py
```

| Mode | What it does |
| --- | --- |
| show, the default | Reads sizes, dates and git, and prints a table. It touches nothing. `--long` gives one line for each folder. `--out captures/clean-list.json` also writes the list, which is the only file it ever writes |
| show with `--draft` | Uses the lines of `done/` that are beside the program and not in main yet, to check them. It cannot write a list |
| `prove <file or folder>` | Reads it twice straight from the disk and prints the first columns of its line in `proofs.csv`. It writes nothing |
| `clean <list>` | Sends an approved list to the Recycle Bin. A person types a word that has part of the hash of that list. Only after the owner says yes |

## What may leave

- `raw/` and `cache/` of closed hunts, when `proofs.csv` has the fingerprint (SHA-256), the address and the day when a part was downloaded again and compared. The file on the disk is read and has to match.
- Pictures in `captures/` that already have their light copy on the branch `captures`.
- Pictures that the owner named, under `leave` in `keep.json`.
- `site/dist` and the results of tests. One command makes them again.
- A whole worktree, when its branch is in main, nobody uses it, and everything git ignores in it could leave or be made again.
- `node_modules` and `.venv` of a finished worktree: its branch is in main, nothing is unsaved, and nobody touched it for 48 hours. One command makes them again. In the main folder they stay.
- Names of branches already in main. The commits stay, and the program prints the command that brings each name back. It never writes on GitHub: for a branch there it only prints the command.

**When `node_modules` is a junction** to the folder of another worktree, only the junction leaves, and never what is behind it. It has no content, so it does not go to the Recycle Bin: the program prints the command that makes it again. A folder that a worktree in use reaches through a junction stays.

## What stays

- What is in [`keep.json`](keep.json), with the reason. It begins with what supports the open findings.
- Everything in a worktree that a session uses, except data under [the rule below](#data-in-a-worktree-that-is-in-use): changes not saved, a commit that is not on GitHub, a branch that is not in main, a lock, or any file changed in the last 48 hours. If GitHub does not answer, it stays.
- Data without a proof, and data whose download was not tested.
- Anything the program does not know, such as `.env`.

## Data in a worktree that is in use

Reading a file does not change its date, so a date alone cannot say that nobody needs it. A file of `raw/` or `cache/` leaves a worktree in use only when all of this is true:

1. It has a complete proof in `proofs.csv`, and no rule of `keep.json` holds it.
2. The session that owns the module wrote in `done/<session>.csv` that it does not use the folder any more. luz-1 speaks for planets, luz-2 for witness, luz-3 for stars, luz-4 for asteroids and luz-5 for worlds.
3. The newest file of that folder, changed or made, is older than 48 hours **and** older than the line. If it is newer than the line, somebody came back, and the line does not count any more.
4. No link of another worktree reaches it.
5. It is in the list that the owner approved.

```csv
folder,date,why
modules/worlds/raw/,2026-12-29T15:30,the hunt is over and its table is in the repository
```

- A folder ends with `/`. One file may be named too. A comma in `why` asks for quotation marks.
- `date` is a day, or a day and an hour, in the time of this computer. A day alone counts from its first minute, so for files made on that same day write the hour.
- The program reads these files as they are in main on GitHub, never from a worktree. Without GitHub, or if main there is newer than here, no line counts.
- A line about another module, outside `raw/` and `cache/`, with `..` or in the future is refused, and the table says why. The others go on.
- To use the data again, take the line away. A thing whose line changed after the list was made stays.

A picture that the owner named under `leave` counts its own 48 hours, because the main folder is always in use.

## Locks of the clean mode

1. The program and its rules have to be the same as on main, and the list needs its own hash and less than 7 days.
2. It looks at everything again. What changed since the list, or is in use now, stays. Sizes and dates are read once more just before each thing leaves, because a person takes time to type.
3. Only plain names inside the project. It refuses `..`, a disk, a network place, a wildcard, the root, `.git`, `claims/` and `hunts/`, and it refuses to work if the project is, or holds, a folder of Windows or of a person.
4. It never goes through a junction or a link. A folder that has one inside is not sent.
5. Always the Recycle Bin. It reads the limit of the bin, leaves 10% free, sends at most 1 GB at a time, and does not send what does not fit, because Windows would delete it, or older things, for good. It does not silence that warning of Windows.
6. The small ones go first. After each piece the bin has to hold exactly that many bytes more, in one thing more. If not, it stops.

## To add a proof

Each session does it for its own hunts, and only for the closed ones.

1. `python -X utf8 tools/clean/clean.py prove modules/worlds/raw/a.bin` gives the name, the size and the SHA-256. For many small files, name the folder: it gets one line and one fingerprint for all of it, and later any change in it cancels the proof.
2. Ask the archive for a few small pieces, never for the whole file, and compare. For something our program made, make a sample again and compare.
3. Write the line in `proofs.csv`. `url` is where the original is, `start` is the byte of the original where our file begins, and `tested` begins with the date and says what was compared.

A rule in `keep.json` always wins over a proof. Only the owner takes something out of a rule, by name, and it goes in the `but` of that rule. It still needs everything else: the proof, the line of the session, the 48 hours and the approved list.

## Tests

```powershell
python -X utf8 -m unittest discover -s tools/clean
```

They plant small projects inside `captures/`, with their own GitHub. With `CLEAN_REAL_BIN=1`, two more tests use the real Recycle Bin, only with things they make: a file of 3 KB and a folder of 5 KB, and then the whole program, with a planted worktree, a junction and a file of 1 GB that takes no room on the disk. What they send stays in the Recycle Bin.
