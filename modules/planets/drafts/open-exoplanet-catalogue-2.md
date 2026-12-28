# Second message to the Open Exoplanet Catalogue

**Draft, not sent.** Only the owner of the project sends it. The first message (`open-exoplanet-catalogue.md`) went out on 27 December 2026. Both rows were read again in the catalogue, in its files on GitHub, and in the papers on 28 December 2026. They have to be read once more on the day it goes out.

It may be better to wait: three more rows of this catalogue, from hunt 1, are still being checked (`modules/planets/hunts/01-rest-errors.csv`). One message with all of them is less work for who reads it.

---

**Subject:** Re: Estimated masses without a label, and nine values that do not seem to match the papers

Hello,

This adds two values to my message of 27 December 2026. Both papers have an erratum, and the files still have the number from before it.

| Planet | Tag | Listed | Erratum |
| --- | --- | --- | --- |
| Kepler-538 b | semimajoraxis | 0.466900 | 0.3548 +0.0066 -0.0068 au, [erratum of Mayo et al. 2019](https://doi.org/10.3847/1538-3881/ab5e5e), also in [version 2 on arXiv](https://arxiv.org/abs/1908.08585v2) |
| TOI-1408 b | period | 4.42471100 | 4.4247173 ± 0.0000012 days, [erratum of Galazutdinov et al. 2023](https://doi.org/10.1093/mnrasl/slae027) |

- **Kepler-538 b** can be checked without the paper: the period (81.73778 days) and the mass of the star (0.89) in your file give 0.355 au by Kepler's third law.
- **TOI-1408 b** is a very small change, about half a second. If you update this planet, there is a newer paper: [Korth et al. 2024](https://arxiv.org/abs/2407.17798) found a second planet that moves its transits by about 8 minutes, and gives a mean period of 4.424703 ± 0.000001 days. Its full model has 4.42587 ± 0.00003 days, which is what NASA lists today.

There is no need to answer this one apart from the first.

The project is at [https://github.com/klucilla/old-light](https://github.com/klucilla/old-light). These checks were made with the help of an AI assistant (Claude). No other person has reviewed them yet.

Best regards,  
Klauber Lucilla  
ORCID 0009-0002-4519-5457
