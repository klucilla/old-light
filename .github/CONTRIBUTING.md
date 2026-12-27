# How to contribute

You don't need to know astronomy, and you don't need to ask first. Write in English or Portuguese, as you like.

## Tell us that something is wrong

A wrong number, a sentence nobody understands, a picture that does not move: [open an issue](https://github.com/klucilla/old-light/issues/new?template=something-wrong.yml).

It also counts if a picture did not surprise you. Our test is simple: in 3 seconds, without reading anything, do you want to ask "what is that?" If not, the picture has to get better or leave.

## Check a finding

This is the help we need most. Every finding is one file in [`claims/`](../claims/), and each file says:

- `claim`: what we say we found
- `data`: where the photos or numbers come from, exact enough to fetch them again
- `reproduce`: the command that repeats our calculation
- `could_be_wrong`: the ways it may fall apart, and how to test each one

Pick one and try to knock it down. Then [tell us what you saw](https://github.com/klucilla/old-light/issues/new?template=check-a-finding.yml), whatever the answer is. "It does not hold" is a good result, and the finding is then marked as withdrawn.

If it holds, and you want your name there, we add you to `confirmed_by` with a link to what you published.

## Show us what to look at

An old photo and a new one of the same place, a star with a strange past, a catalog with odd numbers: [send the idea](https://github.com/klucilla/old-light/issues/new?template=idea.yml). The data must be public, and its license must allow us to show it.

## Send code

1. Fork the repository, and make one small change per pull request.
2. To change the site, work in `site/`. Run `npm ci`, `npm run dev`, and before you send it `npm run typecheck`, `npm test` and `npm run build`.
3. To change a search, work in `modules/<name>/`. Run `uv run pytest`. The answer key, the test with things that are already known, has to pass.
4. Put a picture in the pull request when something on the screen changes.
5. Name the source of every number and every photo, and its license.

A few rules that keep the project honest:

- **The rule before the look.** A new hunt starts with a file in `modules/<name>/hunts/` that says what you will search, with which limit, and what would count as a finding. Commit it before you open the data.
- **Never "discovery".** What we find is a `candidate` or a `possible-error`. Other people confirm it.
- **Both languages.** Every text on the site exists in English and in Portuguese. If you speak only one, send that one and say so.
- **No cost, no trackers, no accounts.** The site is a set of files, and nothing about the visitor leaves the device.
- **AI is welcome, and declared.** Most of this project is made with it. Say what you used, and check what you send: you answer for it.

[`CLAUDE.md`](../CLAUDE.md) has the full rules, the map of the code and the steps to add an example. It is in Portuguese.
