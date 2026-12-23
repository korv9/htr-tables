# Choosing an answer, predicting its quality, repairing it

Searched and read on 2026-12-23 for Sprint 1.5, on top of [consensus and routing](consensus-and-routing.md). The last column says how much was read. What came of each idea is in the table at the end.

## Choosing between finished answers

| Source | What it says | Consequence here | Read |
|---|---|---|---|
| [ASlib, 2016](https://arxiv.org/abs/1506.02465) | Benchmark for choosing an algorithm per case. Compares classification, regression and clustering by how much of the gap between the best single method and a perfect chooser is closed. Regression forests did best on 11 of 13 collections; clustering did worst; some scores were negative, that is, worse than no choice | Report the recovered share, and that it can be negative. A regression forest must be tried | Method and results |
| MIP-HYDRA, RCRA 2011 (Xu, Hutter, Hoos, Leyton-Brown) | Chooses pairwise with decision forests whose training cases are weighted by the performance difference | The weighted logistic and weighted forest settings | Method |
| Regression with deferral: [Mao, Mohri and Zhong 2024](https://arxiv.org/abs/2403.19494) | Theory for sending a case to one of several experts when the target is a number | Same decision, for cases with far more data. No method taken | Extract |
| Neural routers and mixtures of experts | Learn experts and gate together | Rejected: the experts here are fixed rules, and there are about 1,000 rows from about 340 source groups | – |

## Predicting quality

| | [QUEST, 2025](https://arxiv.org/abs/2506.14568) | [Clausner et al., DAS 2016](https://www.primaresearch.org/www/assets/papers/DAS2016_Clausner_QualityPrediction.pdf) | Riksarkivet, `quality-prediction` | This project |
|---|---|---|---|---|
| Predicts | F1 of an extracted table | Text success and **layout success** of an OCR pipeline | Bag-of-words F1 of a transcription | F1 and correctness of a **column structure**, and which of two is better |
| From | 21 layout and content measures, their distance from the training distribution, model confidences | Image, layout and text measures, metadata | Segmentation, layout, confidences, text, optional image and language measures | Retrieval, alignment, votes, agreement of two methods, visible lines |
| Model | Boosted trees | Support vector and Gaussian process regression, among others | Boosted trees | Ridge and logistic; forest beside |
| Data | About a thousand annotated documents | 600 newspaper pages, half for training | Their own; not read | 1,252 pages, about 360 source groups, whole groups held out |
| Reported | Correlation 0.80 with F1 on private data, against 0.22 for the model's own confidence; 0.67 on DocILE | Mean error 6.1% for text and **11.3% for layout**: "a much harder problem" | Not compared | [0011](../experiments/0011-quality-and-unknown-forms.md) |
| Use | Pick pseudo-labels; proposed as a way to reject | Sorting material before digitisation | Show and sort pages | Order of manual review |

The numbers of the four cannot be compared: other targets, other data, other splits.

**Riksarkivet's and ours** share the idea of a page-level regression on readable measures, where truth is needed for training only. Theirs asks how good a transcription is. Ours asks whether columns stand in the right places, which bag-of-words F1 cannot see. Agreement between two independent methods, and votes among retrieved pages, have no counterpart in theirs as far as the source shows. Text and recogniser confidence, which theirs uses, have no counterpart here: nothing in this project reads text.

**Which signals need no annotation at all?** Lines found, their support, likeness of the two halves, image measures. **Which need annotated reference pages, but not the page itself?** Retrieval score, residual, votes, agreement with M2-5. **Every trained estimate** needs annotated pages to learn from.

**Calibration.** Logistic regression optimises log-loss and is usually well calibrated without a second step; forests and boosted trees are not always, and a monotone (isotonic) correction needs much data ([scikit-learn's guide](https://scikit-learn.org/stable/modules/calibration.html), [Niculescu-Mizil and Caruana](https://arxiv.org/abs/1207.1403); extracts). No correction step is therefore fitted. Reliability is measured instead.

## Repairing a structure (for a later M4)

| Source | What it does | Relevance | Read |
|---|---|---|---|
| Kleber et al., matching table templates by association graphs (Naver Labs, READ project) | Lines of a **known** template and of the page become nodes; the largest consistent set of pairs is the match. Colinear lines are joined first, to avoid patchy cells. Mean cell match 88% on 142 pages with four layouts. Weighted cliques are named as future work | Same constraints as wanted here: order, and similar distances. Column lines have one dimension, so dynamic programming solves the ordered case exactly and cheaply, where a general clique is hard | Method and results |
| Chen and Lopresti: [rulings in noisy handwritten documents, 2011](https://bibtex.github.io/ICDAR-2011-ChenL11a.html), and a tabular-structure paper by the same authors | Fits all rulings of a page together by least squares; the later paper finds cells with a minimum cut | Fitting a regular model to all lines at once tolerates missing ones. The ICDAR 2013 paper named in the brief (DOI 10.1145/2505377.2505392) was **not found in full text and not read** | Extracts |
| [Clinchant et al., 2019](https://arxiv.org/abs/1906.11901) | Conditional random fields against graph networks for rows and columns in historical registers. Both reach about the same F1, near 89 | Structured prediction without deep features was competitive | Results |
| Finnish migration records, dataset paper | Source of the data used here | Describes the forms and the annotation | Read in Sprint 1.0 |
| Dynamic programming for tables | Used since the 1990s to split a page into tables | Not new in itself; nothing found that combines it with votes of retrieved pages, which does not show that nothing exists | Extracts |

A repair step could join visible lines, retrieved lines and votes under order and spacing constraints, pay for insertions and deletions, and leave the page alone when the gain is small. Whether that is worth building depends on the boundary oracle: [0012](../experiments/0012-boundary-oracle.md).

## What became of the ideas

| Idea | Outcome |
|---|---|
| Gap to a perfect chooser as the measure (ASlib) | Reproduced as a measure |
| Regression forest for choosing (ASlib) | Adapted and tested |
| Weights by the loss of a wrong choice (HYDRA, SATzilla) | Adapted: logistic regression and a forest instead of pairwise trees |
| One quality model per candidate (QUEST) | Adapted: ridge and forest, own inputs. No boosted version of it |
| Distance from the training distribution as inputs (QUEST) | Rejected: 80 more inputs for 1,000 rows |
| Predicted quality as a reason to reject (QUEST) | Adapted: orders pages for review, changes no answer |
| Layout quality from the image alone (Clausner) | Tested in small: the image group as an ablation |
| Pseudo-labels for more training data (QUEST) | Untested; belongs to training data, not to M3 |
| Association graphs, ordered matching with votes, minimum cut | Untested; only the upper limit was measured |
| Neural routing | Rejected |
