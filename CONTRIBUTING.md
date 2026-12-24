# Contributing

Start with the [public API](docs/api.md) and [repository instructions](AGENTS.md). Use a small synthetic example to demonstrate a change. Include the expected output, a failure case and any compatibility implications.

## Local checks

With Git and uv installed, run from the root.

```sh
uv sync --locked
uv run python scripts/verify.py quick
uv run python scripts/verify.py full
```

Quick runs formatting, lint, documentation, publication checks and fast tests. Full adds type checking, the lock check, package builds, slow tests and research regressions. Logs go to `tmp/checks/`. Neither command requires a GPU or private data. The [optional HTRflow test](docs/htrflow-cells.md#the-optional-test) uses a separate environment and a simulated reader.

CI also tests the wheel in a separate environment. To repeat that check after a full build in a POSIX shell, run

```sh
(
  export UV_PROJECT_ENVIRONMENT="$(mktemp -d)/core"
  uv sync --locked --no-dev --no-install-project
  python="$UV_PROJECT_ENVIRONMENT/bin/python"
  uv pip install --python "$python" --no-deps tmp/checks/dist/*.whl
  "$python" -I scripts/check_wheel.py
)
```

On Windows use the environment's `Scripts/python.exe`. The isolated interpreter must load the installed wheel and run the example without the checkout on the import path.

## Where changes belong

| Path | Responsibility |
|---|---|
| `src/htr_tables/` | Reusable modules. Keep public operations in [api.py](src/htr_tables/api.py) and implementations in their subject modules. |
| `src/htr_tables/experiments/` | Studies, training jobs, reporting and research figures. Run these from a checkout. Library code may never import them. |
| `examples/` | Developer workflows using public interfaces and a local preview template. |
| `scripts/` | Executable examples, verification and maintenance. Keep algorithms in the library. |
| `tests/` | Tests grouped by subject. Use the existing slow, regression and HTRflow markers. The runner discovers top-level `test_*.py` files. |
| `docs/` | [Guides, experiments, cards and decision records](docs/README.md). Preserve frozen protocols and append corrections to finished records. |
| `benchmark/` | Versioned definitions, manifests, dataset rights and stored measurements. Do not refresh them during normal use. |
| `results/` | Published research exports. Only the publication command writes here. |

Use `uv add` for dependencies and review the lockfile diff. Keep ML, cloud and reporting dependencies optional. See [engineering](docs/engineering.md) and [ADR 0025](docs/adr/0025-library-and-studies.md) for the import boundary and compatibility rules.

## Data and generated files

Prefer generated fixtures. Reuse attributed public examples in [the ledger export](results/rotemansarkivet/README.md) instead of duplicating scans. Check the [dataset registry](docs/datasets/registry.md) before sharing any derived material.

Keep input data in ignored `data/`, weights and checkpoints in `models/`, predictions in `runs/` and temporary files in `tmp/`. Keep model caches outside the package. See [resource management](docs/resources.md) for cache settings and cleaning. Avoid original scans, credentials, private paths and restricted register values in tests, logs, screenshots and issues. Do not inspect sealed data. Never include restricted material in a contribution.
