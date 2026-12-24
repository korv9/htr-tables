# Six earlier works beside ours

Studied on 2026-12-24 for the owner's programme on dates, names and occupations. "Read" says how far.

| Work | Read | What it settled before us | Weights and licence | What we do with it |
|---|---|---|---|---|
| [OccCANINE](https://arxiv.org/abs/2402.13604), Vedel, Dahl and Johansson | Article, model card, code | A character model turns short occupational texts into HISCO codes: 15.8 million pairs, 13 languages, about 96% right on its test part. Strikes in Sweden, kept out of training: 89.6% at five digits | [Open](https://huggingface.co/Christianvedel/OccCANINE_s2s_mix), Apache-2.0 | **Used as it is**, with text read by a machine ([0047](../experiments/0047-occupations-to-codes.md)) |
| [tablecell-htr](https://huggingface.co/Kansallisarkisto/tablecell-htr), National Archives of Finland | Model card | TrOCR trained on 6,704 lines from Finnish death and census tables of the 1930s: 10.7% letters wrong on its own validation part. "May generalize poorly to other datasets" | Open, MIT | **Compared** on older Finnish and Swedish cells ([0046](../experiments/0046-names-occupations-places.md)) |
| [DARE](https://arxiv.org/abs/2210.00503), Dahl, Johansen, Sørensen, Westermann and Wittrock | Article, code | A date is not a text but three small choices: one head for the day, one for the month, one for the year. Swedish births 94.5 to 94.7% whole dates right after 598,000 training cells | Code MIT; weights behind plain links, no terms stated | **Not run**, see below. Its data are our Swedish test of dates |
| [WiSE-FT](https://arxiv.org/abs/2109.01903), Wortsman and others | Article | The mean of the weights before and after fine-tuning keeps most of the gain and most of the old robustness. Half and half is their advice when nothing is known | Method | **Tried on handwriting** ([0040](../experiments/0040-what-the-reader-forgets.md), [0045](../experiments/0045-weights-on-the-way.md)) |
| [PHOCNet](https://arxiv.org/abs/1604.00187), Sudholt and Fink | Article | A network maps a word picture to the letters it holds and where. Search by picture 96.7 and by string 92.6 mAP on the Washington letters, 72.5 and 83.0 on IAM | Open for Washington only, Caffe | **Its two tasks** done with the readers we have ([0049](../experiments/0049-finding-the-same-word.md)) |
| [Historical censuses](https://doi.org/10.1007/s10032-023-00428-9), Petitpierre, Kramer and Rappo | Abstract and metadata; the publisher's page did not open | The whole chain for the censuses of Lausanne, 1805 to 1898: 18,831 pages, columns found as areas, rows from the text, 3.44% letters wrong after mending with rules | Data on Zenodo, article CC BY | **A model for the chain.** Their finding on word lists is known to us second-hand and was not checked in the text |

## DARE and our guided reading

Both use the same fact: a date can only be written in few ways. DARE builds it into the network, which can answer nothing else. We leave the network alone and forbid, sign by sign, what is not a date ([0037](../experiments/0037-dates-written-by-the-calendar.md)).

| | DARE | Guided reading |
|---|---|---|
| Needs labelled dates | Hundreds of thousands | None |
| Knows the calendar | The parts, not that 31 February is wrong | The parts, the order and the days of the month |
| Order of day, month and year | Learned from the data | Given for the column |
| Swedish dates of 1918 to 1920 | 94.5 to 94.7%, own split | 86.0% on 41 volumes the reader never learned from |

**The two shares may not be compared.** DARE's test part shares volumes and pages with its training part (20,453 pages occur in both, [audit](../datasets/acquisitions.md#dare-dates-in-swedish-tables)), and its weights have seen volumes from which all our Swedish cells come. On those cells it would be tested on its own school-books. The other Swedish date pictures we have either lack labels or are the ledger, where 100 dates were read by one person. So a fair duel needs dates labelled by people from a source that DARE never saw. Its weights also come without terms of use, need an old CUDA and `timm`, and were not downloaded.

## Weights on the way, in handwriting

The article mixes weights for pictures sorted into classes: at half and half, 86.8% on ImageNet and 76.9% on shifted test sets, where plain fine-tuning gave 86.2% and 68.6%. It names its limits: classes of pictures only, models that start out good at the task, small learning rates. In two cases the half-way point failed.

We found no earlier trial with TrOCR or with historical handwriting by searching; that does not show that none exists. The nearest, [work on editing and averaging OCR models](https://arxiv.org/abs/2506.06761), adds and averages task vectors and reports no sweep of the share. Our setting differs in three ways: what comes out is a string, the weights mixed are those of a writer of text as well as a viewer of pictures, and "shift" means another country, another century and another kind of text.

## Whole chains

| Step | Lausanne, 2023 | Here |
|---|---|---|
| Columns | Areas marked by a network | Lines drawn by a network, then rules (M6b-P4) |
| Rows | From where the text lies | Rules and measured rulings (R3) |
| Handwriting | One network trained on 34,913 marked segments of the same censuses | Published readers, a guide for dates, weights half-way |
| Mending | Rules and re-framing | Calendar rules; word lists tested in [0046](../experiments/0046-names-occupations-places.md) |
| Trust | – | Limits on confidence, checked by volume |
| Test | Same city | Other volumes, other country |

They had one city and trained for it. We ask what can be had before anyone has labelled a new volume.

Beside ours in one table, with numbers: [methods compared](methods-compared.md).
