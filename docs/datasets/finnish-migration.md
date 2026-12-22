# Dataset audit: Finnish migration records

Audited 2026-12-22. Counts and annotation problems are in the generated [quality report](finnish-migration-quality.md); this page holds rights, leakage and limits.

## Rights

| Question | Answer |
|---|---|
| Annotations | CC BY according to their README, commit `07cea7d` |
| Images | [Zenodo 15836012](https://zenodo.org/records/15836012), v1. May train models, and those models may be distributed. **No redistribution of images** |
| Cloud processing | **Unknown.** Nothing found. Treated as not allowed |
| Attribution | TurkuNLP; Finland's Family History Association |

Features such as thumbnails, profiles and hashes are derived from restricted images and stay local. Aggregates may be published.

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

- 64 also share no book with the development split.
- 19 are from a parish outside training, and 15 from a parish outside both training and development.
- 24 have one catalogued form.

Across the whole test split, 96 pages have one catalogued form, and every one of those forms occurs in training.

A perceptual hash gave no confirmed duplicates in training. It flagged six train–test pairs, which were not viewed because the test split is sealed.

## Coverage and limits

- The project drew pages by form type, so the pool is already balanced. Results on a raw archive may differ.
- 522 of 781 training books have one page. Consecutive pages are almost absent.
- One country and one kind of record. There are no writer labels.
- 397 of 1,252 usable training pages are hand-drawn.
