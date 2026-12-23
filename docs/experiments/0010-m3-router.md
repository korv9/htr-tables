# Experiment 0010: M3, choosing between M0+ and M2-5 for every page

**Label:** `exploratory`. Development data, protocol v1 with [extension 1.5](extension-1.5.md). Run 2026-12-23. The rows marked oracle are `oracle`. Inputs: [feature contract](../feature-contract.md).

## Question

Can a page be sent automatically to M0+ or M2-5, so that printed forms keep the gain of retrieval and hand-drawn or unfamiliar pages lose nothing?

## Short answer

1. **Yes, against either method alone on mixed material.** Over all pages M3 has F1 0.867, against 0.815 for always M0+ and 0.796 for always M2-5. It recovers 70% of what a perfect choice between the two could add.
2. **Hand-drawn pages are protected:** 0.792 against 0.793.
3. **On printed pages alone M3 is not better than always M2-5.** F1 +0.009 [−0.008, 0.028], and the whole structure is right on **2.2 points fewer** pages [−3.9, −0.7]. On forms that recur in the index it is worse in both.
4. **Machine learning did not clearly beat one threshold.** The best linear family is 0.007 [−0.001, 0.016] above the rule. Trees add nothing to logistic regression.

![Comparison](../figures/m3_comparison.png)

![One choice, synthetic](../figures/m3_steps_synthetic.png)

## What a perfect choice could give (`oracle`)

Computed before any router was fitted, from exactly the answers the router receives. **M2-5** is five equal votes, fixed after Sprint 1.4. The original M2, selected under protocol v1, is unchanged.

| | M0+ | M2 (original) | **M2-5** | Best choice per page | Room above the better method |
|---|---:|---:|---:|---:|---:|
| F1 printed | 0.825 | 0.890 | 0.892 | 0.928 | 0.036 |
| F1 hand-drawn | 0.793 | 0.594 | 0.588 | 0.804 | 0.012 |
| F1 all pages | 0.815 | 0.796 | 0.796 | 0.889 | 0.074 |
| F1 at 1%, printed | 0.713 | 0.723 | 0.724 | 0.775 | 0.051 |
| F1 at 3%, printed | 0.838 | 0.915 | 0.917 | 0.943 | 0.026 |
| Structure printed | 8.8% | 48.8% | 50.2% | **52.9%** | 2.7 points |
| Structure hand-drawn | 11.1% | 0% | 0% | 11.1% | 0 |
| Structure all pages | 9.5% | 33.3% | 34.3% | 39.6% | 5.4 points |

The ceiling of 51.2% from [0009](0009-choosing-and-unknown-forms.md) held for the original M2. For M2-5 it is 52.9%. M2-5 differs from the original M2 on 186 pages: on printed pages structure +1.4 points [0.2, 2.8] and F1 +0.002 [−0.003, 0.007]; on hand-drawn pages F1 −0.006 [−0.011, −0.001]. M2-5 has the higher F1 on 69% of the printed pages and 9% of the hand-drawn ones.

## Result of the frozen procedure

The procedure chose the rule in folds 1 and 2 and the weighted logistic regression with 17 inputs in folds 0, 3 and 4. For new material, with all five folds, it chooses **the rule: M2-5 when the mean score of the five nearest references is at least 0.618.**

| Out of fold | M0+ | M2-5 | **M3** |
|---|---:|---:|---:|
| F1 printed | 0.825 | 0.892 | **0.901** |
| F1 hand-drawn | **0.793** | 0.588 | 0.792 |
| F1 all pages | 0.815 | 0.796 | **0.867** |
| F1 at 1% / 3%, printed | 0.713 / 0.838 | 0.724 / 0.917 | 0.750 / 0.92 |
| Structure printed | 8.8% | **50.2%** | 47.9% |
| Structure hand-drawn | **11.1%** | 0% | **11.1%** |
| Structure all pages | 9.5% | 34.3% | **36.3%** |
| Column counts right, printed | 16.5% | **64.2%** | 60.8% |
| Table count right, printed | 87.0% | **95.3%** | 94.2% |
| Sent to M2-5, printed / hand-drawn | – | – | 78% / 2% |

### Judged by protocol v1

| Condition | Result | |
|---|---|---|
| **Primary: M3 minus M0+, F1, printed** | **+0.077 [0.062, 0.092]** | Practical improvement; the target 0.03 itself is established |
| Structure, printed | +39.2 points [33.1, 45.7] | Met |
| Hand-drawn, lower one-sided limit above −0.02 | −0.003 (difference −0.001 [−0.003, 0.001]) | Met |
| Better than a random reference, printed | +0.461 [0.443, 0.479] | Met |
| Better than the most frequent template, printed | +0.418 [0.389, 0.447] | Met |
| Gain on the 96 printed test pages above 0 | – | **Not tested.** The split is sealed |

Folds 3 and 4, not scored while M0+ and M1 were explored, give +0.080 [0.056, 0.103] on printed and +0.001 on hand-drawn pages. By fold on printed pages: +0.076, +0.083, +0.065, +0.065, +0.096.

One small loss: at the stricter tolerance of 1%, hand-drawn pages lose 0.003 [−0.007, −0.001].

**Meeting these conditions says that M3 beats M0+. Most of that comes from M2-5.** What the *choice* adds is below.

### What the choice adds

| M3 minus M2-5 | F1 | Structure |
|---|---:|---:|
| All pages | +0.071 [0.055, 0.087] | +2.0 points [0.4, 3.7] |
| Hand-drawn | +0.204 [0.189, 0.220] | +11.1 points [8.2, 14.3] |
| Printed | +0.009 [−0.008, 0.028] | **−2.2 points [−3.9, −0.7]** |
| – known form, 701 pages (`post-hoc`) | **−0.011 [−0.022, −0.002]** | **−3.4 points [−5.2, −1.9]** |
| – rare form, 42 pages (`post-hoc`) | +0.008 [−0.022, 0.044] | 0 |
| – form absent from the index, 92 pages, 17 groups (`post-hoc`) | +0.165 [0.121, 0.194] | +5.4 points |

The router pays for its safety on recurring forms. If all material is known to be printed forms that exist in the index, always using M2-5 is better. The router is for mixed or unknown material.

## Families compared

For every fold, the best setting *within* the family on inner folds. All with the same rows and pages.

| | F1 all | F1 printed | F1 hand-drawn | Structure printed | Right choice, no ties | Severe wrong choices | Recovered share, all / printed |
|---|---:|---:|---:|---:|---:|---:|---:|
| M3a rule | 0.865 | 0.899 | 0.790 | 48.1% | 83% | 4.2% | 67% / 19% |
| M3b logistic | 0.872 | 0.908 | 0.792 | 49.2% | 87% | 3.4% | 77% / 45% |
| M3c ridge on the difference | 0.870 | 0.905 | 0.793 | 46.9% | 84% | 3.4% | 74% / 37% |
| M3q two qualities, ridge | 0.870 | 0.907 | 0.791 | 47.9% | 85% | 3.4% | 75% / 41% |
| M3d forest | 0.872 | 0.909 | 0.792 | 49.6% | 87% | 3.0% | 77% / 47% |
| M3e boosting | 0.872 | 0.909 | 0.793 | 48.7% | 86% | 3.0% | 77% / 46% |
| **M3, as frozen** | 0.867 | 0.901 | 0.792 | 47.9% | 85% | 4.4% | 70% / 26% |

On hand-drawn pages the recovered share is between −21% and 4%: nothing is gained there, and little is lost.

![Potential](../figures/m3_potential.png)

| Difference in F1, all pages | | Reading |
|---|---:|---|
| Logistic minus rule | +0.007 [−0.001, 0.016] | Not established |
| Ridge minus rule | +0.005 [−0.002, 0.014] | Not established |
| Ridge minus logistic | −0.002 [−0.005, 0.001] | **Regression is not better than classes** |
| Two qualities minus ridge | +0.000 [−0.003, 0.003] | No difference |
| Forest minus logistic | +0.000 [−0.004, 0.005] | **Trees not kept:** the required 0.005 is missed |
| Boosting minus logistic | +0.000 [−0.002, 0.003] | The same |
| Forest minus rule | +0.008 [0.002, 0.014] | Above the rule, but no more than logistic regression is |
| M3 minus rule | +0.002 [−0.003, 0.009] | Not established |

**The step of 0.005 had a price** (`post-hoc`). Without it the procedure would have taken a logistic setting in every fold, with F1 0.872, 0.005 [0.000, 0.012] above M3. In folds 1 and 2 the inner advantage was 0.0046 and 0.0040, just below the step. This is known only because the outer folds have now been seen, so M3 stays as frozen. A logistic router is a reasonable candidate for the next protocol, not a result of this one.

All 29 settings lie between 0.862 and 0.874 (`results-1.5.json`). Plain and weighted logistic regression are alike. The structure bonus, the margin for ridge and the residual limit for the rule did not help.

## Wrong choices

| | Pages | Severe (over 0.2) | F1 lost over all pages | Typical |
|---|---:|---:|---:|---|
| M2-5 taken, M0+ better | 81 | 16 | 0.008 | High score (median 0.75), the two answers nearly agree |
| M0+ taken, M2-5 better | 99 | 39 | 0.015 | Middling score (0.54), many or no lines found by M0+ |

- Regret over all pages: mean 0.022, median 0, 95th percentile 0.17, worst 0.63. It exceeds 0.1 on 8% of the pages.
- 55 severe wrong choices in 35 source groups: 37 on known forms, 9 on hand-drawn pages, 4 each on rare and absent forms, one uncatalogued. One form has 12 of them.
- On 14 of these pages M2-5 had the whole structure right and M0+ was taken.
- Twelve severe cases were viewed, drawn at random (local pictures, never committed). M0+ was taken wrongly where M0+ had itself broken down: far too many lines, or two tables read as one, while the score stayed moderate. M2-5 was taken wrongly where the opening has one blank page and the reference has two tables, and where the alignment is shifted by about a column. One viewer, no systematic coding.

The router sees that references fit poorly. It hardly sees that **M0+** has failed. That is the clearest gap.

![Decisions](../figures/m3_routing.png)

![Regret](../figures/m3_regret.png)

## Which inputs matter

Measured on held-out folds. This says what the models use, not what causes good results.

| Input | Loss when shuffled: logistic / ridge / forest | Loss when removed: logistic / ridge | Weight in the logistic model over folds |
|---|---:|---:|---|
| **Mean score of five** | 0.040 / 0.054 / 0.068 | 0.004 / 0.004 | +1.22 to +1.47 |
| Residual of the alignment | 0.016 / 0.009 / 0.008 | 0.001 / 0.002 | −1.27 to −0.75 |
| Share of boundaries matched | 0.004 / 0.008 / 0.007 | 0.002 / 0.001 | +0.45 to +0.70 |
| Agreement of M0+ and M2-5 | 0.001 / 0.006 / 0.001 | 0.000 / 0.000 | −0.52 to −0.39 |
| Mean support of M0+ lines | 0.000 / 0.002 / 0.001 | −0.002 / 0.000 | −0.59 to −0.36 |
| Entropy of the vote | 0.001 / 0.000 / 0.000 | 0.000 / 0.000 | −0.48 to −0.03 |

Losses are in the average of printed and hand-drawn F1.

- **One signal carries the decision.** Shuffling it destroys the choice; removing it costs little, because the residual and the matched share say much the same.
- Signs of all weights are the same in all folds, except entropy in the ridge model.
- Best score and mean score correlate at 0.99, and the three measures of the vote at 0.97 to 0.99. The extra inputs repeat the core.
- **On hand-drawn pages no input tells much:** AUROC of the mean score is 0.36 there, against 0.79 on printed pages. The router protects them because all of them score low.
- Removing any group costs at most 0.003. No vote signals: no loss.

![Inputs](../figures/m3_inputs.png)

| Router with other inputs (logistic, C 0.1) | Average of printed and hand-drawn F1 |
|---|---:|
| Always M0+ | 0.809 |
| Image measures only | 0.815 |
| Known before retrieval: support of M0+ lines, likeness of halves | 0.815 |
| **Retrieval inputs only** | **0.849** |
| Core | 0.849 |
| All 17 | 0.852 |
| All 17 and image measures | 0.852 |

Contrast and page size add 0.001 and are left out: they could identify a scanner or volume.

## Time

One process, 120 pages, Windows 10 laptop CPU. No other job was running. The process peaked at 504 MB, which includes the stored study data.

| Step | Median | 95th percentile |
|---|---:|---:|
| M0+ | 0.063 s | 0.187 s |
| M2-5, page description included | 0.171 s | 0.292 s |
| Inputs of the router | 0.003 s | 0.005 s |
| **M3, everything** | 0.237 s | 0.481 s |

- The decision itself takes 0.03 ms and the inputs 3 ms. Fitting takes under 0.02 s for linear models, 0.5 to 1.1 s for forests.
- **Both methods are worth running.** M2-5 needs the line step of M0+ for its page description anyway. This code computes that step twice; sharing it would save most of the time of M0+.
- **Deciding early:** before retrieval it is not possible (0.815). After retrieval, M0+ is not needed for the decision, but its lines are.
- Building the nested rows took 13 minutes with one process, choosing among 29 settings 2.4 minutes, everything else under 3.

## Development split

Scored once, after everything above. 93 printed and 95 hand-drawn pages. Nothing was changed.

| | M0+ | M2-5 | M3 |
|---|---:|---:|---:|
| F1 printed | 0.861 | 0.868 | **0.894** |
| F1 hand-drawn | **0.789** | 0.622 | 0.787 |
| Structure printed | 22.6% | 51.6% | **53.8%** |
| Structure hand-drawn | **11.6%** | 0% | **11.6%** |

M3 minus M0+ on printed pages: +0.034 [0.011, 0.064]. M3 minus M2-5: +0.027 [0.007, 0.049], better than out of fold. This split has been used for M0+, M1 and M2 before and has weaker standing than the test split.

## Leakage and controls

| Check | Result |
|---|---|
| Settings chosen without the outer fold and the page's own fold | `runs/1.5/settings.json`. In most cases the same as in the original selection |
| Outer fold replaced by nonsense in the training rows | Same routers, bit for bit (test) |
| A source group on both sides | Refused (test) |
| 20 pages repeated from images while annotation files could not be opened | Identical answers, 0 attempts |
| Run repeated | Choices, all gains and written answers identical |
| Unknown, missing or non-finite inputs | Refused (test) |

## What this does not show

- All pages have shaped M0+, M1, M2-5 and the inputs. Nested evaluation removes tuning on the outer fold, not that history.
- 0.618 is a limit for this retrieval score and this index. It does not carry over to other material.
- Comparisons among families were many and are not corrected. None is close enough to a decision for that to matter.
- One collection, a few dominant forms.

## Record

Reproduce: `uv run python -m htr_tables.routing_study inputs`, then `rows`, `select`, `quality`, `ablate`, `isolate`, `timing`; `python -m htr_tables.routing_oracle`; `python -m htr_tables.routing_report`. Needs the stored runs of 1.2 and 1.3. Numbers: `benchmark/results-1.5.json`.

| | |
|---|---|
| Settings listed / budget | 29 / 50 |
| Informal variants scored on real pages | 0 of 100 allowed |
| Frozen at | 2026-12-23 13:35, before the first router was scored |
| SHA-256 of [extension 1.5](extension-1.5.md) | `50711a8e65e8…` |
| SHA-256 of the feature contract, as frozen | `4493509138e7…` |
| SHA-256 of `routing.py` | `14234d284d4f…` |

Changes to code after the freeze: `routing_study` stores rows as plain values instead of an object that other modules could not read; rows and choices were computed again and are identical. `routing_report` gained the `post-hoc` section and a moved legend. `routing.py` and the plan are unchanged.
