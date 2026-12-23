# htr-tables

Can automatically retrieved reference documents improve column reconstruction in historical forms from previously unseen archival volumes?

Many archive forms were printed centrally and used in hundreds of parishes. If the system can find annotated pages that use the same form, it can borrow their columns. The open question is whether that helps on volumes it has never seen, and whether it knows when not to.

**Status:** retrieval works on printed forms and fails on hand-drawn tables, measured on training pages from held-out volumes (Sprints 1.3 to 1.5.1). On printed pages the retrieving method M1 gets the whole structure right on 46%, against 9% for the baseline M0+, and boundary F1 rises from 0.83 to 0.88. A vote among several references (M2) adds about three points of structure and 0.01 F1. On hand-drawn pages retrieval lowers F1 from 0.79 to 0.59. A router (M3) that chooses one of the two answers per page protects the hand-drawn pages and gives F1 0.87 over all material, against 0.81 for the baseline. On printed forms that are in the index, retrieval without the router is still better. Choosing single lines instead of whole answers (M4) raises printed F1 to 0.92 but gets no more whole pages right. Nothing has been confirmed on the sealed test pages. See [experiments](docs/experiments/README.md).

| Read | For |
|---|---|
| [Architecture](docs/architecture.md) | Methods M0 to M4 and what is and is not unsupervised |
| [Protocol](docs/experiments/protocol-v1.md) | How success, failure and doubt are defined |
| [Evaluation](docs/evaluation.md) | Coordinates, matching, metrics and what they can tell |
| [Related work](docs/research/related-work.md) | What others did first |
| [Dataset](docs/datasets/finnish-migration.md) | Rights, leakage and limits |
| [Sprints](docs/sprints/README.md) | History and roadmap |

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
- HTRflow is EUPL-1.2 and is not included; see [ADR 0001](docs/adr/0001-external-htrflow-extension.md).

This is an independent project. It is not made or endorsed by Riksarkivet.
