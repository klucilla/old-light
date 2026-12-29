---
to: Exoplanet.eu
state: answered
sent: 2026-12-27
claims: [planets-eu-earth-masses, planets-eu-km-per-second]
---

# Message to Exoplanet.eu

**Sent on 27 December 2026** by the owner of the project, by email, to the address at the bottom of <https://exoplanet.eu/home/>. This is the text that was sent.

---

**Subject:** 11 rows in the catalogue where the unit seems to be wrong

Hello,

Thank you for keeping the encyclopaedia open and so up to date. Your CSV file is one of the sources of a small open project that compares planet catalogues with each other and with the papers. In the file of 27 December 2026, 11 rows seem to have a value in the wrong unit. Checking reports takes time, so each row below comes with its paper and with the value in the unit of your column.

**Mass.** The column is in Jupiter masses.

| Planet | Column | Listed | Paper | In Jupiter masses |
| --- | --- | --- | --- | --- |
| KMT-2023-BLG-1431L b | mass | 13.5 | 13.5 Earth masses, [Bell et al. 2024](https://arxiv.org/abs/2311.13097) | 0.0425 |
| TOI-1444 c | mass_sini | 11.8 | 11.8 Earth masses, [Dai et al. 2021](https://arxiv.org/abs/2105.08844) | 0.0371 |
| Kepler-104 Ad | mass, mass_sini | 5.54 | 5.54 Earth masses, [Weiss et al. 2024](https://arxiv.org/abs/2304.00071) * | 0.0174 |
| TOI-139 b | mass | 6.6119 | 6.8 ± 3.0 Earth masses, predicted from the radius, with the same k of 2.43 m/s, [Mistry et al. 2023](https://arxiv.org/abs/2301.09865) | 0.0208 |
| 55 Cnc Ad | mass_sini | 0.01202 | 3.82 Jupiter masses, [Moutou et al. 2026](https://ui.adsabs.harvard.edu/abs/2026A&A...705A.190M/abstract) *. Here it is the other way round: 3.82 divided by 317.8 gives 0.01202 | 3.82 |

**Velocity semi-amplitude k.** The column is in m/s.

| Planet | Listed | Paper | In m/s |
| --- | --- | --- | --- |
| CoRoT-15 b | 7.36 | 7.36 km/s, [Bouchy et al. 2011](https://arxiv.org/abs/1010.0179) | 7360 |
| BD-14 3065 Ab | 1.21 | 1.210 km/s, [Šubjak et al. 2024](https://arxiv.org/abs/2403.12311) | 1210 |
| WASP-59 Ab | 0.1096 | 109.6 m/s, [Bonomo et al. 2017](https://arxiv.org/abs/1704.00373) | 109.6 |
| TOI-4701 b | 1.915 | 1.915 km/s, [Šubjak et al. 2026](https://arxiv.org/abs/2602.02836) | 1915 |
| TOI-2530 b | 0.862 | 0.862 km/s, same paper | 862 |
| TIC 13344668 b | 4.8 | 4.8 km/s, same paper | 4800 |

\* Read in the NASA Exoplanet Archive's copy of the paper, not in the paper itself.

Seven more rows look the same when compared with the rest of their own row. We have not checked their papers, so please take them only as hints:

- k that looks like km/s: HD 30774 b (5.0), Kepler-2002 b (2.0) and Gaia-15 B b (3.03).
- Mass that looks like Earth masses: K2-123 b (8.9), K2-153 b (9.0), K2-174 b (8.6) and K2-166 c (6.0). In Jupiter masses, with the listed radii, their densities would go from about 800 to 6,100 g/cm³.

Kepler-104 Ad, TOI-139 b, 55 Cnc Ad and Gaia-15 B b were all updated on 24 December 2026, which may help you find where it happened.

We may be missing a source that you used. If so, please tell us and we will correct our notes.

The code and the data are public: <https://github.com/klucilla/old-light/tree/main/modules/planets>

These checks were made with the help of an AI assistant (Claude). No other person has reviewed them yet.

Best regards,

Klauber Lucilla
ORCID 0009-0002-4519-5457
