# Exploratory Extension 1.5.10.3

**Status:** written on 2026-12-24, before groups were compared with anything known about evaluation cells. Hash: [0038](0038-groups-of-alike-cells.md). Nothing is trained but the grouping itself.

**Question:** do groups of alike cells, made without labels, catch anything of use beyond book and paper?

| Part | Fixed as |
|---|---|
| Groups from | Development cells: 1,290 of DARE, 1,879 Finnish (fold 4) |
| Judged on | Evaluation cells of other volumes and source groups: 744 of DARE, 4,016 Finnish (folds 2 and 3) |
| Features | `look`: ten simple measures and sizes. `profile`: ink by column and row. `fin`, `lion`: mean of the encoder's output on the cut that the reader gets, 256 random projections. The first two know the form of DARE and are used there only |
| Grouping | Standardised, 20 main directions, K-means with 12 groups, five seeds. HDBSCAN (at least 20 cells) to see whether there are dense groups at all |
| Beside | Random groups; groups by simple rules (place of the printed rule, writing above, stroke, blank); for Finnish cells printed or drawn table |

**Rules.** Each use is judged by itself.

1. **Kind of form:** adjusted mutual information with the form in new volumes is at least 0.5 and above that of the simple rules.
2. **Stable:** adjusted Rand index at least 0.6 between groups from two random halves of the development cells.
3. **Review:** group and confidence together find wrong answers of `fin` better than confidence alone; the interval of the gain in AUROC, over whole volumes, lies above 0.
4. **Odd cells:** the 5% that stand most alone hold at least five times their share of blank and shifted cells.

A set of features is **of use** if rule 2 holds and one of the others. If none is: document and end. Ten sets are compared, so one rule may hold by chance. Nothing here can show that groups follow a hand, since writers are not labelled.

UMAP is left out: it would only draw pictures and needs a new dependency. Main directions are drawn instead.
