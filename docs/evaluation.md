# Evaluation definitions

**Frozen as part of [protocol v1](experiments/protocol-v1.md).** Change nothing here without a new protocol version. Code: `src/htr_tables/`. Measurements quoted below are in `benchmark/v1/study.json`; they describe the metric on altered training annotations, not a method.

## 1. Objects

| Object | Meaning | Code |
|---|---|---|
| Source group | Volumes that must stay on one side of an evaluation | `splits.SourceGroup` |
| Document | One volume, as photographed once. Two photographs of a volume are two documents in one group | `splits.Document` |
| Page | One image, either a page or an opening of two pages | `splits.PageRecord` |
| Ground truth, prediction | The tables of one page, with its image size | `contracts.GroundTruth`, `Prediction` |
| Table | An outline with four corners, inner boundaries, and cells if annotated | `contracts.Table` |
| Boundary | A straight line that may slant | `contracts.Boundary` |
| Column | The space between two neighbouring boundaries | `contracts.Column` |
| Cell | Row, column, spans and polygon, from PAGE XML | `page2013.Cell` |
| Page score, evaluation result | One page; one complete run | `metrics.PageScore`, `EvaluationResult` |

**Indexing.** Tables, rows, columns and boundaries count from 0. Columns and boundaries run left to right. A table with *n* columns has *n* + 1 boundaries.

**External and internal.** The left and right sides of the outline are the two external boundaries. All others are internal. A table with one column has no internal boundary.

**Data table.** An annotated table with more than one cell. Boxes with a single cell are page headers and are not data tables. A method that reports one as a table has made an additional table.

## 2. Coordinates

x runs right and y runs down. The image frame starts at the top left corner of the image, so the centre of pixel *i* is at *i* + 0.5. OpenCV puts pixel centres at whole numbers: add 0.5 when converting.

| Frame | Unit | Made by |
|---|---|---|
| `image` | Pixels of the original image. **All stored records use this** | – |
| `crop` | Pixels from the corner of a crop | `crop` |
| `page` | Shares of image width and height, 0 to 1 | `normalise_page` |
| `table` | Shares of a table: its outline becomes the unit square | `from_quad` |
| `rectified` | Pixels of a straightened table image | `from_quad(size=...)` |

- Every transform can be inverted and names its source and target frame. Combining maps that do not fit raises an error.
- A transform remembers its steps and whether any step used **annotated** coordinates of the page. A prediction made with such a transform is refused outside the oracle settings.
- The map to `table` is projective. It handles rotation, skew and perspective, but not curved pages.
- Round trips are exact to a millionth of a pixel on images 9,500 pixels wide.

## 3. Ground truth from cells

Each boundary is a least-squares line through the corners of the cells that touch it. In training, 99% of boundaries have no corner farther than 0.7% of table width from the line, so straight lines are adequate.

| Case | Rule |
|---|---|
| Merged cell | Gives corners at its outer sides only. The boundary it covers still exists, from other rows |
| Missing cell | Gives nothing. Other rows define the boundary |
| Boundary that no cell touches | Cannot be known: the page is refused. This happens on no training or development page |
| Size in the XML differs from the image | The image decides |
| Two tables on an opening | Two tables, as annotated |
| One table across both pages of an opening | One table, as annotated. The gutter is not a special case |

Three pages are odd and are left as they are: one training page has two columns of zero width, and one training and one development page have no data table.

## 4. Matching

1. **Tables** are paired one to one between truth and prediction, largest overlap (IoU) first. Any overlap may pair. A pair with IoU of at least 0.5 counts as *detected*.
2. **Boundaries** are compared only within a pair. Both sets are expressed in the frame of the reference table. That is allowed in scoring, never in a method.
3. **Distance** between two lines is the larger of their horizontal distances at the top and bottom edge of the reference table. For straight lines this is the largest distance anywhere in the table. A short line is extended to both edges.
4. A pair of boundaries can match if the distance is within the tolerance, limit included. Each boundary matches at most once. As many pairs as possible are matched from left to right; ties go to the smallest total distance.

### Why slant is scored this way

23% of annotated boundaries lean by more than 2% of table width from top to bottom. Comparing only midpoints would hide this, and comparing whole pixels would depend on resolution. Drawing every true line upright costs little at 2% (F1 0.975) but much at 1% (0.783). A tilted line is therefore accepted when it is close along its whole length.

Because positions are measured in the reference table's own frame, scores do not change when image, truth and prediction are scaled, moved, tilted or seen in perspective together. This is tested.

### Why 2% of table width

| | 1% | **2%** | 3% |
|---|---:|---:|---:|
| Columns narrower than the tolerance | 0% | 3% | 10% |
| F1 of correct lines drawn upright | 0.78 | 0.98 | 1.00 |
| F1 of correct inner lines moved at random, sd 1% | 0.75 | 0.97 | 1.00 |
| F1 of evenly spaced columns, right number | 0.31 | 0.44 | 0.53 |

At 1% the score punishes skew and small offsets that do not matter for reading a table. At 3% every tenth column is narrower than the tolerance, so a line can match the wrong side. 2% is the primary tolerance; 1% and 3% are always reported.

## 5. Scores

For one page, with *hits*, predicted and true boundaries added up over all its tables:

**Primary metric:** boundary F1 at 2% = 2 × hits / (predicted + true), external boundaries included. The result of a method is the **mean over all pages** (macro).

| Situation | Effect |
|---|---|
| Table missed completely | All its boundaries are missing |
| Additional table | All its boundaries are additional |
| One table split in two | The best overlapping part is paired; the lines of the other are additional |
| Two tables merged | One is paired; the lines of the other are missing |
| Copies of a table or a line | One can match; the others are additional |
| Empty prediction | F1 is 0 |
| No answer for a page, or a record that breaks the contract | Same as empty, and counted under its own status. Records are not repaired |
| Page without data tables | F1 is 1 if nothing was predicted, otherwise 0 |

External boundaries are included so that every table has something to find, and a wrong outline costs. The score without them is a diagnostic.

**Secondary metrics**

| Aspect | Measures |
|---|---|
| Columns | Precision; recall; F1 at 1% and 3%; internal F1; missing and additional boundaries per page |
| Position | Median displacement of boundaries matched at 3%. Read it only beside recall |
| Column count | Share of pages where the number of tables is right and each is detected with the right number of columns |
| **Structural correctness** | Share of pages where, in addition, every boundary is within 2% and none is extra |
| Tables | Precision and recall at IoU 0.5 (micro); mean IoU, with 0 for missed tables; table count; missed and additional tables |
| Micro F1 | Boundaries pooled over pages. Large tables weigh more, so it is secondary |
| Time | Median seconds per page, with the number of pages timed, on named hardware |

All are reported for printed and hand-drawn pages separately.

## 6. What F1 can and cannot tell

True tables with random lines added:

| Added per table | F1 at 2% | Right column count | Structurally correct |
|---:|---:|---:|---:|
| 0 | 1.00 | 100% | 100% |
| 1 | 0.95 | 0% | 0% |
| 2 | 0.91 | 0% | 0% |
| 5 | 0.80 | 0% | 0% |
| 10 | 0.67 | 0% | 0% |
| 40 | 0.34 | 0% | 0% |

- Too many lines always cost, but **a few cost little**. F1 alone does not show whether a table is usable. Structural correctness must stand beside it.
- An extra line raises F1 only when its chance of being right is more than half the current F1. Guessing can therefore pay for a very poor method, never for a good one.
- The floor is not zero. With the true outline given, no inner lines score 0.34, evenly spaced columns 0.44, and the best even grid tried 0.47.

## 7. Abstention and fallback

| `decision` | `reason` | Tables scored |
|---|---|---|
| `direct` | – | The method's own. For methods that never abstain |
| `accepted` | – | Retrieved or hybrid structure |
| `fallback` | `candidate_rejected`, `unknown_template` or `low_structural_confidence` | Exactly those of M0+, which is checked |
| `failed` | `extraction_failed` | None: F1 is 0 |

- The main result always covers every page.
- Accuracy on accepted pages appears only beside coverage, the baseline on the same pages, and both methods on all pages. The function returns them together.
- The risk–coverage curve has one point per distinct confidence, so pages with equal confidence cannot be ordered favourably. It gives the risk of accepted pages, of the baseline on the same pages, and of the complete system.

## 8. Comparing two methods

- The unit is the **source group**, not the page. Score both methods on the same pages, take the difference per page, then resample whole groups with replacement, 10,000 times, seed 0. The interval runs from the 2.5th to the 97.5th percentile.
- A draw's value is the sum of page differences divided by the number of pages drawn. A second version gives each group equal weight.
- Always report pages, groups and *effective groups*, (Σn)² / Σn², which falls when a few groups hold most pages.

### How far to trust the interval

Simulated with the real group sizes. A 95% interval should cover the truth 95% of the time. "Shared" is the part of the variation that pages of one group have in common; its true size is unknown.

| Pages | Groups | Coverage, normal | Coverage, skewed | Detects +0.03, normal |
|---|---:|---:|---:|---:|
| Training folds, printed (855) | 252 | 93–95% | 88–95% | 65–100% |
| Training folds, hand-drawn (397) | 198 | 95% | 93–95% | 68–96% |
| Test, printed (96) | 64 | 94–95% | 89–93% | 32–47% |
| Test without training volume, printed (23) | 22 | 92–93% | **79–87%** | 17–19% |
| Test, unseen parish (19) | 17 | 91–92% | **74–85%** | 16% |

Each range runs over 0%, 30% and 60% shared. The page spread, 0.16, comes from the planning probe and may be wrong for M3.

- Intervals are somewhat too narrow when a few pages change a lot.
- **Below 30 groups, give the numbers without a verdict.**
- Pages that share reference pages or tuned parameters depend on each other across groups. No resampling of groups corrects for that.
