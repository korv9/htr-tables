---
name: experiment
description: Define, freeze, run and record computer-vision or ML experiments in htr-tables. Load before any run whose result will be reported or will decide something. Not needed for unit tests or for a quick look at data.
---

# Experiment

One experiment has one frozen protocol, one config and one record in `docs/experiments/<id>-<slug>.md`. General evidence rules are in `docs/sprints/METHODOLOGY.md`.

## Before the run

Fill in: identifier, question, hypothesis, baseline, candidate, dataset and version, split, config path, seeds, metrics, compute budget, expected failure modes, success criteria, conditions for rejecting the hypothesis, reproduction command.

Then freeze: record the SHA-256 of the protocol and config. A later change needs a new version and a line under Deviations.

Run where it is fastest and cheapest, which has so far been the owner's computer. In the cloud: estimate first, stay within `docs/cloud.md#budget`, and measure GPU types with the real workload before choosing one.

## After the run

Record: actual config, commit or source snapshot, `uv.lock` hash, hardware, runtime, memory if measured, results with intervals, failure cases, deviations, limitations, interpretation, follow-up questions.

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
- Never put oracle and automatic results in one row or one average.
- Retrieval from annotated references is not unsupervised. Say what the references carry.
- With abstention, report all pages with fallback, and coverage, and the baseline on the same accepted pages.
- Printed and hand-drawn material get separate rows.
- Never edit a finished record to change its result. Add a dated correction.
- Keep negative and inconclusive results in the index.
