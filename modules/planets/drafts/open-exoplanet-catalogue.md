---
to: Open Exoplanet Catalogue
state: sent
sent: 2026-12-27
claims: [planets-oec-nasa-labels, planets-oec-earth-units, planets-oec-old-radii, planets-oec-star-temperature, planets-single-cells]
part: [planets-paper-tables]  # only LHS 1140, one of its five papers
---

# Message to the Open Exoplanet Catalogue

**Sent on 27 December 2026** by the owner of the project, by email, to the address in the [README of the catalogue](https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue#readme). This is the text that was sent. The nine values and the examples were read again in the catalogue that evening, at 22:17 (UTC-3).

---

**Subject:** Estimated masses without a label, and nine values that do not seem to match the papers

Hello,

Thank you for keeping the Open Exoplanet Catalogue open. I run a small open project that compares planet catalogues with each other and with the papers. In your files of 27 December 2026 we found one thing in the import from NASA and nine single values. Checking reports takes time, so each one comes with its source and with the value ready for the file.

**1. Estimated masses and upper limits without a label**

[generate_exoplanetarchive_systems.py](https://github.com/OpenExoplanetCatalogue/oec_continuity/blob/b0337fc54924d0200ff2d156afae16b17a79a7df/generate_exoplanetarchive_systems.py#L237) copies pl_bmassj from pscomppars, but not pl_bmassprov or pl_bmassjlim. So 318 planets have as mass a value that NASA only estimates from the radius ("M-R relationship"), and 25 have an upper limit written as a plain value. Two examples:

- Kepler-1984 b: 0.117. That is NASA's estimate for a radius of 6.81 Earths, while your file has a radius of 0.072 Jupiters.
- K2-416 b: 5.2. In Incha et al. 2023 it is an upper limit.

One way to fix it: skip the mass when pl_bmassprov is "M-R relationship", and write `<mass upperlimit="..." />` when pl_bmassjlim is 1. The [full list](https://github.com/klucilla/old-light/blob/main/modules/planets/hunts/02-oec-labels.csv) is public.

**2. Nine values that do not fit the papers**

Earth radii in a column of Jupiter radii:

| Planet | Listed radius | Paper | In Jupiter radii |
| --- | --- | --- | --- |
| TOI-451 d | 4.03 | 4.07 ± 0.15 Earth radii, [Newton et al. 2021](https://arxiv.org/abs/2102.06049) | 0.363 ± 0.013 |
| TOI-1411 b | 1.36 | 1.36 ± 0.16 Earth radii, [Giacalone et al. 2022](https://arxiv.org/abs/2201.12661) | 0.121 ± 0.014 |
| TOI-2076 c | 4.438 | 3.38 ± 0.08 Earth radii, [erratum of Hedges et al.](https://doi.org/10.3847/1538-3881/ac4477) | 0.302 ± 0.007 |

Sizes from before the same erratum, of February 2022:

| Planet | Listed radius | Erratum | In Jupiter radii |
| --- | --- | --- | --- |
| TOI-2076 b | 0.2928 | 2.50 ± 0.06 Earth radii | 0.223 ± 0.005 |
| TOI-2076 d | 0.3693 | 3.16 +0.08 -0.09 Earth radii | 0.282 +0.007 -0.008 |
| TOI-1807 b | 0.16496 | 1.258 +0.040 -0.039 Earth radii | 0.112 +0.004 -0.003 |

Temperatures:

| Object | Listed | Paper |
| --- | --- | --- |
| Qatar-3 b | 6007 K, the one of the star | 1681 ± 84 K, [Alsubai et al. 2017](https://arxiv.org/abs/1606.06882) |
| TOI-2236 b | 6248 K, the one of the star | 1688 K, [Yee et al. 2022](https://arxiv.org/abs/2205.09728) |
| TOI-2445, the star | 333 K | 3333 K, [Giacalone et al. 2022](https://arxiv.org/abs/2201.12661) |

**3. Four notes**

- EPIC 22881391 b (K2-137 b): the mass of 0.7 is the upper limit in the first version of [Smith et al. 2018](https://arxiv.org/abs/1707.04549). The published one has 0.5. The name also seems to have lost digits: the star is EPIC 228813918.
- The mass of TOI-1411 b, 2.5, looks like Earth masses too. In Jupiter masses it would be 0.0079. We did not find it in a paper.
- The orbits of Kepler-445 and Kepler-446 seem to be the a/R* of [Muirhead et al. 2015](https://arxiv.org/abs/1501.01305) turned into au without the size of the star. With the masses of the stars in your files, Kepler's third law gives 0.023, 0.032 and 0.045 au for Kepler-445 b, c and d, and 0.016, 0.025 and 0.035 au for Kepler-446 b, c and d.
- The temperatures of LHS 1140 b and c, 378.9 and 708.9 K, are copied correctly from [Lillo-Box et al. 2020](https://arxiv.org/abs/2010.06928). But the star and the orbits in that paper give about 215 and 403 K.

There is also an open proposal by hirokisnd, of 24 December 2026, with corrections in 11 other systems: [8e4d24c](https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue/commit/8e4d24c145e1fc5c21c385065b7c9beac4e5e2c8). None of the rows above is in it.

We may be missing a source that you used. If so, please tell us and we will correct our notes.

The project is at [https://github.com/klucilla/old-light](https://github.com/klucilla/old-light). These checks were made with the help of an AI assistant (Claude). No other person has reviewed them yet.

Best regards,  
Klauber Lucilla  
ORCID 0009-0002-4519-5457
