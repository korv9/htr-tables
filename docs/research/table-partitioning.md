# How many tables, and where does one end? Literature for Sprint 1.5.4

Searched on 2026-12-23, on top of [related work](related-work.md), [neural segmentation](neural-separators.md) and [choosing separators](line-fusion.md). *Read* says how much was read; most entries are from search extracts and abstracts, and should be read whole before they are quoted elsewhere. Numbers are the authors' own.

## The original study of our data

[Vesalainen et al., 2025](https://arxiv.org/abs/2506.07960), whole text read. Tables are found as boxes by YOLO, with F1 0.97 at an overlap of 0.5. Three things matter here:

- **"The most frequent issue involves two-page tables, which are often detected as two separate tables":** 16 of 192 test images. Joining them is left for later. That is our problem from the other side: they split what is one, M6b joins what are two.
- The right number of tables and columns on 52% of test images. Not comparable with our measure, which also asks for the place of every line.
- How annotators decide between one and two tables is not stated. We find that they do not always agree ([0022](../experiments/0022-division-errors.md)).

## What others do

| Approach | Source | Idea | Complexity | Use for our data | Read |
|---|---|---|---|---|---|
| Table detection | [cTDaR 2019](https://doi.org/10.1109/ICDAR.2019.00243), historical track | Boxes from detectors made for photographs | A network and its training | Low: a box does not say why two tables are one, and boxes cannot lean | Extract |
| | [Robust table detection, 2022](https://arxiv.org/abs/2203.09056) | Names neighbouring tables as the hard case for detectors | Same | Confirms the difficulty | Abstract |
| Split and merge | SPLERGE; [TSRFormer](https://arxiv.org/abs/2208.04921); [SEMv3](https://arxiv.org/abs/2405.11862) | Find all separators, then join cells | A network of its own | M6b does the first half. All assume that one table has already been cut out | Method parts |
| Several tasks in one network | [TableNet](https://arxiv.org/abs/2001.01469), [CascadeTabNet](https://arxiv.org/abs/2004.12629) | Tables and columns as two outputs | New training | M6b already has outputs for left and right sides. A map of the fold or of the table's area would be the next step, with training | Abstract |
| Structured prediction, dynamic programming | Hu et al., table detection as best division of a document | Score every way to cut a page into tables, take the best sum | Small | **High.** The search of M4 and M6b is of this kind; P2 adds the evidence it lacked | Extract |
| | Hidden semi-Markov models of layout | Segments with a length model | Small | Same idea; the search has no length model, and likeness of halves does that work | Extract |
| Graphs | Cells or lines as nodes, relations learned | A network and its training | Low now: with about 20 lines in order, a path is enough | Extract |
| Constrained optimisation | Integer programming over cells | Any rule can be stated | Middle | Not needed: at most three tables, so all cases can be listed | Extract |
| Rules for tables side by side | US patent 12265516 | Gap in the middle, no horizontal line across it | Small | Tested as P1 and as separate signs. A rule alone does harm on printed pages | Extract |
| The gutter | Detection by column histogram (DAAAM 2010), Stamatopoulos, Shafait | Darkness or ink along the fold | Small | Weak here: AUROC 0.71 printed, 0.48 hand-drawn. Many tables run across the fold, so its place does not say whether a table ends there | Extract |
| Known layouts | Kleber et al., 2018: register books matched to known table structures, 88% mean match of cells | A template from the same book series | Small, needs templates | **High for the number of tables;** M1 to M3 did this for columns | Extract |

## What follows

1. A page with all its lines needs a comparison of whole hypotheses, not another detector. That is cheap, since there are only a few.
2. References are more natural witnesses to "how many tables" than to "where is this line". The count survives a bad alignment.
3. Nobody was found who uses retrieved pages only for the number of tables. That is a statement about a short search, not a claim of novelty.
