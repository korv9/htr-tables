# Dataset Registry

Written by `python -m htr_tables.registry write` from `benchmark/datasets.json`. Do not edit by hand.

**Datasets are never pooled into one evaluation.** Each has its own purpose, its own kind of truth and its own table of results. A result on one says nothing about another without an experiment that tests just that.

| Dataset | Role | Truth | Cloud | Images may be shown |
|---|---|---|---|---|
| [Finnish migration records](finnish-migration.md) | Main experimental and development dataset | Made by people. Agreement between annotators is unknown here. Known slips are left in | Private, by list | **No** |
| [Rotemansarkivet, ward ledger 07393](rotemansarkivet.md) | Primary Swedish application and final demonstration | Weak: row numbers ±5 pixels, rulings ±3 pixels, unchecked by a person. No verified transcription | Never | Yes, with credit |
| [Tax return for 1870, one page](rotemansarkivet.md) | Example of a free layout. Not a part of the ledger | None | Never | Yes, with credit |
| [SwedPop, Rotemannen](swedpop.md) | Structured reference for linking and agreement | Weak: harmonised values, one birth date per person, not a transcription of any line | Never | **No** |
| [ARDIS date strings](ardis.md) | Research reference for reading of numbers | Labels of the makers. One wrong label in 104 looked at | Never | **No** |

Research questions: [objectives](../research/project-objectives.md). Is everything in place on this computer? `python -m htr_tables.registry status`; how to say where data lies: [local data](../engineering.md#local-data).

## Finnish migration records

| | |
|---|---|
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
| Used for | table segmentation; row and column detection; cell reconstruction; date recognition; fine-tuning of readers; annotation efficiency; primary benchmark |
| Models | M0 to M6b-P4; R0 to R4; fin, lion, ctc |
| Suitable for | RQ1; RQ2; RQ3; RQ6 |
| Not suitable for | RQ5; Accuracy on Swedish registers; Reading of names in general |
| Location | `FINNISH_DATA_ROOT`, else `data/finnish-migration/` |
| Key | `finnish-migration` |

## Rotemansarkivet, ward ledger 07393

| | |
|---|---|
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
| Used for | transfer to Swedish registers; reconstruction of whole documents; external application; end-to-end demonstration; independent validation, with volumes not yet seen only |
| Models | ledger-v3 |
| Suitable for | RQ4; RQ7; RQ8 |
| Not suitable for | Claims about Swedish registers in general; Held-out evaluation; Training |
| Location | `ROTEMANSARKIVET_DATA_ROOT`, else `data/rotemansarkivet/` |
| Key | `rotemansarkivet` |

## Tax return for 1870, one page

| | |
|---|---|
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
| Used for | illustration |
| Models | None |
| Suitable for | None |
| Not suitable for | Every evaluation; Linking to Rotemannen, which begins later |
| Location | `ROTEMANSARKIVET_DATA_ROOT`, else `data/rotemansarkivet/` |
| Key | `mantalsuppgift-1870` |

## SwedPop, Rotemannen

| | |
|---|---|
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
| Used for | linking to a register; weak reference labels; analysis of agreement; quality of data; checks of consistency |
| Models | None |
| Suitable for | RQ5; RQ8 |
| Not suitable for | Ground truth for reading; Ground truth for geometry; RQ1; RQ2 |
| Location | `SWEDPOP_DATA_ROOT`, else `data/swedpop/` |
| Key | `swedpop` |

## ARDIS date strings

| | |
|---|---|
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
| Used for | recognition of historical numbers; generalisation to unseen digits; specialised baselines; earlier evidence |
| Models | ardis-m0, ardis-m1, ardis-m2 (earlier project) |
| Suitable for | RQ3, as a comparison |
| Not suitable for | RQ1; RQ2; Years before 1891; Whole dates |
| Location | `ARDIS_DATA_ROOT`, else `data/ardis/` |
| Key | `ardis` |
