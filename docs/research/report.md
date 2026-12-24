# From scanned registers to attributable fields

**How often does an extracted value match the transcription and belong to the intended person and variable? Which failures can a reviewer detect?** The first question can be measured for selected Finnish fields. The second has been studied through simulations and a Swedish demonstration. Neither establishes the reliability of a complete population register.

[Follow a Stockholm row](../person-records.md) · [Evidence audit](review.md) · [Experiment records](../experiments/README.md) · [Result tables](../../results/README.md)

## 1. Locate the entry before reading it

A missing vertical rule can shift several fields into the wrong variable. Can examples from other volumes restore the layout? On five development folds grouped by source, the fraction of pages passing the whole-column criterion varied sharply by form.

| Finnish migration records | Printed (855 pages) | Hand-drawn (397 pages) |
|---|---:|---:|
| Detected lines (M0+) | 8.77% | 11.08% |
| Retrieved annotated references (M2-5) | 50.18% | 0% |
| Learned separators and table partition (M6b-P4) | 62.22% | 40.30% |

[Method totals](../../results/segmentation/methods.csv) · [Partition study](../experiments/0021-table-division.md) · [Metric definitions](../evaluation.md)

Retrieval helped printed forms but failed the whole-page criterion on hand-drawn pages. The learned partition still uses reference evidence for table count. Its boundary F1 at 2% tolerance reached 0.9598 and 0.9251 respectively. A high average can coexist with many incomplete pages. The [model card](../models/cards/m6b-p4.md) records how earlier errors on these folds informed the design.

What happens when rows must also be found? With [annotated rows](../experiments/0025-cells-with-annotated-rows.md), the mean linked-cell rates were 81.9% and 75.8% respectively. With [automatic rows](../experiments/0026-automatic-rows.md) they fell to about 45% and 37% ([macro averages](../../results/segmentation/cells.csv)). A [neural row pilot](../experiments/0029-neural-rows.md) covered only one fold. Reliable row assignment across forms remains open.

## 2. Count the right digits in the wrong place

The [reader comparison](../experiments/0033-reading-dates.md) held the target set fixed at 4,063 Finnish date fields, including fragments, across 126 pages. The National Archives of Finland reader (`fin`) led the three readers on annotated crops. With supplied geometry it matched all digits in **64.1%** of fields. Literal text matched in 52.9%. Small stacked days and months were particularly difficult.

With automatic rows and columns the same reader matched the digits in **59.3%** of targets. Requiring the correct person and variable reduced this to **51.8%** (95% interval 45.0–57.2). Missing outputs count against the method. The [stored comparison](../../benchmark/reading-1.5.7.json) under `segmentation → fin → D` records 308 correct digit strings in the wrong place. An error in the column can turn one event into another even if the handwriting is perfectly legible.

These scores concern annotated targets. They do not measure false records per page or recovery of complete individuals. Later improvements on supplied cells cannot simply be added to 51.8%.

## 3. Constrain the date, then test what training changes

[Separating fields and removing lines](../experiments/0037-dates-written-by-the-calendar.md) gave little benefit. Restricting decoding to possible dates in the expected order helped. Would adapting the reader to Finnish dates preserve its Swedish performance?

| Whole dates matching labels on reused crops | Finnish, 1,073 | Swedish DARE, 744 |
|---|---:|---:|
| Published reader, free | 58.4% | 78.0% |
| Published reader, guided | 66.0% | 86.0% |
| Decoder fine-tuned, guided | 71.5% | 73.7% |
| All weights fine-tuned, guided | 80.2% | 58.1% |
| 25% fine-tuned full model and 75% published weights, guided | 78.4% | 86.4% |

[Mixture results](../../results/domain-adaptation/mixtures.csv) · [Training and rerun](../experiments/0039-learning-from-finnish-dates.md) · [Running text](../../results/domain-adaptation/running-text-by-mixture.csv)

The two training strategies used 3,927 Finnish date cells. Interpolation mitigated forgetting on these samples. The Finnish evaluation cells informed the choice of mixture. Its gain needs confirmation elsewhere.

![Performance across interpolation weights](../figures/blending.png)

**One subsequent comparison** used [1,775 DARE cells from 31 reserve volumes](../../results/domain-adaptation/new-swedish-dates.csv). The prespecified half-decoder mixture improved on the guided published reader by only 0.3 percentage points (95% volume interval −0.5 to 1.1). The earlier gain was unconfirmed. Descriptively, the quarter mixture of the full model added 1.5 points (0.3 to 2.6). Guidance alone added 8.8 (7.4 to 10.3), from 1,384 to 1,540 matches. See the [ordered comparisons](../experiments/0045-weights-on-the-way.md).

The reserve covers the same register type. Even here guided performance differed between births (77.3%) and deaths (95.6%). A new mixture of fields could change the average. The [crop audit](../experiments/0036-quality-of-date-cells.md) also found apparent clipping and label discrepancies. Its single visual reading cannot establish a ceiling.

## 4. Choose what to annotate and what to check

[Simulated annotation](../experiments/0042-which-cells-to-annotate.md) used existing Finnish labels. Random sets of 203 cells reached 66.4–68.3% against 58.4% before adaptation and 72.5% with 4,063 cells in that study. None of the tested selection rules consistently beat random sampling. The [learning curves](../../results/annotation-efficiency/sets.csv) reflect a fixed step budget, one training seed and an incomplete sweep. No annotator time was measured.

Selecting likely **errors** is a different task. At 10% review coverage on 744 DARE cells, adding a second reader found 55% of 104 errors versus 34% by confidence alone ([study](../experiments/0043-which-dates-to-check.md), [results](../../results/handwriting/date-errors-and-review.csv)). This is retrospective error capture. Agreement can conceal shared mistakes.

For [Finnish records](impact-review/results.md), prioritising missing values before confidence matched the more complex strategy at a 10% budget. Missing outputs are easy to flag. Misplaced values are harder. A practical trial should measure time per resolved field and audit a random sample outside the queue.

## 5. Decide what a Swedish record can support

The [Stockholm demonstration](../person-records.md) preserves a route back to the image. Finnish networks agreed poorly with the form-specific extractor on [cell locations](../experiments/0041-the-chain-on-a-swedish-ledger.md). Neither supplies independent truth. Of 60 selected birth strips, 44 of 46 assistant-read dates matched the guided reading. Two of 14 apparent blanks still received dates after filtering. A valid date can therefore merit review even when the score is high.

For [names](../experiments/0048-names-in-the-ward-ledger.md), 80 of 101 words matched an AI assistant on 36 fully read rows. Excluding 11 apparent blanks and 13 uncertain rows favours easier cases. [Finnish text](../experiments/0046-names-occupations-places.md) showed benefits from lists for some closed vocabularies, with no corresponding gain for names. [Text search](../experiments/0049-finding-the-same-word.md) outperformed image similarity in the reported comparisons.

Occupation coding adds a further decision. On Swedish strike records, five-digit HISCO agreement fell from 79.7% on clean titles to 76.4% at 10% **simulated** character corruption ([experiment](../experiments/0047-occupations-to-codes.md), [results](../../results/handwriting/occupation-codes-with-simulated-errors.csv)). A missing title or a plausible substitution is a different failure. No end-to-end Stockholm occupation accuracy follows.

The present use is source inspection and candidate generation. [Independent transcription](../experiments/swedish-validation-protocol-v1.md) is the next test of the ledger. The [Finnish column protocol](../experiments/protocol-v2.md) is a separate proposal awaiting authorisation. Its [development rehearsal](../experiments/0044-rehearsal-of-the-final-test.md) provides no final test result.
