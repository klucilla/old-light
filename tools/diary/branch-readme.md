# Diary of three planet catalogs

This branch is written every day by a robot, [catalog-diary.yml](https://github.com/klucilla/old-light/blob/main/.github/workflows/catalog-diary.yml).
It has no code. The program is in [tools/diary](https://github.com/klucilla/old-light/tree/main/tools/diary).

- `changes/<year>-<month>.csv`: what changed, one line per cell. `since` is the day of the copy before.
- `nasa.csv`, `exoplanet-eu.csv` and `open-exoplanet-catalogue.csv`: the last good copy, only with the columns that we compare, and without the date of each row.
- `last-read.json`: the day each catalog was read for the last time.
- `tepcat.md`: one line a day until 5 January 2027. Does the server of TEPCat, a list that we would like to read, answer from inside GitHub?

A change here is a change in a catalog, not an error and not a finding.

## Sources

- NASA Exoplanet Archive, table pscomppars, <https://exoplanetarchive.ipac.caltech.edu/>. This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program. DOI of the service: <https://doi.org/10.26133/NEA45>. Paper: Christiansen et al. 2025, <https://doi.org/10.3847/PSJ/ade3c2>.
- Exoplanet.eu, CC BY 4.0, <https://exoplanet.eu/>. This research has made use of data obtained from or tools provided by the portal exoplanet.eu of The Extrasolar Planets Encyclopaedia.
- Open Exoplanet Catalogue, MIT licence, <https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue>, [arXiv:1211.7121](https://arxiv.org/abs/1211.7121). Its licence:

  > Copyright (C) 2012 Hanno Rein
  >
  > Permission is hereby granted, free of charge, to any person obtaining a copy of this database and associated scripts (the "Database"), to deal in the Database without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Database, and to permit persons to whom the Database is furnished to do so, subject to the following conditions:
  >
  > The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Database.
  > A reference to the Database shall be included in all scientific publications that make use of the Database.
  >
  > THE DATABASE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE DATABASE OR THE USE OR OTHER DEALINGS IN THE DATABASE.
