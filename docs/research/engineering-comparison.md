# How Riksarkivet Builds Its Software, and What We Take From It

Read in local clones on 2026-12-24, at fixed commits. No code was copied. HTRflow and htrflow-batch are under EUPL-1.2, Workbench and Rask under Apache-2.0. Counts are of tracked Python files with their tests. The judgements are ours.

| | HTRflow `ad686f5` | htrflow-batch `8903519` | Workbench `36ce76c` | Rask `57f1dbf` | Here, after Sprint 1.5.9 |
|---|---|---|---|---|---|
| Size | 54 files, 7,102 lines | 147 files, 59,821 lines | 469 files, 95,500 lines | 1,104 files, 207,000 lines | 97 modules, 27,300 lines, without tests |
| Shape | One package | Three packages in one workspace | Services and packages | Services and packages, 139 decision records | One library, one subpackage of studies |
| Models | `models/base_model.py`: one abstract class of 64 lines, one method `_predict`; a folder per supplier | Runs HTRflow | Over a protocol | – | A function per method; two reader classes |
| Settings | YAML checked by Pydantic, `pipeline/steps.py:35` | Checked settings | Services' own | Services' own | Frozen dataclasses, written with the results |
| Test markers | `slow`, `gpu`, `teklia`, `kraken` (`pyproject.toml:85`) | `htrflow`, run inside the real image (`Makefile:64`) | `e2e`, `slow`, `annotator`, `media_catalog` (`pyproject.toml:171`) | `e2e` and many below it (`pyproject.toml:231`) | `slow`, `regression`, `htrflow` |
| CI | One job, `uv run pytest -m "not gpu …"` (`tests.yml:26`) | Dagger, read-only rights, pinned actions, no kept token (`ci.yml:8`) | One workflow, Dagger | Several gates through Dagger | One job, read-only rights, pinned actions |
| Optional parts | Extras `kraken`, `ultralytics` | Own packages | Own services | Own services | Extras `neural`, `reading`, `registers`, `reports`, `cloud` |

## Taken over

| Principle | From | Here |
|---|---|---|
| A small core with suppliers at the edge | HTRflow | The library loads neither PyTorch, Modal nor plotting until asked |
| Markers for what needs something special | All four | A test that needs a real HTRflow has its own command |
| The real other program in a test, not an imitation | htrflow-batch, `test-driver-real` | `verify.py htrflow` |
| Unknown markers are errors | Workbench, Rask | `--strict-markers` |
| CI that can only read, with actions pinned by hash | htrflow-batch | `.github/workflows/ci.yml` |
| One invented document shared by tests | HTRflow, `tests/unit/conftest.py` | `drawn.synthetic`, also used by the example |
| The same command on a computer and in CI | htrflow-batch, Workbench | `verify.py full` |

## Too large for this project

| Seen | Why not here |
|---|---|
| A workspace of several packages | One library and one user. A folder divides as well |
| Dagger, containers, charts, services | Nothing is deployed |
| A registry of steps found by subclass (`steps.py:676`) | We have one step, which registers itself |
| An abstract base class for models | Our methods take different inputs, and none is chosen by name at run time |
| Budget scripts for lines of code | A number to look at in a review, not a gate |
| Documentation site | Markdown on GitHub is read directly |

## How near is the structure?

**Near:** one `src/` package, uv, Ruff, pytest markers, optional extras, steps with settings as data, results that enter HTRflow's own `Document`. **Apart:** we have no command-line pipeline, and our unit is a table with rows and columns, which HTRflow has no type for; the grid lives in annotations of its regions ([what survives](../htrflow-cells.md#what-survives)). Two thirds of our code is studies, for which none of the four has a counterpart.
