# The page "What we have found"

How a finding gets a card at https://oldlight.refute.science/findings/. The order of the owner is at the end of [many-people.md](many-people.md).

## One file for each card

`site/src/scenes/<module>/findings/<name>.json`, and its two pictures in `site/public/data/findings/<name>/`. The name goes in the address, `/findings/<name>/`: English, short, and it never changes.

```json
{
  "claims": ["witness-sn-2020xqj"],
  "order": 1,
  "question": { "en": "Who photographed this explosion before everybody?", "pt": "Quem fotografou esta explosão antes de todo mundo?" },
  "sentence": { "en": "The star was already shining in this photo 28 hours before the first official record.", "pt": "A estrela já brilhava nesta foto 28 horas antes do primeiro registro oficial." },
  "before": { "file": "before.webp", "date": "2019-11-02", "alt": { "en": "...", "pt": "..." } },
  "after": { "file": "after.webp", "date": "2020-10-17", "alt": { "en": "...", "pt": "..." } },
  "mark": [50, 50],
  "see": [{ "en": "...", "pt": "..." }],
  "wrong": [{ "en": "...", "pt": "..." }],
  "credit": "ZTF/IPAC/Caltech",
  "source": "https://irsa.ipac.caltech.edu/Missions/ztf.html"
}
```

- `claims`: the files in `claims/`. A photo has one card for each finding. Findings that are numbers in a table share a card when they are the same kind of slip **and** stand at the same step. Every file in `claims/` is in exactly one card, and a test checks it.
- `order`: 1 is the easiest to see with the eyes. The page puts the weak candidates last by itself: their `claim` starts with "Weak candidate".
- `question`: up to 60 letters. `sentence`: up to 110. No catalog name, no unit that a child does not know, no "discovery". Two cards never ask the same question.
- `before` and `after`: WebP, square, 640 × 640, up to 90 kB each. Same place, same size, same contrast, north up, the thing in the middle. Nothing written or drawn on them: the page draws the little cross at `mark` (percent from the left and from the top) and writes the date. `date` is the night in UTC: a year, a month or a day. When a date says nothing, `label` takes its place: `{ "en": "1 photo", "pt": "1 foto" }`.
- `drawn: true` when it is a drawing. The page writes "drawing" on both.
- `see`: what the two pictures show, in one to three short sentences. `wrong`: the two to four strongest reasons in `could_be_wrong`, in plain words. Nothing here can say more than the file in `claims/` says.
- `credit`: the official sentence of the source, unchanged.

## The four steps come from the files

Nobody types them.

| Step | Lights up when |
| --- | --- |
| Found | the file is in `claims/` |
| Checked | it has `checks`: somebody measured it, or read it in the paper, a second time |
| Told | a message in `modules/<module>/drafts/` has `state: sent` and names it |
| Confirmed | it has `confirmed_by` |

Every message in `drafts/` opens with these lines, and they are the outbox:

```
---
to: Exoplanet.eu
state: sent            # checking, ready, sent, answered or corrected
sent: 2026-12-27       # only after the owner has really sent it
claims: [planets-eu-earth-masses, planets-eu-km-per-second]
waits: { en: 'a second photo has to confirm it first', pt: 'antes, falta uma segunda foto que confirme' }  # only while checking
---
```

`waits` ends the sentence "We have not told the list yet: ..." on the page. So the page and the outbox always give the same reason. `part` has the findings that the message speaks of only in part: the outbox says so, and the step "Told" stays dark.

`claims` has only the findings that the text of the message speaks of. A finding that falls keeps its file, with `status: withdrawn` and `withdrawn: { date, why: { en, pt } }`, and goes to "Knocked down" on the page.

## The finding on the home page

It is the first of the list, by `order`, that has nothing against it. The owner's rule, of 29 December 2026:

- While nobody outside the project has confirmed it, the page says so under the question. The sentence comes from `claims/` and leaves by itself when there is a `confirmed_by`.
- If another measurement does not confirm it, or an older record turns up, it leaves the home page and the next one goes in. Whoever learns of it writes `not_on_home`, with the day and the reason, in the file in `claims/`. If it fell, `status: withdrawn` is enough.
- A weak candidate is never there.
