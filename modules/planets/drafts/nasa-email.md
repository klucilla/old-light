---
to: NASA Exoplanet Archive
state: sent
sent: 2026-12-27
claims: [planets-exofop-energies, planets-toi-6478-b]
---

# Message to the NASA Exoplanet Archive

**Sent on 27 December 2026** by the owner of the project, through the archive's own help desk: <https://exoplanetarchive.ipac.caltech.edu/support/helpdesk/>. This is the text that was sent.

---

**Subject:** ExoFOP insolation values that do not fit the orbit (pscomppars)

Hello,

Thank you for the archive. While checking the composite table we found a pattern that may be useful to you.

For many transiting planets, `pl_insol` comes from ExoFOP while the period, the star and often the temperature come from a paper. In part of those rows, the insolation does not fit the star and the period. We know that a composite row can mix sources and is not necessarily self-consistent, so these are possible errors, not certain ones.

Three examples, read on 27 December 2026. "Expected" is R² (T / 5772)⁴ / a², with a from Kepler's third law and the values in the same row.

| Planet | pl_insol (ExoFOP) | Expected | pl_eqt and its source |
| --- | --- | --- | --- |
| TOI-6478 b | 0.0003 | 0.34 | 204.4 K, Scott et al. 2025 |
| TOI-178 f | 0.607 | 12.7 | 521 K, Leleu et al. 2021 |
| TOI-1136 d | 626 | 82.8 | 843 K, Beard et al. 2024 |

In all three, the published temperature agrees with the expected value and not with the listed one.

Of the 811 transiting planets with an ExoFOP insolation and every value the calculation needs, 150 differ from the expected value by more than 2 times. For every other source together it is 233 of 3,810.

This query returns the ExoFOP rows with everything the calculation needs:

```sql
select pl_name, pl_orbper, st_rad, st_teff, st_mass, pl_insol, pl_insol_reflink
from pscomppars
where tran_flag = 1 and pl_insol_reflink like '%ExoFOP%'
```

The likely reasons, which are our reading of the numbers and not confirmed:

- In rows from SPOC, the value usually fits the star and the period. It goes wrong when the period was corrected later and the insolation was not. The comments of five candidates give the first period, and in all five the value still fits that one: TOI 6888.02, 7068.01, 7395.01, 7512.01 and 7855.01.
- In rows from QLP, 117 of the 379 planets that we could match in your table are more than 2 times off. In ExoFOP's own list it is 45% of 4,660 QLP candidates, also when the period is right. They seem to come from the shape of the transit.

These two reasons do not explain every row. For TOI-6478 b, ExoFOP still lists a period of 1,462.21 days, which is the gap between two transits and 43 times the published 34.005 days, but that period would give about 0.0023 and not 0.0003. A recent preprint describes related cases among TESS candidates: Pagés Navarrete 2026, <https://arxiv.org/abs/2611.03019>.

Would it make sense for the composite table to prefer a value calculated from the row's own star and period when the only other source is ExoFOP?

The code, the data and the full list of checks are public: <https://github.com/klucilla/old-light/tree/main/modules/planets>

These checks were made with the help of an AI assistant (Claude). No other person has reviewed them yet.

Thank you,

Klauber Lucilla
ORCID 0009-0002-4519-5457
