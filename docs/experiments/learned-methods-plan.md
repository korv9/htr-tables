# Plan for M5, M6 and M7

**Update, Sprint 1.5.2:** M5 and the pilot of M6 are done ([0016](0016-m5-learned-lines.md), [0017](0017-m6-pilot.md)), and M7 has [a design](m7-design.md). The text below is the plan as it was.

**Status:** proposal, 2026-12-23. Nothing is built, trained or downloaded. Each needs the owner's approval and an own frozen plan. Times and costs are `simulated`: calculated from assumptions named below, not measured.

## Recommendation

**Neural separator segmentation (M6) first, begun as a small pilot. Learned classification (M5) as a one-day control inside the same sprint, not as a sprint of its own.**

| Reason | Evidence |
|---|---|
| Three ways to combine the same evidence end at 50% whole printed pages | M2-5 50.2%, M3 47.9%, M4c 49.6% ([0014](0014-m4-fusion.md)) |
| Learning on such evidence has not beaten a simple rule before | M3: one threshold was as good as four kinds of models ([0010](0010-m3-router.md)) |
| Most is missing where references do not help | Hand-drawn 10.6% of a possible 69.8%; absent forms 4.3% of 48.9% ([0015](0015-line-errors.md)) |
| There the ruling filter judges poorly | AUROC 0.77 among rulings on hand-drawn pages |
| Over a third of the lines missed by both have no candidate | Only better detection can find them |

**Against it:** nothing shows yet that a network trained on about 1,000 pages without pretrained weights sees more than the filters. Annotations differ on lines that are visible, and a network learns that noise too. M5 has one unused strong signal, slope, and costs nothing. If the pilot fails, M5 is what remains.

## M5: learned classification of candidates

| | |
|---|---|
| Question | Do learned weights beat the hand-set ones of M4c, with the same path search? |
| Data | 42,466 candidates inside tables on 1,252 pages, about half of them true. Few independent sources: about 360 groups |
| Input | The twelve kinds of evidence of 0015, slope included, and the retrieval score |
| Models | Logistic regression first. LightGBM second: small trees, group-wise validation. CatBoost only if categories enter, and none do now. scikit-learn's boosting would spare a new dependency |
| Output | A probability per line and per column, used as weights in the path of M4c. Clinchant et al. saw classification without structure fail |
| Validation | Nested, by source group, at most 50 settings |
| Time and cost | Seconds to minutes per fold on the owner's computer, under 1 GB of memory, **$0**. No cloud |
| Success | Printed structure at least 3 points over M2-5, interval above 0, hand-drawn not worse than M3 by 0.02 |
| Expected limits | Same candidates, same evidence, so the same ceiling. Risk of learning the annotators' habits |

## M6: neural segmentation of separators

| | |
|---|---|
| Question | Does a small network find column lines better than filters, most of all on hand-drawn pages? |
| Target | Thin masks drawn from the annotated column boundaries, 2 to 3 working pixels wide; a second channel for table sides |
| Network | **Small U-Net from scratch, 2 to 8 million weights.** Input 1,024 pixels wide, grey. SegFormer needs pretrained weights to be worth it at this size: a later step, with approval of its licence |
| Loss | Cross-entropy with a Dice term; pixels near unruled annotated lines get less weight |
| Use | The mask replaces the ruling array of M4c. Everything after stays the same, so the gain is the network's |
| Data | About 1,000 real pages per outer fold, plus synthetic ones |
| Memory | 4 to 10 GB at batch 4 (assumption). Fits the 16 GB of a T4 |

**Pilot first,** one fold, one setting, 20 epochs. Go on only if, among rulings on hand-drawn pages, AUROC rises from 0.77 to at least 0.85 and printed is not worse.

### Time and cost, calculated

Assumed speed on a T4: 8 to 20 pages per second in training. **This is the largest uncertainty,** and the first thing to measure. Price: (T4 $0.54 + 2 cores and 8 GiB $0.16) × 1.15 for Europe = $0.80 per hour.

| Step | Page passes | T4 hours | Cost | Booked, twice |
|---|---:|---:|---:|---:|
| Speed on T4, L4 and A10, 10 min each | – | 0.5 | $0.50 | $1.00 |
| Pilot: 1 fold, 20 epochs | 20,000 | 0.3–0.7 | $0.25–0.55 | $0.50–1.10 |
| One full outer fold, 40 epochs with synthetic pages | 80,000 | 1.1–2.8 | $0.90–2.20 | $1.80–4.40 |
| **Five outer folds** | 400,000 | 5.6–14 | **$4.50–11** | **$9–22** |

Five folds **do not fit** the limit of $2 per experiment, and at the slow end they would take most of the $24.72 that is left. The owner must decide on that after the pilot. Ways to save: 768 pixels instead of 1,024 (about half the time), fewer epochs, or L4 or A10 if they do more per dollar. Choosing settings by full nesting is not affordable: one setting fixed by the pilot, named as such.

**Expected limits:** folds share handwriting styles and archives; the test of absent forms has 92 pages; lines without ruling cannot be seen; annotation noise.

## M7: retrieval-augmented neural fusion

| | |
|---|---|
| Question | Does a network that also sees where references have lines beat M6 followed by the path of M4c? |
| Input | Page image and one or two extra channels: votes for lines and for sides, placed by M1 |
| Network | That of M6. The channels are dropped at random in training, so that it also works without references |
| Trap | References for training pages must exclude the page's own source group, as in M1. Otherwise the network learns to copy |
| Cost | About 1.2 times M6, plus alignment for all pages, which exists for the nested folds already |
| When | Only if M6 beats the filters **and** M4c on top of M6 still leaves a gap on known forms |

## Synthetic training data from the CC BY annotations

**It looks possible.** The annotations of TurkuNLP carry CC BY and hold table outlines and cells for 1,440 training and development pages. Column positions, row heights and page proportions come from there. No pixel of a restricted image is needed.

| Step | Source |
|---|---|
| Layout | Annotated geometry, with small random changes |
| Rulings | Drawn: gaps, double lines, faint ink, slant and bend |
| Paper, stains, bleed-through | Procedural noise |
| Writing | Random pen strokes in the cells. Fonts would need their licences checked |
| Hand-drawn forms | Uneven lines with more bend; the weakest part of the idea |

Rules: attribution to TurkuNLP in every set; layouts from training folds only, never from the outer fold or the test set; synthetic pages labelled as such; a result on them is never reported as quality. Such pages could be published with attribution, unlike the images. If paper texture were taken from real pages, that would no longer be so.

The cost is about 0.1 to 0.3 s per page on a processor (assumption): 10,000 pages in under an hour here, free. Whether it helps is unknown; literature reports help for other targets ([notes](../research/line-fusion.md#synthetic-training-data)). **Test:** the pilot with and without synthetic pages.

## Before the first GPU run

1. Upload the training and development images, 2.3 GB once: `cloud upload finnish-images`, then `verify`. The terms and what is uncertain about them: [dataset record](../datasets/finnish-migration.md#cloud-processing).
2. Measure speed, memory, start and cost per 1,000 pages on T4, L4 and A10, with the real network. Pick by dollars per epoch.
3. Freeze the plan. Decide with the owner on the limit per experiment.
