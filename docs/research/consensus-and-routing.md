# Consensus among references, and choosing between methods

Searched on 2026-12-23 for Sprint 1.4. Two decisions: which votes should M2 use, and how should M3 choose between finished answers? Most sources were read as search extracts only; the last column says so.

## Consensus (M2)

| Idea | What it says | Used in M2 | Read |
|---|---|---|---|
| [Nielson and Barrett, IJDAR 2006](https://doi.org/10.1007/s10032-005-0002-9); [ICDAR 2003 version](https://scholarsarchive.byu.edu/facpub/484) | Agreement within and between pages of **one known layout** gives a better table template than any single page | The idea of consensus between pages. **Direct precedent**; the difference is that here the pages are retrieved and may have several layouts | Abstracts |
| Multi-atlas segmentation: [survey](https://arxiv.org/abs/1412.3421) | Many annotated images are placed on a new one, and their labels are fused by equal or similarity-weighted votes. Choosing references matters more for equal votes than for weighted ones. The best number is an open, empirical question | The closest methodical relative of M2: retrieve, align, vote | Extracts |
| [Joint label fusion](https://pmc.ncbi.nlm.nih.gov/articles/PMC3837555/) | Independent weights ignore that similar references make the same mistake | The reason for testing one vote per volume or source group | Extracts |
| [Dudani 1976](https://doi.org/10.1109/TSMC.1976.5408784); [review of weighted neighbours](https://arxiv.org/abs/2311.16872) | Weights by distance were reported to help; Bailey and Jain traced that gain to how ties were counted | Ties are defined before the run. No gain from weights was expected when scores are close | Extracts |
| Medoid and coordinate-wise median | A medoid is a real member of the group. A median can combine values that no member has | Both tried. The median only within one pattern and near the representative | Extracts from [other fields](https://arxiv.org/abs/2609.37488) |

**Not used:** probabilistic fusion (STAPLE and relatives) estimates an error rate per annotator, and there are no annotator labels here. Fusing single boundaries by vote would create column patterns that nobody annotated.

## Choosing a method (M3)

| Idea | What it says | Consequence for M3 | Read |
|---|---|---|---|
| Algorithm selection: [Kotthoff](https://arxiv.org/abs/1210.7959), [Kerschke et al.](https://arxiv.org/abs/1811.11597), [ASlib](https://arxiv.org/abs/1506.02465) | The best method per case can be predicted by regression of each score, by classification, or by pairs. Results are compared with the best single method and with a perfect chooser | The framing of M3. Report the share of the gap to the perfect chooser that is closed | Extracts |
| [SATzilla 2012](https://www.cs.ubc.ca/~kevinlb/papers/2012-SATzilla2012-Solver-Description.pdf) | Moved from regression to classification with **weights by the loss** of a wrong choice | Errors between two almost equal answers should cost almost nothing. A regression of the difference does the same | Extracts |
| [Hybrid LLM, ICLR 2024](https://arxiv.org/abs/2404.14618) | A router sends easy queries to a small model by expected quality | Same decision in another field. Its large data do not carry over | Abstract |
| Dynamic selection: [Cruz, Sabourin and Cavalcanti 2018](https://doi.org/10.1016/j.inffus.2017.09.010) | Judge each method by its success on the nearest validation cases | A possible rule without a trained model. It needs out-of-fold results for every reference page | Extracts |
| Mixture of experts | Trains the experts and the gate together | Not suitable: M0+, M1 and M2 are fixed rules with nothing to train | General knowledge, no source read |
| Selective prediction: [Geifman and El-Yaniv](https://arxiv.org/abs/1705.08500), [calibrated selection](https://arxiv.org/abs/2208.12084) | Refuse below a confidence and report risk against coverage | Already in the evaluation (`risk_coverage`). Refusing here means M0+, not silence | Extracts; the first from other papers' accounts |
| Unknown cases: [Sun et al., ICML 2022](https://arxiv.org/abs/2204.06507) | Distance to the *k*-th neighbour flags unknown cases; false alarms at 95% recall is the usual figure | The retrieval score is such a distance. Report false alarms, not only AUROC | Extracts |
| Selection bias: [Cawley and Talbot, JMLR 2010](https://www.jmlr.org/papers/v11/cawley10a.html) | Choosing on the data that are reported can bias as much as the differences being measured | Nested selection for the router, with whole source groups | Extracts |
| Trees on tables: [Grinsztajn et al. 2022](https://arxiv.org/abs/2207.08815) | Trees beat neural networks at around 10,000 rows | No neural router. Here are about 1,000 rows in about 340 groups, so even trees need care | Extracts |

## Riksarkivet's quality prediction

Read on 2026-12-23: HTRflow's `QualityPrediction` step at `ad686f5`, the design note in `htrflow-batch` at `8903519`, and the source of `quality-prediction` 0.1.1 from PyPI (EUPL-1.2). Nothing was run or copied.

| | Their page quality | Proposed router (M3) |
|---|---|---|
| Predicts | How good a finished **transcription** is: bag-of-words F1 | Which of two or three finished **column structures** is better |
| Input | Segmentation, layout, recogniser confidence, text; optional image, n-gram and language-model features | Retrieval scores, votes, alignment, agreement between methods, image measures |
| Model | XGBoost regression, random search, best by mean absolute error; more weight on bad pages | Rule or logistic regression first; trees only if they win |
| Use | Show and sort pages by expected quality | Choose or fall back, automatically |
| Split | The training tool draws 10% of the pages at random unless an external set is given. The README advises to keep a volume together | Whole source groups, nested |
| Without truth at use | Yes | Yes |

**Similar:** page-level regression on interpretable features, truth needed only for training, and models compared with simple baselines. **Different:** theirs is an absolute estimate for one output, ours a comparison of outputs on the same page, where the difficulty of the page largely cancels out. The two complement each other: a wrong column structure can go with a good bag-of-words score, because that score ignores where words stand. That last point follows from the definition and was not measured.

An estimate of structural quality could later be stored next to theirs. It should not reuse the key `page_confidence`, which their design reserves for text quality.

## Novelty

None claimed. Consensus templates, voting over aligned references and choosing among algorithms are all established. No use of them together for columns in historical registers was found, which does not show that none exists.
