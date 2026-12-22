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

Not added yet: CI, pre-commit hooks, OpenCV, HTRflow. The sprint that first needs one adds it and gives the reason.

## Verification

| Step | quick | full |
|---|:---:|:---:|
| `ruff check`, `ruff format --check` | x | x |
| `scripts/check_docs_workflow.py` | x | x |
| `scripts/check_public.py` | x | x |
| `pytest -m "not slow"` | x | |
| `uv lock --check`, `mypy`, all tests, `uv build` | | x |

- `--plan` prints the steps without running them. A run stops at the first failure and saves logs in `tmp/checks/`.
- Verification needs no dataset, GPU or model. After `uv sync` and one build it also runs offline: set `UV_OFFLINE=1`.
- The publication check needs a Git repository, because Git decides what is tracked. It cannot tell what a figure shows, so list each figure in [docs/figures/README.md](figures/README.md) after looking at it.
- Real-data experiments have their own commands and never run inside `verify.py`.

**Covered.** Page reader, annotation checks, downloader, checkers, transforms, ground truth, scoring against hand-computed values, attempts to cheat the score, splits, intervals, and that the frozen protocol is unchanged.

**Not covered yet.** Tests that a method cannot reach annotations arrive with the first method in Sprint 1.2. HTRflow integration tests arrive in Sprint 1.7.

## Code and tests

- Small modules named by responsibility. No empty modules.
- Validate files, archives and configs where they enter.
- Tests use synthetic pages and need no network. Metrics are tested against hand-computed values.
- Experiment parameters live in config files, not in code. The format is chosen with the first experiment.

## Long commands

Write output to a log and keep the exit code. Do not pipe a check into `tail` or `grep`, since the pipe returns their exit code. After a restart, look for finished output before running again.

## Provenance of reused code

| Here | Source | Rights |
|---|---|---|
| `scripts/verify.py`, `scripts/check_docs_workflow.py`, their tests, the `sprint` and `project-memory` skills, `docs/sprints/METHODOLOGY.md` and `TEMPLATE.md` | `korv9/swedish-historical-htr` at `b791713`, adapted | Written in the owner's repository; every commit to them is by the owner. Released here under Apache-2.0 by the owner's decision of 2026-12-22 |

| `src/htr_tables/bootstrap.py` | `year_metrics.py` in the same repository, adapted: draw counts instead of indices, equal group weights, one-sided limit, verdicts | As above |
| Volume names and form notes in `catalogue.py`, `splits.py` | Written for the exploratory Sprint 0.2 of this project | Own work |

Approved for later, not copied yet: calibration and selective prediction, ruling masks and line fitting. Check history and third-party notices again when copying. Code, data and text from others cannot be relicensed here.

## Git

`main` holds verified work. Sprint branches are named `sprint/<id>-<slug>`. Agents never commit or push without authorization.
