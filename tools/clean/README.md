# Clean

Shows what could leave the folder of the project, and why the rest stays. Python only, nothing to install.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/cores.ps1 luz-5 python -X utf8 tools/clean/clean.py
```

| Mode | What it does |
| --- | --- |
| show, the default | Reads sizes, dates and git, and prints a table. It touches nothing. `--long` gives one line for each folder. `--out captures/clean-list.json` also writes the list, which is the only file it ever writes |
| `clean <list>` | Sends an approved list to the Recycle Bin. A person types a word that has part of the hash of that list. Only after the owner says yes |

## What may leave

- `raw/` and `cache/` of closed hunts, when `proofs.csv` has the fingerprint (SHA-256), the address and the day when a part was downloaded again and compared. The file on the disk is read and has to match.
- Pictures in `captures/` that already have their light copy on the branch `captures`.
- `site/dist` and the results of tests. One command makes them again.
- A whole worktree, when its branch is in main, nobody uses it, and everything git ignores in it could leave or be made again.
- Names of branches already in main. The commits stay, and the program prints the command that brings each name back. It never writes on GitHub: for a branch there it only prints the command.

`node_modules` and `.venv` are not in the owner's order. They are counted apart, and leave only inside a whole worktree.

## What stays

- What is in [`keep.json`](keep.json), with the reason. It begins with what supports the open findings.
- Everything in a worktree that a session uses: changes not saved, a commit that is not on GitHub, a branch that is not in main, a lock, or any file changed in the last 48 hours. If GitHub does not answer, it stays.
- Data without a proof, and data whose download was not tested.
- Anything the program does not know, such as `.env`.

## Locks of the clean mode

1. The program and its rules have to be the same as on main, and the list needs its own hash and less than 7 days.
2. It looks at everything again. What changed since the list, or is in use now, stays.
3. Only plain names inside the project. It refuses `..`, a disk, a network place, a wildcard, the root, `.git`, `claims/` and `hunts/`, and it refuses to work if the project is, or holds, a folder of Windows or of a person.
4. It never goes through a junction or a link. A folder that has one inside is not sent.
5. Always the Recycle Bin. It reads the limit of the bin, leaves 10% free, sends at most 1 GB at a time, and does not send what does not fit, because Windows would delete it, or older things, for good. It does not silence that warning of Windows.
6. After each piece the bin has to hold exactly that many bytes more, in one thing more. If not, it stops.

## To add a proof

Read the file twice from the disk and take its SHA-256. Ask the archive for a few small pieces, never the whole file, and compare. Then write the line in `proofs.csv`; `start` is the byte of the original where our file begins. Only for a hunt that is closed.

## Tests

```powershell
python -X utf8 -m unittest discover -s tools/clean
```

They plant small projects inside `captures/`, with their own GitHub. With `CLEAN_REAL_BIN=1`, one more test sends a file of 3 KB and a folder of 5 KB, made by itself, to the real Recycle Bin. They stay there.
