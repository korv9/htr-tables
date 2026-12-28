# Figures

Every image here is listed with its source. `scripts/check_public.py` refuses unlisted images. List a figure only after looking at it and confirming that it shows no part of a restricted page.

| File | Made by | Shows |
|---|---|---|
| `ledger_preview.png` | Edge screenshot of `examples/quickstart.py` output | Stockholms stadsarkiv, Rotemansarkivet, ledger 07393 folio 7 via Stockholmskällan post 8502, CC BY. Cropped and labelled with predicted geometry and machine readings. |
| `readme_overview.png` | `python scripts/generate_readme_figures.py` | Stockholms stadsarkiv, Rotemansarkivet, ledger 07393 folio 7 via Stockholmskällan post 8502, CC BY. Cropped and scaled; form-specific grid (`ledger-v3`) and unverified model predictions added. |
| `readme_detection.png` | `python scripts/generate_readme_figures.py` | Stockholms stadsarkiv, Rotemansarkivet, ledger 07393 folio 7 via Stockholmskällan post 8502, CC BY. Side-by-side original and form-specific cell polygons (`ledger-v3`). |
| `readme_transcription.png` | `python scripts/generate_readme_figures.py` | Stockholms stadsarkiv, Rotemansarkivet, ledger 07393 folio 7 via Stockholmskällan post 8502, CC BY. Cropped cells with unverified `fin` and guided `swedish-lion` predictions. |
| `readme_structure.png` | `python scripts/generate_readme_figures.py` | Stockholms stadsarkiv, Rotemansarkivet, ledger 07393 folio 7 via Stockholmskällan post 8502, CC BY. Row 24 with mapped fields highlighted and unverified structured record output. |
| `readme_review.png` | `python scripts/generate_readme_figures.py` | Stockholms stadsarkiv, Rotemansarkivet, ledger 07393 folio 7 via Stockholmskällan post 8502, CC BY. Low-confidence Row 25 cell highlighted alongside enlarged crop, model prediction, confidence and flags. |
| `readme_redaction.png` | `python scripts/generate_readme_figures.py` | Synthetic demonstration table (no real personal data), before and after `htr_tables.redact()` and `htr_tables.sanitize_for_sharing()`. |
| `readme_batch.png` | `python scripts/generate_readme_figures.py` | Stockholms stadsarkiv, Rotemansarkivet, ledger 07393 folios 1, 3, 5 and 7 via Stockholmskällan post 8502, CC BY. Cropped and scaled with `ledger-v3` grids and measured `process_batch` resume counts. |
| `readme_dates.png` | `python scripts/generate_readme_figures.py` | DARE Database (Dahl et al., doi.org/10.5281/zenodo.17589563), CC BY 4.0. Five held-out Swedish date cells comparing standard recognition, constrained decoding and reference labels. |
| `table_shapes.png` | `python -m htr_tables.experiments.quality` | Counts of rows and columns per table, training split |
| `cell_types.png` | `python -m htr_tables.experiments.quality` | Share of cell types, training and development splits |
| `baseline_comparison.png` | `python -m htr_tables.experiments.baseline_report` | M0 and M0+: F1, table count and column counts right, training split |
| `baseline_f1_structure.png` | `python -m htr_tables.experiments.baseline_report` | Pages by F1, and how many have the whole structure right, training split |
| `baseline_extra_missing.png` | `python -m htr_tables.experiments.baseline_report` | Missing and additional boundaries per page, training split |
| `localisation_error.png` | `python -m htr_tables.experiments.baseline_report` | Error of the outer sides, training split |
| `outline_loss.png` | `python -m htr_tables.experiments.baseline_report` | F1 lost by a copied layout with automatic outlines (oracle comparison), training split |
| `outline_error_and_f1.png` | `python -m htr_tables.experiments.baseline_report` | F1 by error of the outer sides, printed pages, training split |
| `baseline_time.png` | `python -m htr_tables.experiments.baseline_report` | Time per page, training split |
| `baseline_steps_synthetic.png` | `python -m htr_tables.experiments.page_views demo` | Steps of M0+ on a drawn page. Not a measured result |
| `m1_comparison.png` | `python -m htr_tables.experiments.retrieval_report` | M1, M0+ and controls, training split |
| `m1_complementarity.png` | `python -m htr_tables.experiments.retrieval_report` | F1 of M1 against M0+ page by page, training split |
| `m1_score_and_quality.png` | `python -m htr_tables.experiments.retrieval_report` | F1 and structure by retrieval score, training split |
| `m1_potential.png` | `python -m htr_tables.experiments.retrieval_report` | Oracle choice between methods and true outlines, training split |
| `m1_outline_gap.png` | `python -m htr_tables.experiments.retrieval_report` | F1 lost by not knowing the outline (oracle comparison), training split |
| `m1_steps_synthetic.png` | `python -m htr_tables.experiments.retrieval_views demo` | Steps of M1 on drawn pages. Not a measured result |
| `m2_comparison.png` | `python -m htr_tables.experiments.consensus_report` | M0+, M1 and M2, training split |
| `m2_neighbours.png` | `python -m htr_tables.experiments.consensus_report` | Gain over M1 by number and kind of votes, with intervals, training split |
| `m2_agreement.png` | `python -m htr_tables.experiments.consensus_report` | F1 and structure by votes for the winner, training split |
| `m2_diversity.png` | `python -m htr_tables.experiments.consensus_report` | F1 and structure by number of source groups among five references, training split |
| `m2_potential.png` | `python -m htr_tables.experiments.consensus_report` | Oracle choice between methods, training split |
| `m2_unknown_forms.png` | `python -m htr_tables.experiments.consensus_report` | Low score as an alarm for unknown forms, training split |
| `m2_disagreements.png` | `python -m htr_tables.experiments.consensus_report` | How pages differ from the usual annotation of their form, training split |
| `m2_steps_synthetic.png` | `python -m htr_tables.experiments.consensus_views demo` | Steps of M2 on drawn pages. Not a measured result |
| `m3_comparison.png` | `python -m htr_tables.experiments.routing_report` | M0+, M1, M2, M2-5, M3 and the best choice per page (oracle), training split |
| `m3_routing.png` | `python -m htr_tables.experiments.routing_report` | Similarity, gain of M2-5 and the choice made, page by page without names, training split |
| `m3_regret.png` | `python -m htr_tables.experiments.routing_report` | F1 lost by the choice, training split |
| `m3_potential.png` | `python -m htr_tables.experiments.routing_report` | Router families against the oracle, training split |
| `m3_inputs.png` | `python -m htr_tables.experiments.routing_report` | Loss when an input is shuffled, training split |
| `m3_calibration.png` | `python -m htr_tables.experiments.routing_report` | Predicted and observed quality, training split |
| `m3_review.png` | `python -m htr_tables.experiments.routing_report` | Errors found by share of pages reviewed, training split |
| `m3_unknown_forms.png` | `python -m htr_tables.experiments.routing_report` | Signals for unknown and poorly placed forms, training split |
| `m3_boundary_oracle.png` | `python -m htr_tables.experiments.routing_report` | Ceilings for combining lines (oracle), training split |
| `m3_time.png` | `python -m htr_tables.experiments.routing_report` | F1 by time per page, training split |
| `m3_steps_synthetic.png` | `python -m htr_tables.experiments.routing_views demo` | Two choices on drawn pages. Not a measured result |
| `m4_results.png` | `python -m htr_tables.experiments.fusion_report` | M0+ to M4c, training split |
| `m4_pages.png` | `python -m htr_tables.experiments.fusion_report` | Pages corrected and broken by M4c, training split |
| `m4_ceiling.png` | `python -m htr_tables.experiments.fusion_report` | Structure reached, and possible with perfect choices (oracle), training split |
| `m4_steps_synthetic.png` | `python -m htr_tables.experiments.fusion_report` | Steps of M4c on an invented page. Not a measured result |
| `m6_results.png` | `python -m htr_tables.experiments.neural_report` | M0+ to M6b+R, outer fold 3 of the training split |
| `m6_curves.png` | `python -m htr_tables.experiments.neural_report` | Training loss, and line F1 on the inner fold |
| `m6_recovery.png` | `python -m htr_tables.experiments.neural_report` | Lines missed by M0+ and M2-5 that M4c and M6b find, outer fold 3 |
| `m6_architecture.png` | `python -m htr_tables.experiments.neural_report` | Diagram of M6 |
| `m6_invented_page.png` | `python -m htr_tables.experiments.neural_report` | The trained network on a page drawn by code. Not a measured result |
| `m6_five_folds.png` | `python -m htr_tables.experiments.validation_report` | M6b minus M3 with intervals: pilot fold, four new folds, all five |
| `m6_five_folds_methods.png` | `python -m htr_tables.experiments.validation_report` | M0+ to M6b, four new folds of the training split |
| `m6_five_folds_curves.png` | `python -m htr_tables.experiments.validation_report` | Training loss, and line F1 on the inner fold, for five networks |
| `m6_error_origin.png` | `python -m htr_tables.experiments.validation_report` | Where missing lines were lost, and what perfect choices would give (oracle) |
| `m6_near_misses.png` | `python -m htr_tables.experiments.validation_report` | Lines 2 to 4% away: answer, annotation and visible ruling (oracle) |
| `m6_division.png` | `python -m htr_tables.experiments.partition_report` | Variants of dividing tables minus M6b, with intervals, five folds |
| `m6_division_counts.png` | `python -m htr_tables.experiments.partition_report` | Pages with tables merged and split, M6b and P4 |
| `m6_bands.png` | `python -m htr_tables.experiments.partition_report` | F1 after a second look in 8 to 64 bands, minus M6b |
| `m6_numerics.png` | `python -m htr_tables.experiments.partition_report` | The two pages where GPU and CPU disagree |
| `cells_methods.png` | `python -m htr_tables.experiments.cell_report` | Correct cells with annotated rows (oracle) and whole pages, M0+ to M6b-P4, training split |
| `cells_overlap.png` | `python -m htr_tables.experiments.cell_report` | Overlap of cells with annotated (oracle) and automatic rows, training split |
| `cells_errors.png` | `python -m htr_tables.experiments.cell_report` | Cells lost to one error. Simulated in annotated grids of the training split |
| `cells_trust.png` | `python -m htr_tables.experiments.cell_report` | Share wrong among accepted cells, surest first, training split |
| `cells_steps_invented.png` | `python -m htr_tables.experiments.cell_report` | From page to cells, and one missed line, on an invented page. Not a measured result |
| `cells_wrong_place_invented.png` | `python -m htr_tables.experiments.cell_report` | How values change variable or person, with invented persons. Not a measured result |
| `rows_results.png` | `python -m htr_tables.experiments.row_figures` | Cells with rows and columns annotated (oracle) or automatic, with R3 and R4, outer fold 3 of the training split |
| `rows_lost.png` | `python -m htr_tables.experiments.row_figures` | What right places, right counts or annotated columns would add to R4. Oracle and post-hoc, outer fold 3 |
| `rows_maps_invented.png` | `python -m htr_tables.experiments.row_figures` | R4 on an invented page: its map and the rows. Not a measured result |
| `text_contents.png` | `python -m htr_tables.experiments.row_figures` | What the transcribed cells hold: training split, development split and three extra volumes |
| `chain_planned.png` | `python -m htr_tables.experiments.row_figures` | Diagram from page to record. Part built, part planned |
| `read_models.png` | `python -m htr_tables.experiments.reading_figures` | Three readers on annotated cells (oracle), and by what is written, evaluation folds 2 and 3 |
| `read_formats.png` | `python -m htr_tables.experiments.reading_figures` | How the transcribed dates are written, by role |
| `read_confusion.png` | `python -m htr_tables.experiments.reading_figures` | Digits written against digits read, annotated cells (oracle), evaluation folds 2 and 3 |
| `read_places.png` | `python -m htr_tables.experiments.reading_figures` | Digits read right by what they stand for, evaluation folds 2 and 3 |
| `read_crops_invented.png` | `python -m htr_tables.experiments.reading_figures` | Crops of an invented column. Not a measured result |
| `read_degradation.png` | `python -m htr_tables.experiments.reading_figures` | Reading with annotated (oracle) and automatic rows and columns, evaluation folds 2 and 3 |
| `read_kinds.png` | `python -m htr_tables.experiments.reading_figures` | Why records are lost, three readers, automatic chain, evaluation folds 2 and 3 |
| `read_confidence.png` | `python -m htr_tables.experiments.reading_figures` | Confidence against accuracy, and accuracy against coverage, evaluation folds 2 and 3 |
| `read_cost.png` | `python -m htr_tables.experiments.reading_figures` | Price against accuracy, evaluation folds 2 and 3 |
| `read_overlap.png` | `python -m htr_tables.experiments.reading_figures` | Overlap of the cell against accuracy, evaluation folds 2 and 3 |
| `read_whole.png` | `python -m htr_tables.experiments.reading_figures` | From page to record, with what each step gives, evaluation folds 2 and 3 |
| `dates_datasets.png` | `python -m htr_tables.experiments.date_views figures` | Three readers on Swedish (DARE) and Finnish dates, and by what is written |
| `dates_kinds.png` | `python -m htr_tables.experiments.date_views figures` | Kinds of wrong dates, both datasets |
| `dates_confusion.png` | `python -m htr_tables.experiments.date_views figures` | Digits written against digits read by `fin`, both datasets |
| `dates_trust.png` | `python -m htr_tables.experiments.date_views figures` | Confidence against dates right, both datasets |
| `dates_examples.png` | `python -m htr_tables.experiments.date_views figures` | Real cells of DARE with input, label and three answers. CC BY 4.0, credit in the picture |
| `dates_two_kinds.png` | `python -m htr_tables.experiments.date_views figures` | Two real cells of DARE, CC BY 4.0, credit in the picture, beside a drawn Finnish date |
| `dates_quality_flags.png` | `python -m htr_tables.experiments.date_quality figures` | Real cells of DARE by flag, with label and answer. CC BY 4.0, credit in the picture |
| `dates_quality.png` | `python -m htr_tables.experiments.date_quality figures` | Dates right by flag, and causes of wrong answers |
| `dates_layout.png` | `python -m htr_tables.experiments.date_layout figures` | Dates right as published and guided by the calendar, evaluation cells |
| `dates_layout_examples.png` | `python -m htr_tables.experiments.date_layout figures` | Real cells of DARE: mended, still wrong, invented. First by hash. CC BY 4.0 |
| `dates_clusters.png` | `python -m htr_tables.experiments.date_clusters figures` | Groups of alike cells of DARE: typical ones and the oddest. CC BY 4.0 |
| `dates_clusters_use.png` | `python -m htr_tables.experiments.date_clusters figures` | Embeddings in two directions; wrong answers among odd and unsure cells |
| `tuning.png` | `python -m htr_tables.experiments.tuning_results figures` | Training curve; dates right before and after training, two countries |
| `tuning_examples.png` | `python -m htr_tables.experiments.tuning_results figures` | Real cells of DARE before and after training. First by hash. CC BY 4.0 |
| `forgetting.png` | `python -m htr_tables.experiments.forgetting figures` | Letter errors in running text, published, half-way and trained. Totals only |
| `annotation.png` | `python -m htr_tables.experiments.annotation_results figures` | Dates right by number and choice of annotated cells |
| `dates_review.png` | `python -m htr_tables.experiments.date_review figures` | Dates right among those kept without review, surest first |
| `ledger_zero_shot.jpg` | `python -m htr_tables.experiments.ledger_dates figures` | Folio 7 of ledger 07393 with cells by networks trained on Finnish records. CC BY, credit in the picture. Not checked |
| `ledger_records.jpg` | `python -m htr_tables.experiments.ledger_dates examples` | Strips with a date of birth from ledger 07393, the record made of them and one reading by eye. All that differ among 60 are shown. CC BY, credit in the picture. Unverified |
| `final_rehearsal.png` | `python -m htr_tables.experiments.final figures` | Whole pages right by method, development split |
| `models_evolution.png` | `python -m htr_tables.experiments.model_docs write` | M0 to M6b-P4, five folds of the training split |
| `models_f1_structure.png` | `python -m htr_tables.experiments.model_docs write` | F1 against whole pages |
| `models_cost.png` | `python -m htr_tables.experiments.model_docs write` | Whole pages against estimated cost of use |
| `ledger_anatomy.jpg` | `python -m htr_tables.experiments.ledger_figures` | A real folio of ledger 07393 and its four panels. CC BY, credit in the picture |
| `ledger_text.jpg` | `python -m htr_tables.experiments.text_figures ledger` | First 14 rows with writing, in an order drawn by hash, of column 1 in ledger 07393: one reading by eye and three readers. CC BY, credit in the picture. Unverified |
| `text_readers.png` | `python -m htr_tables.experiments.text_figures readers` | Words in Finnish cells: letters wrong of four readers, and what a list of known words does |
| `spotting.png` | `python -m htr_tables.experiments.text_figures search` | Finding the same word again by string, reading and picture; one reading by a person given to many cells |
| `occupations.png` | `python -m htr_tables.experiments.text_figures codes` | HISCO codes right against simulated errors in the titles |
| `blending.png` | `python -m htr_tables.experiments.blending figures` | Dates and running text by share of the trained weights, known cells and 31 new volumes |
| `blending_examples.png` | `python -m htr_tables.experiments.blending figures` | Cells of DARE (CC BY 4.0) from the new volumes, read by the published and the half-way weights |
| `ledger_cells.jpg` | `python -m htr_tables.experiments.ledger_figures` | Part of the same folio, with cells found by ledger-v3. CC BY, credit in the picture. Nothing read or checked |
| `ledger_versions.png` | `python -m htr_tables.experiments.ledger_figures` | Errors of v1 to v3 of the ledger reader, from the earlier project. Development results |
| `ardis_years.png` | `python -m htr_tables.experiments.ledger_figures` | Years read right by three networks of the earlier project, on ARDIS |
| `datasets_years.png` | `python -m htr_tables.experiments.ledger_figures` | Years covered by the datasets |
| `m7_design.png` | `python -m htr_tables.experiments.neural_report` | Diagram of the proposed M7 |

## Credit for DARE

Dahl, Johansen, Sørensen, Wittrock and Westermann, DARE Database, [doi.org/10.5281/zenodo.17589563](https://doi.org/10.5281/zenodo.17589563), CC BY 4.0. Changes: scaled, cut as the readers see them, labels and answers added.

## Credit for the ledger

Source: Stockholms stadsarkiv, Rotemansarkivet, via [Stockholmskällan, post 8502](https://stockholmskallan.stockholm.se/post/8502), CC BY. Changes: cut, scaled, outlines and labels added. Never show them together with register values.

## Local gallery

`uv run python -m htr_tables.experiments.gallery` writes `runs/gallery/index.html` in about 20 seconds: Finnish pages with annotated and found tables, read cells sorted by kind of failure, the ledger with its flags, the tax return, and years from ARDIS, each with its source and status. **It shows restricted pictures and must stay on this computer.** Sections whose data are missing say so.

The [fetched datasets](../datasets/acquisitions.md) have two pages of their own, with choices by dataset, period, volume, length and kind: `python -m htr_tables.experiments.outside_gallery development` writes `runs/gallery-lines/index.html`, and `... evaluation` writes `runs/gallery-evaluation/index.html`. The second shows open lines only. Both must stay on this computer.

## Where to find which picture

| Subject | Public | Local gallery |
|---|---|---|
| `ledger_preview.png` | Edge screenshot of `examples/quickstart.py` output | Stockholms stadsarkiv, Rotemansarkivet, ledger 07393 folio 7 via Stockholmskällan post 8502, CC BY. Cropped and labelled with predicted geometry and machine readings. |
| Datasets | `datasets_years.png`, [registry](../datasets/registry.md) | Table |
| Finnish against Swedish layouts | Table in [domain transfer](../research/domain-transfer.md), `ledger_anatomy.jpg` | Both, real |
| Years in ARDIS | `ardis_years.png` | Pictures |
| Anatomy of the ledger | `ledger_anatomy.jpg` | Folio 5 |
| Reconstructed tables | `cells_steps_invented.png` | Finnish pages |
| Original and extracted cells | `ledger_cells.jpg` | Cells with flags |
| Special geometry | `ledger_versions.png` | Folio 5 |
| Network | `m6_architecture.png` | – |
| Readings | `read_models.png`, `read_kinds.png` | Cells of dates, three readers |
| Linking and lineage | [Diagram](../register-linkage.md#lineage) | Not shown: restricted |
| Design of the Swedish test | [Protocol](../experiments/swedish-validation-protocol-v1.md) | – |
| From model to model | `models_evolution.png` | – |
| Limits | `read_whole.png`, [data gaps](../research/data-gaps.md) | Failures |
| Whole chain | [Diagram](../source-profiles.md#stages) | – |

## Pictures with every evaluation

A permanent rule since Sprint 1.5.9, for every model that works on images. Numbers hide what a glance shows.

| Shown | For |
|---|---|
| Original, and the **actual input** of the model after cutting, scaling and normalising | Every example |
| Prediction and truth, on the same picture | Every example |
| Successes, failures and doubtful cases | Drawn by a rule written down before looking, such as a hash of the name. Hand-picked ones are marked as such |
| Versions side by side, on the same examples | When two versions are compared |

- **Public:** drawn pages, or images whose entry in the [registry](../datasets/registry.md) says that they may be shown, with their credit. Listed above after being looked at.
- **Restricted:** in a local gallery only (`python -m htr_tables.experiments.gallery`), below `runs/`. The record names the command and says what was seen, in words.
- Never pages of the sealed test set, nor closed lines of an evaluation set.
| `impact_budget.png` | `python -m htr_tables.experiments.impact_views figures` | Consequential errors found by share of records checked, eight orders. Totals only |
| `impact_coverage.png` | `python -m htr_tables.experiments.impact_views figures` | Risk-coverage curves of four orders. Totals only |
| `impact_confidence.png` | `python -m htr_tables.experiments.impact_views figures` | Missing, wrong and misplaced values by confidence. Totals only |
| `impact_meaning.png` | `python -m htr_tables.experiments.impact_views figures` | Wrong letters against wrong meaning; two entropies of Swedish cells |
| `impact_statistics.png` | `python -m htr_tables.experiments.impact_views figures` | Error of ten research questions by share checked. Totals only |
| `impact_causes.png` | `python -m htr_tables.experiments.impact_views figures` | Records won by putting the columns of pages right. Totals only |
| `impact_examples.png` | `python -m htr_tables.experiments.impact_views figures` | Real cells of DARE, chosen by rule: sure but wrong, unsure but right, found, missed. CC BY 4.0, credit in the picture |
| `impact_demo_cells.jpg` | `python -m htr_tables.experiments.impact_views demo` | Real cells of DARE for the [demo](../research/impact-review/demo.html), which has the credit. CC BY 4.0 |
