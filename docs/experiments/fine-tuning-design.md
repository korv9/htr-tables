# Design: fine-tuning a reader on dates

> Carried out in changed form as [extension 1.5.11](extension-1.5.11.md) and [1.5.12](extension-1.5.12.md) on 2026-12-24; results in [0039](0039-learning-from-finnish-dates.md) and [0040](0040-what-the-reader-forgets.md).

**Status:** proposal after [0035](0035-dates-across-datasets.md), 2026-12-24. **Nothing has been trained.** Needs the owner's approval, a budget and a frozen extension. Replaces stage 1 of the [earlier design](date-adaptation-design.md); its choice of what to annotate stays there as a later step.

## Proposal

| Question | Proposal | Ground |
|---|---|---|
| Model | `fin` | Best on both datasets, by a frozen rule |
| Learn from | Finnish folds 2 to 4: 5,983 cells, 96 source groups. In a second arm also the 1,290 development cells of DARE | The largest loss is Finnish (39% wrong); Swedish cells show whether a second country is needed |
| Amount | All cells first, then 100, 400 and 1,600 | **No learning curve exists yet.** `tablecell-htr` used 6,704 lines |
| Method | Full fine-tuning as the main arm, LoRA as rival | See below |
| Judged on | Finnish folds 0 and 1 (3,462 cells) and the 31 reserve volumes of DARE | Never read |

DARE is not short of labels: over a million training cells exist. **What is scarce is Swedish ledger cells read by people.** So the useful question is how few of those are needed after Finnish and DARE dates.

## Full fine-tuning or LoRA

- A comparison on handwriting found that LoRA neither beats full fine-tuning of TrOCR nor trains much faster ([Huttner, WACV workshops 2025](https://openaccess.thecvf.com/content/WACV2025W/VISIONDOCS/html/Huttner_Low-Rank_Adaptation_vs._Fine-Tuning_for_Handwritten_Text_Recognition_WACVW_2025_paper.html); abstract read, not the tables).
- For language models LoRA learns less and forgets less ([Biderman and others, 2024](https://arxiv.org/abs/2405.09673)). Whether that holds for readers of handwriting is not known here.
- A reader for date cells gets date cells only, so some forgetting is acceptable if the original stays in use for other text. That speaks for full fine-tuning. LoRA leaves a small file beside an unchanged model, which speaks for it in daily use.

One seed of each first. The better one by the rule below gets two more seeds. LoRA needs one new dependency (`peft`).

## Rules to freeze

1. **Gain:** at least +5 points of `date` on Finnish folds 0 and 1, interval above 0.
2. **Transfer:** on the DARE reserve, interval of the change above −2 points.
3. **Choice:** full fine-tuning unless LoRA is within 1 point and forgets less.

Smallest change that can be seen on 744 Swedish cells, from the spread in 0035 (80% power): about 4 points between readers as alike as `fin` and `lion`.

## Forgetting

| Measured on | Where | Note |
|---|---|---|
| Lines of `finnish-court-500`, by court (24), running text | Private Modal, CC BY 4.0 | `fin` may have trained on them. The *change* still counts, not the level |
| `ra-ood-lines`, 19 volumes | This computer only: no terms stated | Needs `fin` here, 2.2 GB, which would bring the disk close to the limit of 6 GB free |

Same lines before and after; paired change in character error rate, drawn over courts or volumes. **Limit to freeze: the upper end of the interval at most +1.0 point.** Also report lines with and without digits, since a reader of dates may start to see digits everywhere.

## Annotation efficiency

- Nested sets of whole pages: 0, 100, 400, 1,600 and all cells, three draws each.
- Report points gained at each size, and the smallest size with 80% of the full gain, with intervals over source groups.
- Count pages as well as cells. **No time of a person has been measured, so no saving may be claimed.**

## Cost

Calculated from reading speed; training speed is not measured. About $0.50 for one training of all cells, five epochs.

| Part | Trainings | Calculated | Booked, doubled |
|---|---:|---:|---:|
| Speed and memory | – | $0.10 | $0.20 |
| Full and LoRA, one seed each, then two more of one | 4 | $2.00 | $4.00 |
| Reading before and after | – | $0.40 | $0.80 |
| **Main question** | 4 | **$2.50** | **$5.00** |
| Learning curve: 3 sizes, 3 draws, half the updates | 9 | $2.25 | $4.50 |
| The arm with DARE cells, one seed | 1 | $0.60 | $1.20 |

$11.42 of the budget is left. Everything together would book $10.70, so the curve should wait until rule 1 is met. The limit of $2 per experiment must be raised for this sprint.

## What it can give Riksarkivet

Knowledge, not a product: whether a few thousand open Finnish cells improve reading of Swedish date columns; how many Swedish cells are then needed; what a specialised reader costs in general reading. **Rotemansarkivet remains untested** until cells of the ledger have been read by people ([protocol](swedish-validation-protocol-v1.md)).
