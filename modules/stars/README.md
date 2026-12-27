# stars

Python pipeline for the `stars` scene. It downloads the source data, checks it against a known answer, and writes light files to `site/public/data/stars/` (20 MB at most).

Not started yet. The plan is in [docs/briefs/luz-3-estrelas.md](../../docs/briefs/luz-3-estrelas.md).

- `raw/` and `cache/` hold downloads. Git ignores both.
- `tests/` holds the answer key. CI runs it as soon as the folder exists.
