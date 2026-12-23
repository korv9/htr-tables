# Choosing separators: literature for M4 to M7

Searched and read on 2026-12-23 for Sprint 1.5.1, on top of [choosing, predicting and repairing](routing-and-quality.md). *Read* says how much. Numbers are the authors' own; none was reproduced, and none can be compared with ours: other data, other measures.

## Separators in table recognition

| Source | Method | Reported | Cost and limits | Read |
|---|---|---|---|---|
| [TSRFormer, 2022](https://arxiv.org/abs/2208.04921) | Finds separators as lines by regression with a two-stage transformer, not as masks; a second step merges cells | SciTSR F1 99.4; PubTabNet TEDS-Struct 97.5; WTW F1 93.4 | ResNet-18 with pretrained weights, 8 V100 cards | Method, results |
| [SEMv2, 2023](https://arxiv.org/abs/2303.04384) | Separators as instances: one mask per separator by conditional convolution | WTW 93.6; iFLYTAB 93.5 | 17,291 tables in iFLYTAB | Results, part by summary |
| [SEMv3, 2024](https://arxiv.org/abs/2405.11862) | Regresses offsets from key points to the separator, which spares the step from mask to line | WTW 95.1; iFLYTAB 94.4; **cTDaR Historical 89.3** with 600 training images | ResNet-34 pretrained on ImageNet, 4 V100, 100 epochs. The text of the paper says 88.9 where the table says 89.3 | Method, tables |
| [Clinchant et al., 2019](https://arxiv.org/abs/1906.11901) | Text lines as a graph; conditional random field against graph network | Row F1 0.897 and 0.892. Logistic regression without structure "totally failed"; relations between lines mattered, features of single lines did not | Rows only. Columns come from templates | Whole paper |
| Rule-made training data for historical tables, [IJDAR 2023](https://doi.org/10.1007/s10032-023-00437-8) | U-Net trained first on synthetic pages; a small network did best | – | – | Search extract |

## Choosing an ordered set exactly

| Idea | Established use | Here |
|---|---|---|
| Weighted interval scheduling, longest path in a graph without cycles | Textbook dynamic programming. Used since the 1990s to split pages into tables | M4c: lines are nodes, columns are edges |
| Integer programming for tables | Named for general cell structure. No example found for column separators alone | Not needed: with order in one dimension the path is exact in quadratic time |
| Association graphs (Kleber et al.) | A known template against the lines of a page | M4c uses the same kind of agreement, with several retrieved pages instead of one known template |
| Weighted boxes fusion ([Solovyev et al., 2021](https://doi.org/10.1016/j.imavis.2021.104117); extract) | Averages overlapping boxes of several detectors | M4a and M4b are the counterpart for lines. We do not average: a line goes to the ruling |

## Retrieval for documents

[LAD-RAG](https://arxiv.org/abs/2510.07233) and a [survey](https://arxiv.org/abs/2510.15253) (extracts) retrieve pieces of text for a language model. None of what was found passes on column geometry.

## Synthetic training data

[Synthesis in Style](https://arxiv.org/abs/2107.06777), [docExtractor](https://arxiv.org/abs/2012.08191) and [synthetic tables from LaTeX](https://arxiv.org/abs/2506.14583) (extracts) all train on generated pages, for other targets. docExtractor reports use on historical pages without real training data. How this carries over to ruled forms with handwriting is unknown.

## Established, and our own hypotheses

| Established by others | Our hypothesis, tested here or not |
|---|---|
| Relations between lines matter more than single lines | Tested: votes for *columns* are what makes M4 work ([0014](../experiments/0014-m4-fusion.md#ablations)) |
| Exact choice of an ordered set by dynamic programming | Votes of retrieved pages can be the weights of that choice. Tested: better lines, **not** more whole pages |
| Networks find separators well with thousands of tables and pretrained weights | About 1,000 pages without pretrained weights are enough for ruled forms. **Untested** |

We found no work that puts votes of retrieved pages into a global choice of separators. The search was short, and this is no claim of novelty.

## Searches

Table structure recognition with separator regression; SEMv2; SEMv3; TSRFormer; historical tables with graphs; integer programming and separators; dynamic programming and column separators; fusion of line detections; retrieval-augmented document understanding with layout; synthetic historical tables and U-Net. Search engine and arXiv, 2026-12-23. The dataset paper and Kleber et al. were read in earlier sprints.
