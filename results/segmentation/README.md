# Segmentation: Columns, Tables, Rows and Cells

How well each method finds the structure of 1,252 pages of Finnish migration records (855 printed, 397 hand-drawn). Every page was scored by a model or setting that had not seen its volume: five folds, by source group. Records: [0001](../../docs/experiments/0001-m0.md) to [0031](../../docs/experiments/0031-audit-of-cell-scores.md). What M0 to M6b-P4 are: [models](../../docs/models/README.md).

| File | One row is |
|---|---|
| [methods.csv](methods.csv) | A method on one material: 15 methods, averages over pages |
| [pages-by-method.csv](pages-by-method.csv) | A page, with the scores of seven methods |
| [cells.csv](cells.csv) | A total: cells found and right when rows and columns are crossed |
| [neural-rows.csv](neural-rows.csv) | A total: the pilot of a network for rows, one fold |
| [errors.csv](errors.csv) | A total: categories of failure, what one error costs, division into tables |
| [learning-curves.csv](learning-curves.csv) | One epoch of one training |

## Columns

| Column | Meaning |
|---|---|
| `page`, `fold`, `source_group` | As in the public benchmark. No coordinates: they are derived from images that may not be shared |
| `<method>_F1` | F1 of column boundaries within 2% of the page width |
| `<method>_whole` | Number of tables and every column boundary right |
| `<method>_tables` | Tables found |
| `missing_boundaries`, `extra_boundaries` | Summed over all pages |
| `finds`, `encoder`, `settings` | What a training was for, how the encoder began, and with what |
| `job` | Number within its run. In `folds`, one job for each fold |
| `check_line_F1` | F1 of lines on check pages from the training folds, every second epoch |

Definitions, frozen before the first run: [evaluation](../../docs/evaluation.md), [cells](../../docs/cell-evaluation.md).

## Limits

- Training pages in cross-validation. The sealed test pages have not been opened.
- One collection, one seed for the networks.
- M6b-P4 is not shown to beat M6b-P3 ([ADR 0020](../../docs/adr/0020-divide-by-whole-hypotheses.md)).
- `errors.csv` holds simulated errors beside observed ones; the levels say which.

Pictures, drawn or allowed: [figures](../../docs/figures/README.md). Exported by `publish segmentation` from `runs/1.2` to `runs/1.5.4` and `benchmark/results-*.json`.
