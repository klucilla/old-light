---
to: Open Exoplanet Catalogue
state: checking
claims: [planets-digits, planets-other-line, planets-oec-before-errata]
missing: 'A resposta à primeira mensagem'
depends: 'Open Exoplanet Catalogue'
waits: { en: 'we are waiting for the answers to our first messages', pt: 'esperamos a resposta às primeiras mensagens' }
---

# Second message to the Open Exoplanet Catalogue

**Draft, not sent.** Only the owner of the project sends it. The first message (`open-exoplanet-catalogue.md`) went out on 27 December 2026. Every row was read again in the files of the catalogue on GitHub and in the paper on 28 December 2026. They have to be read once more on the day it goes out.

---

**Subject:** Re: Estimated masses without a label, and nine values that do not seem to match the papers

Hello,

This adds five values to my message of 27 December 2026. They are in your files of 28 December 2026, and each one comes with the value of the paper.

| Object | Tag | Listed | Paper |
| --- | --- | --- | --- |
| WASP-91 b | period | 1.798581 | 2.798581 ± 0.000003 days, [Anderson et al. 2017](https://arxiv.org/abs/1701.03776) |
| WASP-60, the star | mass | 0.514 | 1.078 ± 0.035 solar masses, [Hébrard et al. 2013](https://arxiv.org/abs/1211.0810). The 0.514 is the mass of the planet |
| LTT 1445 A c | semimajoraxis | 0.0396 | 0.02661 +0.00047 -0.00049 au, [Winters et al. 2022](https://arxiv.org/abs/2107.14737). The 0.0396 is Rp/R* |
| Kepler-538 b | semimajoraxis | 0.466900 | 0.3548 +0.0066 -0.0068 au, [erratum of Mayo et al. 2019](https://doi.org/10.3847/1538-3881/ab5e5e), also in [version 2 on arXiv](https://arxiv.org/abs/1908.08585v2) |
| TOI-1408 b | period | 4.42471100 | 4.4247173 ± 0.0000012 days, [erratum of Galazutdinov et al. 2023](https://doi.org/10.1093/mnrasl/slae027) |

- **Kepler-538 b** can be checked without the paper: the period (81.73778 days) and the mass of the star (0.89) in your file give 0.355 au by Kepler's third law.
- **TOI-1408 b** is a very small change, about half a second. If you update this planet, there is a newer paper: [Korth et al. 2024](https://arxiv.org/abs/2407.17798) found a second planet that moves its transits by about 8 minutes, and gives a mean period of 4.424703 ± 0.000001 days. Its full model has 4.42587 ± 0.00003 days, which is what NASA lists today.

We may be missing a source that you used. If so, please tell us and we will correct our notes.

The project is at [https://github.com/klucilla/old-light](https://github.com/klucilla/old-light). An AI assistant (Claude) made these checks. No specialist has checked them yet.

Best regards,  
Klauber Johanes Lucilla  
ORCID https://orcid.org/0009-0002-4519-5457  
https://oldlight.refute.science/  
https://doi.org/10.5281/zenodo.25760119
