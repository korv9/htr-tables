# Models for Reading Handwriting

Read for Sprint 1.5.6 on 2026-12-24 from the model cards on Hugging Face. No weights were downloaded for this note. Rows 1, 2 and 4 were run in Sprint 1.5.7: [results](../experiments/0033-reading-dates.md). All error rates are the makers' own, on their own data. They cannot be set beside each other or expected on our cells.

## Short answer

1. The best first choice is Finnish, not Swedish: `Kansallisarkisto/multicentury-htr-model`. It reads both languages of the material. The makers of our data used an earlier version of it, so there is a published number to compare with: 0.19 character error rate and 49.9% exact on their test cells.
2. The most interesting contrast is `Kansallisarkisto/multicentury-ppocrv6-medium`: a small CTC model trained on purpose with table cells and strings of digits.
3. Riksarkivet's `swedish-lion` models run in HTRflow as they are. Their cards describe running text in Swedish from the 17th to 19th century. Finnish words, dates and single numbers in cells lie outside that.
4. No card says whether our pages were among the training data. This must be asked or assumed.

## Models, in the order proposed

| | Model | Kind | Languages | Trained on | Maker's CER | Licence | Size | HTRflow |
|---:|---|---|---|---|---|---|---:|---|
| 1 | [Kansallisarkisto/multicentury-htr-model](https://huggingface.co/Kansallisarkisto/multicentury-htr-model) `fe70dcf3` | TrOCR large, 192 × 1024 | Finnish, Swedish | Over 913,000 lines, 16th to 20th century | 2.8% on about 111,800 lines | Apache-2.0 | 2.2 GB | TrOCR step; needs its image size set, untested |
| 2 | [Kansallisarkisto/multicentury-ppocrv6-medium](https://huggingface.co/Kansallisarkisto/multicentury-ppocrv6-medium) `01a6a541` | PP-OCRv6, CTC | Finnish, Swedish | 1.45 million lines from both national archives; 6.7% table cells and 3.3% made digit strings added | 6.1% on 50,055 lines | Apache-2.0 | 77 MB | ONNX file; no step for it in the clone |
| 3 | [Kansallisarkisto/tablecell-htr](https://huggingface.co/Kansallisarkisto/tablecell-htr) `ff3b401a` | TrOCR large | Finnish | An earlier multicentury model, then 6,704 cells from death and census tables of the 1930s | 10.7% on 836 cells | MIT | 2.2 GB | TrOCR step, untested |
| 4 | [Riksarkivet/swedish-lion-trocr-large-handwritten-char](https://huggingface.co/Riksarkivet/swedish-lion-trocr-large-handwritten-char) `211e6b9c` | TrOCR large, letter by letter, 192 × 1024 | Swedish | 31,000 pages, about 1.7 million lines, mostly 17th to 19th century | 5.2% on 19 unseen volumes | CC-BY-4.0 | 2.0 GB | Yes, example on the card |
| 5 | [Riksarkivet/swedish-lion-kraken-ppocrv6-medium-handwritten](https://huggingface.co/Riksarkivet/swedish-lion-kraken-ppocrv6-medium-handwritten) `f2d6a927` | PP-OCRv6 in Kraken, CTC | Swedish | Swedish archives | 7.2% on unseen volumes | CC-BY-4.0 | 64 MB, runs on a CPU | Through the Kraken step |
| 6 | [Riksarkivet/trocr-base-handwritten-hist-swe-2](https://huggingface.co/Riksarkivet/trocr-base-handwritten-hist-swe-2) `aa79fcb1` | TrOCR base | Swedish | Running text 1600 to 1900 | 7.9% on the volumes of row 4 | Apache-2.0 | 1.5 GB | Yes |
| – | [Riksarkivet/satrn_htr](https://huggingface.co/Riksarkivet/satrn_htr) | SATRN | Swedish | About a million lines | 3.7 to 21.5% by test set | MIT | 0.8 GB | Older framework. Left out |
| – | [Kansallisarkisto/court-records-htr](https://huggingface.co/Kansallisarkisto/court-records-htr) | TrOCR base | Finnish, Swedish | 314,228 lines of court records | not noted | MIT | 1.3 GB | Replaced by row 1 |
| – | [microsoft/trocr-base-handwritten](https://huggingface.co/microsoft/trocr-base-handwritten) | TrOCR base | English | Modern English | – | MIT | 1.3 GB | Lower bound only |

Smaller versions exist of rows 1 (247 MB, 4.1%) and 5 (13 MB and 3 MB). PyLaia, a classic CRNN with CTC, has a step in HTRflow; no published PyLaia model for this material was looked for.

A helper: [Kansallisarkisto/empty-tablecell-detection](https://huggingface.co/Kansallisarkisto/empty-tablecell-detection), 99% on its own 994 cells from the 1930s. Empty cells must be sorted out first, since readers make up text for them.

## Why this order

| What the cells are | What follows |
|---|---|
| 9,445 training cells are dates written `day/month year` | Digits and slashes decide. Rows 2 and 3 saw such material on purpose |
| Names and places in Finnish and Swedish | Rows 1 to 3 before 4 to 6 |
| Short: median 5 to 7 characters | A reader that leans on language has little to lean on. CTC models may do comparatively well. This is a guess to test |
| Cells hold parts of neighbours, rulings, several lines | None was trained on crops from an automatic grid |

## Overlap with our data

| Data | Known |
|---|---|
| Kansallisarkisto, rows 1 and 2 | "Various" collections of the national archives. The study behind our data says that the training material of its model included tables. **Overlap with our pages cannot be excluded** |
| Kansallisarkisto, row 3 | Death records and census of the 1930s. Other series |
| Riksarkivet | Listed Swedish archives and partners not all named. Row 6 lists 814 lines of letters and recipes from the Finnish archives. Overlap is unlikely and not excluded |

If row 1 has seen some of our cells, its score is too good. The comparison between annotated and automatic crops still holds, since the same reader reads both.

## Cost and adaptation

- Reading 10,000 cells is small work for one GPU. No time is given here: speed must be measured on about 200 cells first.
- Fine-tuning row 1 or 4 needs a large GPU and storage for 2 GB weights per step. Rows 2 and 5 are far lighter.
- [Kohút and Hradiš, 2025](https://arxiv.org/abs/2503.19546) (extract) report 10% lower error from 16 lines and up to 40% from 256 lines, when a model is adapted to a writer or document.
- Riksarkivet's SATRN card reports that 57 pages halved the error on their 16th-century test sets.

**Every download needs the owner's approval**, with revision and checksum, as for the ResNet weights.
