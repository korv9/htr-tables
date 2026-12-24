# Architecture Decision Records

For decisions that outlive a sprint. Small or reversible choices belong in the sprint record.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-external-htrflow-extension.md) | External HTRflow extension, not upstream changes | Accepted |
| [0002](0002-retrieval-not-clusters.md) | Retrieval, not fixed clusters | Accepted |
| [0003](0003-cpu-first.md) | CPU first | Accepted |
| [0004](0004-column-representation.md) | Canonical column representation | Accepted |
| [0005](0005-automatic-localisation-is-principal.md) | Automatic localisation is the principal setting | Accepted |
| [0006](0006-unseen-volumes-by-exclusion.md) | Unseen reference volumes by exclusion | Accepted |
| [0007](0007-public-and-restricted-data.md) | Public and restricted data | Accepted |
| [0008](0008-boundary-scoring.md) | How column boundaries are scored | Accepted |
| [0009](0009-source-groups.md) | Source groups are connected components | Accepted |
| [0010](0010-ruling-baselines.md) | Baselines from rulings, oracle kept apart | Accepted |
| [0011](0011-joint-retrieval.md) | Reference and placement are found together | Accepted |
| [0012](0012-consensus-by-structure.md) | Vote on structure, then copy one reference | Accepted |
| [0013](0013-router.md) | Choose a whole answer per page, by a rule unless learning clearly wins | Accepted |
| [0014](0014-optional-modal.md) | Modal as an optional place to run and store | Accepted; rule on images changed by 0016 |
| [0015](0015-path-over-lines.md) | Choose lines as the best path; keep M3 as the main method | Accepted, pending review |
| [0016](0016-images-in-private-cloud.md) | Finnish images in a private cloud | Accepted |
| [0017](0017-neural-segmentation.md) | Find lines with a small U-Net; five folds before it replaces M3 | Accepted; the five folds are done, see 0019 |
| [0018](0018-robust-reconstruction.md) | The aim is robust reconstruction; the retrieval findings stay | Accepted |
| [0019](0019-m6b-replaces-m3.md) | M6b replaces M3 as the main method | Accepted by the owner, with an exception to frozen condition 6 |
| [0020](0020-divide-by-whole-hypotheses.md) | Divide tables by comparing whole hypotheses, with references for the number of tables | Accepted by the owner. P4 incumbent, P2 fallback, P3 alternative |
| [0021](0021-cells-from-crossed-lines.md) | Cells are crossings of straight rows and columns, and rows are found apart from columns | Accepted by the owner. R3 baseline for rows, R2 fallback |
| [0022](0022-keep-r3-for-rows.md) | R3 stays the row baseline, and R4 is not trained on five folds | Accepted by the owner. No five folds of R4 |
| [0023](0023-reader-for-dates.md) | Read dates with the Finnish TrOCR, cut as HTRflow cuts, and let people check | Accepted |
| [0024](0024-swedish-register-as-application.md) | Rotemansarkivet is the Swedish application, and sources are described by profiles | Scope accepted by the owner; technical part proposed |
| [0025](0025-library-and-studies.md) | One library, one subpackage of studies | Accepted by the owner |
| [0026](0026-fine-tune-the-finnish-reader.md) | Fine-tune `fin` for dates, and judge it on two countries | Accepted |
| [0027](0027-guided-reading-of-dates.md) | A column of dates is read by a guided reader | Accepted |
| [0028](0028-half-way-weights-for-dates.md) | Mixed weights for columns of dates | Proposed, changed after its test; awaits the owner |

Each ADR has the seven fields that `scripts/check_docs_workflow.py` checks. To replace one, write a new ADR and mark the old one as superseded.
