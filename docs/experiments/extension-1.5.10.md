# Exploratory Extension 1.5.10

**Status:** written and hashed on 2026-12-24, after the cuts were compared on development volumes and before any reader saw an evaluation cell of DARE. Hashes: [0035](0035-dates-across-datasets.md#record).

Protocol v1 and the earlier extensions are unchanged. The test split stays sealed. Nothing is trained.

## A. Material

| Part | Unit | Cells | Groups | Use |
|---|---|---:|---:|---|
| DARE, development | volume | 1,290 | 24 with dates, of 26 | Rules for normalising, cuts. 355 cells, at most 20 a volume, were read |
| **DARE, evaluation** | volume | 744 | 41, weighing as 32 | Read once with the frozen cuts |
| DARE, reserve | volume | not fetched or not listed | 31 | Neither read nor looked at. For judging a trained reader |
| **Finnish, folds 2 and 3** | source group | cells with a whole date | 69 | Answers of [0033](0033-reading-dates.md), scored again. **Not new evidence** |
| Finnish, folds 0 and 1 | source group | 3,462 | 53 | Not read. Kept as before |
| ARDIS | volume | up to 50 a decade | | Years only, on this computer only |
| Riksarkivet's out-of-domain lines | volume | 6,358 | 19 | Not read. Kept as a check of forgetting |

The role of every volume of DARE is in `benchmark/dates-volumes-v1.json`. Development volumes are those that were here, and partly looked at, before the sprint. The others got their role from a hash of their name. The evaluation cells come from 100 pieces at even steps through the archive and are the first person on each page. No cell is left out, blank pictures and doubtful labels included. **The datasets are never pooled.**

**Known limits before the run.** DARE's evaluation part has no ditto marks and covers forms of 1918 to 1920 only. Whether `fin`, `lion` or `ctc` were trained on these volumes or on Finnish pages like ours is not stated by their makers; `fin` and `ctc` used Finnish and Swedish archives. `ctc` was trained with DIDA, by the makers of ARDIS.

## B. Measures

| Name | Meaning |
|---|---|
| **`date`** | **Main.** Every written part is right after normalising; year as two digits |
| `loose` | The same, where a month word may be off by one letter, or two if longer than four |
| `day`, `month`, `year` | Each part alone, where it is written |
| `exact` | Raw text right, but for case, spacing and separators |
| Character and digit error rate | Raw text, edits summed over all cells |
| `impossible` | A whole date came out that no calendar has |
| Calibration | Ten bins, expected calibration error, AUROC, share accepted at 95% right |

**Raw and normalised are apart.** `date_norm.py` gets the text and the printed order of the columns (date of birth: year, day/month; date of death: month, day). That is knowledge of the form, so results on DARE are **adapted to the source**.

**DARE's labels are dates, not transcriptions.** Raw measures there compare with the nearest of the ways in which the label can be written, and so flatter the reader.

## C. Cuts

Finnish cells as in [extension 1.5.7](extension-1.5.7.md). For DARE six cuts were compared (`benchmark/dates-development-v1.json`); the highest `date` was taken: **the lower three quarters of the cell, stretched to the input of the reader**, for all three. Its gain over the whole cell is certain for `ctc` only.

## D. Rules

1. **Better reader:** the paired interval of `date` lies above 0, on each dataset by itself.
2. **A reader generalises to Swedish dates** if Swedish minus Finnish `date` has an interval above −10 points. The two are different tasks, so this is a rough check and no measure of language.
3. **Model to fine-tune:** the better reader on Swedish cells if rule 1 decides. Otherwise the better one on Finnish cells.
4. **Room for training:** 72 cells, 48 that the best reader got wrong and 24 that it got right, are drawn by hash and shown mixed, without label or answer. The assistant writes what it sees. Room is the share of wrong cells whose label it could read, times the error rate. Training is worth proposing at 10 points or more. One reader, not an expert.
5. **Visual or language:** wrong digits, lost digits and added digits are called visual. Wrong month words, letters for digits and right digits that were not understood are called language or form. The names describe the output. They do not prove a cause.
6. **Picture quality:** contrast, sharpness, share of ink, brightness of paper and writing in the top quarter, all from the picture alone. Thirds of the cells are compared; a factor matters if the interval of best minus worst third lies above 0. Five factors for three readers are 15 comparisons, so one or so may look real by chance.
7. **Handwriting** has no labels. Only the spread between volumes is reported, against the spread expected if all volumes were alike.
8. **Period** cannot be studied in DARE. ARDIS is given by decade.

Intervals: 95%, 10,000 draws of whole volumes or source groups.

## E. Pictures

Public examples come from evaluation cells of DARE only, with credit. For each kind of writing: the first two by hash where all readers are right, where they disagree, and where all are wrong. Finnish and ARDIS pictures stay in a local gallery.

## F. `tablecell-htr`

Judged by its card, not run. Its weights are not among those approved.
