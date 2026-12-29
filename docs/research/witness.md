# witness: who photographed the explosion without knowing?

## It happens

Víctor Buso, an amateur in Argentina, was testing a camera in September 2016 and caught the first light of a supernova, SN 2016gkg ([Berkeley News](https://news.berkeley.edu/2018/02/21/amateur-astronomer-captures-rare-first-light-from-massive-exploding-star), [Bersten et al. 2018](https://doi.org/10.1038/nature25151) (not read in full)).

## Answer key: SN 2023ixf, in the galaxy M101

| What | Value |
| --- | --- |
| Position | RA 14:03:38.58, Dec +54:18:42.1 (210.91075, +54.31169 degrees) |
| First light | 18 May 2023, about 17:50 UT, give or take 2 hours |
| Image that announced it | 19 May 2023, 17:27:15 UT, magnitude 14.9, by Koichi Itagaki |

From [Hiramatsu et al. 2023](https://doi.org/10.3847/2041-8213/acf299) and [Hosseinzadeh et al. 2023](https://doi.org/10.3847/2041-8213/ace4c4).

The report reached the Transient Name Server at 21:42:21 UTC, four hours after the image.

**Any photo of that spot from those 24 hours is a witness.** These ten are already known. A smaller magnitude is brighter.

| Who | Hours before the announcement image | Magnitude |
| --- | --- | --- |
| Chufarin et al. | 21.6 | 18.76 ± 0.25 |
| Mao et al. | 21.0 | 17.7 ± 0.1 |
| Hamann | 17 to 20 | not given |
| Oostermeyer | 16 to 20 | about 17.3 |
| Limeburner | about 14 | 15.5 ± 0.5 |
| Filippenko et al. | about 11 | 16.0 ± 0.3 |
| ZTF survey (Perley and Irani) | about 10 | 15.87 ± 0.01, green filter |
| Koltenbah | 7 to 12 | not given |
| Kennedy | 7 to 11 | about 15.3 |
| Potapov (Chufarin et al.) | 0.5 | 14.27 ± 0.02 |

The first row is from Hiramatsu et al., the others from Hosseinzadeh et al. (section 2.1).

**Photos with nothing there** narrow down when the star exploded. Magnitude 20.4 or fainter by Chen on 18 May at 15:51 UTC, 20.5 or fainter by ATLAS (orange) 31 hours before the announcement image, and 21.27 or fainter by ZTF (green) two days before it.

**The two papers disagree on the first one.** Hiramatsu et al. list a detection by Chufarin et al. at 19:49 UTC on 18 May, 40 minutes before the one by Mao et al. at 20:29. Hosseinzadeh et al. give Chufarin's group only an upper limit. On screen, "about 21 hours before" holds either way.

**The ZTF image is public**, in the IRSA archive since September 2023: exposure 20230519322986, field 792, 19 May at 07:45:07 UTC, 30 seconds, green filter. It is the only one of the 439 ZTF photos from those hours that covers the star. We measured 15.88 in it. ObsTAP does not list it, see below.

## How to search

Many professional archives answer the same question in the same way, through a standard called ObsTAP: which images cover this point, at this time? In Python, `pyvo` can ask.

We ran it on 27 December 2026 against the 54 ObsTAP services in the registry: 43 list no image, 11 did not answer (MAST and VizieR among them). The full list is in [archives.json](../../modules/witness/archives.json).

**A "no" from ObsTAP is not proof.** IRSA's own ObsTAP says no, because it does not list ZTF. The photo is in another IRSA table, `ztf.ztf_current_meta_sci`. For each new explosion, ask that table too.

```sql
SELECT obs_collection, instrument_name, t_min, t_max, access_url
FROM ivoa.obscore
WHERE dataproduct_type = 'image'
  AND CONTAINS(POINT('ICRS', 210.91075, 54.31169), s_region) = 1
  AND t_max > 60082.743
  AND t_min < 60083.727
```

The times are days in MJD: 60082.743 is first light, 60083.727 is the announcement image.

## The list of supernovas

Use the daily public file of the Transient Name Server (TNS), the official list. It needs no account. Read on 27 December 2026.

- [How it works](https://www.wis-tns.org/content/tns-getting-started), under "Daily CSV staging". [The full file](https://www.wis-tns.org/sites/default/files/tns_public_objects/tns_public_objects.csv.zip) is a ZIP of 15 MB.
- The TNS asks people not to use its API for large searches or to match many objects. Download the file once and work on the copy.

## AstroBin

- Searching by date needs a Lite or Premium plan, and by coordinates the Ultimate plan ([its features page](https://welcome.astrobin.com/features/advanced-search)). We don't know whether its API allows either.
- Don't scrape it. The owner asked for a partnership, and on 29 December 2026 they answered that they don't run searches for other projects and that each photo needs the permission of its author ([the request](../../modules/witness/partnership-astrobin.md)). So: no automatic search there, and no plan.
- Two pages came up as early photos of this supernova: [first](https://app.astrobin.com/i/oddwjt), [second](https://app.astrobin.com/i/tmug9r). They did not open on our second visit, so check them before you use them.

## What already exists

SSOS finds old images that happen to show a given asteroid ([Gwyn et al. 2012](https://doi.org/10.1086/666462) (not read in full)). We found nothing like it for explosions that is open to everyone.

## Traps

- **A photo has an owner.** Show the date, the place and a link. Never copy the image.
- **One photo can span hours.** Use the start and the end of the exposure.
- **Local time.** Amateur pages often use it. Convert to UT before you write "before".
