# Feature Contract of M3

What the router may see about a page, and nothing else. `htr_tables.routing.FEATURES` holds the same list; `tests/test_routing.py` fails when the two differ, when a feature is missing and when an unlisted one is given.

All values exist at inference time: they need the image, the reference index and the finished answers of M0+ and M2-5. None needs the annotation of the page. Agreement is boundary F1 between two *predictions*.

**Cost:** M0+ takes about 0.07 s per page and M2-5 about 0.18 s. The features themselves are arithmetic on what those steps leave behind. Only the image group reads the image again. Measured times: [experiment 0010](experiments/0010-m3-router.md).

| Feature | Origin | Group | Missing | Needs |
|---|---|---|---|---|
| `mean score of five` | M1 stage 2 | retrieval | 0.0 | retrieval |
| `residual of the alignment` | M1 stage 2 | alignment | 0.02 | retrieval |
| `share of reference boundaries matched` | M1 stage 2 | alignment | 0.0 | retrieval |
| `entropy of the vote` | vote of M2-5 | vote | 1.0 | retrieval |
| `agreement of M0+ and M2-5` | M0+ against M2-5 | agreement | 0.0 | both |
| `mean support of M0+ lines` | accepted lines of M0+ | lines | 0.0 | M0+ |
| `best score` | M1 stage 2 | retrieval | 0.0 | retrieval |
| `spread of five scores` | M1 stage 2 | retrieval | 0.0 | retrieval |
| `unexplained rulings` | M1 stage 2 | alignment | 1.0 | retrieval |
| `share of the winning vote` | vote of M2-5 | vote | 0.0 | retrieval |
| `structural patterns` | vote of M2-5 | vote | 5.0 | retrieval |
| `source groups` | vote of M2-5 | vote | 0.0 | retrieval |
| `difference in columns` | M0+ against M2-5 | agreement | 0.0 | both |
| `different number of tables` | M0+ against M2-5 | agreement | 0.0 | both |
| `likeness of the two halves` | M0+ on the opening | lines | 0.0 | M0+ |
| `clear rulings` | candidate rulings | lines | 0.0 | retrieval |
| `share of faint rulings` | candidate rulings | lines | 1.0 | retrieval |
| `contrast` | grey image | image | 0.0 | image |
| `spread of grey values` | grey image | image | 0.0 | image |
| `image width in pixels` | grey image | image | 0.0 | image |
| `proportions of the image` | grey image | image | 0.0 | image |

*Missing* is the value when the step found nothing, for example no reference with enough support. It lies at the bad end of the scale, and is fixed, never estimated from data.

## Meaning and weakness

| Feature | Definition | Weakness |
|---|---|---|
| mean score of five | Mean soft F1 between rulings and the five best references | Low when no reference fits. Not a probability |
| residual of the alignment | Root mean square distance of matched boundaries to the best reference, share of image width | Few matched boundaries give a small value too |
| share of reference boundaries matched | Matched boundaries of the best reference divided by all of its boundaries | Low on faint pages also when the form is right |
| entropy of the vote | Spread of the votes over column patterns, 0 to 1 | 0 also when five references agree on a wrong form |
| agreement of M0+ and M2-5 | Boundary F1 at 2% between the two answers | Says that they differ, not who is right |
| mean support of M0+ lines | Mean share of the table height that the accepted lines cover | High on false lines that are long |
| best score | Soft F1 with the best reference | Correlates strongly with the mean of five |
| spread of five scores | Standard deviation of the five best scores | None noted |
| unexplained rulings | Share of ruling weight on the page without a boundary in the best reference | None noted |
| share of the winning vote | Votes of the winning pattern divided by five | Near duplicate of the entropy |
| structural patterns | Number of different column patterns among the five | None noted |
| source groups | Number of source groups the winning references come from; the count only, never which | Says something about the index as well as the page |
| difference in columns | Absolute difference in number of boundaries between the two answers | None noted |
| different number of tables | 1 when the two answers have different numbers of tables | None noted |
| likeness of the two halves | Similarity of the left and right half of an opening, from M0+ | 0 also when M0+ did not compare halves |
| clear rulings | Number of candidate rulings covering more than half of the ruled height | None noted |
| share of faint rulings | Share of candidate rulings covering less than 40% | None noted |
| contrast | 5th to 95th percentile of grey values | Separate ablation only: may identify a volume or a camera |
| spread of grey values | Standard deviation of grey values | As above |
| image width in pixels | Width of the original image | As above |
| proportions of the image | Width divided by height | As above |

The first six are the core set. The image group is used in one ablation and in no listed router.

## Forbidden

True form, material, true number of tables or columns, any score, geometry derived from the annotation, split or fold, parish, volume, source group identity, page identifier and file name. `describe` has no parameter for any of them. References bring their own annotated columns and source group: that is what the index is made of.

## Provenance

Rows for outer fold *k* are stored in `runs/1.5/rows-k.pkl`, never committed. A page of fold *j* in that file was answered with settings chosen without *j* and *k*, and with references from neither. The file carries a key of the code, the settings and the source groups that shaped it.
