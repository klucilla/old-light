# planets

Python pipeline for the `planets` scene. It downloads the source data, checks it against a known answer, and writes light files to `site/public/data/planets/` (20 MB at most).

Not started yet. The plan is in [docs/briefs/luz-1-planetas.md](../../docs/briefs/luz-1-planetas.md).

- `raw/` and `cache/` hold downloads. Git ignores both.
- `tests/` holds the answer key. CI runs it as soon as the folder exists.
