# Methods for finding ruled tables on a CPU

Searched and read on 2026-12-22 and 2026-12-23 for Sprint 1.2. The question was which few techniques deserve an implementation, given these measured properties of the training pages:

- 88 to 92% of annotated inner boundaries on printed pages, and 88% on hand-drawn ones, have a visible line over more than half of their height.
- Rulings are nearly straight: one straight line fits 99% of boundaries within 0.6% of table width. 23% slant by more than 2% of table width, and the slant changes across a page.
- 79% of training pages show two tables side by side on an opening.
- On hand-drawn pages a quarter of the outermost sides have no line at all; the paper edge is the side.

## Chosen

| Technique | Why | Used in |
|---|---|---|
| Local threshold and morphological opening with long thin kernels | Standard, two understandable parameters, milliseconds per page | M0, M0+ |
| Black-hat ridge filter: dark strokes with brighter paper on **both** sides | A paper edge or scan border is a one-sided step. A threshold turns it into a line, a ridge filter does not | M0+ |
| Radon-type sum over horizontal bands and small slopes | Adds up broken pieces wherever the breaks are and tolerates slant. Equals a projection profile when slope is 0 | M0+ |
| Slope as a linear function of position, then a second search near it | One robust fit replaces a separate deskewing step and covers mild perspective | M0+ |
| Least-squares line fit per ruling | Position between pixels, and corrects a systematic error of the search (see the [experiment](../experiments/0002-m0-plus.md)) | M0+ |
| Connected components | Simplest honest table finder | M0 |

## Considered and left out

| Technique | Reason |
|---|---|
| Probabilistic Hough | Votes single pixels, random by design, and returns many fragments that must be merged by further rules. The band sum gives the same evidence without randomness |
| LSD and other segment detectors | Return short segments, two per ruling (one per edge). Merging becomes the real method |
| RANSAC | Useful for few points with many outliers. Here the search already gives a good start and least squares is enough; the slant field uses two rounds of trimming |
| Directional single-connected chains ([Zheng et al., ICDAR 2001](https://bibtex.github.io/ICDAR-2001-ZhengLDP.html)) | Handles breaks and slant through run lengths. A credible alternative; more code for the same goal. Abstract read only |
| Parallel-line decoding with hidden Markov models ([Zheng, Li and Doermann](https://lccd.umiacs.umd.edu/node/13497)) | Finds all lines jointly, needs training. Worth a look if false lines remain the main error. Abstract read only |
| Graph of line crossings | Horizontal rulings are too weak: on half of the hand-drawn pages the crossing signal is near zero. Tested as a filter instead |
| Full dewarping | Lines are straight within 0.6% of table width, so there is little to gain |
| Learnt detectors (SLANet-1M, TableNet, YOLO keypoints) | Need pretrained weights or training, which are not approved |

## Existing software

| Software | Licence | Finding |
|---|---|---|
| [TurkuNLP/htr-table-pipeline](https://github.com/TurkuNLP/htr-table-pipeline) | Apache-2.0 | Its deskewing finds page corners with two trained YOLO models. No classical line code to reuse |
| [taulu](https://github.com/GhentCDH/taulu) 3.0.2 | MIT | Closest active CPU tool: thresholding, morphology, a cross-shaped kernel and grid growing. Needs an annotated header image per form, so it is not automatic in our sense. Not used |
| [DALAI Table_segmentation](https://github.com/DALAI-project/Table_segmentation) | MIT | OpenCV line detection; the README says parameters need adjusting per dataset. Not used |
| `korv9/swedish-historical-htr`, `ledger_table.py` | Owner's code | The idea of fitting one line per ruling over horizontal bands comes from here. The code was written anew, because the original fixes the number of rows and columns of one form |

No third-party code was copied.

## Related results

- [Kleber et al. 2018](https://doi.org/10.1109/icfhr-2018.2018.00046) match the detected lines of a page to a known template and find the table at the same time. That is a precedent for recommendation C in Sprint 1.2: use the structure to find the outline, instead of finding the outline first.
- Kefali et al. (Computer Science, 2020) combine rulings and white space for scanned Algerian school-leaving transcripts. Their localisation starts by finding the page frame. Their scores come from other data and other definitions and cannot be compared with ours.
- [TableVision](https://arxiv.org/abs/2610.17448) (October 2026, preprint) recovers column structure in historical statistics by checking that columns add up to their totals. Migration records have no such totals.
