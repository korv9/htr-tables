# Design: a digit classifier against general readers

**Status:** feasibility only, 2026-12-24. **Nothing was run.** `swedish-historical-htr` was read, not changed. No file of ARDIS or trained on it left the owner's computer.

## Question

Does a small network trained on four-digit years from another country beat general readers on the years in our cells?

## What exists

| | |
|---|---|
| Models | M0, M1 (one digit classifier shared by four places), M2; three seeds each, about 1.5 MB, in the ignored `runs/s16/` of that project |
| Accuracy on its own test years | M0 90.9%, M1 93.4%, M2 92.2% (as recorded there) |
| Input | Grey, scaled with proportions kept, inverted, padded with 0 |
| Output | Always four digits. It cannot say "no year" |
| Seen in training | 1891 to 1978 |
| Rights | ARDIS is for research only and may not be passed on. Whether trained weights are covered is **not settled**; they are treated as restricted |

## What fits

| Four-digit years in our cells | Development | Evaluation | Reserve |
|---|---:|---:|---:|
| 1891 to 1978: M1 has seen such years | 169 | 325 | 413 |
| 1880 to 1889: third digit 8 was never seen | 91 | 189 | 110 |
| Other, nearly all 1800 to 1879 | 253 | 399 | 294 |

- Only 50 of 9,445 cells hold a year alone. In the others **the year must be cut out of `28/8 1874` first**, and we have no annotation of where it begins. A rule such as "the right-hand 60%" would be a new source of error.
- Two thirds of the years lie outside what the classifier has learned.
- General readers already do well there: on 900 dates with a full year `fin` ends with the right year in 88%, `lion` in 75%, `ctc` in 72% (`post-hoc`, annotated cells).

## Judgement

**Feasible, small and lopsided.** It would have to run on the owner's computer, on at most 325 evaluated years, after a step that cuts out the year, against a reader that is right in 88%. A fair test has three parts: the years M1 has seen, the years it has not, and the same crop of the year for all readers.

It would tell whether a specialised classifier survives a change of archive, which is a good question. It would not improve this pipeline, since days and months are the weak part. Suggested: after the adaptation of `fin`, as a small local experiment.
