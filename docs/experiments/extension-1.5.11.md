# Exploratory Extension 1.5.11

**Status:** written on 2026-12-24, after speed and memory were measured with 25 steps and before any arm was trained or any judging cell of folds 0 and 1 was read. Hash: [0039](0039-learning-from-finnish-dates.md). Replaces the proposal in the [design](fine-tuning-design.md), which asked for $5.

**Question:** does `fin` read dates better after learning from a few thousand Finnish cells, better than the guide of [0037](0037-dates-written-by-the-calendar.md) already makes it, and does it carry over to Swedish cells?

## Arms

| Arm | What learns | Why |
|---|---|---|
| `published` | Nothing | The untouched reader, read by the same program |
| `whole` | All 558 million weights, rate 2e-5 | For TrOCR a published comparison found LoRA neither better than full fine-tuning nor much faster ([Huttner 2025](https://openaccess.thecvf.com/content/WACV2025W/VISIONDOCS/html/Huttner_Low-Rank_Adaptation_vs._Fine-Tuning_for_Handwritten_Text_Recognition_WACVW_2025_paper.html), abstract) |
| `decoder` | The decoder only, 254 million, rate 5e-5 | Cheapest. Answers whether the loss lies in seeing or in writing. The encoder stays the same for all other text |

These are the two strategies that the owner allowed. LoRA is left out: a new dependency for a method that the comparison above does not favour.

Shared: five epochs, batches of 16, AdamW, weight decay 0.01, warm-up over a tenth of the steps and then down in a straight line, gradients cut at 1, half precision (`bfloat16`), one seed. Cells are varied by small turns, slants, shifts and light. Rates come from common practice; **none is searched for**.

The target is the text **as annotated** (`15/11 82`), not a normalised date. Learning a date straight from the picture (formulation B in the programme) is not tried: it would hide what was read, and DARE's makers needed far more cells for it.

## Cells

| Part | Cells | Source groups |
|---|---|---|
| Learning: Finnish folds 2 and 3, annotated without `?` | 3,927 | 69 |
| Choosing the epoch: fold 4, whole dates, sample of 1.5.7 | 457 | 27 |
| **Judging, Finnish: folds 0 and 1**, whole dates, at most ten per page, evenly drawn. Never read before | 1,073 | 53 |
| **Judging, Swedish: DARE evaluation cells.** Read before, but no choice in this sprint uses them | 744 | 41 volumes |

No Swedish cell is learned from. The 31 reserve volumes of DARE stay unread, for the final reader. The epoch kept is the one with most whole dates right on fold 4, read without guide.

Every arm reads every judging cell twice: `plain`, and `guided` by the known order of the columns.

## Rules

1. **Gain:** guided and trained minus guided and `published`, share of whole dates right on Finnish folds 0 and 1: at least +5 points and the interval above 0. The same without guide is reported.
2. **Transfer:** the same difference on Swedish cells has an interval above −2 points. It is called a gain only if the interval lies above 0.
3. **Choice:** the arm that meets both. If both do, `whole` if it is more than 1 point better on Finnish cells, else `decoder`.
4. If none meets both, the guided published reader stays.
5. Reported without a rule: dates and years that no learning cell has, formats, day, month, year, digits, confidence, learning curves, cost.

Intervals as before: 10,000 draws of whole source groups or volumes. Forgetting of other text is Sprint 1.5.12 and may still reject an arm that passes here.

**Limit:** $2 booked for benchmark, training and reading together.
