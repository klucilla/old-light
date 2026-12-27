# witness

Python pipeline for the `witness` scene. It downloads the source data, checks it against a known answer, and writes light files to `site/public/data/witness/` (20 MB at most).

Not started yet. The plan is in [docs/briefs/luz-2-testemunha.md](../../docs/briefs/luz-2-testemunha.md).

- `raw/` and `cache/` hold downloads. Git ignores both.
- `tests/` holds the answer key. CI runs it as soon as the folder exists.
