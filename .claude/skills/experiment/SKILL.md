---
name: experiment
description: Define, freeze, run and record computer-vision or ML experiments in htr-tables. Load before any run whose result will be reported or will decide something. Not needed for unit tests or for a quick look at data.
---

# Experiment

One experiment has one frozen protocol, one config and one record in `docs/experiments/<id>-<slug>.md`. General evidence rules are in `docs/sprints/METHODOLOGY.md`.

## Before the run

Fill in: identifier, question, hypothesis, baseline, candidate, dataset and version, split, config path, seeds, metrics, compute budget, expected failure modes, success criteria, conditions for rejecting the hypothesis, reproduction command.

Then freeze: record the SHA-256 of the protocol and config. A later change needs a new version and a line under Deviations.

**Modal first for heavy work:** training, and anything over ten minutes here that splits into parts and may leave this computer. Shorter work runs locally, since starting costs more than it saves. In the cloud: estimate first, try one small job, stay within `docs/cloud.md#budget`, and measure GPU types with the real workload before choosing one.

## After the run

Record: actual config, commit or source snapshot, `uv.lock` hash, hardware, runtime, memory if measured, results with intervals, failure cases, deviations, limitations, interpretation, follow-up questions.

## When a model or variant was made or changed

In the same sprint, also when it was rejected:

1. **Card** from `docs/models/model-card-template.md`, all fields. Write **not measured** rather than leave out or guess.
2. **Registry and comparison:** add it to `MODELS` in `src/htr_tables/experiments/model_docs.py`, then run `uv run --extra neural python -m htr_tables.experiments.model_docs write`. Never type generated numbers.
3. **Cost** of training and of use, measured or marked as an estimate.
4. **Failures** by the names in `docs/models/failure-taxonomy.md`, with pages corrected and broken.
5. **Decision** in `docs/models/model-selection.md`, with the rule that was frozen.
6. **Reproducibility:** what was run again, and whether bits, a stated tolerance or scores were equal.

`scripts/check_docs_workflow.py` checks cards and registry; a test compares the numbers with the results.

## When the model works on images

The record has pictures, by the rule in `docs/figures/README.md#pictures-with-every-evaluation`. Decide before the run how examples are drawn.

## Label every result

| Label | Meaning |
|---|---|
| `exploratory` | No frozen protocol, or uncommitted code |
| `development` | Data used to build or tune the method |
| `validation` | Frozen method on the validation split |
| `held-out` | Final split, opened once |
| `oracle` | Uses true boxes, true form or other truth at test time |
| `post-hoc` | Decided after seeing results |
| `reproduced` | Rerun from a clean checkout and matching |

## Rules

- Never tune on, or look at, the sealed split. Log each time it is opened.
- Never put oracle and automatic results in one row or one average, nor zero-shot and source-adapted ones, nor two datasets.
- Retrieval from annotated references is not unsupervised. Say what the references carry.
- With abstention, report all pages with fallback, and coverage, and the baseline on the same accepted pages.
- Printed and hand-drawn material get separate rows.
- Never edit a finished record to change its result. Add a dated correction.
- Keep negative and inconclusive results in the index.
