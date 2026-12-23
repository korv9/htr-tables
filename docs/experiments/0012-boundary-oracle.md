# Experiment 0012: what could be gained by combining lines within a page?

**Label:** `oracle`. Uses the annotation of the page itself; **no row here is a method.** Development data. Run 2026-12-23 under [extension 1.5](extension-1.5.md). Code: `routing_oracle.py`, which nothing imports.

## Question

M3 copies a whole answer. Would it be worth building a method that takes single lines from both, moves them, or adds new ones?

## Short answer

**Yes, there is enough room to justify one try, with rules rather than learning.** On printed pages, taking the right lines from both answers would raise the ceiling for whole structures from 53% to 73%, and to 83% if each line may also move by 1% of the table width. For hand-drawn pages the ceilings are 11%, 31% and 44%. Only 4% of the true lines on printed pages are missing from both answers.

A ceiling is not a forecast: M3 reached 26% of the room at page level on printed pages.

## Four kinds of freedom

| | F1 printed | F1 hand-drawn | Structure printed | Structure hand-drawn |
|---|---:|---:|---:|---:|
| M3, a real method | 0.901 | 0.792 | 47.9% | 11.1% |
| 1. Page: all lines from one answer | 0.928 | 0.804 | 52.9% | 11.1% |
| 2. Boundary: any lines from both, where they stand | 0.975 | 0.931 | 72.9% | 31.0% |
| 3a. The same, each moved up to 1% of the table width | 0.984 | 0.949 | 82.6% | 43.8% |
| 3b. The same, up to 2% | 0.987 | 0.960 | 86.9% | 53.4% |
| 4. New lines that nobody drew | 1 | 1 | 100% | 100% |

Row 4 is true by definition and says nothing. Boundary minus page in F1: +0.047 [0.035, 0.060] printed, +0.127 [0.109, 0.147] hand-drawn.

![Ceilings](../figures/m3_boundary_oracle.png)

**Rules of the count.** Lines pair one to one and in order, so a doubled line never counts twice. An oracle takes only lines that are right, so its precision is 1 and its F1 follows from the true lines it reaches. Positions are compared in the frame of the true table each predicted table overlaps most. A *whole structure* needs every line of every table, one method with the right number of tables, and an outline with IoU of at least 0.5 for each table. The two answers disagree on the number of tables on 11% of the pages. There, lines are still compared inside each true table, and the structure counts only if one of the two numbers is right.

## Where are the true lines?

| Share of true lines found | Printed | Hand-drawn | All |
|---|---:|---:|---:|
| By M0+ | 85.0% | 82.2% | 84.2% |
| By M2-5 | 90.3% | 63.5% | 82.5% |
| **By either** | **95.9%** | **88.6%** | **93.8%** |
| **By neither** | **4.1%** | **11.4%** | **6.2%** |
| By neither, if lines may move 1% / 2% | 2.6% / 2.0% | 8.4% / 6.6% | 4.3% / 3.4% |

The two miss different lines. That is the case for combining them.

By form, F1 and whole structure at level 2: known 0.982 and 80%, rare 0.989 and 81%, absent 0.933 and 22%.

## Which errors?

Share of all wrong lines, one-to-one matching:

| | M0+ printed | M2-5 printed | M0+ hand-drawn | M2-5 hand-drawn |
|---|---:|---:|---:|---:|
| Additional line | 41% | 37% | 53% | 49% |
| Missing line | 39% | 31% | 32% | 29% |
| Displaced: 2% to 5% off | 6% | **23%** | 9% | 16% |
| Duplicate of a line already found | 2% | 1% | 1% | 1% |
| In a table without a partner | 11% | 8% | 5% | 5% |

- **Duplicates hardly matter.** Joining double lines would solve almost nothing.
- M0+ needs lines *removed and added*. M2-5 also needs lines *moved*, which visible rulings could do.

## What a rule-based method could try (M4 proposal, not built)

Candidates from both answers and from all five references; one pass of dynamic programming from left to right that picks an ordered set. Terms: visible support of the line, votes of the references for it, distance to the matching line in the other answer, spacing relative to the reference; fixed prices for adding and leaving out a line. The table count comes from the vote. If the best set is hardly better than the whole answer of M3, keep M3.

| Question | View |
|---|---|
| Is it justified? | Yes for printed pages with a known form: M2-5 fixes the structure there, and errors are few and local |
| And hand-drawn pages? | Room is large, but M2-5 supplies wrong candidates, and only 31% of the structures are within reach without moving lines |
| Rules before learning? | Yes. Prices are few and can be tuned within the nested scheme. A learnt probability per line is a second step, if rules recover too little |
| When to stop | If printed structure does not rise by at least 3 points over always M2-5, with an interval above 0 |
| Why the ceiling may mislead | It knows which of two nearby lines is annotated. Pages of one form are annotated differently ([0008](0008-consensus-ambiguity.md)), and no evidence on the page can settle that |
| New in it? | The parts are old: ordered matching, votes, dynamic programming ([sources](../research/routing-and-quality.md#repairing-a-structure-for-a-later-m4)) |

## Directions after M3

| | Benefit | Complexity | Data | Compute | View |
|---|---|---|---|---|---|
| A. Lines from both within a page | Ceiling +20 points of structure over choosing pages | Middle | Have it | CPU, minutes | **First,** together with B |
| B. Correction with ordering and spacing, solved exactly | Makes A possible; moves lines (+10 points more) | Middle | Have it | CPU, minutes | **With A.** One method, not two |
| C. Learnt embeddings | Unclear. Known forms are already found; the open problem is lines, not search | High | More pages wanted | GPU or slow | Not now |
| D. Finding gaps in training data | Unknown forms are noticed (0.93), but hand-drawn pages disturb | Low to middle | Have it, simulated annotation | CPU | Second, or beside |
| E. HTRflow step | No new knowledge; shows that it can be used | Low | One page that may be shown | CPU | After the method is final |

Before any of it: open the test split once for a frozen method, or decide to wait for A and B.
