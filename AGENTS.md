# Repository Instructions

Canonical instructions for all coding agents. `CLAUDE.md` and `GEMINI.md` import this file; edit only this one.

`htr-tables` is a reusable table-aware extension for HTRflow. Preserve the [public API](docs/api.md) and a CPU example that a developer can try within about five minutes. Research on Nordic registers supports the software. Finnish migration records are the main dataset for development and measurement; Rotemansarkivet is the Swedish application ([ADR 0024](docs/adr/0024-swedish-register-as-application.md)). Its first question, whether automatically retrieved reference pages improve columns, stays with its protocol and findings ([ADR 0018](docs/adr/0018-robust-reconstruction.md)). It is an independent project, not part of Riksarkivet. Design: [docs/architecture.md](docs/architecture.md). Protocol: [docs/experiments/protocol-v1.md](docs/experiments/protocol-v1.md).

## Work Modes (Choose Before Reading Extra Context)

| Mode | Examples | Required context | Sprint docs? |
|---|---|---|---|
| **EXPLORE** | Questions, debugging, literature or architecture reviews | This file + directly relevant files | Never (read-only unless asked) |
| **TASK** | Bug fixes, small refactors, targeted tests, generic `/goal` fixes | This file + relevant code/docs | Never (unless tied to an active sprint) |
| **SPRINT** | Explicit requests: `Plan/Start/Continue/Review/Verify/Close Sprint X`, `What should we do next?`, or the same in Swedish | This file + `docs/agents/CONTINUITY.md` + `.claude/skills/sprint/SKILL.md` + target sprint file | Milestone updates only |

Explicit user instructions override automatic mode selection. A mention of a past sprint is not `SPRINT` mode.

## Engineering Rules

- Reuse existing code and the standard library; make the smallest clear change that fixes the cause. No speculative modules, abstractions or dependencies.
- Python 3.12+ with `uv`. Add dependencies with `uv add` so `uv.lock` stays the source of resolved versions.
- `htr_tables` is the library, `htr_tables.experiments` the studies. The library never imports a study; no circles ([ADR 0025](docs/adr/0025-library-and-studies.md)).
- Local pools of processes ask `common.at_once`. Memory, caches and cleaning: [docs/resources.md](docs/resources.md).
- Type-annotate `src/` and `scripts/`. Raise specific exceptions with context; never swallow errors.
- UTF-8 with LF line endings. Docs and code comments in English; talk to the owner in Swedish.
- No runtime dependency on the owner's other local repositories. HTRflow stays an optional external dependency. Record copied code in [docs/engineering.md](docs/engineering.md#provenance-of-reused-code).
- Upstream repositories are read-only: no branches, forks, issues or pull requests.
- Do not commit, push, create remotes, merge or publish without explicit authorization. Preserve unrelated uncommitted work.

## Research and Data Rules

- Every new or changed model gets a card, a row in the registry and generated comparisons in [docs/models](docs/models/README.md), rejected ones too, in the same sprint.
- **Every evaluation of a model that works on images includes pictures**: original, actual input, prediction, truth, successes, failures, doubtful cases, and versions side by side ([how](docs/figures/README.md#pictures-with-every-evaluation)). Restricted images only in local galleries.
- Results that may be shown lie in [results/](results/README.md), written by `publish.py` only. Never add a source there without checking its rights.
- Never fabricate, round away or cherry-pick results. Keep negative and inconclusive ones.
- Automatic methods receive an image and a reference index. Never give them true table boxes, form identities, column counts or layout labels. Oracle runs are separate and labelled.
- Protocol v1 and [docs/evaluation.md](docs/evaluation.md) are frozen. Never edit them; log deviations in `docs/experiments/README.md` or make a new version.
- The test split is sealed. Never tune on it or look at it; open it once per frozen protocol, with the owner's approval.
- Retrieval from annotated references is not unsupervised. Do not call it that.
- Consensus templates, template matching and column correction from a known form are prior work ([docs/research/related-work.md](docs/research/related-work.md)). Do not claim them.
- Datasets have separate purposes and are never pooled ([registry](docs/datasets/registry.md)). Rights come from `benchmark/datasets.json`. DARE and SHIBR are split by volume, never by their makers' lists. `ra-ood-lines` is for evaluation only.
- What is known about one source lies in `profiles.py` and `ledger.py`. General methods may not import them. Zero-shot and source-adapted results are reported apart.
- SwedPop: this computer only. Never print, commit or publish records, ids, counts or results computed from them. A register value is never ground truth, and agreement never verifies a reading.
- Finnish images may not be redistributed. Images, crops, thumbnails, overlays and features stay in ignored folders. Training and development images, and what is computed from them, may go to the private Modal volumes, on European machines, by an approved list ([ADR 0016](docs/adr/0016-images-in-private-cloud.md)). DARE cells (CC BY 4.0) go by their own list; its reserve volumes were for one confirmation (1.5.17). Never the test set, SwedPop, ARDIS or the Swedish scans. No public endpoint, no other service.
- Approved: `timm/resnet18.a1_in1k` for M6 and R4, M5, M6 (pilot and five folds, done) and R4 (pilot, done); private use of four published readers at pinned revisions (`readers.py`); fine-tuning on Finnish dates with at most two strategies; interpolated weights; `tablecell-htr` and OccCANINE for comparison; at most $6 booked per experiment. Other weights, other training of readers, more training of M6 or R4, and M7 ([design](docs/experiments/m7-design.md)) need separate approval. Never commit weights or checkpoints. GPU runs are allowed on Modal within the owner's [budget](docs/cloud.md#budget), for approved experiments only.
- Heavy work goes to Modal first; work of a few minutes stays local.
- Use Modal only through `htr_tables.experiments.cloud`, which checks rights and cost ([docs/cloud.md](docs/cloud.md)). Never type in the owner's spending confirmation.

## Verification

- While developing: `uv run python scripts/verify.py quick`.
- Before handing over a sprint or changing dependencies: `uv run python scripts/verify.py full`.
- A real HTRflow: `verify.py htrflow` ([how](docs/htrflow-cells.md#the-optional-test)). No verification costs money.
- Report results as run, not as expected. Logs land in ignored `tmp/checks/`.

## Conditional Skills

Catalog: `.claude/skills/README.md`. Load a skill only when it applies:

- Sprint work: `.claude/skills/sprint/SKILL.md`
- Handover or resuming: `.claude/skills/project-memory/SKILL.md`
- Literature, related work, feasibility: `.claude/skills/research/SKILL.md`
- Any run whose result will be reported: `.claude/skills/experiment/SKILL.md`
- A new or changed dataset: `.claude/skills/dataset-audit/SKILL.md`
