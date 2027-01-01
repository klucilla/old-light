---
to: Transient Name Server
state: checking
claims: [witness-sn-2024ahv, witness-sn-2021qvv, witness-sn-2021smj]
missing: 'Medir de novo no serviço do ZTF, nas mesmas fotos'
depends: 'dono: rodar o comando do ZTF'
waits: { en: 'first we measure it again with the program of the telescope itself', pt: 'antes, vamos medir de novo com o programa do próprio telescópio' }
---

# Draft for the TNS: three earlier ZTF detections

Not sent. The owner decides, and sends it with their own account, as an AstroNote or as a comment on each page.

**Title:** Pre-discovery detections of SN 2024ahv, SN 2021qvv and SN 2021smj in public ZTF images

**Text:** We measured public ZTF difference images at IRSA at the positions of 50 nearby supernovas. Three of them are detected before the earliest detection listed in the TNS. We found no earlier mention of these images. Magnitudes come from a fit of the ZTF point shape on the difference image. The errors come from empty spots around the supernova. The rule, the control photos and the full table are at https://github.com/klucilla/old-light.

| Supernova | UTC start | MJD | Filter | Magnitude | Error | ZTF exposure |
| --- | --- | --- | --- | --- | --- | --- |
| SN 2024ahv | 2024-01-14 12:36 | 60323.5252 | i | 17.71 | 0.10 | 20240114525150 |
| SN 2021qvv | 2021-06-22 04:37 | 59387.1926 | r | 17.41 | 0.04 | 20210622192593 |
| SN 2021qvv | 2021-06-22 06:00 | 59387.2502 | r | 17.39 | 0.04 | 20210622250104 |
| SN 2021qvv | 2021-06-22 06:42 | 59387.2792 | g | 18.23 | 0.19 | 20210622279155 |
| SN 2021qvv | 2021-06-22 06:43 | 59387.2801 | g | 18.15 | 0.16 | 20210622280093 |
| SN 2021smj | 2021-07-07 04:57 | 59402.2061 | g | 19.27 | 0.09 | 20210707206111 |
| SN 2021smj | 2021-07-07 05:10 | 59402.2154 | r | 19.04 | 0.08 | 20210707215405 |

An AI assistant (Claude) found these detections and made the measurements. No person has checked them yet.

Klauber Johanes Lucilla  
ORCID https://orcid.org/0009-0002-4519-5457  
https://oldlight.refute.science/  
https://doi.org/10.5281/zenodo.25760119

**The text ends here.**

**Before sending, the text needs one more line:** the alert program of ZTF probably noticed SN 2021smj that same night, in photos that were not public at the time. See [hunts/ztf-names.md](../hunts/ztf-names.md).

**Before sending:** ask the ZTF forced photometry service for the same three positions, and compare. They go in [one request with the other five](../hunts/zfps-eight.md). It needs an account, so it is the owner's step. What counts as a match is in [hunts/zfps-three.md](../hunts/zfps-three.md), written before the request.

**Second measurement, recorded on 28 December 2026.** The project measured the three supernovas again, separately, on the same photos in the ZTF archive. In all three the star is at the right place and is absent from a photo of days before. It is the same project and the same photos, so do not present it as an independent confirmation.

| Supernova | Exposure | Signal over noise | Earlier exposure | Signal over noise there |
| --- | --- | --- | --- | --- |
| SN 2021qvv | 20210622192593 | 40.1 | 20210620214676 | -0.6 |
| SN 2021smj | 20210707215405 | 12.8 | 20210701187801 | 1.5 |
| SN 2024ahv | 20240114525150 | 12.7 | 20240110570961 | 1.3 |

Aperture with a radius equal to the seeing, and 300 empty spots in each photo. No empty spot is above the signal.
