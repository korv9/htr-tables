# htr-tables

From scanned Nordic population registers to structured, traceable information: tables, cells, handwriting and links to registers, on volumes that the system has never seen.

The methods are developed and measured on Finnish migration records. The Swedish application is **Rotemansarkivet**, the ward ledgers of Stockholm. **No accuracy has been measured on Swedish pages yet**; the [protocol](docs/experiments/swedish-validation-protocol-v1.md) for that is written, not run.

![A folio of the Stockholm ledger](docs/figures/ledger_anatomy.jpg)

*Source: Stockholms stadsarkiv, Rotemansarkivet, via Stockholmskällan (post 8502), CC BY. Scaled, labels added.*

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

Retrieval helps on printed forms and harms hand-drawn tables. A network trained on column lines does better on both, one training per fold. It is still wrong on four of ten printed pages and six of ten hand-drawn ones, mostly because of single extra lines and sides of tables that are hard to place. References come back for one question: how many tables are there? Nothing has been confirmed on the sealed test pages. See [experiments](docs/experiments/README.md) and [hypotheses](docs/research/hypotheses.md).

**Cells.** Given true rows, 82% of the cells on printed pages and 76% on hand-drawn ones are right, and 61% on pages where some column is wrong. With rows found automatically, 45% and 37% end up with the right person and variable. That is not enough for use without review, and rows are the weak part ([0026](docs/experiments/0026-automatic-rows.md)). A network for rows helped little in a pilot on one fold: 47% and 41%, against 46% and 35% on the same pages ([0029](docs/experiments/0029-neural-rows.md)).

**Text.** Three published readers were tried on 4,063 dates. The best, from the National Archives of Finland, gets every digit right in 64% of the annotated cells. Through the automatic chain 52% are right *and* belong to the right person and variable. The reader is now the largest cause of loss ([0033](docs/experiments/0033-reading-dates.md)), and hardly any record can skip review ([0034](docs/experiments/0034-confidence-and-review.md)).

![From page to cells](docs/figures/cells_steps_invented.png)

## What did not work

- **Retrieved references** copied from similar forms: worse than plain line detection on hand-drawn tables, 0.588 against 0.793 ([0010](docs/experiments/0010-m3-router.md)).
- **A learned judge of single lines** (M5) and **bent lines in bands** gave no useful gain ([0016](docs/experiments/0016-m5-learned-lines.md), [model comparison](docs/models/model-comparison.md)).
- **M6b failed one of its own six conditions,** and was made the main method as a documented exception ([ADR index](docs/adr/README.md)).
- **Skipping review:** no signal finds cells or readings that are safe to accept unseen ([0028](docs/experiments/0028-can-cells-be-trusted.md), [0034](docs/experiments/0034-confidence-and-review.md)).
- **Saved annotation work** has not been shown, and is not claimed.

## Limits

- One collection carries all measurements. Transcribed training cells are nearly all dates, so nothing is known about names, places or occupations.
- Choices were made on the same training pages that results come from, though always on inner folds. The numbers are exploratory.
- The Swedish part rests on one volume that has been looked at in full, and on rules made for its form.
- Rights to the images forbid showing real Finnish pages. Pictures of pages here are drawn by code, except for the Stockholm ledger.

More: [data gaps](docs/research/data-gaps.md).

## Objectives

The project began with one question: can automatically retrieved reference documents improve column reconstruction? Many archive forms were printed centrally and used in hundreds of parishes. If the system can find annotated pages that use the same form, it can borrow their columns. The open question is whether that helps on volumes it has never seen, and whether it knows when not to.

Since then the aim is wider: how can Nordic population registers be reconstructed, read and turned into structured data where every value leads back to its place in the picture? [Eight questions](docs/research/project-objectives.md) say what is measured and what is not.

## Architecture

```mermaid
flowchart LR
  A[Scan] --> B[Column lines: U-Net, M6b] --> C[Division into tables: P4] --> D[Rows: R3] --> E[Cells]
  E --> F[Handwriting: published readers] --> G[Fields] --> H[Review by people] --> I[JSON, PAGE, HTRflow]
  G -.-> R[Register records, kept apart] -.-> H
```

Every stage hands on the place in the picture, a confidence and its origin. What a model read, what a register says and what a person has verified are separate fields. [Architecture](docs/architecture.md), [stages and sources](docs/source-profiles.md).

## Documentation

| Read | For |
|---|---|
| [Architecture](docs/architecture.md) | Methods M0 to M6 and what is and is not unsupervised |
| [Models](docs/models/README.md) | Every model compared, with cards, costs and decisions |
| [Protocol](docs/experiments/protocol-v1.md) | How success, failure and doubt are defined |
| [Evaluation](docs/evaluation.md) | Coordinates, matching, metrics and what they can tell |
| [Cells](docs/cell-evaluation.md) and [HTRflow](docs/htrflow-cells.md) | What a right cell is, and how cells are handed on |
| [Related work](docs/research/related-work.md) | What others did first |
| [Objectives](docs/research/project-objectives.md) | Eight research questions: what is measured, what is not |
| [Datasets](docs/datasets/registry.md) | Purpose, rights, truth and limits of each |
| [Source profiles](docs/source-profiles.md) and [register linkage](docs/register-linkage.md) | The whole chain, and how readings and registers are kept apart |
| [Previous research](docs/research/previous-research.md) | Years on ARDIS and the Swedish ledger, checked again |
| [Data gaps](docs/research/data-gaps.md) | What is missing, and what it would take |
| [Integration](docs/integration.md) | HTRflow and Riksarkivet's other open tools |
| [Sprints](docs/sprints/README.md) | History and roadmap |

## Set up

Needs [uv](https://docs.astral.sh/uv/) and Git.

```sh
uv sync
uv run python scripts/verify.py quick
```

If `uv` is not on `PATH`, use `python -m uv`. Optional extras: `neural` (PyTorch, for M6), `reading` (readers of handwriting), `registers` (DuckDB, PDF) and `cloud` (Modal), as in `uv sync --extra neural`.

## Try it without data

```sh
uv run python scripts/example.py
```

It draws a page with two tables, finds columns and rows, and writes the cells as a picture and as JSON lines to `runs/example/`. The page is invented, so its score says nothing about real records.

## Test

```sh
uv run python scripts/verify.py quick   # style, documents, publication check, fast tests
uv run python scripts/verify.py full    # and types, all tests, package build
```

No dataset, model, account or graphics card is needed. Tests use invented data only; those that need an extra are skipped without it.

## Reproduce

Each [experiment](docs/experiments/README.md) names its commands, settings and data. Folds and pages are fixed in `benchmark/v1/`, and `benchmark/` holds the totals behind every table. Old commit numbers in the records: [public history](docs/history.md). Training and reading ran on rented graphics cards, and [cloud](docs/cloud.md) tells how and at what cost. Trained weights are not published.

## Get the data

Not needed for tests or verification.

```sh
uv run python -m htr_tables.dataset sample   # 24 images, about 31 MB
uv run python -m htr_tables.dataset full     # 2.55 GB; needs a valid sample
uv run python -m htr_tables.dataset verify   # check what is on disk
uv run python -m htr_tables.quality          # rewrite the quality report
uv run python -m htr_tables.benchmark check  # rebuild folds and cohorts, compare with the manifest
```

Downloads resume, and stop if less than 6 GB would remain free. The full run needs about 5.2 GB at its peak and 2.8 GB afterwards.

The Swedish ledger, SwedPop and ARDIS are fetched by hand under their own terms: [how, and where to put them](docs/datasets/registry.md).

**The images may not be redistributed.** They and everything that shows them stay in `data/`, which Git ignores.

## Roadmap

1. Swedish ledger: does the Finnish system find its cells, untouched? Needs folios annotated by people.
2. Reading of those cells, checked by people.
3. A demonstration from scan to structured data, on openly licensed pages.
4. The frozen final test on the sealed Finnish pages, once.

Everything is a proposal until it is approved: [roadmap](docs/sprints/ROADMAP.md).

## Licence and sources

Code and documentation: [Apache-2.0](LICENSE), with [notices](NOTICE). The licence does not cover the dataset or third-party software.

- Annotations: [TurkuNLP](https://github.com/TurkuNLP/htr-annotations), CC BY.
- Images: Finland's Family History Association, through [Zenodo](https://zenodo.org/records/15836012).
- Ledger 07393: Stockholms stadsarkiv, Rotemansarkivet, via Stockholmskällan (post 8502), CC BY.
- SwedPop and ARDIS are used on one computer only and are not included. Citations: [registry](docs/datasets/registry.md).
- HTRflow is EUPL-1.2 and is not included; see [ADR 0001](docs/adr/0001-external-htrflow-extension.md).
