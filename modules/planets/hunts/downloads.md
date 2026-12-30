# What we downloaded, and what can come back

Written on 29 December 2026, for the owner's order to clean the folder. Nothing was deleted. The proofs are the lines of Planets in [tools/clean/proofs.csv](../../../tools/clean/proofs.csv). A proof has the size and the fingerprint of the file, read twice from the disk itself in separate runs, and an address where two small pieces were the same as ours.

## The tables in `raw/`: they stay

**A catalog that changes every day cannot be downloaded again as it was.** For each file, what holds the findings, and if the copy stays.

| File | Can it come back? | What holds the findings without it | Case |
| --- | --- | --- | --- |
| `pscomppars.csv.gz` | No. NASA only gives the table of today | The wrong cells: `01-slips.csv`, `01-other-quantity.csv`, `claims/`. All the checks: `01-half-a.csv.gz`, `01-half-b.csv.gz` | Stays: the false alarm of the [daily search](daily-rows.md) is measured on it |
| `ps.csv.gz` | No, the same | The papers that were read: `01-sources.csv`, `01-sources-rest.csv` | Stays, the same reason |
| `eu.csv.gz` | No. Exoplanet.eu only gives today's file | As for `pscomppars` | Stays, the same reason |
| `oec.xml.gz` | Yes. The file in [commit 253d999](https://github.com/OpenExoplanetCatalogue/oec_gzip/commit/253d999172c51cb091fd7a37c5740357a3504911) is the same, byte by byte, again on 30 December, and it has a line in `proofs.csv` | As for `pscomppars`, and `02-oec-labels.csv` | Stays: the measure reads it from the disk, together with the other three. It is 1 MB |
| `ps-dates.csv.gz` | No. It says on which day each paper came into NASA's table, as it was on 29 December | The numbers in `daily-rows.md` | Stays: without it, "changed in the last 90 days" cannot be measured again |
| `04-nasa-a.csv`, `04-nasa-b.csv` | No. The two are equal, byte by byte | `04-distances.csv.gz`, with both distances of the 4,480 stars, and `04-gaia.csv` | What holds the finding is in the repository. They wait only because the finding was not sent yet |
| `04-tic-a.jsonl`, `04-tic-b.jsonl` | The numbers, yes, from MAST. The file, no: the service answers to a question and not to an address, and the order of the rows changes. The two have the same rows | The same | The same |

So the first five stay until the false alarm of the daily search is counted again, after four weeks of real days. The other four could leave when `planets-nasa-old-distance` is closed.

## The photos in `cache/`: they can come back

They belong to the stories in `daily/archive/`, which are done, and not to a hunt. No finding stands on them. `planets.gallery` downloads again the ones that it needs.

| Folder | With a proof | Without a proof |
| --- | --- | --- |
| `cache/gallery/`, the photos of the stories | 81 files, 114.4 MB: all of them | 0 |
| `cache/shelf/`, photos that we looked at while choosing | 105 files, 26.8 MB: all of them | 0 |
| `cache/shelf/`, made by us: contact sheets, captures of the page, small programs and notes | | 57 files, 11.5 MB |

- **All 176 addresses of the first day were tested, and not only a sample,** because the line of each file says that its own address was tested. For each one, two pieces of up to 16 KB, one from the middle and one from the end, and the size of the whole file. One request at a time, with a pause.
- **10 of these are small versions that Wikimedia draws when asked.** Its server gives them whole and not in pieces. On 30 December 2026 each one was downloaded again whole, and every byte is the same.
- **What we made ourselves** has no address, so it can have no proof. No finding and no page uses it.
