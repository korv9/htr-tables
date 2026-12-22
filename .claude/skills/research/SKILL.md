---
name: research
description: Literature reviews, related work, upstream repository analysis, dataset discovery, research questions and feasibility assessments for htr-tables. Load for explicit research tasks in EXPLORE or SPRINT mode. Not needed for a question answered by one file, and not for running experiments (use `experiment`).
---

# Research

Read-only by default. Write a note in `docs/research/` only when the owner asks or an active sprint requires it.

## Workflow

1. State the question and what decision depends on it.
2. Read what the repository already knows: `docs/research/`, then ADRs.
3. Search. Record each query, date and source.
4. Read primary sources. Write down how much was read: full text, sections, abstract or search extract.
5. Look for contradicting evidence and for a simpler alternative. Include both.
6. End with a recommendation: do, defer or reject, and what would change it.

## Rules

- Each claim links to its source. Give publication date and status (peer-reviewed, accepted, preprint, code only).
- Never cite a result from an abstract or search extract as if the paper had been read.
- Mark every statement as evidence, inference or hypothesis when it is not obvious.
- Check identifiers. An arXiv number can point to another paper.
- Novelty: write "not found in searches on <date>", never "first" or "novel".
- Missing public code does not show that a team has not tried something.
- Upstream repositories are read-only. Pin the commit that was read.

## Note format

Question, short answer, evidence table (claim, source, status, how much was read), contradicting evidence, simpler alternatives, uncertainty, recommendation, search log.
