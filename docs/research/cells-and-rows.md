# Rows, Cells and What Errors Do Downstream

Read for Sprint 1.5.5 on 2026-12-23. "Extract" means that only the abstract or a search extract was read; such rows support a direction, not a number.

## Short answer

1. Rows are the harder half in registers written by hand, since they follow entries and not lines. Several groups say so, and the Finnish annotation rules say it outright.
2. The usual ways to make cells are: cross rows with columns; split into a fine grid and merge; or predict cells and join them. **Crossing rows and columns fits this material**, because every annotated table here is a full grid without merged cells.
3. A score that asks for exact row and column numbers punishes one shift for every cell after it. GriTS avoids that. Both are needed here: GriTS tells how alike two grids are, exact numbers tell where a value would be stored.
4. No source was found that measures how wrong cell crops spread into linked population data. That is a gap in this reading, not a claim that nobody has done it.

## Sources

| Source | What it gives | Read | Use here |
|---|---|---|---|
| [Vesalainen et al., 2025](https://doi.org/10.5334/johd.345) and its [code](https://github.com/TurkuNLP/htr-table-pipeline) | The study behind the data. Cells are detected, their borders clustered into rows and columns with DBSCAN, and crossed. Row F1 97.5% preprinted, 93.6% hand-drawn, on their test pages and by their matching | Relevant sections and code | Reference for method and error kinds. Their numbers cannot be set beside ours: other pages, other matching |
| – cell types | Four classes on 46 images and 16,000 cells: single line F1 92%, several lines 69%, empty 88% | Same | Empty cells and ditto marks need their own class before reading |
| – reading | TrOCR, character error rate 0.19 on 2,277 cells; exact match 49.9% | Same | **Even a perfect crop is read exactly right only about half the time there** |
| Annotation guidelines of the data | Rows follow persons; the row line is moved so that text is not cut; empty ends are not divided | Whole | Explains most of what is found about rows below |
| [Clinchant et al., 2018](https://arxiv.org/abs/1906.11901) | Register books: row separators are not used consistently, so rows are the main problem | Extract | Rows treated apart from columns |
| [Petitpierre, Kramer and Rappo, IJDAR 2023](https://infoscience.epfl.ch/record/301381) | Lausanne censuses: columns by segmentation, rows implied by the places of text; over 98% of columns but 88% of rows found | Extract | Basis for R2 |
| [Boillet et al., 2024](https://arxiv.org/abs/2404.18706) | French censuses: one model reads the whole page and groups persons into households, without cutting out columns | Extract | An alternative without cells, where all pages share one template |
| [Table Transformer, PubTables-1M](https://arxiv.org/abs/2110.00061) | Rows, columns and cells as detected objects, on scientific articles | Extract | Needs training on other material. Not tried |
| [GriTS](https://arxiv.org/abs/2203.12555) | Similarity of grids through the most similar rows and columns; compared with adjacency relations and TEDS | Relevant sections | Implemented from the description for cell location |
| [TEDS](https://arxiv.org/abs/1911.10683), [TEDS-IOU](https://arxiv.org/abs/2208.00385) | Edit distance between tables as HTML trees | Extract | Built for merged cells and headings, which are absent here |
| [Metrics against people, 2026](https://arxiv.org/abs/2603.18652) | GriTS and TEDS agree about equally with human judgement, near 0.7 | Extract | No single score is enough |
| Adjacency relations (ICDAR 2013 onwards) | Counts right neighbours | Through GriTS | A shifted grid scores nearly perfect. Hides the error that matters most here |
| [Split and merge, SEM](https://arxiv.org/abs/2107.05214) | Predict separators, then merge pieces | Extract | M6b already does the split. Nothing to merge |
| [GraphTSR](https://arxiv.org/abs/1908.04729) | Relations between text pieces as a graph | Extract | Needs text boxes first |
| [Uncertainty by test-time augmentation](https://arxiv.org/abs/2407.01731) | Cells that change between versions of an image are doubtful | Extract | Would need the network again. Agreement between methods is used instead |
| [Conformal cell selection](https://arxiv.org/abs/2507.02009) | Accept cells up to a chosen risk, review the rest | Extract | Idea of thresholds by accuracy. No guarantee is claimed here, since pages in one book are not exchangeable |
| [Noisy text and entities, survey](https://arxiv.org/abs/2109.11406) | Errors in segmentation and reading harm entity recognition | Extract | Direction only |

## What can be reused

Clones, read only: `htrflow` `ad686f5`, `htrflow-batch` `8903519`, `workbench` `36ce76c`, `rask` `57f1dbf`.

| Part | Has | Lacks for tables |
|---|---|---|
| HTRflow | Nested regions with free annotations, steps from YAML, crops of leaf regions, export to JSON, PAGE, ALTO and text | A table step; rows and columns in PAGE and ALTO; registration of outside steps |
| htrflow-batch | Runs pipelines over many volumes | A way to run our export. JSON is the only output that keeps row and column |
| Workbench | Polygons in page pixels, published labels | A contract for tables was not found |
| Rask | Runs, transactions and Lance tables | A cell table. The workspace holds an own proposal, and `cell_export.records` follows its names |
| [htr-table-pipeline](https://github.com/TurkuNLP/htr-table-pipeline) | Demonstration that joins cells into a grid; row score by greedy IoU | A maintained library. Nothing was copied |

Details of the HTRflow side: [docs/htrflow-cells.md](../htrflow-cells.md).
