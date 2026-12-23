# Experiment 0011: does the system know when it is wrong?

**Label:** `exploratory`. Development data, protocol v1 with [extension 1.5](extension-1.5.md). Run 2026-12-23. Follows [0010](0010-m3-router.md).

## Question

Can the answer of M3 be judged without its annotation, so that people look at the right pages first? This is another question than which method to choose, with models of its own. The choice never changes here.

## Short answer

1. **Severe failures are found well.** Reviewing the 10% of pages with the lowest expected F1 finds 66% of them. Random review finds 10%.
2. **Wrong structures are not.** 64% of all pages have some structural error, so 10% review can find at most 16% of them; it finds 15.7%. No ranking changes that.
3. **High expected quality is not a promise.** In the most confident quarter no page fails severely, but 28% still have a wrong structure.
4. **Unknown forms are noticed by the similarity score, not by expected quality.**

## Predicting quality

M3 on all 1,252 pages: 7.5% severe failures (F1 below 0.5), 22.5% below 0.8, 63.7% with a wrong structure.

| Linear models, out of fold | All | Printed | Hand-drawn |
|---|---:|---:|---:|
| Expected F1: correlation / rank correlation | 0.75 / 0.69 | 0.69 / 0.59 | 0.78 / 0.73 |
| – root mean square error, against always the mean | 0.128 / 0.193 | 0.122 / 0.166 | 0.139 / 0.222 |
| Severe failure: AUROC | 0.90 [0.87, 0.94] | 0.89 [0.82, 0.94] | 0.91 [0.85, 0.95] |
| – PR AUC, against its share of pages | 0.56 / 0.08 | 0.44 / 0.05 | 0.66 / 0.13 |
| – Brier, against always the share | 0.045 / 0.069 | 0.035 / 0.046 | 0.068 / 0.116 |
| Structure right: AUROC | 0.85 [0.83, 0.88] | 0.81 [0.76, 0.85] | 0.75 [0.69, 0.82] |
| – Brier, against always the share | 0.147 / 0.231 | 0.173 / 0.250 | 0.091 / 0.099 |
| Calibration error, severe / structure | 0.015 / 0.021 | 0.014 / 0.033 | 0.032 / 0.018 |

Forests give nearly the same: AUROC 0.91 for severe failure and 0.86 for structure, with somewhat worse calibration (0.033 and 0.030). The linear models stay the main ones, as decided beforehand.

![Calibration](../figures/m3_calibration.png)

**Two quality models or one difference?** For choosing, no difference ([0010](0010-m3-router.md#families-compared)). Expected quality is useful for review. The preference of the router is not: a small preference finds severe failures no better than chance (AUROC 0.55). **How sure M3 is of its choice says little about whether the answer is good,** because both answers can be bad.

## Order of review

Share of the errors found among the pages reviewed first. Random review finds the budget itself.

| Pages reviewed | Severe failures: expected F1 | – low score alone | – disagreement alone | F1 below 0.8 | Wrong structure | Severe failures left among the unreviewed |
|---:|---:|---:|---:|---:|---:|---:|
| 5% | 45% | 33% | 28% | 22% | 8% | 4.4% |
| **10%** | **66%** | 51% | 55% | 41% | 16% | 2.8% |
| 20% | 83% | 72% | 82% | 63% | 30% | 1.6% |
| 30% | 87% | 81% | 90% | 78% | 44% | 1.4% |
| 50% | 95% | 90% | 96% | 90% | 68% | 0.8% |

- Random review of 10% found between 4% and 16% of the severe failures in 95% of 1,000 draws.
- At 10%, half of the pages reviewed are severe failures; the other half (50%) are false alarms for that purpose, but all have some structural error.
- By material at 10%: 63% on printed, 55% on hand-drawn pages.
- The model beats a single signal up to a budget of 10%. From 20%, plain disagreement between M0+ and M2-5 does as well. These differences have no interval of their own.
- Quality without the reviewed pages: the best-ranked half has F1 0.960 and 59% right structures, against 0.867 and 36% for all.

![Review](../figures/m3_review.png)

**What this is:** *detection* of poor pages and an *order* of review. The automatic answer is the same with or without it. *Correction* was not tested, and nothing is known about *time saved*: a structure that is nearly right may take as long to check as one that is wrong.

## Unknown forms

AUROC, with intervals that resample whole forms. The catalogue makes the conditions; no method is told.

| Signal | Form naturally absent | Known form taken out of the index | Known form, poorly placed |
|---|---:|---:|---:|
| **Low mean score of five** | **0.93 [0.90, 0.96]** | **0.77 [0.67, 0.85]** | 0.85 [0.76, 0.90] |
| High residual | 0.89 [0.85, 0.93] | 0.74 [0.64, 0.83] | 0.78 [0.70, 0.84] |
| Entropy of the vote | 0.80 [0.70, 0.89] | 0.72 [0.50, 0.87] | 0.67 [0.57, 0.77] |
| M0+ and M2-5 disagree | 0.81 [0.76, 0.87] | 0.63 [0.55, 0.73] | 0.86 [0.75, 0.94] |
| Low expected F1 | 0.81 [0.74, 0.88] | 0.71 [0.63, 0.78] | 0.86 [0.77, 0.92] |
| Chance of severe failure | 0.78 [0.70, 0.86] | 0.70 [0.59, 0.79] | 0.84 [0.72, 0.92] |
| Pages with the condition | 92 of 835 | 743 of 1,486 | 91 of 743 |

- **0.93 holds under grouping.** By source group the interval is [0.90, 0.96]; by outer fold the value is 0.84, 0.91, 0.95, 0.96 and 0.95. It rests on 23 forms in only **17 source groups**.
- **Prevalence matters.** Unknown forms are 11% here. Finding 80% of their pages flags 146 pages, of which 74 are unknown: every second alarm is false. For 90%: 172 flagged, 83 unknown.
- Those alarms touch 20 and 22 of the 23 unknown forms.
- **Hand-drawn pages set off the same alarm:** 380 of 397 at the first level. The score says "no reference fits", not "new printed form". Somebody must still tell the two apart.
- **Related forms are harder.** When a known form is taken out, similar forms remain and the score stays higher.
- Expected quality and similarity answer different questions. An unknown page can be read well from its lines, and then it is no quality problem.

![Unknown forms](../figures/m3_unknown_forms.png)

### Does M3 fall back when a form is missing?

743 pages, form taken out of the index:

| | F1 |
|---|---:|
| M0+ | 0.828 |
| M2-5 | 0.838 |
| **M3** | **0.876** |
| Best choice per page (`oracle`) | 0.909 |
| M3 with the form in place | 0.916 |

M3 sends 58% to M2-5, against 88% with the form in place. M3 minus M0+ is +0.048 [0.034, 0.062]: related forms still help. On the 92 naturally absent pages 3% go to M2-5 and F1 is 0.808 against 0.811 for M0+.

### Use for choosing what to annotate

Plausible, not tested. A list of pages with low scores would contain most unknown forms, mixed with hand-drawn pages and poor images. Whether annotating them improves results more than annotating random pages is the experiment protocol v1 section 7 foresees. Nothing was built for Workbench, Rask or any other system.

## What this does not show

- The limit 0.5 for a severe failure is a choice made before the run, not a user's need.
- 94 severe failures; 41 on printed pages. The intervals are correspondingly wide.
- Quality models learnt from the choices of M3. Another router or index needs new models.
- No person took part.

Record, commands and frozen hashes: [0010](0010-m3-router.md#record).
