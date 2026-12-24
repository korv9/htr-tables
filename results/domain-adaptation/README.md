# Domain Adaptation: a Reader Trained on Finnish Dates

`fin` was trained further on 3,927 Finnish dates, either its decoder or the whole network, and then mixed with the weights it came from (WiSE-FT). Records: [0039](../../docs/experiments/0039-learning-from-finnish-dates.md), [0040](../../docs/experiments/0040-what-the-reader-forgets.md), [0045](../../docs/experiments/0045-weights-on-the-way.md).

**The predefined claim failed:** half-way weights gave +0.3 points [−0.5, 1.1] on new Swedish volumes. Fully trained weights are much worse there than the untouched reader.

| File | One row is |
|---|---|
| [mixtures.csv](mixtures.csv) | A mixture on one set of cells: share of dates right |
| [new-swedish-dates.csv](new-swedish-dates.csv) | One of 1,775 cells of 31 volumes that nobody had read before: label, and 18 readings |
| [new-swedish-dates-confidence.csv](new-swedish-dates-confidence.csv) | The same cells: mean confidence of each reading |
| [running-text-by-mixture.csv](running-text-by-mixture.csv) | A mixture on 180 lines of Swedish text: per cent of letters and words wrong |
| [learning-curves.csv](learning-curves.csv) | An epoch of the two trainings. Epoch 0 is before training |
| [finnish-dates-by-parish.csv](finnish-dates-by-parish.csv) | A source group: cells, and how many dates each reader has right |

## Columns

`decoder_0.25_guided_raw` is the text by the reader with a quarter of the way to the trained decoder, allowed to write only possible dates; `plain` is without that guide, `published` untouched. `_right`: every part of the label is met. `chosen` marks the share picked on cells used before, by a rule frozen first. `rise` is the change against the published reader in points. In the learning curves `check_dates_right` comes from Finnish cells kept out of the training.

Labels and cell names: DARE, CC BY 4.0 ([credit](../README.md#credits)). Finnish results are counts only.

## Limits

One seed. Births and deaths of one Swedish collection. The 31 volumes are now used, and no volume of DARE is left for another confirmation. Weights are not shared.

Made by `tuning_study` and `blending`; exported by `publish domain-adaptation`.
