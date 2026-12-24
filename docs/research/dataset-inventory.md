# Inventory of Outside Datasets

Looked up on 2026-12-24 through the interfaces of Hugging Face, Zenodo, Kaggle and GitHub, and three web searches. Two Zenodo searches (Transkribus, occupations) were refused for too many requests. **Not exhaustive.** Sizes are those of the download. Research value is a judgement.

All sources in the first two tables answer without a login. *Lion* marks datasets named as training data of Swedish Lion: possible contamination for every test of it. Riksarkivet's line sets have no card and state no licence.

## Fetched

In order of value for this project. Details: [fetched datasets](../datasets/acquisitions.md).

| | Dataset | Period | Language | Annotation | Licence | Size | Seen by a reader? | Fits our code | Use |
|---|---|---|---|---|---|---|---|---|---|
| 1 | [DARE](https://zenodo.org/records/17589563), Swedish part | 1918 to 1920 | Swedish | Dates of cells, ditto, empty | CC BY 4.0 | 32 MB of 39.2 GB | Unknown | Cells and `dates` | Dates across datasets |
| 2 | [Evaluation lines](https://huggingface.co/datasets/Riksarkivet/eval_htr_out_of_domain_lines) | 1654 to 1899 | Swedish | Lines | None stated | 993 MB | Not by `lion`, its makers say | Readers | Evaluation only |
| 3 | [SHIBR](https://www.kaggle.com/datasets/cheddad/shibr-the-swedish-historical-birth-records) | 1800 to 1840 | Swedish | Index rows per page | Research only | 274 MB of 52.7 GB | Unknown | Rows, linking | Weak supervision |
| 4 | [Finnish Court Records](https://zenodo.org/records/3945088) | 1850s to 1870s | Swedish, some Finnish | Regions, baselines, lines | CC BY 4.0 | 1,242 MB | Possibly all three | PAGE XML | Development |
| 5 | [Älvsborgs lösen](https://huggingface.co/datasets/Riksarkivet/alvsborgs_losen_lines) | Around 1600 | Swedish | Lines | None stated | 677 MB | *Lion* | Readers | Development |
| 6 | [Older](https://zenodo.org/records/15121019) and [younger maps](https://zenodo.org/records/15118501) | 1630 to 1700 | Swedish | Names, places, texts | CC BY 4.0 | 66 MB | No pictures | – | Place names |
| 7 | [SWENER-1800](https://huggingface.co/datasets/Riksarkivet/swener_1800) | 1730 to 1900 | Swedish | Entities in text | CC BY 4.0 | 5 MB | No pictures | – | After reading |

## Not fetched, worth a look

| | Dataset | Period | Language | Annotation | Licence | Size | Seen by a reader? | Why it matters |
|---|---|---|---|---|---|---|---|---|
| 1 | [Lausanne censuses](https://zenodo.org/records/7780712) | 1805 to 1898 | French | 34,913 text segments of census tables | CC BY 4.0 | 164 MB | Unknown | Cells of a population register. The best next one within the limits |
| 2 | [AIDA](https://huggingface.co/datasets/Kansallisarkisto/AIDA_ocr_training_data) | Not stated | Finnish, some Swedish | Lines, a quarter by hand; ship registers | MIT | 1.8 GB | `fin`, `ctc`: likely, same maker | 4,737 lines of registers. Would leave about 4.8 GB free |
| 3 | [Göteborg police, pages](https://huggingface.co/datasets/Riksarkivet/goteborgs_poliskammare_fore_1900) | Before 1900 | Swedish | PAGE XML | None stated | 7.7 GB | *Lion* | Late hands, whole pages. A part only |
| 4 | [Göteborg police, lines](https://huggingface.co/datasets/Riksarkivet/goteborgs_poliskammare_fore_1900_lines) | Before 1900 | Swedish | Lines | None stated | 59.3 GB | *Lion* | One of 22 files is enough |
| 5 | [Finnish migration records, extracted](https://zenodo.org/records/15606656) | 1800 to 1920 | Finnish, Swedish | 6.2 million records made by program | CC BY 4.0 | 540 MB | – | Output of a comparable system, for our own main dataset. Could overlap the sealed test pages: check before use |
| 6 | [NorHand v3](https://zenodo.org/records/10255840), [v2](https://zenodo.org/records/10628791) | 1800s, early 1900s | Norwegian | Lines | CC BY 4.0 | 11.7 and 8.6 GB | Unknown | Neighbouring language and hand |
| 7 | [Danish council minutes](https://huggingface.co/datasets/aarhus-city-archives/historical-danish-handwriting) | 1841 to 1939 | Danish | Pages with ALTO | CC BY 4.0 | 15.2 GB | Unknown | Same; can be streamed |
| 8 | [Land registry, *lagfarter*](https://huggingface.co/datasets/Riksarkivet/lagfarter) | Not stated | Swedish | Not stated | Apache-2.0 | 13.1 GB | Unknown | Perhaps tables. The card is empty, and one packed archive in parts cannot be sampled easily |
| 9 | [cBAD 2019](https://zenodo.org/records/3568023), [cTDaR 2019](https://zenodo.org/records/3239032) | Mixed | Mixed | Baselines; tables | CC BY 4.0 | 4.7 and 6.0 GB | – | Benchmarks for lines and tables |
| 10 | [Historical queries](https://huggingface.co/datasets/KeithPemb05/modern-query-historical-swedish-bench) | 1600 to 1900 | Swedish | Search judgements on Riksarkivet's lines | CC BY 4.0 | 17 MB | Text of *Lion* sets | Searching transcriptions |

## All of Riksarkivet

34 datasets are visible. Beside those above:

| Kind | Datasets | Size | Note |
|---|---|---|---|
| Lines, *Lion* | Nora mines 949 MB; Board of Mines 11.0 GB; committees of the Age of Liberty 1.8 GB; Göta court 487 MB; Jönköping town court 123 MB; court martial 3.5 GB; Svea court 6.6 GB; witchcraft commission 6.5 GB; Påhlman's journals 1.4 GB | 32 GB | Same two fields as here. No licence |
| Regions and lines on pages | Eight sets ending in `_seg`: Board of Mines (two), Age of Liberty, Göta, Jönköping, court martial, Svea, witchcraft commission | 43 MB to 2.2 GB, 6.0 GB in all | PAGE XML. The smallest, Jönköping at 43 MB and Göta at 65 MB, would be cheap tests of line finding |
| Pages | Age of Liberty 440 MB | | PAGE XML |
| Raw archives | Court records 77.3 GB; police records 204.4 GB | | No description |
| Single evaluation volumes | 1654; 1887 to 1892 | | The same files as in the evaluation set, by checksum |
| Print | Fraktur newspapers 1.4 GB | | Apache-2.0. Not handwriting |
| Texts | Four *diachronic* collections; medieval charters and fragments (CC BY) | 0.5 to 0.9 GB each | No handwriting pictures |

Kansallisarkisto shows five: AIDA above, two collections of text made by a reader, medieval charters (CC0), and Cyrillic training data with no files yet.

**No open Swedish dataset with the text of whole tables, cell by cell, was found.** DARE comes nearest: dates only, without the pages.

## Needs the owner

| Source | What is asked |
|---|---|
| SHIBR | To confirm the terms: research only, no redistribution, citation |
| Pages behind DARE | Access to the image server, or a word from Riksarkivet on why public-domain pages answer 401 |
| Riksarkivet's line sets | A licence. Until then no cloud and no pictures |
| CArDIS | The names and regions, from the makers. Size and terms of the letters |
| DIDA | No repository at the address that was tried |

## What could be studied

A ranking of ideas. **H**igh, **M**iddle, **L**ow are judgements; for *work* and *compute*, L is good. Prior work is what the searches showed, not a full review.

| | Idea | Science | Prior work | Our part | For archives | Data | Work | Compute |
|---|---|---|---|---|---|---|---|---|
| 1 | Reading dates across datasets: Finnish cells, Swedish tables of 1918 to 1920, ARDIS | H | [DARE](https://arxiv.org/abs/2210.00503) transfers between Danish and Swedish sources | H: with ditto marks, empty cells and cells found automatically | H | H | L | L |
| 2 | What adapting to dates makes a reader forget | H | Known in general; not found for Swedish | H: measured by volume over two centuries | H | H | L | M |
| 3 | Finding wrong links between register and page | H | Little found | H | H | M: public index, wrong links can be made on purpose | M | L |
| 4 | Weak supervision from birth registers | H | [SHIBR](https://doi.org/10.1007/s00521-021-06207-z) tests word spotting | H: rows tied by order | H | M: terms, no truth for places | H | M |
| 5 | Telling a shift before reading | H | [Garrido-Munoz and Calvo-Zaragoza](https://arxiv.org/abs/2411.17332) predict errors outside the domain | M | H | H | M | L |
| 6 | How hard a volume is, from a few pages | H | [Ströbel et al.](https://arxiv.org/abs/2201.06170) judge readers without truth | M | H | **L: 19 volumes** | M | L |
| 7 | Swedish against Finnish reader | M | Model cards | M | H | H, but `fin` may know some pages | L | L |
| 8 | Reading across centuries | M | Makers' table by volume | L | M | H | L | L |
| 9 | Spelling of place names | M | Much on spelling in general | M | H | H, after cleaning | M | L |
| 10 | Fewer annotations for reading | H | Much | L | H | M | H | H |
| 11 | Places as a help for the reader | M | Not searched | M | M | L: names without outlines | H | M |
| 12 | Groups of hands without labels | M | Much | L | M | **L: no writer is named anywhere** | M | L |

### The first three

1. **Dates across datasets.** The published readers, as they are, on Swedish cells of DARE; then the stage that is [already designed](../experiments/date-adaptation-design.md), tested on both. Split by volume, not by the makers' lists. Needs a protocol and approval of its own for any training.
2. **Forgetting.** The same run, before and after, on Riksarkivet's evaluation lines. The change by volume is the result. It costs little once the first is done. For `fin` it must be said that its training pages are not listed. Those lines may not leave this computer, so the run is local, or a licence comes first.
3. **Wrong links.** In the public index, move rows to other pages, skip rows or swap neighbours, and see which signs find it: order of dates, number of entries, agreement of a reading. This is a rehearsal with open data for what cannot be published about SwedPop.

What would change the most is not a model: **access to the pages behind DARE**, which would give the first large Swedish set of table pages with known values per row.
