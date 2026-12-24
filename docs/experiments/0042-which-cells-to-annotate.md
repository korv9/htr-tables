# Experiment 0042: which cells to annotate

**Label:** `exploratory`, rules frozen first in [extension 1.5.13](extension-1.5.13.md) (SHA-256 `4a15cbd7…86130c`), cut short, see below. Annotation is **simulated** with labels that exist. Sprint 1.5.13, 2026-12-24. Numbers: `benchmark/annotation-v1.json`.

## Short answer

**Take a few hundred cells at random.** 203 cells lift `fin` from 58.4% to 66.4–68.3% on new Finnish source groups, about two thirds of what all 4,063 give (72.5%). None of four ways of choosing cells beats chance. Nobody's time was measured, so nothing is said about hours saved.

![Learning curves](../figures/annotation.png)

## Against the frozen rules

| Way | Mean of 5 and 10% | Minus random, points | Better than chance? |
|---|---:|---|---|
| `random`, three draws | 66.9, 68.5, 69.1% | – | – |
| `spread` over source groups | 67.2% | −0.9 [−2.3, 0.9] | No |
| `unsure` | 67.0% | −1.1 [−2.6, 0.6] | No |
| `varied` | 67.2% | −0.9 [−2.0, 0.2] | No |
| `both` | 67.7% | −0.4 [−1.8, 1.1] | No |

Three random draws differ by 2.2 points among themselves, more than any way differs from their mean. **By rule 3 random choice stays the advice.** No share below 100% came within a point of all cells: 1,016 cells gave 70.6% (random) and 70.9% (unsure).

## Are unsure cells useful or unreadable?

Both. Of the 203 least sure cells 8.4% have a digit that people could not read either, against 3.3% of the pool, so more of the work is lost. At 5% they were the worst choice (64.3%); at 10% and 25% level with chance. With few cells the hard ones teach less than ordinary ones.

## Deviations

- **Shares 50% and, for five ways, 25% were not trained.** The first run stopped at once, because the program on Modal was older than the plan, and its $1.28 stayed booked although nothing had run. The rest of the owner's $2 bought 580 seconds. The sets were put in order before any result was seen: all ways at 5 and 10%, then 25%. Rule 1 is therefore judged on the mean of two shares instead of four. `cloud start` now refuses old code before it books.
- Swedish cells were judged for the set of all cells only: 20.6% right, plain, against 78.0% untrained. Forgetting is as bad as in [0039](0039-learning-from-finnish-dates.md).

## Limits

One seed of training; the draws show the luck of the choice, not of the training. One kind of record. Finnish cells that had judged 1.5.11. With 300 steps small sets are seen 24 times and the whole pool about once; a longer training could favour large sets.

**Cost:** upper estimate $0.33.
