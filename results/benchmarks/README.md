# Benchmarks: All Experiments and Their Cost

| File | One row is |
|---|---|
| [experiments.csv](experiments.csv) | A numbered experiment and its outcome in a sentence, failures included, with the path of its record |
| [cloud-runs.csv](cloud-runs.csv) | A run on Modal or on the computer at home |

`where`, `jobs`, `processor` and `seconds` come from the answers of the jobs; empty where the job did not report it. `upper_cost_usd` is computed from time and list prices and errs upwards; empty for early runs, which had only the booking. `booked_usd` is what was set aside against the budget before the run, or what remained booked after it. **It is not what was paid.** How cost is kept: [cloud](../../docs/cloud.md).

The files behind the numbers are in `benchmark/`: frozen lists of pages and folds, and one JSON for each study. Methods side by side: [segmentation](../segmentation/methods.csv), [model comparison](../../docs/models/model-comparison.md), [methods in the literature](../../docs/research/methods-compared.md).

Exported by `publish benchmarks`.
