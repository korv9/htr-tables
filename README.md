# htr-tables

From scanned Nordic population registers to structured, traceable information: tables, cells, handwriting and links to registers, on volumes that the system has never seen.

The methods are developed and measured on Finnish migration records. The Swedish application is **Rotemansarkivet**, the ward ledgers of Stockholm. **No accuracy has been measured on its pages**, since nobody has transcribed any; the [protocol](docs/experiments/swedish-validation-protocol-v1.md) for that is written, not run. Swedish dates from another collection, DARE, have been measured.

![A folio of the Stockholm ledger](docs/figures/ledger_anatomy.jpg)

*Source: Stockholms stadsarkiv, Rotemansarkivet, via Stockholmskällan (post 8502), CC BY. Scaled, labels added.*

**Problem.** Archives hold millions of pages of ruled tables filled in by hand. A reader of handwriting gives text; it does not say *who* the text is about or *which column* it stands in.

**Solution tried.** Find columns, tables and rows first, cut the cells, read them with published readers, and keep for every value its place in the picture, its confidence and its origin.

**Questions.** How well do published readers cope with table cells of two countries? How much of the error is the reader's? What do knowledge of the form, training and annotation each give? Which answers should a person check?

**Result so far.** Dates right on single cells:

| | Swedish (DARE) | Finnish, new parishes |
|---|---:|---:|
| Best published reader | 78% | 58% |
| Allowed to write dates only, no training | 86% | 66% |
| And a quarter of the way to weights trained on 3,927 Finnish dates | 86% | **78%** |
| *The three rows above on 31 Swedish volumes read only once* | *78, 87, 88%* | – |

A small network draws all columns right on 62% of printed and 40% of hand-drawn Finnish pages. **People must still check every record.** The whole story: [research report](docs/research/report.md).

**[All results as tables](results/README.md)**, among them [405 rows of the Stockholm ledger](results/rotemansarkivet/records.csv) with names, occupations, dates of birth, confidence and places on the scan.

[Try it](#try-it-without-data) · [Results](results/README.md) · [Findings](#findings-so-far) · [Limits](#limits) · [Architecture](docs/architecture.md) · [Models](docs/models/README.md) · [Datasets](docs/datasets/registry.md) · [Experiments](docs/experiments/README.md) · [Sprints](docs/sprints/README.md)

**This is research, not a product.** All results are from cross-validation on training pages; the official test pages have never been viewed or evaluated, only checked as files. No result has been confirmed by anyone else. The project is independent: it is not made, commissioned or endorsed by Riksarkivet, Stockholms stadsarkiv, SwedPop or any other institution.

## Findings so far

**Status:** measured on training pages from held-out volumes (Sprints 1.2 to 1.5.7). F1 is for column boundaries; *whole* is the share of pages with every column right.

| Method | F1, printed / hand-drawn | Whole, printed / hand-drawn |
|---|---|---|
| M0+: line detection | 0.825 / 0.793 | 9% / 11% |
| M2-5: retrieved references | 0.892 / 0.588 | 50% / 0% |
| M3: chooses one of the two per page | 0.901 / 0.792 | 48% / 11% |
| M6b: small neural network, no references | 0.941 / 0.882 | 60% / 38% |
| **M6b-P4: the same lines, better divided into tables** | **0.960 / 0.925** | **62% / 40%** |

Retrieval helps on printed forms and harms hand-drawn tables. A network trained on column lines does better on both, one training per fold. It is still wrong on four of ten printed pages and six of ten hand-drawn ones, mostly because of single extra lines and sides of tables that are hard to place. References come back for one question: how many tables are there? Nothing has been confirmed on the sealed test pages; in a rehearsal on 188 development pages the last method got 57% of all pages whole, M3 32% ([0044](docs/experiments/0044-rehearsal-of-the-final-test.md)). See [experiments](docs/experiments/README.md) and [hypotheses](docs/research/hypotheses.md).

**Cells.** Given true rows, 82% of the cells on printed pages and 76% on hand-drawn ones are right, and 61% on pages where some column is wrong. With rows found automatically, 45% and 37% end up with the right person and variable. That is not enough for use without review, and rows are the weak part ([0026](docs/experiments/0026-automatic-rows.md)). A network for rows helped little in a pilot on one fold: 47% and 41%, against 46% and 35% on the same pages ([0029](docs/experiments/0029-neural-rows.md)).

**Text.** Three published readers were tried on 4,063 dates. The best, from the National Archives of Finland, gets every digit right in 64% of the annotated cells. Through the automatic chain 52% are right *and* belong to the right person and variable. The reader is now the largest cause of loss ([0033](docs/experiments/0033-reading-dates.md)), and hardly any record can skip review ([0034](docs/experiments/0034-confidence-and-review.md)). On Swedish dates of another collection the same reader is also the best, 78% against 73% for Swedish Lion ([0035](docs/experiments/0035-dates-across-datasets.md)).

**Reading better.** A reader that may only write possible dates gains 7 to 8 points in both countries ([0037](docs/experiments/0037-dates-written-by-the-calendar.md)). Training on Finnish dates helps there and costs 12 points on Swedish ones; a mixture of old and new weights keeps the gain and forgets nearly nothing. **On 31 Swedish volumes that nobody had read,** the guide gave +8.8 points, half-way weights +0.3 and not the +1.7 seen before, a quarter of the fully trained weights +1.5 ([0045](docs/experiments/0045-weights-on-the-way.md)).

![Dates and running text by share of the trained weights](docs/figures/blending.png)

**Annotating and checking.** 203 cells chosen at random give two thirds of the gain of 4,063 ([0042](docs/experiments/0042-which-cells-to-annotate.md)). Where two readers disagree, errors are most common: the 10% most doubtful Swedish cells hold 55% of the errors ([0043](docs/experiments/0043-which-dates-to-check.md)). If only some records can be checked, begin with those without a usable value, then the least sure: on Finnish records that is, up to 20%, as good as knowing the errors ([impact review](docs/research/impact-review/results.md)).

**Names, occupations and places.** The same reader gets 11% of the letters wrong in Finnish tables, better than a reader made for table cells. A list of known words mends closed columns and never names ([0046](docs/experiments/0046-names-occupations-places.md)). In the Stockholm ledger 80 of 101 words of names agree with one reading by eye, made by the assistant ([0048](docs/experiments/0048-names-in-the-ward-ledger.md)). A published model turns occupations into HISCO codes and bears one wrong letter in ten ([0047](docs/experiments/0047-occupations-to-codes.md)). How this stands beside earlier research: [methods compared](docs/research/methods-compared.md).

![Names in the Stockholm ledger and three readers](docs/figures/ledger_text.jpg)

**The Stockholm ledger.** Dates of birth on 15 folios go through HTRflow to records with place, reader and confidence, all marked unverified. Networks trained on Finnish pages find only part of its cells ([0041](docs/experiments/0041-the-chain-on-a-swedish-ledger.md)).

![From page to cells](docs/figures/cells_steps_invented.png)

## What did not work

- **Retrieved references** copied from similar forms: worse than plain line detection on hand-drawn tables, 0.588 against 0.793 ([0010](docs/experiments/0010-m3-router.md)).
- **A learned judge of single lines** (M5) and **bent lines in bands** gave no useful gain ([0016](docs/experiments/0016-m5-learned-lines.md), [model comparison](docs/models/model-comparison.md)).
- **M6b failed one of its own six conditions,** and was made the main method as a documented exception ([ADR index](docs/adr/README.md)).
- **Skipping review:** no signal finds cells or readings that are safe to accept unseen ([0028](docs/experiments/0028-can-cells-be-trusted.md), [0034](docs/experiments/0034-confidence-and-review.md)).
- **Choosing cells to annotate** by doubt, variety or both: no better than chance ([0042](docs/experiments/0042-which-cells-to-annotate.md)).
- **Training alone:** the reader forgot Swedish dates and made twice as many errors in running text ([0039](docs/experiments/0039-learning-from-finnish-dates.md), [0040](docs/experiments/0040-what-the-reader-forgets.md)).
- **Saved annotation work** has not been shown, and is not claimed.

## Limits

- One collection carries all measurements of tables, two those of dates. Transcribed training cells are nearly all dates; names, places and occupations rest on 695 cells, and on 36 rows of the ledger read by eye by the assistant.
- Choices were made on the same training pages that results come from, though always on inner folds. The numbers are exploratory.
- The Swedish part rests on one volume that has been looked at in full, and on rules made for its form.
- Rights to the images forbid showing real Finnish pages. Pictures of pages here are drawn by code, except for the Stockholm ledger.

More: [data gaps](docs/research/data-gaps.md).

## Architecture

```mermaid
flowchart LR
  A[Scan] --> B[Column lines: U-Net, M6b] --> C[Division into tables: P4] --> D[Rows: R3] --> E[Cells]
  E --> F[Handwriting: published readers] --> G[Fields] --> H[Review by people] --> I[JSON, PAGE, HTRflow]
  G -.-> R[Register records, kept apart] -.-> H
```

Every stage hands on the place in the picture, a confidence and its origin. What a model read, what a register says and what a person has verified are separate fields. [Architecture](docs/architecture.md), [stages and sources](docs/source-profiles.md).

`htr_tables` is the library. `htr_tables.experiments` holds the studies behind the numbers, and the library never imports them ([ADR 0025](docs/adr/0025-library-and-studies.md)).

## Documentation

| Read | For |
|---|---|
| [Results as data](results/README.md) | Predictions, scores, learning curves and costs as CSV; what stays local and why |
| [Research report](docs/research/report.md) | Questions, answers, failures, bottlenecks and suggestions, on two pages |
| [Architecture](docs/architecture.md) | Methods M0 to M6 and what is and is not unsupervised |
| [Models](docs/models/README.md) | Every model compared, with cards, costs and decisions |
| [Protocol](docs/experiments/protocol-v1.md) | How success, failure and doubt are defined |
| [Evaluation](docs/evaluation.md) | Coordinates, matching, metrics and what they can tell |
| [Cells](docs/cell-evaluation.md) and [HTRflow](docs/htrflow-cells.md) | What a right cell is, and how cells are handed on |
| [Related work](docs/research/related-work.md) | What others did first |
| [Objectives](docs/research/project-objectives.md) | Where the project began, and eight research questions: what is measured, what is not |
| [Datasets](docs/datasets/registry.md) | Purpose, rights, truth and limits of each |
| [Source profiles](docs/source-profiles.md) and [register linkage](docs/register-linkage.md) | The whole chain, and how readings and registers are kept apart |
| [Previous research](docs/research/previous-research.md) | Years on ARDIS and the Swedish ledger, checked again |
| [Data gaps](docs/research/data-gaps.md) | What is missing, and what it would take |
| [Integration](docs/integration.md), [comparison](docs/research/engineering-comparison.md) | HTRflow and Riksarkivet's other open tools; how they are built |
| [Engineering](docs/engineering.md), [resources](docs/resources.md) | Tools, tests, memory, disk and cleaning |
| [Sprints](docs/sprints/README.md) | History and roadmap |

## Set up

Needs [uv](https://docs.astral.sh/uv/) and Git.

```sh
uv sync
uv run python scripts/verify.py quick
```

If `uv` is not on `PATH`, use `python -m uv`. Optional extras: `neural` (PyTorch, for M6), `reading` (readers of handwriting), `registers` (DuckDB, PDF), `reports` (figures) and `cloud` (Modal), as in `uv sync --extra neural`.

## Try it without data

```sh
uv run python scripts/example.py
```

It draws a page with two tables, finds columns and rows, and writes the cells as a picture, as JSON lines and as PAGE XML to `runs/example/`. The page is invented, so its score says nothing about real records.

In a program of your own, from a scan to cells:

```python
from pathlib import Path
from htr_tables.baselines import M0PlusParams, predict

page, _ = predict(Path("page.png"), "page", M0PlusParams())  # columns; rows: scripts/example.py
```

**With a real page.** Ledger 07393 is open (CC BY) and fetched by hand ([how](docs/datasets/registry.md)). With it and Swedish Lion in place, three commands go from scan to records and to a page for checking them ([details](docs/htrflow-cells.md#a-whole-ledger)):

```sh
uv run python -m htr_tables.experiments.ledger_dates prepare
PYTHONPATH=src <python with HTRflow> scripts/htrflow_ledger.py
uv run python -m htr_tables.experiments.review_page review
```

M0+ needs no trained weights and is the weaker method. The better one, M6b-P4, needs weights that are not published, or pages to train on.

## Test

```sh
uv run python scripts/verify.py quick   # style, documents, publication check, fast tests
uv run python scripts/verify.py full    # and types, slow tests, package build
```

No dataset, model, account or graphics card is needed. Tests use invented data only; those that need an extra are skipped without it. They take about ten seconds and a minute.

## Reproduce

Each [experiment](docs/experiments/README.md) names its commands, settings and data. Folds and pages are fixed in `benchmark/v1/`, and `benchmark/` holds the totals behind every table. Old commit numbers in the records: [public history](docs/history.md). Training and reading ran on rented graphics cards, and [cloud](docs/cloud.md) tells how and at what cost. Trained weights are not published.

## Get the data

Not needed for tests or verification.

```sh
uv run python -m htr_tables.dataset sample   # 24 images, about 31 MB
uv run python -m htr_tables.dataset full     # 2.55 GB; needs a valid sample
uv run python -m htr_tables.dataset verify   # check what is on disk
uv run python -m htr_tables.experiments.quality          # rewrite the quality report
uv run python -m htr_tables.benchmark check  # rebuild folds and cohorts, compare with the manifest
```

Downloads resume, and stop if less than 6 GB would remain free. The full run needs about 5.2 GB at its peak and 2.8 GB afterwards.

The Swedish ledger, SwedPop and ARDIS are fetched by hand under their own terms: [how, and where to put them](docs/datasets/registry.md).

**The images may not be redistributed.** They and everything that shows them stay in `data/`, which Git ignores.

## Roadmap

1. Dates across datasets, guided reading, training, forgetting, annotation and review: done.
2. The frozen final test on the sealed Finnish pages, once. [Protocol v2](docs/experiments/protocol-v2.md) and its command are ready and wait for approval.
3. Swedish ledger cells read blind by two people, so that the chain can be measured there.
4. Fields other than dates, and more forms.

Everything is a proposal until it is approved: [roadmap](docs/sprints/ROADMAP.md).

## Licence and sources

Code and documentation: [Apache-2.0](LICENSE), with [notices](NOTICE). The licence does not cover the dataset or third-party software.

- Annotations: [TurkuNLP](https://github.com/TurkuNLP/htr-annotations), CC BY.
- Images: Finland's Family History Association, through [Zenodo](https://zenodo.org/records/15836012).
- Ledger 07393: Stockholms stadsarkiv, Rotemansarkivet, via Stockholmskällan (post 8502), CC BY.
- SwedPop and ARDIS are used on one computer only and are not included. Citations: [registry](docs/datasets/registry.md).
- HTRflow is EUPL-1.2 and is not included; see [ADR 0001](docs/adr/0001-external-htrflow-extension.md).
