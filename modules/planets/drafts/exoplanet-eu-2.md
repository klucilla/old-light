---
to: Exoplanet.eu
state: corrected
sent: 2026-12-27
claims: [planets-eu-km-per-second, planets-eu-other-companion, planets-single-cells, planets-eu-gravity-units, planets-eu-wobble-angle, planets-solar-radii]
---

# Second message to Exoplanet.eu

**Sent on 27 December 2026** by the owner of the project, by email, as a reply to the first one (`exoplanet-eu.md`). This is the text that was sent. Every row was read again in the catalog that evening, at 22:17 (UTC-3).

---

**Subject:** Re: 11 rows in the catalogue where the unit seems to be wrong

Hello,

This corrects my message of 27 December. The 11 rows in its two tables still stand, but four of the seven hints at the end pointed to the wrong cause. The papers behind them have now been checked, and I am sorry for the extra work.

**1. The hints, corrected**

- K2-123 b (8.9), K2-153 b (9.0) and K2-174 b (8.6) are **not** in Earth masses. The numbers are Jupiter masses from Table B.1 of [Kiefer et al. 2024](https://arxiv.org/abs/2409.16993), but they belong to another companion of each star, inferred at 1.75 to 1.90 au. Section 4.2 of the paper says that the transiting planets are within 0.1 au. K2-321 b (7.8) is the same.
- K2-166 c (6.0): the page cites [de Regt et al. 2024](https://arxiv.org/abs/2405.10841), about the brown dwarf DENIS J0255-4700, which does not mention this planet. "K2166" is there a setting of the instrument. We did not find where the 6.0 comes from.
- The other three hints are right. Their papers give the values in km/s: HD 30774 b, 5.000 ([Barbato et al. 2023](https://arxiv.org/abs/2303.16717)), Kepler-2002 b, 2.0 ([Cañas et al. 2023](https://arxiv.org/abs/2302.07713)) and Gaia-15 B b, 3.03 ([Thomas et al. 2026](https://arxiv.org/abs/2612.39110)).

The same comparison showed more rows. All of them are in your file of 27 December 2026.

**2. Single values that do not match the paper**

| Planet | Column | Listed | Paper |
| --- | --- | --- | --- |
| TOI-2374 Bb | mass | 1.194 | 0.194 Jupiter masses, Yee et al. 2025 \*. The k of 29.6 m/s in the same row also gives about 0.2 |
| TOI-677 b | k | 0.2 | 112.9 m/s, [Hu et al. 2024](https://arxiv.org/abs/2402.07346). The next line of its table has 0.199 |
| TOI-2379 b | k | 10002 | 1002.5 m/s, [Bryant et al. 2024](https://arxiv.org/abs/2409.01239) |
| TOI-402 Ab | temp_calculated | 3109 | 1006 K, [Dumusque et al. 2019](https://arxiv.org/abs/1903.05419) |
| HIP 41378 b | radius | 0.054 | 2.595 ± 0.036 Earth radii, [Howard et al. 2025](https://arxiv.org/abs/2502.04436), which is 0.2315 ± 0.0032 Jupiter radii |
| K2-309 Ac (V1298 Tau c) | radius | 0.0428 | 0.45 Jupiter radii, [Feinstein et al. 2022](https://arxiv.org/abs/2111.08660) |
| TIC 65910228 b | log_g | 95.0 | 95.1 m/s², [Rojas et al. 2026](https://arxiv.org/abs/2602.13125). As a logarithm (cgs), 3.98 |
| TOI-1422 b | log_g | 6.37 | [Naponiello et al. 2026](https://arxiv.org/abs/2511.11492) call it log g, but their own mass and radius give 6.35 m/s². As a logarithm (cgs), 2.80 |

\* Read in the NASA Exoplanet Archive's copy of the paper, not in the paper itself.

**3. Angular distance.** In 17 rows the number seems to be the wobble of the star, and not the orbit divided by the distance:

- [Kalinowski et al. 2026](https://arxiv.org/abs/2611.41859), Table 1, row alpha: 2MASS J0933-5828 b, 2MASS J0323-4542 b, 2MASS J0844-4814 b, 2MASS J2041-0326 b, 2MASS J1926-1045 b and L 386-14 b.
- Same table, and also 10 times too small: G 145-23 b, 2MASS J1653-5741 b, UCAC4 042-004661 b, HD 43920 Bb and L 83-26 b.
- [Barbato et al. 2026](https://arxiv.org/abs/2606.29001), Table A.3, row a0: 2MASS J2057+1406 b, HIP 105707 b, TYC 198-493-1 b, HIP 60865 b and TYC 4998-437-1 b.
- [Marcussen et al. 2026](https://arxiv.org/abs/2609.08590): HD 30246 b. The paper gives 1.6 mas for the star and 40.4 mas for the orbit.

**4. Orbits that are too small.** The semi_major_axis of seven planets seems to come from Table 1 of [Hedges et al. 2019](https://arxiv.org/abs/1907.08244), where the column a/R* equals the orbit in radii of the Sun.

| Planet | Listed, au | From Kepler's third law, au |
| --- | --- | --- |
| K2-43 b | 0.0201 | 0.0372 |
| K2-43 c | 0.0148 | 0.0275 |
| K2-168 b | 0.0979 | 0.1182 |
| K2-168 c | 0.06231 | 0.0753 |
| K2-198 b | 0.09083 | 0.1203 |
| K2-198 c | 0.03077 | 0.0407 |
| K2-198 d | 0.05234 | 0.0693 |

**5. Two doubts**

- TOI-2374, the entry with no letter: the mass, k and inclination are close to those of TOI-2374 b, but the radius is 0.0596, the orbit 0.00193 au and the period 4.3236 days instead of 4.3136. It may be two objects in one entry.
- HD 99706 c: the 5.69 Jupiter masses of Bryan et al. 2016 do not fit the k, the period and the star in the same table, which give about 1. [Trifonov et al. 2022](https://arxiv.org/abs/2206.03899) describe a typo in that table, for HD 33142 c.

We may be missing a source that you used. If so, please tell us and we will correct our notes.

The code and the data are public: [https://github.com/klucilla/old-light/tree/main/modules/planets](https://github.com/klucilla/old-light/tree/main/modules/planets)

These checks were made with the help of an AI assistant (Claude). No other person has reviewed them yet.

Best regards,  
Klauber Lucilla  
ORCID 0009-0002-4519-5457
