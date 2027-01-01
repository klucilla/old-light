# Who had these photos first? The program of ZTF and the name of each star

Written on 1 January 2027, after the results of hunts 1 and 3. It is not a hunt and has no cut: it changes no verdict. It says what the ZTF team may have known, so that the eight findings don't claim more than they can.

## What ZTF says
In the [ZTF Explanatory Supplement](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_explanatory_supplement.pdf), version 5.0, sections 9.3 and 9.4:
- Every photo has a program: 1 is the public survey, 2 is the time of the partners, 3 is the time of Caltech. A public alert only carries photos of the public survey. The other photos open to everyone later, in the archive.
- When the alert program notices a light in a new spot, the spot gets a name (ZTF21..., with letters). Names are given in order. So the names that the public objects were getting at a given hour say when another name was given.

## What we looked at, twice, on 31 December 2026 and 1 January 2027
- The program of each photo, and the day it opened: columns `ipac_gid` and `ipac_pub_date` of `ztf_current_meta_sci`, in IRSA. On 1 January another program, written apart and without seeing this table, asked IRSA again for the 18 photos of seven of the eight, all but SN 2022ubg, in two separate runs. The program and the day were the same in all 18.
- The public alerts: the light curve of each object in [ALeRCE](https://alerce.online/). "As empty" means that the alert program lists the photo as one without a detection, with a limit.
- The hour of the name: all the public objects first seen in each hour around our photo, up to 300, and the middle one of their names.

| Supernova | Our photos, by program | Open to everyone since | In the public alerts | First public alert, after our first photo | The name was given |
| --- | --- | --- | --- | --- | --- |
| SN 2020xqj | three of 2 | 9 May 2022 | no | 14.0 days | in 2018, so it can't say |
| SN 2021smj | two of 3 | 9 January 2023 | no | 115.3 days | near 04:56 UTC on 7 July 2021, the hour of our first photo |
| SN 2021qvv | 1, 2, 2 and 1 | 31 August 2021, and 9 January 2023 | the two of program 1, as empty, limits 19.4 and 18.4 | 4.1 days | 26 June 2021, after the first record |
| SN 2024ahv | one of 2 | 17 July 2025 | no | 28.0 days | 17 January 2024, after the first record |
| SN 2021bhd | 1, then 2 | 31 March 2021, and 7 September 2022 | the first, as empty, limit 20.6 | 17.0 days | near 10:42 UTC on 18 January 2021, the hour of our second photo |
| SN 2022acfz | one of 2 | 8 July 2024 | no | 1.0 day | near 09:25 UTC on 30 November 2022, the hour of our photo |
| SN 2022ubg | five of 1 | 8 November 2022 | all five, as empty, limits 20.7 to 20.8 | 15.9 days | 17 September 2022, after the first record |
| SN 2024jz | five of 1 | 15 May 2024 | all five, as empty, limits 18.0 to 18.3 | 4.0 days | 6 January 2024, after the first record |

## What it means
- **SN 2021smj, SN 2022acfz and, for its second photo, SN 2021bhd:** the program of ZTF probably noticed the star that night. We found no public alert from that night. So our photo is earlier than the first official record, and is probably not news to the team.
- **SN 2020xqj and SN 2024ahv:** the photos were not public at the time. The team may have seen the star. For SN 2024ahv the name came days later, so the alert program does not seem to have noticed it in our photo.
- **SN 2021qvv:** the alert program lists two of our four photos as empty. In the first, its limit is two magnitudes fainter than the star that we measure. In the last, a quarter of a magnitude. We don't know why. The core of the galaxy is close.
- **SN 2022ubg and SN 2024jz:** all the photos were public, and all are listed as empty. In SN 2024jz the star would be fainter than every limit.

"Probably" stays in every sentence: the hour of a name is our reading of the order of the names, and not something that ZTF says about these stars.
