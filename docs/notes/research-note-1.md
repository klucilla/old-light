# Draft of a Research Note of the AAS

**Not sent.** Written with AI for the author to rewrite, check and send, or not. What to know first:

- RNAAS [does not take new notes until January 2027](https://journals.aas.org/news/rnaas-to-pause-new-submissions-until-january-2027/). The rules below were read on 28 December 2026. Read them again when it opens.
- The limits: 1,500 words with the references, 150 in the abstract, one figure or one table. It is free, under CC BY 4.0, and moderated, not peer reviewed.
- **The [AI rules of the AAS](https://journals.aas.org/author-llm-guidelines/), of 9 September 2026,** ask the author to say which tool was used and for what, and to read and check every sentence, number and reference. An AI cannot be an author, and a text that an AI wrote without the author's supervision is not accepted. So this draft cannot go as it is.
- The numbers are the ones of the files on 28 December 2026. The hunt of the 123 supernovas is not in it, because it is not closed.
- Fill in the DOI of the release first.

---

# Seven Searches of Public Archives with the Rules Written First

Klauber Johanes Lucilla, ORCID 0009-0002-4519-5457, independent researcher

## Abstract

I report seven searches for unnoticed objects or errors in public archives: catalogs of exoplanets, images of the Zwicky Transient Facility (ZTF), films of TESS, digitized Harvard plates and images of the Moon by the Lunar Reconnaissance Orbiter. In each one the criterion was written before the data were opened, a known case had to be recovered, and the rate of false alarms was measured with the same criterion. Three searches gave no candidate. The others gave five candidates, one of them weak, and 19 sets of possible errors in exoplanet catalogs. None has been confirmed by others. The rules, the code and the tables of everything searched, including the null results, are public. The searches were carried out with an AI system under my direction.

## Text

Archives are often searched for one kind of object, and searches that find nothing are seldom published. I ran seven small searches with the same protocol. (1) A known case must be recovered without being pointed to. For TESS it was recovered only later than the criterion asked, when the scattered light dropped, and that is recorded. (2) The sample, the threshold and what would count as a find are committed to a public repository before the data are opened. Later changes are recorded with their reason. (3) The same threshold is applied to data where nothing new can be, to count false alarms. (4) Whatever passes is looked up in official lists and in ADS. (5) Everything searched is tabulated, found or not.

Table 1 gives the results.

**Table 1.** Searches closed by 2026 December 28

| Archive | Target | Searched | False alarms with the same criterion | Result |
| --- | --- | --- | --- | --- |
| NASA Exoplanet Archive, Exoplanet.eu, Open Exoplanet Catalogue | Values that disagree with each other or between catalogs | 8,626 planets | 629 flags, about 160 expected from published errors, in the first 8,200 | 19 sets of possible errors |
| ZTF images | Light before the first report, 30 days | 50 supernovae | 0 of 782 control images | 3 candidates |
| TESS films | The same, last hours of the film | 28 supernovae, 84 more not usable | 8 hits, 0.7 expected | 0 candidates, 5 known, 2 undecided |
| Harvard plates | Outbursts and fadings of 1 magnitude or more | 477 stars | Outbursts: 7 of 416 field stars, 16 of 477 targets | 0 candidates |
| Harvard plates | Light before the discovery, 30 days | 15 supernovae, 60 more not testable | 3 of 327 older plates | 1 weak candidate |
| ZTF images, 144 added along trial motions | Asteroids below the limit of one image | 1 field, 1 night | 0 in 10 shuffles of the times | 1 candidate |
| LRO narrow angle images | New craters | 60 strips, 3,998 km² | 33 events, 0.8 per 100 km² | 0 candidates, 65 changes of the surface |

*Exoplanet catalogs.* The errors are mostly systematic: Earth masses in a column of Jupiter masses, velocities in the wrong unit, numbers from before an erratum. In 150 planets of the NASA table the insolation differs by more than a factor of 2 from what the parameters of the star give. The three catalogs were told on 2026 December 27 about most of these cases. Not all reports have been sent.

*Supernovae in ZTF.* SN 2024ahv is present in one image 55.8 hours before its first report, SN 2021qvv in four images from 25.5 hours before, and SN 2021smj in two images from 1.9 hours before. I found these images in no list. The supernovae were discovered and classified by others.

*Harvard plates.* SN 1986G shows a faint image on one plate of the day before its discovery. The test that it passes also gives a false positive on about 1 older plate in 100, and I found no second plate in ten archives. I consider it weak. The search for outbursts is not sensitive: planted changes of 3 magnitudes that last one year are recovered in fewer than half of the trials, so the null result is not a limit on such events.

*Asteroid.* A source of magnitude 22.5 moves at 28 arcsec per hour in the images of 2020 January 14, at R.A. 95.179, decl. +22.321 at 07:00 UT, and is in neither of the two lists of known objects that I checked. Images of three other nights do not confirm it, and many known asteroids with poor orbits could be there. The method follows KBMOD (Whidden et al. 2019).

*Moon.* The 65 changes are surface marks without a visible crater. The team of the camera knows far more than it has published, so some may be known.

The false alarms are the most useful product. Two criteria looked clean at first and were not. The one for the Moon gave no false event in 176 km² of quiet ground and 0.8 per 100 km² in the search. The one for supernovae on plates passed 0 of 208 older plates, and then 3 of the next 119.

The searches have limits in common. They were run by one person with an AI system, no astronomer has reviewed them, and the second measurements of four of the candidates were made inside the same project. I invite others to test them.

**Data and code.** https://github.com/klucilla/old-light, version of 2026 December, DOI [to be filled in].

**Use of AI.** Claude (Anthropic) wrote the code, ran the searches and the checks, and drafted this text, under my direction. I [read and checked every statement, number and reference, and take responsibility for them: **only true after it is done**].

**Acknowledgments.** [The sentences of credit of each archive, copied from the `Sources` of each module. They count as words.]

**Facilities:** PO:1.2m (ZTF), TESS, LRO (LROC), IRSA, Exoplanet Archive

**References**

- Akeson, R. L., Chen, X., Ciardi, D., et al. 2013, PASP, 125, 989
- Bellm, E. C., Kulkarni, S. R., Graham, M. J., et al. 2019, PASP, 131, 018002
- Grindlay, J., Tang, S., Los, E., & Servillat, M. 2012, in IAU Symp. 285, 29
- Masci, F. J., Laher, R. R., Rusholme, B., et al. 2019, PASP, 131, 018003
- Perley, D. A., Fremling, C., Sollerman, J., et al. 2020, ApJ, 904, 35
- Rein, H. 2012, arXiv:1211.7121
- Ricker, G. R., Winn, J. N., Vanderspek, R., et al. 2015, JATIS, 1, 014003
- Robinson, M. S., Brylow, S. M., Tschimmel, M., et al. 2010, SSRv, 150, 81
- Schneider, J., Dedieu, C., Le Sidaner, P., et al. 2011, A&A, 532, A79
- Whidden, P. J., Kalmbach, J. B., Connolly, A. J., et al. 2019, AJ, 157, 119
