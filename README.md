# htr-tables

From scanned Nordic population registers to structured, traceable information: tables, cells, handwriting and links to registers, on volumes that the system has never seen.

The methods are developed and measured on Finnish migration records. The Swedish application is **Rotemansarkivet**, the ward ledgers of Stockholm. **No accuracy has been measured on Swedish pages yet**; the [protocol](docs/experiments/swedish-validation-protocol-v1.md) for that is written, not run.

![A folio of the Stockholm ledger](docs/figures/ledger_anatomy.jpg)

*Source: Stockholms stadsarkiv, Rotemansarkivet, via Stockholmskällan (post 8502), CC BY. Scaled, labels added.*

The project began with one question: can automatically retrieved reference documents improve column reconstruction? Many archive forms were printed centrally and used in hundreds of parishes. If the system can find annotated pages that use the same form, it can borrow their columns. The open question is whether that helps on volumes it has never seen, and whether it knows when not to.

**Status:** measured on training pages from held-out volumes (Sprints 1.2 to 1.5.7). F1 is for column boundaries; *whole* is the share of pages with every column right.

| Method | F1, printed / hand-drawn | Whole, printed / hand-drawn |
|---|---|---|
| M0+: line detection | 0.825 / 0.793 | 9% / 11% |
| M2-5: retrieved references | 0.892 / 0.588 | 50% / 0% |
| M3: chooses one of the two per page | 0.901 / 0.792 | 48% / 11% |
| M6b: small neural network, no references | 0.941 / 0.882 | 60% / 38% |
| **M6b-P4: the same lines, better divided into tables** | **0.960 / 0.925** | **62% / 40%** |

Retrieval helps on printed forms and harms hand-drawn tables. A network trained on column lines does better on both, one training per fold. It is still wrong on four of ten printed pages and six of ten hand-drawn ones, mostly because of single extra lines and sides of tables that are hard to place. References come back for one question: how many tables are there? Nothing has been confirmed on the sealed test pages. See [experiments](docs/experiments/README.md) and [hypotheses](docs/research/hypotheses.md).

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

**Cells.** Given true rows, 82% of the cells on printed pages and 76% on hand-drawn ones are right, and 61% on pages where some column is wrong. With rows found automatically, 45% and 37% end up with the right person and variable. That is not enough for use without review, and rows are the weak part ([0026](docs/experiments/0026-automatic-rows.md)). A network for rows helped little in a pilot on one fold: 47% and 41%, against 46% and 35% on the same pages ([0029](docs/experiments/0029-neural-rows.md)).

**Text.** Three published readers were tried on 4,063 dates. The best, from the National Archives of Finland, gets every digit right in 64% of the annotated cells. Through the automatic chain 52% are right *and* belong to the right person and variable. The reader is now the largest cause of loss ([0033](docs/experiments/0033-reading-dates.md)), and hardly any record can skip review ([0034](docs/experiments/0034-confidence-and-review.md)).

![From page to cells](docs/figures/cells_steps_invented.png)

## Set up

Needs [uv](https://docs.astral.sh/uv/) and Git.

```sh
uv sync
uv run python scripts/verify.py quick
```

If `uv` is not on `PATH`, use `python -m uv`.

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

**The images may not be redistributed.** They and everything that shows them stay in `data/`, which Git ignores.

## Licence and sources

Project code: [Apache-2.0](LICENSE). The licence does not cover the dataset or third-party software.

- Annotations: [TurkuNLP](https://github.com/TurkuNLP/htr-annotations), CC BY.
- Images: Finland's Family History Association, through [Zenodo](https://zenodo.org/records/15836012).
- Ledger 07393: Stockholms stadsarkiv, Rotemansarkivet, via Stockholmskällan (post 8502), CC BY.
- SwedPop and ARDIS are used on one computer only and are not included. Citations: [registry](docs/datasets/registry.md).
- HTRflow is EUPL-1.2 and is not included; see [ADR 0001](docs/adr/0001-external-htrflow-extension.md).

This is an independent project. It is not made or endorsed by Riksarkivet.
