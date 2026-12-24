# Engineering Standards

The short version is in `AGENTS.md`.

## Tools

| Concern | Tool |
|---|---|
| Python and dependencies | uv, with `uv.lock` |
| Lint and format | Ruff |
| Types | mypy on `src/` and `scripts/` |
| Tests | pytest |
| Build | hatchling |

The core needs NumPy and headless OpenCV for image processing. Pillow and scikit-learn are in the `research` extra and the default `dev` group. They support dataset utilities and learned baselines. Use `uv sync --locked` in a research checkout. When disabling development dependencies for studies, include `--extra research` alongside any task-specific extras. The Modal environments do so explicitly.

The wheel and source distribution contain the library, metadata and licences. Experiments, protocols, scripts, tests and figures remain in the checkout. The compatibility importer for legacy study names activates only when the studies are present. See [contributor checks](../CONTRIBUTING.md) and the [public API](api.md).

The `reading` extra supplies Transformers, ONNX Runtime and YAML. For PyTorch readers include `--extra neural` as well. HTRflow is tested separately with [a pinned revision](htrflow-cells.md#the-optional-test).

Modal (`modal`, Apache-2.0) is the optional extra `cloud`. Checks and tests pass without it; one test is then skipped. See [cloud.md](cloud.md).

PyTorch (BSD-3), torchvision (BSD-3) and safetensors (Apache-2.0) are the optional extra `neural`, for M6 only: `uv sync --extra neural`. Tests that need them are skipped without it. The network code in `segmenter.py` is our own; the ResNet-18 comes from torchvision, its weights from [timm](research/neural-separators.md#pretrained-weights).

DuckDB (`duckdb`, MIT) and pypdf (BSD-3) are the optional extra `registers`, for register files and for pictures in a PDF. They are also in the group `dev`, so that the tests run.

Matplotlib is the optional extra `reports`, for figures of the studies, and in the group `dev`.

Not added: pre-commit hooks. HTRflow stays outside, in an environment of its own.

## Verification

| Step | quick | full |
|---|:---:|:---:|
| `ruff check`, `ruff format --check` | x | x |
| `scripts/check_docs_workflow.py` | x | x |
| `scripts/check_public.py` | x | x |
| Fast tests, in five parts | x | x |
| Tests marked `slow` or `regression`, `uv lock --check`, `mypy`, `uv build` | | x |

- `--plan` prints the steps without running them. Steps run side by side, every failure is shown, and logs lie in `tmp/checks/`.
- Aim: `quick` below 10 seconds, `full` below 60, on the owner's computer. Measured on 2026-12-24: about 9.5 and 44 seconds; `full` takes 63 when the cache of mypy is empty.
- **Neither starts a paid job, a graphics card or a download, nor reads private data.** What needs that has its own command:

| Needs | Command |
|---|---|
| A real HTRflow | `verify.py htrflow` with `HTRFLOW_PYTHON` ([how](htrflow-cells.md#the-optional-test)) |
| Modal | `python -m htr_tables.experiments.cloud`, with an estimate and the owner's confirmation |
| A graphics card, long experiments | The commands named in each experiment |
| Private datasets | `python -m htr_tables.registry status --hashes` |

- **CI** (`.github/workflows/ci.yml`) runs `full` on Linux for pull requests and pushes to `main`, with the locked packages, reading rights only, and no secret.
- Mark a test `slow` when it takes more than half a second, and `regression` when it guards tracked results.
- Verification needs no dataset, GPU or model. After `uv sync` and one build it also runs offline: set `UV_OFFLINE=1`.
- Figures lie in `docs/figures/`, scans of the open ledger in `results/rotemansarkivet/images/`, and no picture anywhere else.
- The publication check needs a Git repository, because Git decides what is tracked. It cannot tell what a figure shows, so list each figure in [docs/figures/README.md](figures/README.md) after looking at it.
- Real-data experiments have their own commands and never run inside `verify.py`.

**Covered.** Page reader, annotation checks, downloader, checkers, transforms, ground truth, scoring against hand-computed values, attempts to cheat the score, splits, intervals, that the frozen protocol is unchanged, M0 and M0+ on drawn pages, and that automatic code neither imports nor opens annotations.

**Not covered.** ALTO against its schema, HTRflow from its package index, and anything on a graphics card.

## Code and tests

- Small modules named by responsibility. No empty modules.
- Validate files, archives and configs where they enter.
- Tests use synthetic pages and need no network. Metrics are tested against hand-computed values.
- Experiment parameters are frozen dataclasses. Every run writes the full list of configurations and its choice to its folder.
- Set `OPENBLAS_NUM_THREADS=1` for runs with several processes. Otherwise each one starts a thread per core.

Where a new module goes: [ADR 0025](adr/0025-library-and-studies.md). Memory, disk and caches: [resources](resources.md).

## Local data

```sh
uv run python -m htr_tables.registry status            # is everything here, and what may be done with it?
uv run python -m htr_tables.registry status --hashes   # compares files with known hashes too
```

| Setting | Dataset | Without it |
|---|---|---|
| `FINNISH_DATA_ROOT` | Finnish migration records | `data/finnish-migration` |
| `ROTEMANSARKIVET_DATA_ROOT` | The two Stockholm PDFs | `data/rotemansarkivet` |
| `SWEDPOP_DATA_ROOT` | Folder with the CSV files | `data/swedpop` |
| `ARDIS_DATA_ROOT` | Folder with `raw/`, `extracted/` and `manifest.csv` | `data/ardis` |

[Fetched datasets](datasets/acquisitions.md) follow the same rule: `<KEY>_DATA_ROOT`, else `data/<key>`.

Set them in the environment, or in `data/roots.json`, which Git ignores: `{"SWEDPOP_DATA_ROOT": "..."}`. The environment wins. `FINNISH_DATA_ROOT` is read by the registry and the gallery only; older programs use the usual folder.

`status` prints states and versions, never a path or a value. Large files are read where they lie; nothing is copied, moved or changed.

## Long commands

Write output to a log and keep the exit code. Do not pipe a check into `tail` or `grep`, since the pipe returns their exit code. After a restart, look for finished output before running again.

## Provenance of reused code

| Here | Source | Rights |
|---|---|---|
| `scripts/verify.py`, `scripts/check_docs_workflow.py`, their tests, the `sprint` and `project-memory` skills, `docs/sprints/METHODOLOGY.md` and `TEMPLATE.md` | `korv9/swedish-historical-htr` at `b791713`, adapted | Written in the owner's repository; every commit to them is by the owner. Released here under Apache-2.0 by the owner's decision of 2026-12-22 |

| `src/htr_tables/bootstrap.py` | `year_metrics.py` in the same repository, adapted: draw counts instead of indices, equal group weights, one-sided limit, verdicts | As above |
| `rulings.py`, `baselines.py` | Idea of ruling masks and fitted lines from `ledger_table.py` in the same repository; code written anew. No third-party code; techniques are cited in [methods considered](research/localisation-methods.md) | Own work |
| Volume names and form notes in `catalogue.py`, `splits.py` | Written for the exploratory Sprint 0.2 of this project | Own work |
| `ledger.py` | `ledger_table.py`, method v3, in the same repository at `b791713` (last changed `606b862`), adapted: the form is data, the answer a `CellPage`, `pypdf` for `pypdfium2`. Same cells as the original | As in the first row |
| `roteman.py` | `swedpop.py` and `ledger_pilot.align` in the same repository (`eaadf42`, `80405dd`), adapted | As above |
| `review.py` | `stratified_sample` and `weighted_estimate` of `ledger_review.py` in the same repository (`606b862`), adapted | As above |
| `tests/test_ledger.py`, parts of `tests/test_fields.py` | Tests of the above, adapted. Invented data only | As above |
| `readers.py` | Loading by `transformers` and `onnxruntime`. Preparation for the CTC model written anew after its published settings; no code copied | Own work |

Everything looked at, and why it was or was not taken: [knowledge transfer](research/knowledge-transfer.md). Check history and third-party notices again when copying. Code, data and text from others cannot be relicensed here.

## Git

`main` holds verified work and is the only public branch, at [korv9/htr-tables](https://github.com/korv9/htr-tables). Branches from before publication carry a private address and are never pushed ([history](history.md)). New commits use GitHub's noreply address. Sprint branches are named `sprint/<id>-<slug>`. Agents never commit or push without authorization.
