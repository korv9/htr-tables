# Results as Data

Everything this project has computed and may show, as tables that open directly on GitHub. Nothing here was made for the occasion: `python -m htr_tables.experiments.publish` rewrites what the studies had already stored. **All machine readings are unverified**, and no result has been confirmed by anyone else.

| Folder | Holds | Begin with |
|---|---|---|
| [rotemansarkivet](rotemansarkivet/README.md) | Names, occupations and dates of birth read from 15 folios of a Stockholm ledger, every cell with coordinates, and the scans | [records.csv](rotemansarkivet/records.csv) |
| [handwriting](handwriting/README.md) | What each reader made of Swedish dates, court records and occupations; errors; HISCO codes | [swedish-dates-by-reader.csv](handwriting/swedish-dates-by-reader.csv) |
| [segmentation](segmentation/README.md) | Scores of the column methods on 1,252 pages, rows, cells, learning curves | [methods.csv](segmentation/methods.csv) |
| [domain-adaptation](domain-adaptation/README.md) | A reader trained on Finnish dates, on 1,775 Swedish cells it had not seen | [mixtures.csv](domain-adaptation/mixtures.csv) |
| [annotation-efficiency](annotation-efficiency/README.md) | How few cells need to be annotated, and which | [sets.csv](annotation-efficiency/sets.csv) |
| [impact-review](impact-review/README.md) | Which records a person should check first | [strategies.csv](impact-review/strategies.csv) |
| [benchmarks](benchmarks/README.md) | All experiments with their outcome, failures included; every cloud run and its cost | [experiments.csv](benchmarks/experiments.csv) |

## How to read the files

- UTF-8, comma as separator, one header line. Shares are between 0 and 1 unless the name says percent. Rounded to four decimals.
- A column ending in `_raw` is what a model wrote, unchanged. Columns with `normalized`, and names split into parts, were made from it by rule.
- **An empty field is not known.** `(empty)` means that the reader was asked and saw no text.
- Files with `level_1`, `level_2` … hold one number per row from a nested result; the levels say which. `low_95` and `high_95` are a 95% interval where one was computed. They are copies of files in `benchmark/`, for reading.

## What is not here, and why

These results exist on the owner's computer only.

| Results | Why | What is public instead |
|---|---|---|
| Readings, coordinates and pictures of single cells in the Finnish migration records | The images may not be redistributed. A reading or a coordinate for each cell is derived from them, and they name persons | Scores for each page, counts for each parish |
| Readings of single lines from Riksarkivet's evaluation lines and Älvsborgs lösen | No licence is stated | Totals |
| ARDIS: images, labels, identifiers, answers | No right to redistribute | [Totals](../docs/experiments/0035-dates-across-datasets.md) |
| SwedPop and everything computed from it, such as an earlier project's comparison with ledger 07393 | Agreement on access | Nothing |
| Trained weights: column networks and tuned readers | Trained on the restricted images; the right to share them is unsettled | [Model cards](../docs/models/README.md), learning curves |
| Galleries of Finnish cells, for review at home | They show restricted images | [Drawn pages and open cells](../docs/figures/README.md) |
| The official test pages | Sealed; nobody has opened them, so there is no result | The [protocol](../docs/experiments/protocol-v2.md) |

## Credits

| Source | Licence | Changes |
|---|---|---|
| Stockholms stadsarkiv, SE/SSA/0032, Rotemansarkivet, ledger 07393, via Stockholmskällan (post 8502) | CC BY | Scans taken out of the PDF, otherwise as they were. Text read by models |
| Dahl, Johansen, Sørensen, Wittrock, Westermann: *DARE Database*, [doi.org/10.5281/zenodo.17589563](https://doi.org/10.5281/zenodo.17589563) | CC BY 4.0 | Part of the Swedish labels, with readings added. No images |
| Quirós, Kallio, Vidal: *Finnish Court Records*, [doi.org/10.5281/zenodo.3945088](https://doi.org/10.5281/zenodo.3945088) | CC BY 4.0 | Some lines and occupations, with readings added. No images |
| Enflo, Molinder, Karlsson: *Swedish strikes*, [doi.org/10.34894/81ADQZ](https://doi.org/10.34894/81ADQZ) | CC0 | Titles and codes counted, with predictions added |

The project's own numbers and tables are under the licence of the repository. Everything taken from a source keeps the licence of the source.

## Making the files again

`python -m htr_tables.experiments.publish [folder ...]` needs `runs/` and the datasets on the same computer; the runs are not public. The occupations also need `pandas`. The page scores and all totals can be checked against `benchmark/`, which is public. A test keeps restricted sources out ([test_publish.py](../tests/test_publish.py)).
