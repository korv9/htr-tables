---
name: project-memory
description: Governs ownership of docs/agents/CONTINUITY.md and session handovers. Use for SPRINT handovers, resuming interrupted work, or recording owner decisions that affect active work. Do not load for minor read-only questions or one-file bug fixes.
---

# Project Memory & Continuity

Facts live in one place; other files link to it.

| File | Owner | Holds | Changed by |
|---|---|---|---|
| `docs/agents/CONTINUITY.md` | Agent | Active handover, at most 40 lines, with the fields that `scripts/check_docs_workflow.py` requires | Agent at handover; replace stale lines, never append history |
| `docs/sprints/README.md` | Agent | Sprint history | Agent at sprint start and close |
| `docs/sprints/ROADMAP.md` | Owner | Proposed and approved direction | Agent may add `PROPOSED` items; only the owner marks an item `APPROVED` |
| `docs/models/` | Agent | Models: cards, registry, comparison, decisions | Agent when a model changes. Generated parts only by `htr_tables.experiments.model_docs` |
| `README.md` | Owner | Project purpose and current state | Agent when the described state changes, in the same change |

## Session Start (SPRINT / Handover Only)

1. Read `docs/agents/CONTINUITY.md`, then the skill for the task and the active sprint record.
2. Verify the active branch, commit and uncommitted files (`git status`) before building on them. Never discard uncommitted work.
3. Before starting an experiment, look for a running process and for finished output in `runs/`. Never restart one unnecessarily.
4. If a doc disagrees with the repository, the repository wins. Note the difference in your reply; fix the doc only if it is agent-owned.

## Handover Format

Before stopping substantial or interrupted work, update the relevant bullet(s) in `docs/agents/CONTINUITY.md`:
- Keep every field. Write `None` when a field is empty, so that a reader can tell it was considered.
- `Next authorised action` names only what the owner has approved.
- Tag lines with provenance: `[CODE]`, `[TOOL]`, `[EXPERIMENT]`, `[DOCS]`, `[USER]`, `[USER-PENDING]`, `[USER-REVIEW]`.
- Record owner decisions as `[USER]` with the date; record decisions awaiting the owner as `[USER-PENDING]`.
- Delete finished items once merged and verified; never append transcripts, prompts, secrets or personal data from source documents.
