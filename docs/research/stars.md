# stars: what did this star do in 130 years?

## The data

Harvard photographed the whole sky on glass for about a century. The DASCH project scanned it: 429,274 plates and about 16 TB of light curves ([Williams 2025](https://arxiv.org/abs/2501.12977)).

## The API

From [the documentation](https://dasch.cfa.harvard.edu/dr7/web-apis). Every call is a POST, with JSON in and out.

Base address, no key needed: `https://api.starglass.cfa.harvard.edu/public/`

| Call | What to send |
| --- | --- |
| `dasch/dr7/querycat` | `refcat` (`apass` or `atlas`), `ra_deg`, `dec_deg`, `radius_arcsec` (3600 at most) |
| `dasch/dr7/lightcurve` | `refcat`, `ref_number`, `gsc_bin_index` |
| `dasch/dr7/queryexps` | `ra_deg`, `dec_deg`, optional `midpoint_min` and `midpoint_max` |
| `dasch/dr7/cutout` | `plate_id`, `solution_number`, `center_ra_deg`, `center_dec_deg` |
| `dasch/dr7/mosaic_package` | `plate_id`, `binning` (1 or 16) |

Limits are per IP address. Too many requests give HTTP 429, and the team says that reaching the limit is fine. Wait, then go on. Save every answer, so that nothing is asked twice.

## What is missing

The plates end around 1990. Today's surveys start later and use other colours. Astronomers still join the two by hand, a few stars at a time:

- AR Scorpii, in [Peterson et al. 2019](https://doi.org/10.3847/1538-3881/ab2ad5) (not read in full)
- ten distant galaxies, in [Adhikari et al. 2025](https://doi.org/10.1093/mnras/staf783) (not read in full)
- one star that fades without warning, in [Budaj et al. 2026](https://doi.org/10.1051/0004-6361/202557525) (not read in full)

We found no public tool that does it for any star.

## The scene: T Coronae Borealis

- It exploded in 1866 and in 1946 ([Orlando et al. 2025](https://doi.org/10.1051/0004-6361/202556617) (not read in full)).
- It had not exploded again by December 2026 ([Wikipedia](https://en.wikipedia.org/wiki/T_Coronae_Borealis)). Check again on the day you publish.
- Nobody has a firm date for the next one. [Pei et al. 2026](https://doi.org/10.1093/mnras/stag1361) (not read in full) give periods to watch, not a day.
- It fades for one or two years before it explodes ([Baptista et al. 2026](https://arxiv.org/abs/2604.02708) (not read in full)).
- Not checked: whether any plate caught the peak of 1946. If none did, say so on screen.

## Traps

- **Scatter.** One star's measurements spread by about 0.15 magnitude. Most stars that never change still show trends or jumps of up to about 0.2 magnitude per century ([Hippke et al. 2016](https://doi.org/10.3847/0004-637X/825/1/73) (not read in full)).
- **The famous example.** [Schaefer 2016](https://doi.org/10.3847/2041-8205/822/2/L34) (not read in full) reported that KIC 8462852 faded by 0.16 magnitude in a century. Hippke et al. found that this trend is not significant.
- **So:** a slow change smaller than about 0.2 magnitude per century is not news. An explosion is, and so is a star that disappears.
- **False rhythms.** Adhikari et al. looked for cycles of decades in ten galaxies. In the end, none was significant.
