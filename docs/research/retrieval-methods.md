# Methods for finding and placing a known layout

Searched on 2026-12-23 for Sprint 1.3. The decision: which few techniques should M1 use, given that the outer sides of a table are unreliable ([experiment 0003](../experiments/0003-outline-study.md))? How much was read is stated for each source; most were read as search extracts only.

## The problem in one paragraph

After the slant is removed, a ruled page is a row of positions on a line, each with a strength. A reference is another such row plus the annotated columns. The two differ by a scale, a shift, missing rulings, false rulings and a slightly different gap at the fold. This is a **one-dimensional** partial matching problem with two main unknowns, which is why most of the listed machinery for images and point clouds is larger than needed.

## Chosen

| Technique | Why | Where in M1 |
|---|---|---|
| Joint search over reference, scale and shift | Neither a table outline nor a separate localisation step is needed. With 961 positions and about 1,000 references it is one matrix product, so it can be exhaustive | Stage 1 |
| Tolerant, truncated distance: a boundary earns less the farther the ruling is, and nothing beyond a limit | The one-sided, truncated form of chamfer matching. A missing ruling costs a fixed amount and cannot pull the frame | Both stages |
| Charge for both sides: boundaries without ruling **and** rulings without boundary | Otherwise dense templates fit everything | Score, a soft F1 |
| Monotonic one-to-one matching by dynamic programming | Keeps the order of columns, and one ruling cannot serve two boundaries | Stage 2 |
| Trimmed least squares, repeated, held by weak springs | The idea of trimmed ICP: fit only matched pairs. The springs stop few or bunched pairs from stretching a table | Stage 2 |
| Price and limits for scale, shift and changed proportions | Rejects transformations that no scan could cause | Both stages |
| Coarse to fine, with a short list | The usual order in image retrieval. The gain is measured, not assumed | Between the stages |
| Competing hypotheses | The best reference with one table and the best with two are always both examined | Stage 2 |

## Considered and left out

| Technique | Reason |
|---|---|
| Dynamic time warping, also with open ends | Stretches every stretch of the page freely. Column widths are what tells forms apart, so free stretching removes the signal. One-to-one matching under a rigid scale keeps it |
| Matching sequences of column widths or width ratios | Free of scale and shift, but one missing or false ruling changes two widths and all later comparisons. Measured as a descriptor in [0004](../experiments/0004-m1.md) |
| RANSAC over pairs of lines | Samples what stage 1 can enumerate. It would add randomness without saving time |
| Geometric hashing | Pays when there are very many models. There are about 1,000 references |
| Association graphs and maximum cliques ([Kleber et al., ICFHR 2018](https://repositum.tuwien.at/handle/20.500.12708/922)) | Built for one known template with horizontal and vertical lines. Clique search over 1,000 templates is costly, and horizontal rulings are weak in this material |
| Matrices of line relations ([Fan and Chang, ICDAR 2001](https://www.academia.edu/42735649/Form_document_identification_using_line_structure_based_features)) | Precedent for identifying a form from its lines. Needs the crossings |
| Affine or projective registration in two dimensions | Slant is already modelled as a line over the page. Two more unknowns would give wrong templates more freedom |
| Learnt embeddings | Need separate approval (M4) |
| Vector database | About 1,250 short vectors. Exact search takes milliseconds |

## Sources and how much was read

| Source | Read | Relevant point |
|---|---|---|
| Fan and Chang, *Form document identification using line structure based features*, ICDAR 2001 | Search extract | Forms can be identified from line crossings and distances alone. **Precedent for retrieving a form by its rulings** |
| [US 5293429](https://patents.google.com/patent/US5293429), [US 6970601](https://patents.google.com/patent/US6970601B1/en), [US 8559729](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8559729) | Search extracts | Coarse comparison by line counts first, then positions; comparison of relative line positions with stored form models; an unmatched form becomes a new model. **Precedent for two stages and for flagging unknown forms** |
| Kleber et al., ICFHR 2018 | Relevant sections (Sprint 0.2) | Template known in advance; 88.28% mean cell match on five layouts |
| [Clinchant et al., arXiv 1906.11901](https://arxiv.org/abs/1906.11901) | Search extract | Hand-drawn tables vary in column width and need a more flexible matcher |
| [Chetverikov et al., *Trimmed ICP*, ICPR 2002](https://doi.org/10.1109/ICPR.2002.1047997) | Search extract | Least trimmed squares for partial overlap. Depends on a good start, which stage 1 supplies |
| [Schönberger et al., ACCV 2016](https://microsoft.com/en-us/research/?p=610107) | Search extract | Voting for transformations instead of RANSAC; verification is usually the slow part of retrieval |
| [Two-stage re-ranking for landmarks, arXiv 2003.11211](https://arxiv.org/abs/2003.11211) | Search extract | **Contradicting evidence:** geometric verification can harm ranking when partial matches inflate the count. Hence the charge for unexplained rulings |
| [Dynamic boundary time warping, arXiv 2010.14464](https://arxiv.org/abs/2010.14464) | Search extract | Partial matching with free ends |

## Novelty

The parts are old, and finding a form by its line structure is at least 25 years old. No work that combines retrieval from annotated historical pages, joint placement without a table outline and evaluation on unseen volumes was found in the searches of 2026-12-22 and 2026-12-23. That is not evidence that none exists.

## Search log

2026-12-23, web search: form identification by line structure; historical table template matching with association graphs; subsequence dynamic time warping; trimmed ICP and partial overlap; retrieval with geometric verification for documents; retrieval-based table recognition in historical registers 2025–2026. No third-party code was read or copied.
