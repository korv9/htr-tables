# Prior findings

Findings of the owner's earlier project on years and the Swedish ledger are elsewhere: [previous research](previous-research.md).

**Everything here is exploratory.** It comes from Sprint 0.2 and a planning probe, run on 2026-12-22 outside this repository, before any protocol was frozen and with uncommitted scripts. These are not benchmark results. Use them to choose what to test, not as evidence that a method works.

Unless stated, the data is the training split of the [Finnish migration records](../datasets/finnish-migration.md). "F1" is agreement of column boundaries. The sampling proxy copied columns from the nearest selected training page to the official development pages; no detector was trained.

## Planning probe: retrieval against direct lines

642 training pages; thresholds from the other half of the parishes; references only from other parishes; boundaries within 1% of page width.

| | Printed, known form (445 pages) | Hand-drawn (190 pages) |
|---|---:|---:|
| Direct lines: F1 | 0.825 | 0.834 |
| Direct lines: precision / recall | 0.76 / 0.92 | 0.84 / 0.87 |
| Direct lines: right number of boundaries | 2% | 10% |
| Nearest reference, automatic box: F1 | 0.843 | 0.531 |
| Nearest reference: right number of boundaries | 58% | 13% |
| Nearest reference, **oracle** outer edges: F1 | 0.962 | 0.661 |

1. **Retrieval alone was about as good as direct lines on printed forms, and much worse on hand-drawn ones.**
2. **Localisation was the bottleneck.** The automatic box was about 4 to 5% of page width too wide on each side of printed pages.
3. **F1 and counts tell different stories.** Direct lines had good F1 and almost never the right number of boundaries, because they add false lines. Report both.
4. Alignment changed little: F1 0.835 without and 0.843 with it on printed pages. The oracle row uses a plain copy, where alignment did not help.
5. Pages far from any reference did worse: F1 fell from 0.95 in the closest quarter to 0.66 in the farthest. Direct lines fell too, from 0.88 to 0.75, so distance partly measures difficulty.

## Sprint 0.2

| Finding | Evidence | Consequence |
|---|---|---|
| Printed forms recur | 835 pages with one catalogued form, 37 forms, five largest 66% | Retrieval is plausible |
| Column profiles find the form | Nearest page from another parish had the same form in 80% of cases; thumbnails 23%, always guessing the commonest form 17% | Start with column profiles. This space was picked after seeing the results |
| Clusters are unstable | Agreement between seeds (ARI) about 0.5 to 0.6; silhouettes below 0.2 | Search neighbours; do not build on clusters |
| Hand-drawn layouts barely repeat | Similarity within one book 0.24, against 0.67 for printed | Report separately; expect fallback |
| Known form **and** known box (**oracle**) | F1 0.90 within 2% of table width; 29% of pages still had another column pattern | A template must be able to lose to the page |
| **Negative:** cost cannot be predicted well | Rank correlation −0.03 from counted lines; 0.45 when learnt from 125 pages | No cost term in selection |
| **Negative:** core-set sampling | Worse than random at 63 and 125 pages in both feature spaces (proxy, no detector) | Do not use |
| **Mostly negative:** representative sampling | TypiClust +0.09 to +0.10 at 13 pages, +0.03 to +0.04 at 63, none at 125 (same proxy) | Secondary, optional study |
| Splits share books | 118 of 192 test pages and 110 of 188 development pages share a book, or a second scan of one, with training | See the protocol |
| Riksarkivet already has | Diversity and uncertainty sampling in its Workbench; quality prediction; published work on tables without rulings. HTRflow has no table step | Do not rebuild these |
| Novelty is uncertain | Each component has a precedent; see [related work](related-work.md) | Claim the combination and the evaluation only |

Not established by any of this: that a full method beats the baseline, that annotation time is saved, or that results carry over to Swedish material.
