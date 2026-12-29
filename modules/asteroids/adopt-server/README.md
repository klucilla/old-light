# The small server of "Adopt an asteroid"

A Cloudflare Worker and a D1 database. It has two jobs: to know how many people have looked at each asteroid (after five, the asteroid leaves the page), and to hear what visitors say about a page with one tap.

**On air since 28 December 2026**, with the owner's yes: https://old-light-adopt.old-light.workers.dev. Nobody publishes a new version without asking the owner.

**The second version is on air since 28 December 2026, 14:04 UTC**, also with the owner's yes. It says how many people have looked (`looks` and `look`). If it breaks, the first one is version `1750535e-8ca9-48a1-a15b-066b45bf2cdc`, and `npx wrangler rollback` brings it back. A login needs only `account:read`, `user:read` and `workers_scripts:write`, unless the database changes.

**The third version, with `/say` and `/said`, is on air since 29 December 2026, 14:39 UTC**, also with the owner's yes. It added two tables, so that login also asked for `d1:write`. The second version is `2cc2dd1e-eb4c-4dc3-af45-b0b6eee344f5`: it works with the two tables there, and ignores them.

## What it keeps

Three tables. `answers`, with three columns: which asteroid (`piece`), yes or no (`seen`) and the time (`at`). `said`: which page (`about`), which word (`say`), how many times (`n`) and the last day (`last`). `links`: the link that somebody pasted under "Somebody had already published it", with the finding and the day. No name, no e-mail, no IP address. The name on the certificate never leaves the visitor's device. The Worker writes no log, and its observability is off.

## What it answers

| Request | Answer |
| --- | --- |
| `GET /done` | `{"done": ["2019-pj"], "looks": {"2019-pj": 5, "2020-rr2": 1}}`: the asteroids with five answers, and how many each one has. Never what people answered |
| `POST /answer` with `{"piece": "2020-rr2", "seen": true}` | `{"kept": true, "look": 2}`: this was the second answer. Or `{"kept": false}`, when it already had five |
| `POST /say` with `{"about": "findings/some-name", "say": "flaw"}` | `{"heard": true}`. The words are `flaw`, `other` and `published` for a finding, and `liked`, `lost` and `broken` for any other page. `published` may bring a `link` |
| `GET /said` | `{"findings/some-name": {"flaw": 2, "links": ["https://doi.org/..."], "other links": 1}}`. Only links to known places of astronomy are shown. The owner reads the others in the table `links` |

Twice a day the workflow `doubts` reads `/said`, and opens an issue for the owner when somebody doubts a finding.

It takes only the asteroids in `src/pieces.json` (the 89 near Earth, then the 42 of the main belt, which the page opens by itself when the 89 are complete), and only requests from the site. In `npm run dev` it also takes requests from this PC.

## Try it

```powershell
npm ci
npm run db      # makes the local database
npm run dev     # http://localhost:8787
npm test        # in another window, with the server on. It leaves its own answers in the local database
```

Then open the site with `VITE_ADOPT_API=http://localhost:8787`. With no address, or with the server off, the page works the same way: the answers wait on the visitor's device and go on the next visit.

## To publish a new version

- The owner says yes and logs in with `npx wrangler login`. No key goes into a file, a log, a pull request or a chat. Log out at the end, with `npx wrangler logout`.
- Check that the account is on the free Workers plan.
- There is only one Worker and one database, both called `old-light-adopt`. Touch nothing else in the account.
- `npm test` on the PC first, then `npx wrangler deploy`. A change in `schema.sql` goes with `npx wrangler d1 execute old-light-adopt --remote --file schema.sql`.

## Known limits

- Without keeping IP addresses, the server cannot tell five people from one person who answers five times. One device does it only once, but a program could do it. An answer is only a clue: every "yes" is tested before anything goes to `claims/`.
- If the page is closed after the answer arrives here and before the reply gets back, the answer goes again on the next visit and counts twice. Telling the two apart would need a mark for each device, and we do not keep one.
- One tap counts as one. The device sends the same word about the same page only once, but a program could send it many times. So the numbers only say where to look: they never change a finding. The tables stop growing at 4,000 rows and 1,000 links.
- Each visit reads the whole table of answers. With 131 asteroids and five answers each, that is at most 655 rows a visit.
