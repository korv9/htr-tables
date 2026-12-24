# Knowledge Transfer from swedish-historical-htr

Every part of the earlier project, and what became of it here. Read on 2026-12-24 at `b791713` plus uncommitted work of its Sprint 1.6 (marked U). Nothing there was changed.

**Rights.** The repository has no licence file. All commits are by the owner, who decided on 2026-12-22 that suitable code may be reused here under Apache-2.0. No third-party code was found in the ported files. Data have their own terms, see the [registry](../datasets/registry.md).

**Working without it.** No code here imports or calls the earlier repository. Data are found through [settings](../engineering.md#local-data).

Kinds: **reuse** as it is, **adapt**, **reimplement**, **keep** as evidence there, **defer**, **reject**.

## Code

Paths are below `src/swedish_htr/`.

| Part | Where, last commit | Kind | Here | Why, and known limits |
|---|---|---|---|---|
| Ledger geometry v3: columns, header, rows, seams | `ledger_table.py`, `606b862` | **Adapt** | `ledger.py` | The only thing that finds cells on the Swedish form. Same arithmetic, 405 of 405 cells equal. Reads columns 1 to 7 of one form at one resolution |
| Flags: second person, cut writing, strokes, empty | `ledger_table.py`, `606b862` | **Adapt** | `ledger.py`, flags in `cells.py` | No person has checked them |
| Pictures out of a PDF | `ledger_table.extract_pages`, `80405dd` | **Reimplement** | `ledger.embedded_images` | `pypdf` in place of `pypdfium2`; same bytes |
| Older detection v1 and v2 | `ledger_table.py`, `80405dd` | **Keep** | – | Worse than v3 on every measure |
| Layout of `ROTEMAN_ID`, page table | `swedpop.py`, `eaadf42` | **Adapt** | `roteman.py` | Layout is inferred, not documented by SwedPop |
| Aligning records with cells | `ledger_pilot.align`, `80405dd` | **Adapt** | `roteman.link` | Never one to one by force. New: reasons, blank rows, estimated dates left out |
| Inventory and statistics of SwedPop | `swedpop.py`, `swedpop_explore.py`, `eaadf42` | **Keep** | Column check in `registry.py` | Its output is restricted. Not needed for linking |
| Sample for review, weighted estimate | `ledger_review.py`, `606b862` | **Adapt** | `review.py` | Small and right. Tests recreate a case where a plain share would mislead |
| Web page for blind review | `ledger_review.py`, `606b862` | **Defer** | Record type `HumanReview` in `fields.py` | Needed in the sprint that annotates; the Workbench may do it better |
| Grouped bootstrap | `year_metrics.py`, U | **Reuse**, done in Sprint 1.1 | `bootstrap.py` | – |
| Calibration, coverage by confidence | `year_metrics.py`, U | **Reject** | `metrics.risk_coverage`, `reading_results.coverage` | We have our own since Sprint 1.5 |
| Ruling masks | `ledger_table.py`, `80405dd` | **Reimplement**, done in Sprint 1.2 | `rulings.py` | General pages need other settings, so `ledger.py` keeps its own two lines of masks |
| Networks for years, training | `year_cnn.py`, `d8227f3`; `year_models.py`, U | **Keep**, may return | – | Cannot read years before 1891; would add training code for four digits. Wanted only if the [side question](../experiments/specialised-reader-design.md) is approved |
| Splits by parish and volume | `splits.py`, `d8227f3` | **Reject** | `splits.py` | Same idea, already here for Finnish records |
| ARDIS download and checks | `ardis.py`, `ccd3379` | **Keep** | Hashes in `benchmark/datasets.json` | Data are already on the computer |
| Robustness sweep | `year_robustness.py`, U | **Reject** | – | Two known faults: two levels of line width are the same, and noise goes one way only |
| Transfer to the ledger | `year_transfer.py`, U | **Keep**, restricted | – | Compares with the register; may not be published |
| Resolution study | `ledger_study.py`, `606b862` | **Keep** | Finding in [rotemansarkivet.md](../datasets/rotemansarkivet.md) | Answered once and for all for this PDF |
| Figures | `year_figures.py`, U, and others | **Reject** | `ledger_figures.py` | New figures from checked numbers |

Commits are the last that changed the file on that branch; first versions are older.

## Settings, annotations and data

| Part | Kind | Why |
|---|---|---|
| `configs/ledger_07393_v3.toml` | **Adapt** | Became `ledger.WARD_LEDGER`, checked by the equal cells |
| `configs/annotations/ledger-07393-*.json` | **Defer** | Made by an agent. A person must make the truth for the Swedish test, without seeing these |
| Stored cells and pages of v1 to v3 | **Keep** | Used to check the port; can be made again here |
| Birth years from the register beside cells | **Reject** | Restricted, and harmonised values are not text |
| Weights trained on ARDIS | **Keep**, restricted | Whether they may be shared is not settled |
| Ledger PDFs, CC BY | **Reuse** | Copied to ignored `data/rotemansarkivet/`, 9 MB, hashes in the registry |
| SwedPop and ARDIS files | **Reuse** in place | Read where they lie. No second copy of 6.4 GB |

## Documents and ways of working

| Part | Kind | Here |
|---|---|---|
| `docs/datasets/rotemansarkivet.md`, the two ledger reports | **Adapt** | [rotemansarkivet.md](../datasets/rotemansarkivet.md), with a corrected description of the folio |
| `swedpop.md`, `swedpop-archival-linkage.md`, data dictionary | **Adapt** | [swedpop.md](../datasets/swedpop.md), [register linkage](../register-linkage.md) |
| `ardis.md`, Sprint 1.6 reports | **Adapt** | [ardis.md](../datasets/ardis.md), [previous research](previous-research.md) |
| `data-gaps-and-research-opportunities.md`, `training-data-coverage.md` | **Adapt** | [data gaps](data-gaps.md) |
| `historical-domain-transfer.md` | **Adapt** | [domain transfer](domain-transfer.md) |
| `annotation-efficiency.md` | **Reject** | Replaced by [our design](../experiments/annotation-efficiency-design.md) and the one for [dates](../experiments/date-adaptation-design.md). Kept from it: uncertainty cannot find what a model has never seen |
| `rotemansarkivet-acquisition-plan.md` | **Adapt** | [Further volumes](../datasets/rotemansarkivet.md#further-volumes) |
| Agent instructions, skills, verification | **Reuse**, done in Sprint 1.0 | – |

## Sprints there

| Sprint | Subject | State |
|---|---|---|
| 1.0, 1.1 | Repository; ARDIS acquired and explored | Done |
| 1.2 | First network for years, 91.10% | Done; weights lost, number not repeatable |
| 1.3 | SwedPop explored, layout of the ids | Done; statistics restricted |
| 1.4 | Ledger v1 and v2, alignment | Done; one of four held-out folios failed |
| 1.5 | Ledger v3, flags, sample for review | Done; **the review itself was never made** |
| 1.6 | Three networks, unseen years | Done, uncommitted, waiting for review |
