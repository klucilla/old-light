---
to: Transient Name Server
state: checking
claims: [witness-sn-2022ubg, witness-sn-2021bhd, witness-sn-2020xqj, witness-sn-2022acfz]
missing: 'Medir de novo no serviço do ZTF, nas mesmas fotos. Sai depois da outra mensagem ao mesmo registro'
depends: 'dono: rodar o comando do ZTF'
waits: { en: 'first we measure it again with the program of the telescope itself', pt: 'antes, vamos medir de novo com o programa do próprio telescópio' }
---

# Draft for the TNS: earlier ZTF detections of four supernovas

Not sent. The owner decides, and sends it with their own account, as an AstroNote or as a comment on each page.

**Title:** Pre-discovery detections of SN 2022ubg, SN 2021bhd, SN 2020xqj and SN 2022acfz in public ZTF images

**Text:** We measured public ZTF difference images at IRSA at the positions of 123 nearby supernovas whose first TNS record comes from another telescope. Four are detected before the earliest detection we found, in the TNS or in the ATLAS AstroNotes. We found no earlier mention of these images. Magnitudes come from a fit of the ZTF point shape on the difference image. The errors come from empty spots around the supernova. For the first image of SN 2021bhd and the five of SN 2022ubg, the public ZTF alert history lists upper limits instead of detections. In all but the first image of SN 2022ubg those limits are fainter than our magnitudes, and we do not know why. The rule, the control photos and the full table are at https://github.com/klucilla/old-light.

| Supernova | UTC start | MJD | Filter | Magnitude | Error | ZTF exposure |
| --- | --- | --- | --- | --- | --- | --- |
| SN 2022ubg | 2022-09-01 10:05 | 59823.4207 | g | 20.93 | 0.16 | 20220901420602 |
| SN 2022ubg | 2022-09-01 11:23 | 59823.4748 | r | 20.10 | 0.07 | 20220901474792 |
| SN 2022ubg | 2022-09-03 11:14 | 59825.4686 | g | 20.40 | 0.09 | 20220903468600 |
| SN 2022ubg | 2022-09-05 10:28 | 59827.4366 | g | 20.29 | 0.09 | 20220905436644 |
| SN 2022ubg | 2022-09-05 11:13 | 59827.4674 | r | 19.39 | 0.04 | 20220905467407 |
| SN 2021bhd | 2021-01-17 11:29 | 59231.4788 | r | 19.95 | 0.09 | 20210117478796 |
| SN 2021bhd | 2021-01-18 10:42 | 59232.4463 | i | 19.09 | 0.06 | 20210118446227 |
| SN 2020xqj | 2020-10-17 12:28 | 59139.5199 | r | 16.90 | 0.01 | 20201017519931 |
| SN 2020xqj | 2020-10-17 12:35 | 59139.5247 | r | 16.86 | 0.01 | 20201017524688 |
| SN 2020xqj | 2020-10-17 12:42 | 59139.5294 | r | 16.89 | 0.01 | 20201017529444 |
| SN 2022acfz | 2022-11-30 09:25 | 59913.3929 | i | 18.11 | 0.07 | 20221130392917 |

An AI assistant (Claude) found these detections and made the measurements. No person has checked them yet.

Klauber Johanes Lucilla  
ORCID https://orcid.org/0009-0002-4519-5457  
https://oldlight.refute.science/  
https://doi.org/10.5281/zenodo.25760119

**The text ends here.**

**Before sending, the text needs one more line:** the alert program of ZTF probably noticed SN 2022acfz and SN 2021bhd that same night, in photos that were not public at the time. See [hunts/ztf-names.md](../hunts/ztf-names.md).

**Before sending:** ask the ZTF forced photometry service for the same positions, and compare. It needs an account, so it is the owner's step. It would also settle why the alerts show nothing in the photos of SN 2021bhd and SN 2022ubg.

**Left out, and not part of the text to send:** SN 2024jz. By decision of the owner, it stays out of this message and out of the stories until the ZTF forced photometry service confirms it. It stays in `claims/` as a weak candidate.
