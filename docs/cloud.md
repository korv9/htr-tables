# Running on Modal

Optional. Everything here also runs on this computer, and nothing needs Modal to be installed. Why it is built this way: [ADR 0014](adr/0014-optional-modal.md).

## Once

```
uv sync --extra cloud
uv run modal setup                                  # only if `check` says you are not signed in
uv run python -m htr_tables.experiments.cloud check
```

Then, **each calendar month**, open [Usage & Billing](https://modal.com/settings/usage), read the credit that is left, set the **spend limit to $0**, and write both down:

```
uv run python -m htr_tables.experiments.cloud confirm --credit 30 --spend-limit 0
uv run python -m htr_tables.experiments.cloud deploy            # after every change of the code
```

According to [Modal's documentation](https://modal.com/docs/guide/budgets), the spend limit stops work that would cost money beyond the credit. Its default is not zero. Modal shows neither credit nor limit through its programs, so `confirm` is the only check there is.

## When is it worth it?

When the work takes over ten minutes here, splits into independent jobs and uses data that may leave this computer. Starting takes about 15 s, and a cloud core is about as fast as one here. [Measurements and advice per kind of work](experiments/0013-modal-backend.md#where-should-work-run).

## Budget

Set by the owner on 2026-12-24, in place of the $25 and $2 of the day before. The numbers are constants at the top of `cloud_cost.py`; only the owner changes them.

| Rule | Value |
|---|---:|
| Further use from 2026-12-24, 18:20 | **$16** |
| Part of the credit never used | $4 |
| Booked for one experiment, resumed runs included | $6 |
| Safety factor on estimates | 2 |
| Spend limit at Modal | $0, unchanged |

**Reconciled when the budget changed.** The meter stood at $9.96 of the $30 credit for the whole account; $7.20 of it was this project. The ledger had $19.20 booked, since it doubles estimates and keeps runs that never started. No container was alive and no job left: every run had finished, failed or been refused, `learn-sets` ($1.28) and one `dates-ways` ($0.68) before any work began. From then on the meter stands for everything earlier, and only later bookings are added to it. No row of the ledger was changed or removed.

- **Before a run** the estimate is printed. It is the time of the same jobs here × price × 1.6. Without such a time, and always for a GPU, it is the most that the run can use. The ledger books twice the estimate, and never less than the most the run can use: every machine from start to the last timeout. If that passes a limit, nothing starts.
- **After a run**, `download` frees what was not used and prints what remains. It keeps twice the price of all machines from the request to the end. Since 2026-12-24, by the owner's decision, this also holds for a run that failed or ran out of time, if the controller itself wrote the end. A cancelled run stays booked in full.
- **What counts as used** is the ledger or Modal's own metering, whichever is higher. Metering is late and may move up and down for some minutes.
- **The metering covers the whole Modal account.** Other projects of the owner count as used here. `modal billing report --start <date> --resolution h` shows each app by itself.
- The ledger is `runs/cloud/ledger.json`, on this computer only. Do not delete it.
- One machine for one experiment can be booked for about 1.6 hours on T4, 1.2 on L4 and 0.9 on A10, since a GPU run is booked at twice its longest time.
- All runs of an experiment count together, also after the program has changed. Before 2026-12-23 a changed program got a new $2, since it gets a new id.
- `start` refuses a plan if the code has changed since `deploy`. Before 2026-12-24 Modal refused it after the cost had been booked.
- **Modal may move a job to another machine.** Its time goes on. Give a training that must finish some room, or let it save checkpoints.
- Do not split an experiment under several `--tag` names to pass its limit.

## Commands

All start with `uv run python -m htr_tables.experiments.cloud`.

| Want | Command |
|---|---|
| Signed in? Prices, use this month | `check` |
| What is left | `budget` |
| Volumes and their size | `storage` (`--create` makes missing ones) |
| Send permitted data | `upload finnish-annotations` |
| Read it back and compare hashes | `verify finnish-annotations` |
| Write the lists of permitted images, with every hash | `list` |
| Send 20 training images to try the way | `upload finnish-images-pilot` |
| Send all training and development images, 2.3 GB (done 2026-12-23) | `upload finnish-images` |
| Send the approved pretrained weights | `weights` |
| Let Modal fetch an approved reader, checked by hash | `weights fin`, `weights lion`, `weights ctc` |
| Read cells | `start read-formal-fin --on modal-gpu --gpu L4 --detach` |
| Send the 2,034 permitted cells of DARE | `upload dare-cells` |
| Read them | `start dates-formal --on modal-gpu --gpu L4 --detach` |
| Estimate cost | `plan pages --on modal-cpu --workers 4` |
| Run here | `start pages --workers 2` |
| Run in the cloud and wait | `start pages --on modal-cpu` |
| Run on a GPU: T4, L4 or A10 | `start training --on modal-gpu --gpu L4 --workers 1` |
| Run in the cloud, computer off | `start pages --on modal-cpu --detach` |
| Progress | `status <id>` |
| Fetch results | `download <id>` |
| Go on after an interruption | `resume <id>` |
| Stop | `cancel <id>` |
| Speed and calculated cost | `measure <id>` |
| Are two results equal? | `compare <id> <id>` |

Experiments: `smoke` (one machine check; also `--on modal-gpu`), `pages` (M0+, M1 and M2-5 on drawn pages), `routers` (nested choice of M3 on invented inputs), `faults` (planned failures), `training` (a small fit with checkpoints and a planned crash; also on a GPU, which it only looks at), `m3` (the same on real inputs, **local only**), `images` (M0+ on the 20 pilot images, in Europe).

For M6, all in Europe: `prepare` (pages brought to one size, once), `overfit`, `speed`, `pilot`, `targets`, `folds` (M6b on the four other folds) and `mild` (weaker augmentation) on a GPU, and `try` (four pages, on this computer). They need `uv sync --extra neural` only for `try`; the machines on Modal have their own image with PyTorch.

For R4, rows, also in Europe: `rows-prepare` (single tables cut out, once, on processors), `rows-overfit` (nine tables by heart) and `rows-pilot` (two networks on one fold) on a GPU. The outlines of tables come from `python -m htr_tables.experiments.row_study outlines`.

## When the computer is off

`start --detach` sends the plan and asks the controller to begin. The controller runs on Modal, starts the jobs, tries failed ones again and writes every result to the volume `htr-tables-experiments`. When the command has printed `started`, the computer is no longer needed. Without `--detach` only the waiting happens here, so closing the lid does no harm either.

## From a phone

1. Sign in at [modal.com](https://modal.com) in the browser of the phone.
2. **Apps → htr-tables → control → Logs** shows `stage 1: 12 of 58`. The command prints a direct link to the run; send it to yourself.
3. **Storage → htr-tables-experiments → `<id>` → `state.json`** says `running`, `finished`, `failed` or `out of time`. `jobs/` has one file per finished job.
4. **Usage & Billing** shows the cost so far.
5. To stop everything: **Apps → htr-tables → Stop**. Results are kept; run `deploy` before the next start.

The menu names are from Modal's site and documentation and may change. The link, the log lines and the state file exist and are right; the steps themselves have not been tried on a phone yet.

## Where things are

| Volume | Holds |
|---|---|
| `htr-tables-data` | `objects/<sha256>` and `manifests/<dataset>/<version>.json`, with attribution |
| `htr-tables-experiments` | `<experiment id>/plan.json`, `state.json`, `jobs/`, `failures/`, `checkpoints/`, `progress/`, and `files/` with maps and the best weights |
| `htr-tables-features` | Cache of intermediate results: pages prepared for M6, 2.8 GB. **Restricted like the images** |
| `htr-tables-models` | Pretrained weights, 47 MB, checked by hash before use |

Jobs go to a machine in batches, and results are saved at least every 10 s and at the end of a batch. A crash loses at most that.

**Long jobs** save their own state: `jobs.checkpoint().save(bytes)` and `.load()`. If the machine dies, the controller starts the job again and it goes on from there. The file before the last is kept, in case the last one is damaged. A checkpoint is removed when its job is done. **Shared inputs** go through `jobs.cached(key, make)`, with a key from `jobs.feature_key` or `jobs.digest`.

Local copies are in the ignored `runs/cloud/`. An experiment id ends in a hash of its jobs and of the code, so changed code never continues an old run.

**Never uploaded:** the test set, annotations included; SwedPop; ARDIS. A new dataset needs an audit, an allowlist and the owner's approval.

## Restricted images

Allowed in private since 2026-12-23 ([ADR 0016](adr/0016-images-in-private-cloud.md)). [What the terms say and what is uncertain](datasets/finnish-migration.md#cloud-processing).

- **What:** training and development images by a list with the SHA-256 of each file. The lists are in `data/finnish-migration/manifests/`, not in Git. Their versions, sizes and own hashes are in `benchmark/cloud/finnish-images.json`; a list that differs is refused, and so is any path of the test set.
- **Once:** files are stored under their hash. A second upload sends nothing, and the pilot images are not sent again with the full set.
- **Where:** a task that needs the images runs with `region="eu"` and refuses to start elsewhere. This costs 15% more, which estimates include. **Files at rest and logs are in the United States;** Modal offers no choice.
- **How:** jobs mount the data volume read-only and compare the hash of each image before using it. Do not print file names or image content: logs leave Europe.
- **Never:** public endpoints, shared volumes, copies to other services.
- **To end it:** `modal volume delete htr-tables-data` and `htr-tables-features`.

For training M6 the **A10 is the cheapest per page** of T4, L4 and A10, and the fastest ([measured](experiments/0017-m6-pilot.md#speed-and-cost)). A training writes a line per epoch to the log, and its last validation to `progress/`, which `status` shows.

**Tried without success, Sprint 1.5.4:** a job that read maps again on the GPU in full precision. Packing the maps took longer than reading them, and the second try ran out of 12 GiB of memory. Metered $0.50. Its code is not kept; a new try should write maps in small parts ([0024](experiments/0024-gpu-and-cpu.md#what-was-not-done-and-what-it-cost)).

## Open images

Cells of DARE (CC BY 4.0) go by `benchmark/cloud/dare-cells.csv`, with the hash of each file. Volumes kept in reserve are not on the list, and a test checks it. The cells are open, but the volume stays private like the others.

## Rules that keep it safe

- **Money:** see [Budget](#budget). Memory and cores cannot grow past the request. Work that Modal itself moves to another machine is bounded by the same deadline.
- **Writing:** one job, one file, one writer. A file is written beside its place and then moved there.
- **Equality:** compare with `compare` before trusting a new place. Chosen methods must be the same on every page. Positions and gains may differ by at most 1e-6: far below what is scored (2% of a table), and above the rounding that other processors and libraries cause. Larger differences must be explained.
- **Caches:** `jobs.feature_key` names an intermediate result by everything it depends on. M0+ and the layout of a page depend on the page and fixed parameters and can be shared by all folds. M1 and M2 also depend on the reference pages, so each held-out fold has its own.
