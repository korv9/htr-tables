# Fetched Datasets

Seven outside sources, fetched by program on 2026-12-24 without any login. Rights and roles: [registry](registry.md). What else exists: [inventory](../research/dataset-inventory.md). **No model was trained on any of them;** the published readers have read DARE only ([0035](../experiments/0035-dates-across-datasets.md)).

```sh
uv sync --extra reading --extra registers                 # huggingface_hub and duckdb
uv run python -m htr_tables.acquire status --hashes       # what is here, and is it unchanged?
uv run python -m htr_tables.acquire fetch KEY...          # only what is missing
uv run python -m htr_tables.experiments.outside_gallery development   # local page with pictures
uv run python -m htr_tables.experiments.outside_gallery evaluation    # the same for open evaluation lines
```

## Policy

Set by the owner on 2026-12-24. It replaces the earlier limits of 100 MB, 300 MB and 2.5 GB in all.

- At most 2 GB per dataset without a new question. Larger ones: a part, by selection or by byte range.
- At least 4 GB stay free on the disk. `HTR_MIN_FREE_BYTES` can raise that, never lower it.
- Sizes are looked up before the download. Nothing is unpacked; readers work on the packed files.
- Versions and checksums are pinned in `benchmark/acquisitions.json`. Another file under the same name is refused. `manifest.json` beside the data records what came, when, and how it was checked.
- A dataset that asks for consent or a login is left to the owner. A refusal by a server is final.
- Terms that are not stated count as *not allowed*: no cloud and no pictures shown.
- Keys for Kaggle are read from the environment if they exist, sent to kaggle.com alone, and never printed.

## What is here

| Key | Content | Size | Truth | Independent evaluation? | Cloud |
|---|---|---|---|---|---|
| `ra-ood-lines` | 6,358 Swedish lines, 19 volumes, 1654 to 1899 | 993 MB | Transcribed | **Yes** for `lion`, by its makers' word. Unknown for `fin` and `ctc` | No: no terms stated |
| `ra-1887-1892` | One of those volumes, 784 lines | in the above | Transcribed | As above, one volume | No |
| `ra-alvsborgs-losen` | 6,258 lines of tax lists | 677 MB | Transcribed | **No.** Training data of Swedish Lion | No: no terms stated |
| `finnish-court-500` | 500 pages, 32,177 lines | 1,242 MB | Transcribed | **No.** `fin`, `ctc` and `lion` may have seen it | Licence allows |
| `dare-swedish`, `dare-sample` | 2,444 cells with dates, and labels of the rest | 52 MB | Labelled cells | Not by the makers' split | Licence allows |
| `shibr` | 70 pages and the index of 10,500 | 274 MB | **Weak:** an index | No | No: research only |
| `georg-older-maps`, `georg-younger-maps` | 46,461 names, texts of maps | 66 MB | Read by researchers, no pictures | – | Licence allows |
| `swener-1800` | 847 texts with entities | 5 MB | Annotated text, no pictures | – | Licence allows |

*Licence allows* is not an approval. Only DARE cells have been sent to Modal, 2,034 of them, in Sprint 1.5.10.

Every file with a pinned checksum matched it. All 15,130 pictures of lines, cells and pages in the first, third, fifth and sixth row could be decoded, and no dataset among them holds the same picture twice. Of the court records, 40 pages with 2,374 lines were cut and looked through by program.

## Riksarkivet's evaluation lines

The dataset has no card and no licence. The files hold a picture and a text, nothing else; volume and period come from the file names.

| | All 19 volumes | 1887 to 1892 |
|---|---|---|
| Lines | 6,358 | 784 |
| Lines with a digit | 981 (15%) | 217 (28%) |
| Texts that occur before | 260 | – |
| Lines ending in or holding `¬`, a divided word | 1,246 | 60 |
| Length of the text, 5 / 50 / 95% | 6 / 36 / 76 signs | median 37.5 |
| Lacking a text | 0 | 0 |

The pictures are masked: outside the outline of the line they are white. **Our own cells are not**, and the makers warn that their model may do worse on such pictures.

### How the makers measured

From the [model card](https://huggingface.co/Riksarkivet/swedish-lion-trocr-large-handwritten-char), read 2026-12-24: beam search with 4 beams, white space normalised, error rates by `jiwer`. Capitals and punctuation count, as far as the card says.

| Model | CER |
|---|---|
| Earlier model, `trocr-base-handwritten-hist-swe-2` | 7.94% |
| Swedish Lion base, by tokens | 5.97% |
| Swedish Lion base, by letters | 5.50% |
| **Swedish Lion large, by letters** (our `lion`) | **5.23%** |

By volume the large model goes from 1.57% (1792) to 13.20% (1800, 37 lines only). 1887 to 1892 has 11.82%, the second highest.

**How the average is formed.** The card does not say. Weighting the 19 published values by lines gives 5.2315%, by signs 5.1624%, and by volume 5.2963%. So 5.23% fits an average over lines. Anyone who compares should form it the same way, and report the other two beside it.

### Rules for its use

- Never for training, tuning or choosing settings. A frozen protocol comes before the first run.
- **5.1% of the lines are open** and may be looked at; `is_open` chooses them by a hash of the name, for good. The rest are read by program for totals only. Leave the open lines out of blind tests; keep them in when repeating the makers' number, and say so.
- With 19 volumes, uncertainty must be drawn over volumes, not over lines.

### Doubts about the volumes

Names of files were compared with the archive's own catalogue through its public manifests. For 15 volumes a catalogue entry came back; three answered 403 (`C0113233`, `C0112394`, `C0101725`), and `mixed_1800` has no id. Four periods do not fit:

| File | Catalogue | Years named in the lines |
|---|---|---|
| `1887-1892_A0002409` | Mattmar, minutes of the parish meeting, **1844 to 1863** | 62 of 67 in the 1880s and 1890s |
| `1690_A0066756` | Payrolls of the War College, **1620 to 1680** | 14, all in the 1680s and 1690s |
| `1723_H0000374` | Lycksele district court, **1729 to 1739** | 13, from the 1660s to the 1730s |
| `1845-1857_B0000011` | Police hearings at Sävar, **1857 to 1915** | 6, all in the 1840s |

The text sides with the file name in the first and the last case, so the *id*, and the link on the model card, may lead to the wrong volume. **Do not fetch neighbouring pages by these ids** before someone has compared a picture. Riksarkivet has not been asked.

### 1887 to 1892 and Rotemansarkivet

Near in time, but another kind of text: running prose, not a form with 41 columns. If the catalogue has at least the series right, it is a parish in Jämtland. What it can tell: whether a reader copes with hands of the 1880s and 1890s. What it cannot: anything about cells, strokes through entries, dates split over columns, or digits 10 to 15 pixels high. Only 8 lines hold a day and month as a fraction, and 51 a month as a word.

## Älvsborgs lösen

Lists for the tax that paid the ransom of a fortress; the ransoms were agreed in 1570 and 1613, and the dataset does not say which lists these are. It is named as training data on the card of the earlier Swedish Lion, and the new one was trained on a larger collection of the same archive. **No result of `lion` on it is evidence.**

- 71% of the lines hold a digit (4,457 of 6,258). Median length 18 signs. 1,248 texts are repeats, mostly of kinds of goods.
- Notation: a long dash for the stroke between goods and amount, `½` and `¼`, `mk`, `öre`, `str`, `℔`. The sign for *mark* is written out as `mk`, `mkr` or `mrr`: abbreviations are partly resolved, and not always alike.
- Letters as written: `Suin`, `Kiör`, `Sölff`. `ß` and `sz` both occur.
- Lines are cut from lists, and are masked like the evaluation lines. A picture often shows parts of the lines above and below.
- No page, volume or place in the file. A fair split needs these, or the page must be guessed from the order.

## Finnish Court Records

Registered as *Swedish*. A rough count of common words gives 459 pages in Swedish, 21 in Finnish and 20 undecided. 24 courts, 1850s to 1870s. 7,161 lines hold a digit. 17 pages have a region marked as a table, without rows or cells. Boxes around lines include parts of their neighbours; outlines exist, so masking like Riksarkivet's is possible.

## DARE: dates in Swedish tables

The cells come from extracts of parish books that Statistics Sweden gathered: deaths of 1918 to 1920, 98 volumes in the training labels. **They are written much like the ledger's own dates:** year and day/month side by side (`50 14/4`), or month as a word and the day (`Jan 22`), with ditto marks.

- Labels are ordered day, month, year (`14-04-50`), not as written. `23-"` is a day under a ditto mark. `,-,-,` is an empty cell.
- In the pieces here: 2,444 training cells, 1,290 with digits, 104 with a ditto mark, 1,154 empty. One labelled cell has a blank picture.
- 28 cells with digits were looked at: 27 labels fit, and one belonged to the blank picture.
- The number in the folder name (`TypeA_birth-dates-7`) is the place of the person on the page. 20,453 pages have cells in both training and test: **the makers' split does not test unseen pages.**
- The pages themselves lie at Riksarkivet and are marked as public domain, but the image server answers 401 at the address its own manifest gives. No way around it was tried. With access, this would be over 56,000 Swedish form pages with known dates per row.

For Sprint 1.5.10 another 25 MB came as 100 pieces at even steps (`dare-spread`): 744 cells with dates from 41 more volumes. 31 volumes were kept unread.

For Sprint 1.5.17 the owner approved one use of those 31, to confirm or reject interpolated weights: 124 pieces, 1,775 cells with dates, 48 to 67 from each volume (`dare-reserve`). No volume is shared with the earlier ones, which a test checks. After that run nothing of DARE that we have is unread.

In all 88 MB of the 39 GB were fetched, as byte ranges from inside the archive. The checksum of the whole cannot be tested on pieces; each file inside is tested by its own.

## SHIBR: birth records and their index

- Kaggle gives metadata, single files and their checksums without a login. The terms (research only, no redistribution, citation) are stated, not clicked. **The owner should confirm that they agree with them**; until then nothing but this audit rests on the data.
- 133,941 rows for 10,500 training pages in 895 volumes. Birth date complete in 98.6% of the rows. Father's title is missing in 35%, birthplace in 9%. 1,970 rows hold a question mark.
- **Order.** On 98.7% of 10,386 pages the birth dates never go backwards in the order of the index; for baptisms 55.6%. On the one page compared by eye, all 13 rows met the 13 entries, in order. So rows could probably be tied to entries by counting. That is a hypothesis: books are themselves kept by date, and one page is no measurement.
- **Not a transcription.** The index fills in year and month, which the page gives once for many entries. It leaves out witnesses and most of the text.
- No places on the picture: no boxes, lines or cells.
- **702 of the 712 volumes in the test part also occur in training.** A result on the makers' split says little about unseen books.
- The article could not be read (the publisher answered 503), so how reliable the index is according to its makers is not known here.

## Names on old maps

The table is called *Nationalutgåva av de äldre geometriska kartorna*; `GEORG` is the name used in our task. Record 13305098 is an earlier edition with one file; that same file, by checksum, is in record 15121019, which we use.

- 46,461 names from 1630 to 1655: 29,931 settlements, 5,927 persons, the rest fields and nature. 36,220 have a TORA id, 35,758 coordinates, 24,699 a link to the map.
- 22,499 settlement names stand beside a present name. Only 2,289 (10%) are spelled the same; the mean distance is 4.2 letters. **Not all of that is spelling:** a farm on the map is often tied to its village (*Backegården* to *Dimbo*). Such pairs must be taken out before anything is learned.
- 856 parishes by name. The names carry no code that SwedPop uses, and no attempt was made to join them. The maps are 200 years older than Rotemansarkivet, whose birthplaces are parishes and counties, so the use for the ledger is indirect: a list of parishes, not of farms.

## Strikes in Sweden

One table of strikes from 1859 to 1902 with the strikers' occupation and its HISCO code, CC0. It is the only Swedish list of occupations with codes by people we found that is neither SwedPop nor, say the makers of OccCANINE, part of what their model learned from. 307 different titles, almost all of workers. Used in [0047](../experiments/0047-occupations-to-codes.md).

## Not fetched

| Source | Why |
|---|---|
| CArDIS | Single letters lie in a shared Google Drive folder, by letter; size not shown. **The 30,000 names and 1,000 regions are "available shortly" since 2022: they are not published.** No licence in the repository |
| SHIBR, the rest | 52.7 GB |
| Pages behind DARE | Server answers 401 |
| Riksarkivet's other line sets | Swedish Lion was trained on them; see the [inventory](../research/dataset-inventory.md) |
