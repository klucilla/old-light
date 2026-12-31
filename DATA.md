# What belongs to whom

This project makes very little of what it shows. It reads photos and tables that other people made and shared. This page says who owns each thing in this repository, and on what terms you can use it.

## Ours

| What | Where | Terms |
| --- | --- | --- |
| The code | `site/src/`, `tools/`, `.github/`, the Python in `modules/` | [Apache 2.0](LICENSE) |
| The rules, the results and the texts | `docs/`, `claims/`, the `.md` files in `modules/` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Our own columns in the tables: what was searched, the measurements and the verdicts | `modules/*/hunts/` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

To cite us, use [`CITATION.cff`](CITATION.cff). Please cite the source of the data too: without it there is nothing here.

## Not ours

Our license does not cover any of this. The exact credit sentence of each source is in the `Sources` section of the module's README, and in **How do we know?** on the site.

| What | Where | Whose | Terms we found |
| --- | --- | --- | --- |
| Values from three planet catalogs | `modules/planets/snapshot/`, `modules/planets/hunts/` | NASA Exoplanet Archive and ExoFOP. The Extrasolar Planets Encyclopaedia. Open Exoplanet Catalogue | The first two ask for a sentence of credit. Exoplanet.eu is CC BY 4.0. The Open Exoplanet Catalogue is under the MIT license |
| Names, places and dates of supernovae | `modules/witness/hunts/` | [Transient Name Server](https://www.wis-tns.org/) and the [ZTF Bright Transient Survey](https://sites.astro.caltech.edu/ztf/bts/bts.php), Fremling et al. 2020, Perley et al. 2020, Rehemtulla et al. 2024 | We found no license and no fixed sentence on the pages we read |
| Small pieces of ZTF photos | `site/public/data/asteroids/`, `modules/witness/tests/` | Zwicky Transient Facility, kept by IRSA | The [IPAC image policy](https://www.ipac.caltech.edu/page/image-use-policy) allows any use, with credit |
| Photos of the Moon and Mars | `site/public/data/worlds/`, `modules/worlds/tests/photos/`, `modules/worlds/daily/`, `modules/worlds/hunts/` | NASA, and the teams of each camera. Mars from orbit, in the daily stories: the copies of the USGS | Public domain, or CC0, with credit |
| Measurements from glass plates | `modules/stars/tests/data/`, `modules/stars/hunts/`, `site/public/data/stars/` | DASCH, Harvard | [Credit and citation](https://dasch.cfa.harvard.edu/citing/) |
| Light and X-rays of two supernovas, in numbers | `site/public/data/witness/`, `modules/witness/hunts/` | TESS, by way of MAST. Swift, by way of HEASARC | NASA asks for a sentence of credit |
| The stars of "What sky is this?" and their names | `site/public/data/sky/` | The [SAO Star Catalog](https://heasarc.gsfc.nasa.gov/W3Browse/star-catalog/sao.html), Smithsonian 1966, in the version of 1989 of NASA's Astronomical Data Center, by way of HEASARC. The names are from the [IAU](https://exopla.net/star-names/modern-iau-star-names/) | NASA marks the catalog as public use permitted. The table of names is CC BY, with credit. What we found and did not find about the terms is in the [README of the module](modules/sky/README.md#sources) |
| Stars, their names and the figures, in the sky of the city | `site/src/today/stars.json` | Taken from the lists of "What sky is this?": the SAO Star Catalog, the names of the IAU, and the figures of [d3-celestial](https://github.com/ofrohn/d3-celestial), by Olaf Frohn. What we changed: only the 692 stars down to magnitude 4.3, rounded to a tenth, 24 names, and 32 of the 88 figures | The stars and the names as in the row above. d3-celestial is BSD 3-Clause, and its notice is inside the file |
| Names, places and time zones of 180 cities | `site/src/today/cities.json` | [Natural Earth](https://www.naturalearthdata.com/) 5.1.2, with names from Wikidata. The time zones are from the [IANA list](https://www.iana.org/time-zones) | Public domain, both |
| Known variable stars | `modules/stars/hunts/`, a name and a kind next to each star | VSX, by the AAVSO: Watson, Henden and Price 2006, read in the copy at VizieR | The site of VSX did not answer us in December 2026, so we did not read its terms |

## On GitHub and on the site, but not in the releases

A release goes to Zenodo and stays there for good. So the pictures below, which have terms of their own, are left out of the release file. They stay in the repository and on the site, with their credit. [`.gitattributes`](.gitattributes) has the list, and `python tools/release.py` checks it.

| What | Where | Why it stays out |
| --- | --- | --- |
| Stars on the globe | `site/public/data/witness/sky.json` | Hipparcos catalogue, ESA, [CC BY-NC 3.0 IGO](https://creativecommons.org/licenses/by-nc/3.0/igo/deed.en): not for commercial use |
| Pictures of the glass plates | in `site/public/data/stars/`, `site/public/data/witness/` and `modules/stars/hunts/` | Harvard asks for credit. We found no written license that names the newer plates |
| Colour photos of the sky | in the same folders of the site | Pan-STARRS, SDSS, SkyMapper and DSS by way of the CDS, under ODbL 1.0. Hubble and Legacy Surveys, under CC BY 4.0, with the credit on the picture |
| The queue of "Adopt an asteroid" | `site/public/data/adopt/` | The first look belongs to the visitors |
| The photos of the stories of the five projects, kept ready for the site | `modules/planets/daily/`, `modules/witness/daily/`, `modules/stars/daily/`, `modules/asteroids/daily/`, `modules/worlds/daily/` | Made from the glass plates of Harvard, the Digitized Sky Survey, whose plates [belong to the observatories](https://archive.stsci.edu/dss/copyright.html), and ZTF. The asteroids from close by are pictures of NASA/JPL-Caltech and its partners, [free to use with their credit](https://www.jpl.nasa.gov/jpl-image-use-policy/), and stay out with the plate of the same story. Photos of Hubble, Webb, ESO, ALMA, [NOIRLab](https://noirlab.edu/public/copyright/) and the Event Horizon Telescope are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and two of Juno, prepared by Kevin M. Gill, under CC BY 3.0. Four more were prepared by other people from public data: three of Juno, by [Roman Tkachenko](https://photojournal.jpl.nasa.gov/catalog/PIA21381), by [Andrea Luck](https://photojournal.jpl.nasa.gov/catalog/PIA26340) and by [Vladimir Tarasov](https://photojournal.jpl.nasa.gov/catalog/PIA25727), under CC BY, and one of Venus, from the Japanese probe Akatsuki, by [Kevin M. Gill](https://commons.wikimedia.org/wiki/File:Venus_-_November_27_2018_-_50495187752.png), under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). The data of Akatsuki are open: [ISAS/JAXA](https://www.isas.jaxa.jp/en/researchers/data-policy/) asks for its name, and for a word about what was changed. One photo of Hubble also has a photo of Euclid in it, and some that ESO publishes were taken by other telescopes, such as the Nordic Optical Telescope: the credit says so. The ones of NASA missions, GALEX, Spitzer and WISE among them, with the photos taken by astronauts and by the camera EPIC, STScI, the U.S. Geological Survey and the U.S. Naval Observatory are free to use. One old photo of Venus, kept by the [Community Archives of Belleville and Hastings County](https://commons.wikimedia.org/wiki/File:45._Photograph_of_crescent_Venus_(22721976006).jpg), is in the public domain. Each story shows the credit of its photos. The texts, the dates and the credits of the stories do go in the release |
| The map of the sky behind "The night that opened" | `site/public/today/` | 2MASS, by way of the CDS |
| The two pictures of each finding, and the ones that go with a link | `site/public/data/findings/`, `site/stills/` | Made from ZTF, from the glass plates of Harvard and from the scenes of the site, with the photos above in them. Each finding shows the credit of its photos |
| The pictures of the README, and small ones for the tests of the page | `docs/media/`, `site/tests/daily/photos/` | Made from the ones above |
| Photos by other people, for the tests of "What sky is this?" | `modules/sky/tests/photos/` | From Wikimedia Commons, reduced: CC0 or CC BY. The author, the license and the link of each one are in [`photos.json`](modules/sky/tests/photos.json), which does go in the release. They stay out because of the size |
| The example of "What sky is this?" | `site/public/data/sky/example.webp`, and `invite.*.webp` and `link.*.jpg` beside it, which are the same picture with the names on it | The sum of 7 photos taken with a phone, made with the help of AI. Its author, who is not named, allowed it only in this page, in its invitation on the home page and in the picture of its link. Our license does not cover these pictures |

If something of yours is here and should not be, [tell us](https://github.com/klucilla/old-light/issues/new) and we take it down.
