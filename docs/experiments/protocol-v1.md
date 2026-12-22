# Protocol v1: columns from retrieved references

**Status: DRAFT.** Sprint 1.1 completes the open points, records the SHA-256 and freezes it. After that, a change needs a new version.

**Primary question:** can automatically retrieved reference documents improve column reconstruction in historical forms from previously unseen archival volumes?

**Secondary question:** can structural similarity and retrieval uncertainty identify underrepresented layouts and prioritise future annotation?

## 1. What "unseen" means

| Term | Definition | Can we establish it? |
|---|---|---|
| Unseen page | The page is neither a reference nor used for tuning | Yes |
| Unseen reference volume | No page of the volume, or of a second scan of it, is in the index for this query | Yes, by exclusion at query time |
| Unseen training volume | The volume, or a second scan, was not used for **any** fitting, scaling, threshold or model choice | Yes inside development folds. On the test split only for the 74 pages without known training-book overlap |
| Unseen parish | As above, for every volume of the parish | By exclusion for references. For the whole process, only 19 test pages |
| Unseen template | The form is absent from the index | Only by experiment: remove all pages of that form. Catalogued forms only |
| Unseen handwriting | The writer is absent | **No.** There are no writer labels. Never claim it |
| Unseen collection | Another archive or record type | **No.** Needs another dataset |

Excluding the query's parish from the index gives an unseen *reference* volume and parish. It does **not** make the page independent of the whole process: thresholds and scaling may have used its volume.

### Leakage that remains

- Design choices (column profiles, the tolerance, the shape of M3) were made after looking at training pages. No split removes this.
- Official development pages were scored in the Sprint 0.2 sampling simulation, with a different task. They are not untouched.
- Ten of the 74 test pages share a book with the development split.
- Every catalogued form in the test split also occurs in training. Test results say nothing about unseen templates.
- Code hashed the test images once to look for duplicates. Published test results of the Finnish project have been read.

## 2. Data

| Role | Pages | Label |
|---|---|---|
| Development: five folds of the training split | 1,252 | `development` |
| Validation: official development split, once per frozen method | 188 | `validation` |
| Final: official test split, once | 192 | `held-out` |
| Final, secondary: no known training-book overlap | 74, count to be verified again before use | `held-out` |

Folds keep parishes whole, which also keeps books and second scans whole. For each fold, scaling, thresholds, confidence model and index use the other folds only.

The official test split is unchanged. Results on all 192 pages are described as "unseen reference volumes", never as "unseen volumes". Cross-validation and test results are never pooled or averaged, and never share a table row.

**Template-out analysis:** on development folds, remove every page of the query's catalogued form from the index. The catalogue builds this condition; the method is not told.

## 3. Settings

| Setting | References | Input at test time |
|---|---|---|
| **R, principal** | Annotated pages | Raw image |
| U | Unlabelled pages, templates by consensus over detected lines | Raw image |
| O-box, oracle | Annotated | Image and true table boxes |
| O-form, oracle | Annotated | Image and true form identity |

In R and U the method never receives true coordinates, form identity, column counts or layout labels. A test removes the annotation files and checks that predictions do not change. Oracle results get their own tables.

## 4. Methods and controls

M0, M0+, M1, M2 and M3 are described in [the architecture](../architecture.md). Same localisation, masks and scoring for all; M0+ and M3 get the same tuning effort.

Controls: the most common template, and a random reference page.

| Ablation | Compare |
|---|---|
| Retrieval | M3 with nearest, random and most common reference |
| Alignment | M1 and M2 with and without |
| Consensus | 1 against 3, 5 and 10 neighbours |
| Direct evidence | M3 against M2 |
| Structural checks and fallback | M3 with and without |
| Localisation, form search | R against O-box, R against O-form |
| Annotated references | R against U |

## 5. Metrics

| Aspect | Measure |
|---|---|
| **Primary** | Column-boundary F1 per page, one-to-one matches in order within 1% of page width, mean over **all** pages |
| Count | Share of pages with the right number of boundaries; mean count error |
| Structural correctness | Share of pages with every boundary found and none extra |
| Localisation | Table-box IoU; share of pages with the right number of tables |
| Boundary detail | Precision, recall, F1 within 0.5% |
| Coverage and fallback | Share accepted; reasons for fallback; how often fallback helped or hurt |
| Time | Seconds per page on named hardware |
| Material | Everything above for printed and hand-drawn pages separately |

A page where localisation fails counts as zero.

### Fallback must not flatter

1. The main number is the **complete system on 100% of pages**. A page where M3 abstains is scored on its M0+ output.
2. Accuracy on accepted pages is shown only next to coverage and next to M0+ on exactly the same pages.
3. The whole risk–coverage curve is shown against random order.

## 6. Primary comparison

**M3 minus M0+, printed pages, setting R, complete system, development folds.**

Let *d* be the mean paired difference in primary F1 and [L, U] its 95% interval. The target +0.03 is the smallest gain judged worth the added machinery; the owner approved it. It is a practical threshold, not a statistical one.

| Interpretation | Rule | Say |
|---|---|---|
| **Meaningful improvement** | L > 0 and *d* ≥ 0.03 | Improvement, estimated at or above target. If also L ≥ 0.03, the target itself is established |
| **Positive, smaller than target** | L > 0 and *d* < 0.03 | A real but smaller gain. If U < 0.03, a target-size gain is excluded; otherwise it remains possible |
| **Inconclusive** | L ≤ 0 ≤ U | The sign is unknown. If U < 0.03, add that a target-size gain is excluded. This is not evidence of harm |
| **Evidence of degradation** | U < 0 | M3 is worse |

Each outcome falls in exactly one row. An interval below +0.03 is never by itself called negative.

### Conditions for recommending M3

Checked separately from the effect, and reported whatever the outcome:

- **Retrieval matters:** the lower bound of M3 minus each control is above 0. Otherwise the gain comes from having a template, not from retrieval.
- **Safe on hand-drawn pages:** the lower one-sided 95% bound of M3 minus M0+ is above −0.02.
- **Held-out agreement:** the difference on the test split has the same sign. If not, say so and do not recommend.

## 7. Intervals

- **Unit:** archival source group, here the parish. Books and second scans never cross parishes in this data. Pages within a group are correlated, so pages are not resampled alone.
- **Pairing:** score both methods on the same pages and take the difference per page first.
- **Method:** draw groups with replacement, 10,000 times. Each draw's statistic is the sum of page differences divided by the number of pages drawn. Take the 2.5th and 97.5th percentiles. Seed fixed in the config.
- **Sensitivity:** give each parish equal weight; repeat with five other fold assignments; repeat with 80% of the index.
- **Multiple tests:** one primary comparison. Holm correction for the two controls. Everything else is exploratory.
- **Not captured:** pages that share a reference page or tuned thresholds are dependent across parishes, so intervals may be somewhat too narrow. With few groups, percentile intervals are unreliable; always give the number of groups.

## 8. Power

From the spread of M1 minus direct lines in the exploratory probe (452 printed pages, 132 parishes), at 80% power and two-sided 5%:

| Printed pages | Detectable difference |
|---:|---:|
| 855, development folds | 0.025 |
| 96, about half the test split | 0.074 |
| 37, about half the 74-page subset | 0.12 |

These are rough planning numbers. They come from another pair of methods, from training pages, and assume a normal approximation and the same number of pages per parish. M3 starts from M0+, so its differences may vary less. Never use them to explain a result afterwards.

It follows that the test split can check direction and rough size but probably cannot establish a gain of 0.03. Cross-validation carries the precision; the test carries the independence. Neither replaces the other.

## 9. Secondary question

Does distance to the nearest reference, or disagreement between neighbours, predict M3 error? Report rank correlation and AUROC for pages with F1 below 0.8, and whether distance adds to M0+ difficulty alone. Then add flagged pages to the index and compare with adding random and TypiClust-selected pages. No claim about annotation time.

## 10. Decided and open

| Decided by the owner, 2026-12-22 | Open until frozen |
|---|---|
| Questions, methods M0 to M3, principal setting | Scoring of openings with two tables, and of pages without tables |
| Primary comparison, target +0.03, four interpretations | Slanted boundaries: at which height positions are compared |
| Test split preserved, 74-page secondary result | GriTS variant, if any |
| Full-coverage reporting with fallback | Fold assignment and seeds |
| No GPU, no pretrained weights | Hyperparameter grids and their equal budget |
