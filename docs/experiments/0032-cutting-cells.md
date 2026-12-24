# Experiment 0032: how should a cell be cut before it is read?

**Label:** `development`, fold 4 only. Used to choose, so the numbers are not evidence of quality. Run 2026-12-24 on Modal (L4), [Sprint 1.5.7](../sprints/tables/1.5.7-handwriting-recognition.md). Modules: `crops`, `readers`, `reading`, `reading_study`. Numbers: `benchmark/reading-development-v1.json`.

## Short answer

**What HTRflow does already, white outside the polygon and no margin, is as good as anything for the two TrOCR readers. Bigger margins harm: they bring in the neighbours.** The small CTC reader gains from 10% above and below.

## Material

467 cells: at most eight from each of the 60 transcribed pages of fold 4, 27 source groups. A: annotated cell (`oracle`). D: cell by M6b-P4 and R3. Share of cells with all digits right:

| Cut | `fin` A / D | `lion` A / D | `ctc` A / D |
|---|---|---|---|
| **White outside the polygon, no margin (HTRflow)** | **.595 / .574** | **.469 / .435** | .227 / .253 |
| Upright box | .591 / .565 | .463 / .437 | .236 / .259 |
| Box, 10% of the height above and below | .587 / .572 | .452 / .439 | **.255 / .257** |
| Box, 20% | .555 / – | .403 / .413 | .206 / .214 |
| Box, 30% | .493 / – | .334 / .349 | .173 / .167 |
| Margin only where ink crosses the edge | .587 / .570 | .465 / .439 | .231 / .244 |

A dash was not run. Chosen in bold.

| Another change, on A | `fin` | `lion` | `ctc` |
|---|---|---|---|
| Polygon with 10% margin | .589 | .463 | – |
| 10% also at the sides | – | .424 | .210 |
| Straightened | – | .456 | – |
| Half the resolution | .580 | .430 | – |
| 48 pixels high | – | .418 | .223 |
| Not stretched to the input shape | .535 | **.285** | – |
| Grey | – | .456 | .261 |
| Contrast evened out | – | .445 | .261 |
| Paper removed | .572 | .418 | .263 |
| Four beams | – | .469 to .486, twice the time | – |
| Input of 1,536 pixels as published | – | – | .266, four times the time |

## Observations

- **Margins harm from 20% on,** on automatic cells too, where they might have saved cut writing. `lion` loses 13 points at 30%. Rows are tight: a wider crop holds parts of the dates above and below.
- **The shape the reader was trained with matters most.** Both TrOCR models stretch every picture to 192 × 1,024. Keeping the proportions costs `lion` 18 points and `fin` 6.
- Cleaning the picture (grey, contrast, paper) gave nothing to the TrOCR readers.
- Differences below about 3 points cannot be told from noise here.

This corrects a worry in [htrflow-cells.md](../htrflow-cells.md) and an idea in 0026 and 0029, that crops for reading need a margin. More of the cell inside the crop does not mean more dates read right.

## Rule and choice

The rule stands in [extension 1.5.7](extension-1.5.7.md#c-readers-and-recipes). It was written with these numbers in view. Four beams for `lion` gave +1.7 points [0.3, 3.5] and cost too much time by the rule.

## Limits

- 467 of 1,920 development cells, to save money. One fold, 27 groups.
- One change at a time; combinations were not tried, except those listed.
- The largest margins were compared for these three readers without training. A reader trained on wide crops may learn to ignore neighbours.

## Speed and price, measured on 783 cells

| | Load s | Preparing ms per cell | L4: cells per s, batch 16 / 64 / 128 | GPU memory at 64 | T4: cells per s at 64 |
|---|---:|---:|---|---:|---:|
| `fin` | 4.6 | 4.9 | 36.5 / 46.6 / 45.9 | 5.3 GB | 28.9 |
| `lion` | 12.7 | 5.2 | 35.0 / 42.8 / 43.4 | 4.6 GB | 27.8 |
| `ctc`, 320 pixels | 1.0 | 0.3 | 210 / 221 / 217 | 2.3 GB | 115 |
| `ctc`, 1,536 pixels | 5.5 | 0.6 | 39.9 / 48.4 / 48.5 | 9.5 GB | 25.9 |

Cutting takes 4.7 ms per cell. **L4 and a batch of 64** give most cells per dollar: $0.0064 per 1,000 cells for `fin` against $0.0081 on T4. A10 was not measured. Weights of all three on the private volume: about 4.4 GB; readings: a few MB. Numbers: `benchmark/reading-cost-1.5.7.json`.
