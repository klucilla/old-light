# worlds

Python pipeline for the `worlds` scene. It downloads the source data, checks it against a known answer, and writes light files to `site/public/data/worlds/` (20 MB at most).

Not started yet. The plan is in [docs/briefs/luz-5-mundos.md](../../docs/briefs/luz-5-mundos.md).

- `raw/` and `cache/` hold downloads. Git ignores both.
- `tests/` holds the answer key. CI runs it as soon as the folder exists.
