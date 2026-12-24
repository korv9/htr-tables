# Memory, Disk and Cloud

How the project stays usable on a computer with 16 GB of memory and little free disk. Measured on 2026-12-24; details in [Sprint 1.5.9](sprints/tables/1.5.9-simpler-architecture.md).

## Rules

1. **Training of neural networks runs on Modal first** ([cloud](cloud.md)), as does anything over ten minutes that splits into parts and may leave this computer.
2. **Processes follow the free memory.** Local pools ask `experiments.common.at_once(most, each)`, which fills at most three quarters of what is free. Fewer processes change the time, never the result. New pools must use it.
3. **Read when needed, not on import.** Library modules load no PyTorch, scikit-learn or plotting unless their work is that; a test checks it. Large archives are streamed in blocks (`outside.py`), and only a bounded sample of pictures is kept.
4. **Caches in memory have a size.** `lru_cache` with a small number, never without a limit.
5. **No second copy of a dataset.** Data is read where it lies ([local data](engineering.md#local-data)). Whoever unpacks or cuts pictures says so and removes them.
6. **At least 6 GB of the disk stays free.** `acquire` and `dataset` refuse to go below their limits.

## What lies where, and how long

| Place | Holds | Made again by | Life |
|---|---|---|---|
| `.ruff_cache`, `.mypy_cache`, `.pytest_tmp`, `__pycache__`, `tmp/checks` | Caches of the tools | The next run | Any time: `scripts/clean.py` |
| `.venv` | Packages, linked from uv's cache | `uv sync` | Keep while working |
| `tmp/` | Loose notes and trial output | Nobody | Look before deleting |
| `runs/gallery*` | Local pages of real examples | Their commands, some minutes | Any time, by hand |
| `runs/<sprint>/` | Results and stages that later studies read | Hours of computing | **Keep** |
| `runs/cloud/` | Results, checkpoints and maps from Modal | Paid runs | **Keep** |
| `models/` | Pinned weights | Download | **Keep** |
| `data/` | Raw data and annotations | Download, if it still exists | **Keep** |

## Cleaning

```sh
uv run python scripts/clean.py          # shows what would go
uv run python scripts/clean.py --yes    # deletes it
```

It knows a fixed list of caches in this folder, skips links and everything Git follows, and never looks into `data/`, `models/` or `runs/`.

Caches shared with other projects are the owner's to clean, with the tools' own commands: `uv cache prune`, `pip cache purge`, `hf cache prune`. Packages in a `.venv` are hard links into uv's cache, so deleting an environment frees little until the cache is pruned.

## Known heavy steps

| Step | Peak | Note |
|---|---:|---|
| Annotated training cells, `cell_study.annotated()` | 0.7 GB | 474,898 cells on 1,252 pages, as Python objects |
| One fold of the rows study | 1.2 GB | Five at once would need about 6 GB. Now as many as fit |
| Scoring of cells, eight processes | 3.2 GB | Half of it in the main process |
| One page as grey picture and masks | below 0.1 GB | |

Cells as arrays instead of objects would cut the first two. It touches frozen code, so it waits for a study that needs it.
