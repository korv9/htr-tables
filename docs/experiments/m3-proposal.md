# Proposal: M3, choosing between M0+ and M2

**Status:** proposal for Sprint 1.5, `PROPOSED`. Nothing here is trained, and no result is claimed. Protocol v1 stays unchanged. Evidence: [0007](0007-m2.md), [0009](0009-choosing-and-unknown-forms.md); literature: [consensus and routing](../research/consensus-and-routing.md).

## Recommendation in short

1. Choose between **two** finished answers, M0+ and M2. M1 adds at most 0.001 F1.
2. **M3a, one threshold on the mean score of five references,** is the method to beat.
3. **M3b, regularised logistic regression weighted by the loss of a wrong choice,** is the main candidate, with about six inputs.
4. Trees (M3c, M3d) are challengers. They are kept only if they beat M3b by a margin stated in advance.
5. Training rows are built again inside every outer fold.

## Candidates

About 1,000 pages in some 340 source groups are available for training in each outer fold. Pages of one volume are alike, so the effective number is nearer the groups.

| | Model | For | Against | Listed settings (at most) |
|---|---|---|---|---:|
| M3a | `score ≥ t`, or two rules | Explained in one line; hard to overfit | Uses one or two signals | 14 |
| **M3b** | Logistic regression, L2, standardised inputs | Few parameters; probabilities; readable weights | Linear; correlated scores share their weight | 12 |
| M3c | Random forest | Handles thresholds and interactions | Rough probabilities; learns volumes | 8 |
| M3d | Shallow boosted trees; XGBoost or scikit-learn's version | Often best on tables of numbers | Most ways to overfit; possibly a new dependency | 12 |
| | **Sum** | | | **46 of 50** |

All four share one budget of 50 formal settings per held-out fold, as protocol 5.3 allows M3, and up to 100 logged informal variants on the 251-page sample of folds 0 to 2.

## What should it learn?

| Target | For | Against |
|---|---|---|
| Which method wins (classes) | Simple | A loss of 0.001 counts as much as one of 0.4 |
| F1 of M2 minus F1 of M0+ (regression) | Sizes count; the sign decides | Outliers steer it; the gap has many small values |
| **Winner, weighted by the size of the gap** | Sizes count, and the output is a usable score | Pages without a gap teach nothing, rightly |

**Proposed:** the weighted winner for M3b to M3d, with regression of the difference as one listed alternative. Ties go to M0+.

**F1 or whole structure?** Train on F1, which is the primary measure, and report structure. For the oracle, choosing by F1 also gave the most right structures. A real router will be unsure on pages where F1 is nearly equal but only M2 has the structure right. One listed alternative therefore adds 0.1 to the gap when only one structure is right. More such weights would be tuning.

## Inputs

*Early* means known before the other method has run. All are computed from the image, the index and the methods' own output.

| Input | Needs | Early? | Evidence | Proposal |
|---|---|---|---|---|
| Mean score of the five nearest | Retrieval | Yes, before M0+ | Strongest | **Core** |
| Score of the first and second | Retrieval | Yes | Same information | Alternative to the mean |
| Margin between them; spread or variance of five | Retrieval | Yes | Near chance | Leave out |
| Residual | Retrieval | Yes | Strong | **Core** |
| Share of reference boundaries matched | Retrieval | Yes | Strong | **Core** |
| Unexplained rulings | Retrieval | Yes | Some | **Core** |
| Mean support of M0+ lines | M0+ | Before retrieval | Near chance | Leave out |
| Vote entropy, winning share, weighted share, number of hypotheses | M2 | Before M0+ | Some; nearly the same thing | **Core:** entropy only |
| Distinct source groups or volumes among the references | M2 | Before M0+ | Chance | Leave out |
| Geometric agreement, M0+ and M2 | Both | **No** | Good on printed pages, reversed on hand-drawn | **Core** |
| Geometric agreement M0+ and M1, M1 and M2 | Two methods | No | The first repeats the row above, the second is at chance | Leave out |
| Different number of columns or tables | Both | No | Weak to some | Trees only |
| Likeness of the two halves | Image | Yes | Weak, both materials alike | Trees only |
| Number of clear rulings; share of faint ones | Image | Yes | Weak | Trees only |
| Contrast, grey spread, width, proportions | Image | Yes | Tells the materials apart, not the methods | **Ablation only:** likely shortcuts |
| Slant | Image | Yes | Chance | Leave out |

**Never:** form names, true boxes, true counts, material label, volume or source identity, file names, year or place.

**Early routing is possible but saves little.** Retrieval inputs alone could decide without M0+. Both methods together take a fraction of a second per page on this CPU, so M3 should run both and use the agreement too. Early routing is worth a separate row in the ablation.

## Avoiding leakage

**Existing out-of-fold predictions must not be reused as they are.** They are right for scoring M0+, M1 and M2. For a router tested on outer fold *k*, a training page in fold *j* has a prediction whose index contained pages of fold *k*, and whose settings were chosen with the answers of fold *k*.

```mermaid
flowchart TB
  A[Outer fold k set aside: images, annotations, statistics] --> B[Four remaining folds]
  B --> C[For each inner fold j: choose settings of M0+, M1, M2 on the other three]
  C --> D[Predict fold j with an index of those three folds]
  D --> E[Inputs and targets for all pages outside k]
  E --> F[Grouped inner folds: choose model, inputs, strength and threshold]
  F --> G[Fit scaling, model and calibration on all pages outside k. Freeze]
  B --> H[Settings and index from all four folds]
  H --> I[Predict fold k from images]
  G --> J[Choose method on fold k]
  I --> J
  J --> K[Score fold k once]
```

| Risk | How | Guard |
|---|---|---|
| Outer pages as references for training pages | Scores of training pages depend on fold *k* | The index holds only the three folds outside *j* and *k*. The study already stores such neighbours (`neighbours-<k>`, pages outside *k*) |
| Settings chosen with outer answers | M0+, M1 and M2 were selected on four folds | Choose again without *k*, and strictly also without *j*. The stored grids allow it without new searches, except when a new M1 setting wins |
| Pages of one source group on both sides | Same volume, same hand, same scanner | Folds keep source groups whole; the inner split uses the same groups |
| Two training pages share a reference | Their inputs and errors go together | No leak to *k*, but rows are not independent. Weight and resample by source group |
| Scaling, missing values, calibration | Fitted on all pages | Inside one pipeline that sees training pages only |
| Image measures reveal the volume or scanner | The model learns "this scanner: M0+" | Out of the core. Report an ablation, and a control with those measures alone |
| Fewer references while training | Three folds instead of four | Measured: the best score falls by 0.005 on average, and moves by more than 0.02 on 28% of the pages. Small beside the spread of 0.14 between pages. Report it |
| Our own knowledge | Inputs above were judged on all five folds | Cannot be undone. Folds 3 and 4 are shown apart, and only the sealed test split confirms |

**Tests to write first:** a planted page in fold *k* never changes the training rows; shuffled targets give no gain over the best fixed method; the frozen model refuses unknown inputs.

## Evaluation

| | |
|---|---|
| Primary (protocol v1) | M3 minus M0+, F1 at 2%, printed, out of fold |
| Safety (protocol v1) | Hand-drawn: lower one-sided 95% limit above −0.02 against M0+ |
| Against always M2 | Printed F1 and structure |
| Against the oracle | Share of the gap closed between the best fixed method and the oracle |
| Trees against M3b | Kept only if F1 over all pages is at least 0.005 higher with an interval above 0 |
| Controls | Always M0+, always M2, random choice with the same share, image measures only |
| Also | Structure, share sent to each method, risk against coverage, calibration, results on folds 3 and 4 |

M3 as proposed **selects a whole answer**. It cannot give more right structures on printed pages than the oracle's 51.8%. Protocol v1 describes M3 as *combining* lines and retrieved structure. A combination within the page, for instance testing each disputed boundary against the visible lines, could go further, and is a second step only if selection works.

## Expected limits

- An oracle gain of 0.036 on printed pages is the ceiling for choosing M0+ or M2. Only part is reachable.
- On hand-drawn pages the aim is to lose nothing.
- Exploratory thresholds in [0006](0006-complementarity.md#what-tells-which-method-is-better) suggest that a single threshold gets far. If M3b does not beat it, **the rule is the result.**

## Decisions needed

1. Selection between M0+ and M2, or combination within the page at once?
2. Is M2 fixed as five equal votes, or selected again inside each fold?
3. Inputs, targets, list of models and the margin of 0.005 for trees.
4. scikit-learn as a dependency. XGBoost only if the owner wants it as well.
