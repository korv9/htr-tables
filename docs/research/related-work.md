# Related work and contribution

Searches on 2026-12-22. The "Read" column says how much was read.

| Work | Did | Read | Relation |
|---|---|---|---|
| [Nielson and Barrett, IJDAR 2006](https://doi.org/10.1007/s10032-005-0002-9) | Consensus over about ten census pages of one layout gives a table template that is snapped to new pages; template error fell by 90% | Abstract | **Direct precedent for consensus (M2).** The pages are known to share a layout |
| [Kleber et al., ICFHR 2018](https://doi.org/10.1109/icfhr-2018.2018.00046) | Match a page to a known template through its ruling lines; 88.28% mean cell match on Passau registers | Relevant sections | Precedent for alignment. The template category is given |
| [Vesalainen et al., JOHD 2025](https://doi.org/10.5334/johd.345) | Finnish migration records: detection, reconstruction and [post-processing code](https://github.com/TurkuNLP/htr-table-pipeline) that corrects columns from a hand-made form catalogue. Table and column counts right on 100 of 192 test images | arXiv version, relevant sections; code | Source of the data. Precedent for correction from a **known** form |
| [Singh and Middleton, IJDAR 2025](https://doi.org/10.1007/s10032-025-00562-6) | Semi-supervised training on historical tables; helps with many labels, hurts at 17% labelled | Both preprints, not the journal text | Other route to fewer labels. No retrieval |
| Löfgren, Lenas and Karsvall, HiC 2025 | Riksarkivet: tables without ruling lines from 1571; region segmentation "proved unstable" | Abstract | Shows that structure is a real problem there. A case that ruling-based methods cannot handle |
| [Lenas, Löfgren and Karsvall, ICDAR 2026](https://doi.org/10.1007/978-3-032-36023-6_26) | Riksarkivet: predicts transcription quality | Package inspected; paper not read in full | Quality of text, not of table structure |

No retrieval-based recognition of table structure was found in two searches. That does not show that none exists.

## Contribution

| | Status |
|---|---|
| Demonstrated | Nothing yet |
| Proposed | An experimental combination: automatic retrieval of references from a mixed collection, geometric alignment, evidence from the target image, robust consensus, and fallback based on confidence, evaluated on unfamiliar archival volumes |
| Not claimed | Consensus templates, template matching, form identification from lines, or a new learning algorithm |

Move an item to "Demonstrated" only with a link to a record in [docs/experiments/](../experiments/README.md).

Still to read: Nielson and Barrett in full, and "Form document identification using line structure based features".
