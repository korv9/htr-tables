# Evidence and reuse audit

Reviewed 2026-12-24 against main `1ba7a89`. This is a review of published outputs and selected implementation paths. It does not certify every historical run, independently transcribe pages or reproduce training. The Finnish test split remains sealed.

**Which contribution survives a change of source?** The strongest contribution is a way to measure losses between locating a cell, reading it and assigning it to the intended field. The Stockholm example demonstrates inspection of those steps. The evidence supports an applied research sample. General register extraction, automatic acceptance and labour savings remain open questions.

## Contribution map

| Area | Work in this repository | Inherited method or external dependency |
|---|---|---|
| Structure | Grouped comparisons of lines, automatically retrieved annotated examples, routing, learned separators and table partitioning. The [partition classifier](../models/cards/m6b-p4.md) combines geometric and retrieval evidence. | Template alignment and consensus have [precedents](related-work.md). Finnish annotations come from TurkuNLP. A known form catalogue changes the information available at inference. |
| Training | Trained separator networks across folds, a [row pilot](../experiments/0029-neural-rows.md), and [adapted a date reader](../experiments/0039-learning-from-finnish-dates.md). Tested transfer and forgetting. | Pretrained visual features and readers. [Weight interpolation](../experiments/0045-weights-on-the-way.md) applies WiSE-FT to handwriting. No foundation model was trained here. |
| Recognition | Compared supplied crops against automatic geometry on common targets, constrained decoding by date format and audited errors. | [Reader definitions](../../src/htr_tables/readers.py) identify third-party models. Swedish Lion, the Finnish reader and the table-cell reader are external. OccCANINE supplies occupation codes. |
| Review and delivery | Compared review priorities, preserved coordinates and raw values, built local HTRflow steps and a browser review page. | [Code provenance](../engineering.md#provenance-of-reused-code) identifies earlier ledger, alignment and sampling code adapted here. [HTRflow](../htrflow-cells.md) is external. |

Matching the earlier ledger implementation is a regression check. Applying a published method to these data is an adaptation. Neither establishes replication of a paper's numerical results. Keep model identifiers, rejected variants, infrastructure proposals and sprint chronology in the [index](../experiments/README.md) and [history](../sprints/README.md). The [report](report.md) follows the decisions a researcher faces.

## What the evidence permits

| Potentially misleading reading | Qualification and evidence |
|---|---|
| “Unseen volumes” applies to every result. | [Finnish grouping](../experiments/protocol-v1.md) connects parish, place and repeat scans. Fold exclusion limits direct leakage. Repeated outer-fold inspection still informed architecture and thresholds. Published reader exposure is unknown. The [rehearsal](../experiments/0044-rehearsal-of-the-final-test.md) is development evidence. |
| A high boundary score means a usable row. | [Whole pages](../../results/segmentation/methods.csv), [linked cells](../../results/segmentation/cells.csv) and [delivered digits](../../benchmark/reading-1.5.7.json) use different units. Exact numbering and linked identity also differ. Compare automatic methods on the same inputs. Keep true geometry as a diagnostic. |
| Thousands of dates imply thousands of independent tests. | [0033](../experiments/0033-reading-dates.md) reports 69 groups with effective size 21.5 under unequal weights. Group intervals cannot cover selection or training-seed variation. Repeated pages, writers and forms can induce further dependence. |
| The best mixture is a confirmed Swedish improvement. | The [primary reserve contrast](../experiments/0045-weights-on-the-way.md) included zero. Other contrasts have different status. One seed per arm, multiple shares, same form and selection on Finnish scores limit inference. The reserve is now used. |
| The dataset summary of 2,444 DARE cells is the evaluation denominator. | It describes the initial sample. See the [acquisition history](../datasets/acquisitions.md) and detailed [registry](../datasets/registry.md). The [744](../../results/handwriting/swedish-dates-by-reader.csv) and [1,775](../../results/domain-adaptation/new-swedish-dates.csv) exports have 41 and 31 distinct volume IDs respectively, with no shared ID. This check cannot exclude pretraining overlap. Date-only sampling bypasses blank detection. |
| The Stockholm export contains 405 identified people. | [405 printed rows](../../results/rotemansarkivet/records.csv) include 347 normalised dates. A row can be blank or contain multiple entries. “By eye” in the [export](../../results/rotemansarkivet/README.md) refers to an assistant. Model comparisons and register matches do not validate the scan. |
| A confidence of 0.99 means one error in a hundred. | [Review simulations](../experiments/0043-which-dates-to-check.md) evaluate ranking and combined scores on specific samples. Calibration does not transfer automatically to a guided ledger reader. Compare the [disputed dates](../person-records.md). |
| Occupation codes withstand real transcription errors. | [Synthetic corruption](../experiments/0047-occupations-to-codes.md) preserves the presence of a title. Parsing a title as a name removes it before coding. Measure omissions as well as code agreement. |
| The final Finnish run is approved. | [Protocol v2](../experiments/protocol-v2.md) says proposed. The [Swedish protocol](../experiments/swedish-validation-protocol-v1.md) separately proposes four folios and 400 sampled cells. Its fields do not validate names and occupations. |

## Engineering and downstream risk

The [dataset registry](../../benchmark/datasets.json) and [acquisitions](../datasets/acquisitions.md) distinguish rights and versions. Finnish annotations are CC BY, images restricted. Swedish DARE is CC BY 4.0. The credited ledger permits reuse. Keep restricted registers local and separate. A repository licence cannot confer dataset rights.

The [wheel boundary](../adr/0025-library-and-studies.md) and [CI](../../.github/workflows/ci.yml) make the reusable parts testable without training. The [synthetic example](../../scripts/example.py) exercises layout and serialisation. Reproduction of historical scores additionally depends on exact manifests, checkpoints and optional environments. [Cloud bookings](../cloud.md) include failed attempts. [Partition timing](../models/cards/m6b-p4.md) excludes earlier inference. Neither is a cost per verified record.

The [adapter](../htrflow-cells.md) supports folio-level resumption. Pin the version and test exported row and column identity after a round trip. HTRflow PAGE and the project's own PAGE writer preserve different information. The [publisher](../../src/htr_tables/experiments/publish.py) indexes date records by row ID. A duplicate key could overwrite an earlier item before export. Check uniqueness before that join on future runs. The [review page](../../src/htr_tables/experiments/review_page.py) uses local storage. Use separate browser profiles for independent readers and retain downloaded answers before clearing storage. The existing blind strip sample is not the proposed stratified validation study.

**Measured** losses include misassignment, lower linked-cell recovery on hand-drawn pages and higher error on some date types. **Risks to investigate** include selective loss of damaged pages, uncommon names and struck entries. If cancelled entries represent moves, excluding them could distort mobility estimates. If spelling variants reduce linkage, apparent attrition could rise. Before longitudinal use, report omissions, false links and unmatched rates by source, period, field and flag. Check a random sample of accepted and rejected links against the scan. Preserve crossings and competing readings. A normalised date alone cannot establish event meaning.

## Public context and decisions

Evidence from public material only. No internal requirements or institutional adoption are inferred.

| Source and reading depth | Public evidence | Implication for this project |
|---|---|---|
| [Riksarkivet annual report 2024](https://riksarkivet.se/files/2024/09/arsredovisning-2024.pdf#page=30), official report, search extracts | Describes the AI lab and data services unit and transcription for HTR. | Source-linked training examples are relevant. The specific review workflow here is a hypothesis. |
| [Swedish Lion model card](https://huggingface.co/Riksarkivet/swedish-lion-trocr-large-handwritten-char) and [data collection](https://huggingface.co/collections/Riksarkivet/swedish-lion-training-and-evaluation-datasets), living resources, card sections and collection extract | Published model variants, baseline, source subsets and domain caveats. | Keep model revisions and per-source results. Line error rates cannot predict cell assignment. |
| [HTRflow](https://github.com/AI-Riksarkivet/htrflow/tree/ad686f558be9dbe9bfa619dd3572f6bafc785a06), [batch](https://github.com/AI-Riksarkivet/htrflow-batch/tree/8903519036c5a9601e2731d2032ed1906d5be87b), [ra-atr](https://github.com/AI-Riksarkivet/ra-atr/tree/c09a9782f641c78d33d769c30d2113bb137009d0), code, README sections or search extract for ra-atr, HEADs recorded at review | Pipeline execution, batch campaigns under development and collaborative HTR are distinct public efforts. | Local steps are implemented. Batch deployment and exchange of corrections with another application remain proposals. |
| [SwedPop databases](https://swedpop.se/databases/), [IDS documentation](https://swedpop.se/wp-content/uploads/2021/08/Documentation-SwedPop-IDS.pdf), [code schemes](https://swedpop.se/data-description/), official documentation, extracts and HISCO section | Longitudinal and cross-sectional data, harmonised variables and occupational classification. | First document a mapping on invented examples separating observation, event, interpretation and code. No compatible ingest or valid person link is demonstrated by this mapping. |
| [Passau register study](https://arxiv.org/abs/1906.11901), 2019 preprint abstract, [census pipeline](https://doi.org/10.1007/s10032-023-00428-9), journal search extract, [Finnish work](related-work.md), prior reading notes | Row and column modelling and census extraction have international precedents. | Compare tasks and available supervision before comparing numbers. The controlled loss analysis is more informative here than a novelty claim. |
| [Stockholmskällan 8502](https://stockholmskallan.stockholm.se/post/8502), catalogue and rights section | Reuse with attribution. | Keep the credit with crops, outlines and the local viewer. |

Search log, 2026-12-24. Living pages are dated by access where publication dates were unavailable. Queries in table order included the following.

```text
site:riksarkivet.se AI-labbet datatjänster HTR annotering
site:huggingface.co Riksarkivet Swedish Lion evaluation datasets
site:github.com Riksarkivet htrflow-batch htrflow
site:github.com/AI-Riksarkivet annotation correction HTR review
site:swedpop.se harmonisation linkage HISCO
site:swedpop.se longitudinal record linkage rotEmansarkivet database
historical tables extraction population registers TurkuNLP census table recognition arxiv
site:stockholmskallan.stockholm.se 8502 rotEmansarkivet
```

## Priorities

| Priority and action | Scientific value and relevance | Credibility and usability | Effort, compute and complexity |
|---|---|---|---|
| P0. Keep denominators, assistant labels and approval status visible wherever figures travel. Reconcile generated summaries at the next authorised export. | High for all comparisons | Prevents false validation claims | Low, CPU only, low risk |
| P1. Independently transcribe and adjudicate the proposed Swedish sample after approval. | Highest for the application | Establishes a human reference within one volume | High human effort, low compute, moderate coordination |
| P1. Have another reviewer reproduce a public row from a fresh checkout and compare the schema and IDs. | High for infrastructure reuse | Tests the handoff beyond synthetic CI | Moderate setup, local inference, low complexity |
| P2. Time blinded review against simple rules with random audits of unflagged fields. | High for labour and selection bias | Tests whether ranking saves work | Moderate human effort, little compute, moderate design risk |
| P3. Consider another volume and a field mapping before batch integration. | Tests external validity if rights and references exist | Extends scope after validation | High access and annotation effort, variable compute, high integration risk |

The current evidence justifies stopping model development for now. A stronger reason to train again would be an independently measured, recurring error that survives simpler corrections.
