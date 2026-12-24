# Finding Rows with a Network

Read for Sprint 1.5.6 on 2026-12-24. "Extract" means a search extract or abstract only. Earlier reading on rows: [cells-and-rows.md](cells-and-rows.md); on networks for separators: [neural-separators.md](neural-separators.md).

## Sources

| Source | What it says | Read | Use here |
|---|---|---|---|
| [Vesalainen et al., 2025](https://arxiv.org/abs/2506.07960) | The study behind the data. Rows found by an instance network for lines and by clustering of cell borders. Row F1 97.5% preprinted, 93.6% hand-drawn on their test pages, by their matching | Relevant sections | Networks find rows in this very material |
| [Clinchant et al., 2018](https://arxiv.org/abs/1906.11901) | Registers without row lines: each text line is tagged as beginning, inside or end of a cell, by a CRF or a graph network. Drawn separators are used unevenly | Extract | Rows are a matter of writing, not of rulings |
| [ARU-Net](https://arxiv.org/abs/1802.03345) | U-Net for baselines of text, with separators as an extra map | Extract | Baselines and separators from one network |
| [Liebl and Burghardt, 2020](https://arxiv.org/abs/2004.07317) | Networks for newspapers, with a class for horizontal separators | Extract | Pixel maps work for thin lines |
| [Transkribus table models](https://website-beta.transkribus.org/table-models) | Two networks side by side, one for row and one for column separators, joined to a grid | Extract, maker's text | The same split as here |
| [Westermann and Dahl, 2022](https://www.aeaweb.org/conference/2022/preliminary/paper/A6BT8T6N) | Nordic records: one wrong row spreads to many cells | Extract | As measured in [0027](../experiments/0027-what-one-error-costs.md) |

Separate row networks, and grids from crossed separators, are therefore **known methods**. Nothing here is claimed as new.

## What could be done

| Way | For | Against | Verdict |
|---|---|---|---|
| **Learn the annotated row line on single, turned tables** | Same code as M6b. Table outline is known from M6b. Rows get 27 to 31 pixels each instead of about 17 on a whole page | One more network | **Pilot, as R4** |
| Turn the whole page and use M6b as it is | No new code | Two tables side by side have different rows; their lines would cross in one map | No |
| Start from the weights of the column network | Free | Column lines are ink; row borders mostly are not | **Second start in the pilot** |
| One network for rows and columns | Shared features, one pass | New columns too, so nothing can be told apart | Later, if R4 works |
| Join rulings and text by rules | No training | This is R1 to R3 | Done in 1.5.5 |
| Baselines of text, then grouping | Matches how rows are meant | No annotated baselines | No |
| Instance masks per row | Direct | Rows are thin, touch and number up to 46 | No |

## Rows and columns do not look alike

Measured on annotated training tables ([row audit](../datasets/finnish-migration-cells.md#rows-measured-for-a-network)):

- A column line is ink. The annotated row line lies about 0.27 rows below the ruling, in the light gap under the writing.
- A table has about 9 columns and 27 rows.
- Rows have a rhythm: most heights lie close to the median of the table. Columns have none.

So the network must learn where writing ends, not where ink runs. That was seen in training as well: nine tables were known by heart after 160 steps, eight pages of columns after 80 ([0029](../experiments/0029-neural-rows.md)).
