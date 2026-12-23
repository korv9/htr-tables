# Exploratory Extension 1.5

**Status:** plan written and hashed on 2026-12-23, before any router was scored on any page. Its hash, with those of the code and settings, is in the ignored `runs/1.5/frozen.txt` and in [0010](0010-m3-router.md#record).

This is **not** part of protocol v1. Protocol v1 and its hashes are unchanged. The extension records what Sprint 1.5 adds, that every addition was decided **after** the results of Sprint 1.4 were known, and which question each addition may answer. Nothing here is confirmatory: all pages are training pages that have shaped earlier choices. The test split stays sealed.

## What was decided when

| Decision | Known at that time | Consequence |
|---|---|---|
| M3 chooses between M0+ and **M2-5**, five equal votes | M2-5 had scored slightly better than the M2 selected under protocol v1, on these same pages | M2-5 is a fixed method informed by development results. The original M2 and its numbers stay as they are |
| Core inputs | Each had been judged alone on all five folds | Known exposure. Nested evaluation cannot undo it |
| Two quality models, cost weights, boundary oracle | Literature read for 1.5; no result of them | New questions, reported apart from the primary comparison |

## Candidates: 29 settings, budget 50

| Family | Settings | Idea |
|---|---:|---|
| M3a rule | 3 | A limit on the mean score of five, on the best score, or on the mean with an upper limit on the residual |
| M3b logistic | 8 | L2, which method wins. Plain or weighted by the size of the difference; one with a bonus of 0.1 for structure; one with 17 inputs |
| M3c ridge | 6 | F1 of M2-5 minus F1 of M0+; one with the bonus, one that asks for an expected gain of 0.02, one with 17 inputs |
| M3q two qualities | 2 | Expected F1 of each method by itself, each from its own inputs |
| M3d forest | 7 | The winner, the difference, or two qualities |
| M3e boosting | 3 | The difference; scikit-learn's histogram version |

Informal variants tried on real pages before this plan: **none**. The exact list is `configurations()` in `routing.py`. Limits and coefficients are fitted inside the training pages, so they are not extra settings.

With ridge and shared inputs, two quality models give exactly the same choice as one model of the difference, because ridge is linear in its target. The ridge version therefore uses separate inputs, and the forest version shared ones.

## How M3 is chosen

1. For outer fold *k*, every setting is scored on the four other folds with inner folds. The score is that of protocol 5.2: the average of printed and hand-drawn F1 at 2%.
2. The best rule is taken. A linear setting replaces it only if its inner score is at least 0.005 higher. A tree setting replaces that one only under the same condition.
3. The chosen router is fitted on the four folds and used once on fold *k*.

**M3 is the result of this procedure.** The best setting *within* each family, chosen the same way, is reported to compare families. Scores of single settings on outer folds are shown as ablations and choose nothing.

## Rows for training

A page of fold *j*, seen while *k* is held out, gets settings of M0+ and M1 chosen on the three folds other than *j* and *k*, and references from those three. This is stricter than reusing earlier out-of-fold answers, whose index held pages of fold *k*.

Accepted remains, all inside the training folds:

- While M1's setting is chosen, pages of fold *j* could be references for other pages.
- A training page's references may come from the inner fold on which a router is being tested.
- On fold *k* the index has four folds, while training pages had three.

None of them lets fold *k* influence what is used on fold *k*. Exposure that cannot be removed: the designs of M0+, M1, M2 and the input list.

## Judgement

| Question | Comparison | Rule |
|---|---|---|
| Primary, protocol v1 | M3 minus M0+, printed, F1 at 2% | The four outcomes of protocol 6 |
| Safety, protocol v1 | M3 minus M0+, hand-drawn | Lower one-sided 95% limit above −0.02 |
| Is choosing better than always M2-5? | M3 minus M2-5, by material | Interval |
| Is learning better than a rule? | Best linear minus rule | At least 0.005, and interval above 0 |
| Are trees worth it? | Trees minus the strongest simple family, and minus logistic | The same |
| Is regression better than classes? | Ridge minus logistic | Interval |

Intervals resample source groups, as in protocol v1. Every row but the first two is exploratory, and no correction is made for their number.

**Regret** is the higher F1 of the two minus the F1 of the chosen one. A *severe* wrong choice loses more than 0.2. **Recovered share** is (M3 − strongest fixed method) / (oracle − strongest fixed method) on the same pages; it is not given when the denominator is below 0.005. Pages whose F1 is equal within 1e-9 are ties and are left out of routing accuracy.

## Quality of the chosen answer

A separate question with separate models: expected F1, chance that the whole structure is right, and chance of a **severe failure**, F1 below 0.5. Two kinds are listed: linear (ridge and logistic), which is the main one, and forest. They are fitted on training pages with the choices of inner folds. They never change which answer is chosen.

Review budgets are 5, 10, 20, 30 and 50% of the pages. The ranking is by lowest expected F1; other rankings are shown beside it. Random review finds the same share of errors as its budget. An error is F1 below 0.5, F1 below 0.8 as in earlier sprints, or a wrong structure. Finding a page is not correcting it, and no time is claimed.

## Unknown forms

Conditions as in [0009](0009-choosing-and-unknown-forms.md): forms naturally absent from the pool, and known forms after all their pages are taken out of it. Added: known forms on which M2-5 scores below 0.8, called *known, poorly placed*. The catalogue of forms makes the conditions. No method is told.

## Boundary oracle

Uses the annotation, and lives in `routing_oracle.py`, which nothing may import. Four kinds of freedom: page, boundary, boundary with a shift of up to 1% or 2% of the table width, and new lines. Pairs are one-to-one, so doubled lines cannot raise recall. Lines are compared in the frame of the true table that each predicted table pairs with. A whole structure also needs that one of the methods has the right number of tables and that each true table has a predicted outline with IoU of at least 0.5.

## Development split

Scored once with M3 after everything above is done. No change follows from it.
