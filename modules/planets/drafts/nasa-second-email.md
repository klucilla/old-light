---
to: NASA Exoplanet Archive
state: checking
claims: [planets-solar-radii, planets-paper-tables, planets-other-line, planets-nasa-old-distance]
missing: 'A resposta à primeira mensagem'
depends: 'NASA Exoplanet Archive'
waits: { en: 'we are waiting for the answers to our first messages', pt: 'esperamos a resposta às primeiras mensagens' }
---

# Second message to the NASA Exoplanet Archive

**Draft, not sent.** Only the owner of the project sends it. The first message, about energies, went out on 27 December 2026. It may be better to wait for that answer.

---

**Subject:** Orbits in solar radii in the column pl_ratdor, and a few values that do not fit their papers

Hello,

Thank you for the archive. We compared the values in the table pscomppars of 27 December 2026 with each other and with the papers.

**1. pl_ratdor in solar radii**

| Planet | Listed | Paper |
| --- | --- | --- |
| ZTF J1230-2655 b | 1.4 | Orbit of 1.400 solar radii, Parsons et al. 2025, Table 2. In radii of the star, about 113 |
| ZTF J1828+2308 b | 0.838 | Orbit of 0.838 solar radii, same table. In radii of the star, about 63 |

**2. Values copied correctly from papers whose tables do not agree with themselves**

| Planet | Listed | What the rest of the table gives |
| --- | --- | --- |
| K2-43 b and c, K2-168 b, EPIC 205950854 c, K2-198 b, c and d | pl_ratdor from Hedges et al. 2019 | The values equal the orbit in solar radii. The radius ratios are close to solar radii too |
| GJ 3929 b | pl_ratror 0.0156, Beard et al. 2022 | 0.0312 |
| TOI-2049 b | pl_ratror 1.49, Guenther et al. 2026 | 0.048. The planet has 1.485 Jupiter radii |
| TOI-4427 b | pl_ratror 0.1073, same paper | 0.135 from the two sizes, 0.136 from the depth. The 0.1073 is also the value of TOI-2578 b, in the next column |
| Kepler-539 b | pl_rvamp 132.3, Mancini et al. 2016 | About 38 m/s for 0.97 Jupiter masses |
| HD 99706 c | 5.69 Jupiter masses, Bryan et al. 2016 | About 0.96. Trifonov et al. 2022 suspect a typo in the same table, for HD 33142 c |

**3. One value on the wrong row**

- TIC 279401253 c has pl_ratdor 75.2. In the table of [Bozhilov et al. 2023](https://arxiv.org/abs/2302.10838) that is the second fit of planet b. The first one, 71.9, is on your row of planet b. The paper gives none for planet c, and its orbit and star give about 120.

**4. Three distances that their source has corrected**

- Gl 725 B has sy_dist 6.842357, credited to TICv8. The parallax on the same page, 285.2 mas, gives 3.51 parsecs, and Gl 725 A is listed at 3.5214. The files of TIC 7, 8 and 8.1 have 6.8423567 for TIC 392572237. The version now at MAST has 3.52247, after the correction of duplicate entries in [Paegert et al. 2021](https://arxiv.org/abs/2108.04778). [Ould-Elhkim et al. 2026](https://arxiv.org/abs/2601.22815) give 3.5231 ± 0.0003.
- Kepler-636 (310.301) and Kepler-633 (680.54) are old numbers too. TIC 7 and 8 have both. MAST now has 497.466 for TIC 138297607 and 933.377 for TIC 138969239, both marked SPLIT. Gaia DR3 gives about 475 and 936 parsecs, so for Kepler-636 the number at MAST is itself about 5% too large. We compared your 4,480 stars with a TICv8 distance, and 4,469 are equal to MAST within 0.1%.

We may have misread a definition. If so, we would like to know and will correct our notes.

An AI assistant (Claude) made these checks. No specialist has checked them yet.

Thank you,

Klauber Johanes Lucilla  
ORCID https://orcid.org/0009-0002-4519-5457  
https://oldlight.refute.science/  
https://doi.org/10.5281/zenodo.25760119
