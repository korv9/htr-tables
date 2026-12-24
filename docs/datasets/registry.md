# Dataset Registry

Written by `python -m htr_tables.registry write` from `benchmark/datasets.json`. Do not edit by hand.

*Labels* say what is written, as somebody read it. *Weak* says something about the same person or page.

**Datasets are never pooled into one evaluation.** Each has its own purpose, its own kind of truth and its own table of results. A result on one says nothing about another without an experiment that tests just that.

| Dataset | Language, period | Documents | Truth | Amount | Cloud | Pictures may be shown | Seen by a published reader? |
|---|---|---|---|---|---|---|---|
| [Finnish migration records](finnish-migration.md) | Swedish and Finnish, 1800 to 1920, mostly | Migration registers of parishes, printed and hand-drawn tables | Labels | 9,445 transcribed training cells | Private, by list | **No** | Published readers: unknown, and cannot be checked by us |
| [Rotemansarkivet, ward ledger 07393](rotemansarkivet.md) | Swedish, 1878 to 1884 | Ward ledger, printed folios | Weak | 15 folios | Never | Yes, with credit | None known |
| [Tax return for 1870, one page](rotemansarkivet.md) | Swedish, 1869 | Tax return, printed form | None | 1 page | Never | Yes, with credit | None known |
| [SwedPop, Rotemannen](swedpop.md) | Swedish, 1878 to 1926 | Database made from ward ledgers | Weak | not stated here: counts are not published | Never | **No** | None known: no pictures |
| [ARDIS date strings](ardis.md) | Swedish, 1891 to 1978 | Church books, ready-cut years | Labels | 10,000 pictures of years | Never | **No** | Published readers: unknown |
| [Riksarkivet, out-of-domain evaluation lines](acquisitions.md) | Swedish, 1654 to 1899 | Court and government records, running text | Labels | 6,358 lines | Never | **No** | `lion`: no, say its makers. `fin`, `ctc`: unknown |
| [Riksarkivet, evaluation lines 1887 to 1892](acquisitions.md) | Swedish, 1887 to 1892 | Running text of one volume | Labels | 784 lines, all of them also in `ra-ood-lines` | Never | **No** | As `ra-ood-lines` |
| [Riksarkivet, Älvsborgs lösen, lines](acquisitions.md) | Swedish, Around 1600 | Tax lists, lines | Labels | 6,258 lines | Never | **No** | `lion`: yes, trained on it. `fin`, `ctc`: unknown |
| [Finnish Court Records, 500 pages](acquisitions.md) | Swedish, a little Finnish, 1850s to 1870s | Court records, running text | Labels | 32,177 lines | Private, by list | Yes, with credit | `fin`, `lion` and `ctc`: possible |
| [DARE, pieces of the Swedish part: dates of birth and death, 1918 to 1920](acquisitions.md) | Swedish, 1918 to 1920 | Death registers in tables, cells with dates | Labels | 2,444 cells here | Private, by list | Yes, with credit | Published readers: unknown |
| [SHIBR, Swedish birth records, sample of the training part](acquisitions.md) | Swedish, 1800 to 1840 | Birth and baptism books, whole pages | Weak | 133,941 rows of the index; 70 pages here | Never | **No** | Published readers: unknown |
| [Geometrical maps of the 1600s: names and texts](acquisitions.md) | Swedish, 1630 to 1700 | Names and texts of maps, no pictures | Labels | 46,461 place names | Private, by list | **No** | None: no pictures |
| [SWENER-1800, named entities in Swedish text](acquisitions.md) | Swedish, 1730 to 1900 | Running text, no pictures | Labels | 847 texts | Private, by list | **No** | Not a reader's data. Language models: unknown |
| [Strikes in Sweden 1859 to 1902, occupations with HISCO codes](acquisitions.md) | Swedish, 1859 to 1902 | A table of strikes, no pictures | Labels | 1,432 strikes | Private, by list | **No** | OccCANINE: kept out of its training, say its makers; many of the titles will be in its other sources |

Research questions: [objectives](../research/project-objectives.md). Is everything in place on this computer? `python -m htr_tables.registry status`; how to say where data lies: [local data](../engineering.md#local-data).

## Finnish migration records

| | |
|---|---|
| Role | Main experimental and development dataset |
| Language | Swedish and Finnish |
| Period | 1800 to 1920, mostly |
| Documents | Migration registers of parishes, printed and hand-drawn tables |
| Source | Annotations: github.com/TurkuNLP/htr-annotations. Images: zenodo.org/records/15836012 |
| Version | Annotations at commit 07cea7d; images v1 |
| Acquired | `python -m htr_tables.dataset full`, 2026-12-22, hashes checked |
| Citation | TurkuNLP, htr-annotations; Finland's Family History Association (Suomen Sukuhistoriallinen Yhdistys), doi.org/10.5281/zenodo.15836012 |
| Licence | Annotations CC BY. Images: may train models that may be distributed; no redistribution |
| May be processed | Here, and training and development parts on private Modal volumes by an approved list (ADR 0016). The test set never leaves this computer |
| May be published | Aggregates and annotations: yes. Images, crops, overlays and features: no |
| Formats | JPEG; PAGE XML 2013 |
| Size | 1,632 annotated pages in three splits; 2.6 GB |
| Annotations | Cells of all tables; 9,445 transcribed training cells, all dates |
| Reliability of the truth | Made by people. Agreement between annotators is unknown here. Known slips are left in |
| Known biases | Pages were drawn by form type; One country, one kind of record; Ten source groups hold a third of the transcribed cells |
| Dependent sources | Parishes, joined where one place has several. Five folds; test set sealed |
| Splits that exist | The makers' training, development and test parts. Test part sealed |
| Seen by a published reader? | Published readers: unknown, and cannot be checked by us |
| Used for | table segmentation; row and column detection; cell reconstruction; date recognition; fine-tuning of readers; annotation efficiency; primary benchmark |
| Models | M0 to M6b-P4; R0 to R4; fin, lion, ctc |
| Suitable for | RQ1; RQ2; RQ3; RQ6 |
| Not suitable for | RQ5; Accuracy on Swedish registers; Reading of names in general |
| Checksums | Commit of the annotations and archives of the images, in `htr_tables.dataset` |
| Location | `FINNISH_DATA_ROOT`, else `data/finnish-migration/` |
| Key | `finnish-migration` |

## Rotemansarkivet, ward ledger 07393

| | |
|---|---|
| Role | Primary Swedish application and final demonstration |
| Language | Swedish |
| Period | 1878 to 1884 |
| Documents | Ward ledger, printed folios |
| Source | Stockholms stadsarkiv, SE_SSA_0032, through Stockholmskällan post 8502 |
| Version | PDF of 8,488,507 bytes, SHA-256 ee341fc1…, 16 pages |
| Acquired | Downloaded by the owner; copied here on 2026-12-24 from the earlier project |
| Citation | Source: Stockholms stadsarkiv, Rotemansarkivet, via Stockholmskällan (post 8502), CC BY. |
| Licence | CC BY, as stated on the page (read 2026-12-22). No credit line is prescribed |
| May be processed | This computer. The licence allows more; the owner has not approved a cloud |
| May be published | Yes, with the credit and a note of every change. Never together with register values |
| Formats | PDF with one JPEG per page |
| Size | A cover and 15 folios; 8.5 MB |
| Annotations | Lines of 9 folios in part, by an agent. No cells, no text |
| Reliability of the truth | Weak: row numbers ±5 pixels, rulings ±3 pixels, unchecked by a person. No verified transcription |
| Known biases | One property in one ward; Chosen because it is open and has a famous resident; 100 pixels per inch |
| Dependent sources | One volume is one source. All 15 folios have been looked at: no held-out material |
| Splits that exist | None. Everything has been looked at |
| Seen by a published reader? | None known |
| Used for | transfer to Swedish registers; reconstruction of whole documents; external application; end-to-end demonstration; independent validation, with volumes not yet seen only |
| Models | ledger-v3 |
| Suitable for | RQ4; RQ7; RQ8 |
| Not suitable for | Claims about Swedish registers in general; Held-out evaluation; Training |
| Checksums | 1 in `benchmark/datasets.json` |
| Location | `ROTEMANSARKIVET_DATA_ROOT`, else `data/rotemansarkivet/` |
| Key | `rotemansarkivet` |

## Tax return for 1870, one page

| | |
|---|---|
| Role | Example of a free layout. Not a part of the ledger |
| Language | Swedish |
| Period | 1869 |
| Documents | Tax return, printed form |
| Source | Stockholms stadsarkiv, Överståthållarämbetets mantalsuppgifter, through Stockholmskällan post 8502 |
| Version | PDF of 784,084 bytes, SHA-256 77708460…, 1 page |
| Acquired | As above |
| Citation | Source: Stockholms stadsarkiv, Överståthållarämbetet, via Stockholmskällan (post 8502), CC BY. |
| Licence | CC BY, as above |
| May be processed | This computer |
| May be published | Yes, with the credit |
| Formats | PDF with one JPEG in CMYK |
| Size | 1 page; 0.8 MB |
| Annotations | None |
| Reliability of the truth | None |
| Known biases | A single page |
| Dependent sources | One source, dated 1869, before the ledger begins |
| Splits that exist | None |
| Seen by a published reader? | None known |
| Used for | illustration |
| Models | None |
| Suitable for | None |
| Not suitable for | Every evaluation; Linking to Rotemannen, which begins later |
| Checksums | 1 in `benchmark/datasets.json` |
| Location | `ROTEMANSARKIVET_DATA_ROOT`, else `data/rotemansarkivet/` |
| Key | `mantalsuppgift-1870` |

## SwedPop, Rotemannen

| | |
|---|---|
| Role | Structured reference for linking and agreement |
| Language | Swedish |
| Period | 1878 to 1926 |
| Documents | Database made from ward ledgers |
| Source | SwedPop portal, database Rotemannen, rectangular files |
| Version | Rotemannen 2.0; metadata of the files say 2.0, 2026-01-15; part of SwedPop harmonised data 4.0 |
| Acquired | Ordered by the owner for exploratory analysis and validation of reading models |
| Citation | SwedPop. (2026). Version 4 of Harmonised Data in SwedPop. (Version 4). [Dataset]. Demographic Data Base (DDB), Umeå University. https://doi.org/10.48524/SWEDPOP-V4-0 |
| Licence | SwedPop terms: no passing on, no commercial use, only the purpose stated in the order |
| May be processed | This computer only |
| May be published | Nothing: no records, identifiers, values, counts or results computed from them, until rights are established |
| Formats | CSV |
| Size | Eight tables, about 6.4 GB |
| Annotations | None. A register is not an annotation |
| Reliability of the truth | Weak: harmonised values, one birth date per person, not a transcription of any line |
| Known biases | Only Stockholm's ward ledgers; Not every written line has a record; Some dates are estimated or interpolated |
| Dependent sources | Persons recur in many ledgers; a split must keep a person on one side |
| Splits that exist | None. A split must keep each person on one side |
| Seen by a published reader? | None known: no pictures |
| Used for | linking to a register; weak reference labels; analysis of agreement; quality of data; checks of consistency |
| Models | None |
| Suitable for | RQ5; RQ8 |
| Not suitable for | Ground truth for reading; Ground truth for geometry; RQ1; RQ2 |
| Checksums | None. Only the columns are checked |
| Location | `SWEDPOP_DATA_ROOT`, else `data/swedpop/` |
| Key | `swedpop` |

## ARDIS date strings

| | |
|---|---|
| Role | Research reference for reading of numbers |
| Language | Swedish |
| Period | 1891 to 1978 |
| Documents | Church books, ready-cut years |
| Source | github.com/ardisdataset/ARDIS, branch Updates-Date-String |
| Version | Commit 71dc5acbc7a59309b262864a8aacfa3aee6649c9 |
| Acquired | Downloaded in the earlier project, 2026-12-22, Git hashes checked |
| Citation | Kusetogullari, Yavariabdi, Cheddad, Grahn, Hall: ARDIS: A Swedish Historical Handwritten Digit Dataset. Neural Computing and Applications, 2019. doi.org/10.1007/s00521-019-04163-3 |
| Licence | Research use; no redistribution |
| May be processed | This computer only |
| May be published | Aggregates with the citation. No images, file names, labels per image or trained weights |
| Formats | JPEG; XLSX |
| Size | 10,000 pictures of years; about 100 MB |
| Annotations | One year per picture |
| Reliability of the truth | Labels of the makers. One wrong label in 104 looked at |
| Known biases | Years 1891 to 1978 only; The third digit is never 8; Ready-cut years, no table around them |
| Dependent sources | Volume and parish, in place of writers, who are unknown. 36 groups in the test part |
| Splits that exist | The makers' training and test parts, joined again by volume and parish |
| Seen by a published reader? | Published readers: unknown |
| Used for | recognition of historical numbers; generalisation to unseen digits; specialised baselines; earlier evidence |
| Models | ardis-m0, ardis-m1, ardis-m2 (earlier project) |
| Suitable for | RQ3, as a comparison |
| Not suitable for | RQ1; RQ2; Years before 1891; Whole dates |
| Checksums | 3 in `benchmark/datasets.json` |
| Location | `ARDIS_DATA_ROOT`, else `data/ardis/` |
| Key | `ardis` |

## Riksarkivet, out-of-domain evaluation lines

| | |
|---|---|
| Role | Evaluation of readers on Swedish running text. Never training |
| Language | Swedish |
| Period | 1654 to 1899 |
| Documents | Court and government records, running text |
| Source | huggingface.co/datasets/Riksarkivet/eval_htr_out_of_domain_lines |
| Version | 9b71f0c96f64766374ea69810f2e10ad82c990b6 |
| Acquired | `python -m htr_tables.acquire fetch ra-ood-lines`, 2026-12-24, no login, checksums checked |
| Citation | Riksarkivet, eval_htr_out_of_domain_lines, Hugging Face, revision 9b71f0c |
| Licence | None stated: no card and no licence tag on 2026-12-24 |
| May be processed | This computer only. No terms are stated, so nothing more is assumed |
| May be published | Totals with the source named. No pictures and no transcriptions, as no licence is stated |
| Formats | Parquet with PNG |
| Size | 6,358 lines in 19 volumes, 1654 to 1899; 993 MB |
| Annotations | One transcription per line |
| Reliability of the truth | Made by people at or for Riksarkivet. How it was checked is not stated |
| Known biases | Lines of running text, no tables; Courts and authorities, mostly; One volume holds 12% of the lines; The way lines were chosen is not stated |
| Dependent sources | The volume, from the file name. No page or writer is given. 5.1% of the lines are open to be looked at, the others closed |
| Splits that exist | None. The whole is for evaluation |
| Seen by a published reader? | `lion`: no, say its makers. `fin`, `ctc`: unknown |
| Used for | evaluation of published readers; change over centuries; difficulty of volumes |
| Models | lion (results of its makers) |
| Suitable for | Readers on Swedish text |
| Not suitable for | Training, tuning, choice of settings; RQ1; RQ4; RQ8 |
| Checksums | 19 in `benchmark/datasets.json` |
| Location | `RA_OOD_LINES_DATA_ROOT`, else `data/ra-ood-lines/` |
| Key | `ra-ood-lines` |

## Riksarkivet, evaluation lines 1887 to 1892

| | |
|---|---|
| Role | Named part of the evaluation lines, nearest to Rotemansarkivet in time |
| Language | Swedish |
| Period | 1887 to 1892 |
| Documents | Running text of one volume |
| Source | huggingface.co/datasets/Riksarkivet/eval_htr_out_of_domain_lines |
| Version | 9b71f0c96f64766374ea69810f2e10ad82c990b6 |
| Acquired | `python -m htr_tables.acquire fetch ra-ood-lines`, 2026-12-24, no login, checksums checked |
| Citation | Riksarkivet, eval_htr_out_of_domain_lines, Hugging Face, revision 9b71f0c |
| Licence | None stated: no card and no licence tag on 2026-12-24 |
| May be processed | This computer only. No terms are stated, so nothing more is assumed |
| May be published | Totals with the source named. No pictures and no transcriptions, as no licence is stated |
| Formats | Parquet with PNG |
| Size | 784 lines of one volume; 80.9 MB, not stored twice |
| Annotations | One transcription per line |
| Reliability of the truth | Made by people at or for Riksarkivet. How it was checked is not stated |
| Known biases | One volume, probably few hands; Running text, not a register; The archive id leads to a volume of 1844 to 1863 in the catalogue |
| Dependent sources | One volume is one source: no interval over volumes can be given |
| Splits that exist | Evaluation only |
| Seen by a published reader? | As `ra-ood-lines` |
| Used for | a first look at late 1800s handwriting |
| Models | lion (results of its makers) |
| Suitable for | Readers on text of the 1880s and 1890s |
| Not suitable for | Training, tuning, choice of settings; RQ4; Claims about Rotemansarkivet |
| Checksums | 1 in `benchmark/datasets.json` |
| Location | `RA_OOD_LINES_DATA_ROOT`, else `data/ra-ood-lines/` |
| Key | `ra-1887-1892` |

## Riksarkivet, Älvsborgs lösen, lines

| | |
|---|---|
| Role | Development: old numerals and short entries in lists |
| Language | Swedish |
| Period | Around 1600 |
| Documents | Tax lists, lines |
| Source | huggingface.co/datasets/Riksarkivet/alvsborgs_losen_lines |
| Version | d63ed47f6b0deaa2005fcb35a066cc072f66c555 |
| Acquired | `python -m htr_tables.acquire fetch ra-alvsborgs-losen`, 2026-12-24, no login, checksums checked |
| Citation | Riksarkivet, alvsborgs_losen_lines, Hugging Face, revision d63ed47 |
| Licence | None stated: no card and no licence tag on 2026-12-24 |
| May be processed | This computer only. No terms are stated, so nothing more is assumed |
| May be published | Totals with the source named. No pictures and no transcriptions, as no licence is stated |
| Formats | Parquet with PNG |
| Size | 6,258 lines; 677 MB |
| Annotations | One transcription per line |
| Reliability of the truth | Made by people. Spelling as written, but some abbreviations are resolved |
| Known biases | Tax lists of around 1600; Same words again and again: 1,248 repeated texts |
| Dependent sources | Volume and page are not given, so no split by volume is possible |
| Splits that exist | None |
| Seen by a published reader? | `lion`: yes, trained on it. `fin`, `ctc`: unknown |
| Used for | numbers in lists; notation of money and goods; preparation of experiments |
| Models | lion: trained on it |
| Suitable for | RQ2, as development |
| Not suitable for | Any evaluation of Swedish Lion; Independent evaluation; RQ1 |
| Checksums | 1 in `benchmark/datasets.json` |
| Location | `RA_ALVSBORGS_LOSEN_DATA_ROOT`, else `data/ra-alvsborgs-losen/` |
| Key | `ra-alvsborgs-losen` |

## Finnish Court Records, 500 pages

| | |
|---|---|
| Role | Development: Swedish lines of the 1800s with their place on the page |
| Language | Swedish, a little Finnish |
| Period | 1850s to 1870s |
| Documents | Court records, running text |
| Source | zenodo.org/records/3945088 |
| Version | record 3945088, 2020-07-14 |
| Acquired | `python -m htr_tables.acquire fetch finnish-court-500`, 2026-12-24, no login, checksums checked |
| Citation | Quirós, Kallio, Vidal: Finnish Court Records-sub500, 2020, doi.org/10.5281/zenodo.3945088 |
| Licence | CC BY 4.0 |
| May be processed | The licence allows private cloud processing. Nothing has been sent, and no list is approved |
| May be published | Yes, with credit and a note of changes |
| Formats | tar.gz with JPEG and PAGE XML 2013 |
| Size | 500 pages of 24 courts, 1850s to 1870s; 32,177 lines; 1.24 GB |
| Annotations | Six kinds of region, baselines, text of each line. Tables on 17 pages, as regions only |
| Reliability of the truth | Made by people. The files say `IN_PROGRESS`, so not all may be proofread |
| Known biases | Finland only; About 21 pages are in Finnish, by a rough count of common words |
| Dependent sources | Court, from the file name |
| Splits that exist | None from the makers |
| Seen by a published reader? | `fin`, `lion` and `ctc`: possible |
| Used for | reading of Swedish running text; regions and lines; change of reader |
| Models | None |
| Suitable for | RQ2, as development |
| Not suitable for | RQ1: no rows, columns or cells; Independent evaluation of `fin` or `lion`: both may have seen it |
| Checksums | Every file in `benchmark/acquisitions.json` |
| Location | `FINNISH_COURT_500_DATA_ROOT`, else `data/finnish-court-500/` |
| Key | `finnish-court-500` |

## DARE, pieces of the Swedish part: dates of birth and death, 1918 to 1920

| | |
|---|---|
| Role | Development and exploratory evaluation: dates in Swedish printed tables |
| Language | Swedish |
| Period | 1918 to 1920 |
| Documents | Death registers in tables, cells with dates |
| Source | zenodo.org/records/17589563, eight pieces of 4 MB and 100 (key `dare-spread`) and 124 (key `dare-reserve`) of 250 kB; labels from zenodo.org/records/19134652 |
| Version | record 17589563, 2025-11-12 |
| Acquired | `python -m htr_tables.acquire fetch dare-swedish`, 2026-12-24, no login, checksums checked |
| Citation | Dahl, Johansen, Sørensen, Wittrock, Westermann: DARE Database, doi.org/10.5281/zenodo.17589563 |
| Licence | CC BY 4.0 |
| May be processed | Private Modal, by lists with the hash of each file: 2,034 cells (`dare-cells.csv`) and 1,775 of the reserve volumes (`dare-reserve.csv`), both sent on 2026-12-24 |
| May be published | Yes, with credit and a note of changes |
| Formats | Pieces of a ZIP with JPEG; CSV |
| Size | 2,444 training cells of 26 volumes, 744 cells with dates of 41 more and 1,775 of the last 31; 1,145,569 Swedish training cells exist; 88 MB |
| Annotations | Day, month and year of birth, or day and month of death; ditto mark; empty |
| Reliability of the truth | Labels of the makers, given as dates and not as written. Of 48 cells the best reader got wrong, eight had a label that did not fit what was seen and eight lacked part of the date |
| Known biases | Deaths of 1918 to 1920 only; Development comes from eight places in the archive; evaluation is the first person on each page; Half of the development cells are empty; evaluation holds dates only |
| Dependent sources | Volume, from the file name. The makers' test part shares volumes and pages with training |
| Splits that exist | The makers' training and test parts share 20,453 pages: not to be used. By volume here: 26 development, 41 evaluation, 31 kept in reserve for one confirmation of interpolated weights (1.5.17) (`benchmark/dates-volumes-v1.json`) |
| Seen by a published reader? | Published readers: unknown |
| Used for | date recognition; ditto marks; empty cells; change of dataset |
| Models | fin, lion and ctc, as published |
| Suitable for | RQ3; RQ2, as development |
| Not suitable for | Independent evaluation by the makers' split; Whole tables: pages are not included |
| Checksums | 8 in `benchmark/datasets.json` |
| Location | `DARE_SWEDISH_DATA_ROOT`, else `data/dare-swedish/` |
| Key | `dare-swedish` |

## SHIBR, Swedish birth records, sample of the training part

| | |
|---|---|
| Role | Development: weak labels for Swedish birth records |
| Language | Swedish |
| Period | 1800 to 1840 |
| Documents | Birth and baptism books, whole pages |
| Source | kaggle.com/datasets/cheddad/shibr-the-swedish-historical-birth-records |
| Version | version 1 |
| Acquired | `python -m htr_tables.acquire fetch shibr`, 2026-12-24, no login, checksums checked. 70 of 10,500 training pages, one per volume, seed 20261224 |
| Citation | Cheddad, Kusetogullari, Hilmkil, Sundin, Yavariabdi, Aouache, Hall: SHIBR, Neural Computing and Applications, 2021. doi.org/10.1007/s00521-021-06207-z |
| Licence | Research only, no redistribution, cite the article |
| May be processed | This computer only |
| May be published | Totals with the citation. No pictures, file names or index rows |
| Formats | ZIP with JPEG; ZIP with CSV in Latin-1 |
| Size | Index of 133,941 rows for 10,500 training pages, and 70 pages; 274 MB. The whole is 52.7 GB |
| Annotations | Rows of a register per page: dates, names, places, titles. No places on the picture |
| Reliability of the truth | Weak: an index by people for searching, with years and months filled in. Not a transcription |
| Known biases | Births of 1800 to 1840; Eight counties; Titles are missing in a third of the rows |
| Dependent sources | Volume, from the path. 702 of 712 volumes in the makers' test part are in training too |
| Splits that exist | The makers' parts share 702 of 712 volumes: not to be used. Split by volume |
| Seen by a published reader? | Published readers: unknown |
| Used for | linking of rows to an index; weak supervision, as a study of feasibility |
| Models | None |
| Suitable for | RQ5, with public data |
| Not suitable for | Ground truth for reading; Ground truth for geometry; Evaluation by the makers' split |
| Checksums | 1 in `benchmark/datasets.json` |
| Location | `SHIBR_DATA_ROOT`, else `data/shibr/` |
| Key | `shibr` |

## Geometrical maps of the 1600s: names and texts

| | |
|---|---|
| Role | Names of places in old and present spelling |
| Language | Swedish |
| Period | 1630 to 1700 |
| Documents | Names and texts of maps, no pictures |
| Source | zenodo.org/records/15121019 (1630 to 1655) and zenodo.org/records/15118501 (1680 to 1700, key `georg-younger-maps`) |
| Version | record 15121019, 2025-04-01 |
| Acquired | `python -m htr_tables.acquire fetch georg-older-maps`, 2026-12-24, no login, checksums checked |
| Citation | Karsvall, O., Riksarkivet, doi.org/10.5281/zenodo.15121019 and doi.org/10.5281/zenodo.15118501 |
| Licence | CC BY 4.0 |
| May be processed | The licence allows private cloud processing. Nothing has been sent, and no list is approved |
| May be published | Yes, with credit |
| Formats | CSV; HTML in ZIP |
| Size | 46,461 names; about 14,000 and 6,500 files with the text of maps; 66 MB |
| Annotations | Name as written, present name, parish, coordinates, TORA id, link to the map |
| Reliability of the truth | Read and located by a research project. No outline of any name on a map |
| Known biases | 1600s; Provinces are unevenly covered; none in Skåne, Blekinge or Bohuslän; A name can be a part of a village, while the present name is the village |
| Dependent sources | Map volume |
| Splits that exist | None |
| Seen by a published reader? | None: no pictures |
| Used for | spelling of place names; linking of places; support for reading place names |
| Models | None |
| Suitable for | Place names, as text |
| Not suitable for | Ground truth for reading pictures; RQ1; Parishes of Stockholm |
| Checksums | Every file in `benchmark/acquisitions.json` |
| Location | `GEORG_OLDER_MAPS_DATA_ROOT`, else `data/georg-older-maps/` |
| Key | `georg-older-maps` |

## SWENER-1800, named entities in Swedish text

| | |
|---|---|
| Role | Named entities in Swedish text |
| Language | Swedish |
| Period | 1730 to 1900 |
| Documents | Running text, no pictures |
| Source | huggingface.co/datasets/Riksarkivet/swener_1800 |
| Version | eec7d239d7e4bd3e7961680739c0dbcb9cb8b55d |
| Acquired | `python -m htr_tables.acquire fetch swener-1800`, 2026-12-24, no login, checksums checked |
| Citation | SWENER-1800, journals.uio.no/dhnbpub/article/view/11489 |
| Licence | CC BY 4.0, in the text of the card |
| May be processed | The licence allows private cloud processing. Nothing has been sent, and no list is approved |
| May be published | Yes, with credit |
| Formats | Parquet |
| Size | 677 training texts and 170 for evaluation, 1730 to 1900; 5 MB |
| Annotations | Nested entities: 9,387 persons, 4,552 places, 3,708 occupations and 2,768 dates in training |
| Reliability of the truth | Annotated by experts, as the card says |
| Known biases | Running text, not registers |
| Dependent sources | Not given |
| Splits that exist | The makers' training and evaluation parts |
| Seen by a published reader? | Not a reader's data. Language models: unknown |
| Used for | finding persons, places, occupations and dates in text |
| Models | None |
| Suitable for | Text after reading |
| Not suitable for | Every question about pictures |
| Checksums | 2 in `benchmark/datasets.json` |
| Location | `SWENER_1800_DATA_ROOT`, else `data/swener-1800/` |
| Key | `swener-1800` |

## Strikes in Sweden 1859 to 1902, occupations with HISCO codes

| | |
|---|---|
| Role | Swedish occupational titles with codes given by people |
| Language | Swedish |
| Period | 1859 to 1902 |
| Documents | A table of strikes, no pictures |
| Source | doi.org/10.34894/81ADQZ, DataverseNL, file 576479 |
| Version | file 576479, SHA-256 in `files` |
| Acquired | Direct download, 2026-12-24, no login |
| Citation | Enflo, Molinder, Karlsson: Strikes in Sweden, 1859 to 1902, doi.org/10.34894/81ADQZ |
| Licence | CC0 1.0 |
| May be processed | Open. Used on this computer only; no list is approved |
| May be published | Yes |
| Formats | Excel |
| Size | 1,449 strikes; 1,432 with a title and a code, 307 different titles; 0.1 MB |
| Annotations | Occupation of the strikers as written in the source, and its HISCO code |
| Reliability of the truth | Codes given by the researchers who made the table |
| Known biases | Workers who went on strike: no farmers, servants or officials to speak of; Common titles, spelled in a modern way |
| Dependent sources | Not given |
| Splits that exist | None |
| Seen by a published reader? | OccCANINE: kept out of its training, say its makers; many of the titles will be in its other sources |
| Used for | testing the coding of occupations |
| Models | OccCANINE |
| Suitable for | Occupations to codes, with correct and with spoiled text |
| Not suitable for | Every question about pictures; Occupations of a whole population |
| Checksums | 1 in `benchmark/datasets.json` |
| Location | `SWEDISH_STRIKES_DATA_ROOT`, else `data/swedish-strikes/` |
| Key | `swedish-strikes` |
