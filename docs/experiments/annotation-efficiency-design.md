# Design: how many annotated pages does M6 need?

> For readers of dates, [experiment 0042](0042-which-cells-to-annotate.md) answered the same question on 2026-12-24. This design, for column networks, has not been run.

**Status:** proposal, 2026-12-23. **Nothing has been run.** Needs approval, a budget and a frozen extension.

## Questions

1. How do F1 and whole structure grow with 10, 25, 50, 75 and 100% of the annotated training pages?
2. Do pretrained weights help more when pages are few? On fold 3 with all pages: M6b − M6a is 0 on printed and +0.015 on hand-drawn F1.
3. Does a chosen sample beat a random one of the same size?

## What an annotation costs

Reported as **pages, column lines and cells**, never as hours or money: no annotation time has been measured.

| Training split | Pages | Column lines | Cells |
|---|---:|---:|---:|
| Printed | 855 | 15,941 | 335,307 |
| Hand-drawn | 397 | 6,498 | 143,328 |
| All | 1,252 | 22,439 | 478,635 |
| Mean per page | | 17.9 | 382 |

**M6 learns from column lines only.** Someone who annotates for M6 needs about 18 lines per page, not 382 cells. Whether that is quicker per page is likely but unmeasured. If the study is run, time about 20 pages of each kind first.

| Share of the training pages of one fold (about 750) | Pages | Lines, about |
|---:|---:|---:|
| 10% | 75 | 1,340 |
| 25% | 188 | 3,360 |
| 50% | 375 | 6,720 |
| 75% | 563 | 10,080 |
| 100% | 750 | 13,440 |

## Rules for a fair comparison

- **The pages that stop the training count.** One fifth of each sample is set aside for stopping and for the choice of reading. The present inner fold of 250 pages would be a hidden cost.
- **Same number of updates, about 1,880, for every size.** With the same number of *epochs*, small samples would lose from short training, not from few pages.
- Outer fold 3 first: it is used already, and M6a and M6b with all pages exist there. They stopped on a whole fold, so 100% is trained again under these rules.
- Smaller samples lie inside larger ones, within a draw.
- No strategy may see annotations of pages that it has not chosen, nor names of forms.

## Strategies

| Strategy | Uses | Note |
|---|---|---|
| Random pages | – | The baseline |
| Stratified | Printed or hand-drawn, and period | Someone must look at each page once; report it as a cost |
| TypiClust | Page descriptions of M1 | One typical page per cluster; made for small budgets |
| Diverse (k-center) | The same | Tends to pick odd pages |
| Uncertain | Maps of a first network | Two rounds, one more training. Known to be weak with few pages |
| Representative by retrieval | Similarity search of M1 | Picks pages that are the best reference for most others. Our own variant, close to facility location; **not new as an idea** |

The project's page descriptions come from rulings, without annotation. Volumes should be spread as well: 75 pages from 10 volumes teach less than 75 from 75. All strategies get the same cap per source group.

## What can be detected

From paired differences between M6a and M6b on fold 3, groups redrawn; the other fold counts are calculated from that.

| Outer folds | Standard error, averaged F1 | Detectable at 80% power | Margin for "not worse" |
|---:|---:|---:|---:|
| 1 | 0.0074 | **0.021** | 0.019 |
| 2 | 0.0051 | 0.014 | 0.013 |
| 5 | 0.0032 | 0.009 | 0.008 |

**These figures leave out the variation between trainings, which is unknown.** The real numbers are worse. Differences between strategies are often about 0.01, so **a single fold can show the learning curve and the value of pretraining, but probably not which strategy is best.**

## Stages and cost

Measured: $0.32 for one training of 1,880 updates on A10. Booked at twice the longest time, about three times that.

| Stage | Runs | Expected | Go on if |
|---|---:|---:|---|
| 0. Variation: M6b, all pages, three seeds | 3 | $1.0 | Spread between seeds below 0.01 |
| A. Learning curve: random, 10, 25, 50, 75%, pretrained and from scratch, two draws; and M6a with all pages, once | 17 | $5.4 | 10 or 25% is clearly below 100% |
| B. Strategies at 10%: the five others, two draws, one extra training for *uncertain* per draw | 12 | $3.8 | The best beats random by at least 0.02 |
| C. The best strategy and random on the four other folds, one draw | 8 | $2.6 | – |
| All | 40 | **$12.8** | |

Stages 0 and A answer questions 1 and 2 for about **$6.4**. Stage C is needed before any claim about a strategy. With $17.74 left, all stages fit in dollars used. They must be booked one at a time.

**Cheaper:** a fixed 750 updates cost about $0.14 per run, but M6a then reaches 0.876 instead of 0.896 on fold 4. The curve would show short training as much as few pages.

## Decision rules, to be frozen

- "Enough pages": the smallest share whose averaged F1 is not worse than 100% by more than 0.02, whole interval.
- "Pretraining helps more with few pages": the gain at 10% minus the gain at 100% is above 0, interval over groups **and** draws.
- A strategy counts only if it wins on the four folds that did not choose it.
