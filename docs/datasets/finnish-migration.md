# Dataset audit: Finnish migration records

Audited 2026-12-22. Counts and annotation problems are in the generated [quality report](finnish-migration-quality.md), rows and cells in [their own audit](finnish-migration-cells.md); this page holds rights, leakage and limits.

## Rights

| Question | Answer |
|---|---|
| Annotations | CC BY according to their README, commit `07cea7d` |
| Images | [Zenodo 15836012](https://zenodo.org/records/15836012), v1. May train models, and those models may be distributed. **No redistribution of images** |
| Cloud processing of images | **Not mentioned in the terms.** Allowed in private by the owner's decision of 2026-12-23, with [the uncertainties below](#cloud-processing) |
| Cloud storage of annotations | Allowed by CC BY with attribution. Training and development files are in a private Modal volume, by the allowlist `benchmark/cloud/finnish-annotations.csv` |
| Attribution | TurkuNLP; Finland's Family History Association |

Features such as thumbnails, profiles and hashes are derived from restricted images. They are never published; they may be kept in the private volumes under the same rules as the images. Aggregates may be published.

### Cloud processing

Read 2026-12-23. The licence text of the record comes from its [DataCite metadata](https://api.datacite.org/dois/10.5281/zenodo.15836012), since Zenodo refuses automated reading. The association's rules were read on [its site](https://www.sukuhistoria.fi/sshy/index_eng.htm), English pages only.

| The terms say | Effect here |
|---|---|
| "You are not allowed to redistribute the images" | No sharing, no endpoint, no public volume |
| "can be used to train computer vision models, and trained models can be freely distributed" | Training is allowed. Where it runs is not limited |
| "the association's usage policies apply": material from member pages is "not to be copied for open use", and publication is restricted | Private use is not open use |
| "The source should be mentioned" | Attribution lies beside the files |

**No rule was found that forbids private cloud processing. No rule was found that allows it either.** What remains uncertain:

1. **Is storing the images with a cloud company redistribution?** Read here as no: only the owner's account can open them, and the company acts for the account holder. The association has not been asked. This is a reading, not legal advice.
2. **Files at rest are in the United States.** [Modal states](https://modal.com/docs/guide/data-residency) that volumes, logs and the arguments of detached calls are stored there and that this cannot be chosen. Only the machines can be kept in Europe.
3. **How long deleted files remain** at Modal is not documented on the pages read.
4. **Personal data.** Most records are from 1800 to 1920, and persons in them are very likely dead, which places them outside the GDPR. This was not checked page by page. *Corrected 2026-12-24:* this used to say that all are. By their names the volumes cover 1739 to 1975, and 90% of the training and development pages lie in volumes within 1800 to 1920. **37 of these pages come from 29 volumes that end after 1926.** Such a volume may name people who are alive. Written years after the 1920s are rare: ten dates, some of them slips.
5. The Finnish pages of the association may say more, and were not read.

**Rules that follow:** training and development images only, by a list with hashes; machines in the European Economic Area only; private volumes; no image data in logs; volume deleted when the project ends. A no from the association ends it: `modal volume delete htr-tables-data` and `htr-tables-features`.

## Integrity

Every image passed the archive checksum when extracted, and every page was decoded and parsed. The accepted flaws are listed in `src/htr_tables/dataset.py`. Any new flaw stops the script.

## Contract

- One JPEG and one PAGE 2013 file per page, with the same stem.
- Coordinates are pixels of the **image**. The size in the XML is wrong on six training pages.
- A data table has more than one cell; a single-cell table is a header box.
- No merged cells. Missing cell types do not mean `line`.
- Form identity is not in the annotations. It exists in a separate catalogue made by the Finnish project. Use it for evaluation only.

## Leakage between official splits

Counted from file names and the public catalogue.

**What has touched the test split:** code has read its files for checksums, decoding, XML parsing and a perceptual hash. Nobody has viewed a page, summarised its content or run a method on it.

| Pages | Development (188) | Test (192) |
|---|---:|---:|
| Same book in training | 98 | 102 |
| Second scan of a training book | 37 | 47 |
| Either | 110 | 118 |
| **Neither: no known training-book overlap** | 78 | **74** |
| Parish not in training | 18 | 19 |

Of the 74 test pages, which come from 71 books in 65 parishes:

- **Only 23 are printed**, and 51 are hand-drawn.
- 64 also share no book with the development split.
- 19 are from a parish outside training, and 15 from a parish outside both training and development.
- 24 have one catalogued form.

Across the whole test split, 96 pages have one catalogued form, and every one of those forms occurs in training.

## Source groups

The catalogue lists 731 pairs of volumes photographed twice. **None crosses a parish border**, so grouping by parish already keeps second scans together. As a precaution, parishes of one place are joined as well: Helsinki, Iisalmi, Kuopio, Lappee, Oulu and Turku. That was judged from names; no shared volume is known.

| | Pages | Parishes | Groups | Effective groups | Largest group |
|---|---:|---:|---:|---:|---:|
| Training | 1,252 | 347 | 340 | 125 | 52 pages |
| Development | 188 | 131 | 127 | 65 | 14 |
| Test | 192 | 128 | 125 | 59 | 16 |
| All three | 1,632 | 377 | 370 | 118 | 82 |

Each of the five training folds has 250 or 251 pages, of which 171 are printed, and leaves about 1,000 pages as references, 684 of them printed. Of 37 catalogued forms in training, 22 occur in one source group only. For 92 of 835 catalogued queries the form is therefore absent from the allowed references, with 5 to 38 such queries per fold. All counts: `benchmark/v1/audit.json`.

The catalogue comes from [htr-table-pipeline](https://github.com/TurkuNLP/htr-table-pipeline) (Apache-2.0) at `1a200e7`. `python -m htr_tables.catalogue` downloads it to `data/`.

## Near duplicates

A perceptual hash gave no confirmed duplicates in training. It flagged six train–test pairs, which were not viewed because the test split is sealed.

## Coverage and limits

- The project drew pages by form type, so the pool is already balanced. Results on a raw archive may differ.
- 522 of 781 training books have one page. Consecutive pages are almost absent.
- One country and one kind of record. There are no writer labels.
- 397 of 1,252 usable training pages are hand-drawn.
