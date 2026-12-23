# Neural segmentation of column separators: literature for M5 to M7

Searched and read on 2026-12-23 for Sprint 1.5.2, on top of [choosing separators](line-fusion.md), which holds the notes on SEMv2, SEMv3, TSRFormer and synthetic pages. *Read* says how much. Numbers are the authors' own; none was reproduced, and none can be compared with ours unless said.

## The original study of our data

[Vesalainen et al., 2025](https://arxiv.org/abs/2506.07960) (whole text read) digitised the Finnish migration records with YOLO for tables and cells, clustering of cell borders into rows and columns, Mask R-CNN for text lines and TrOCR for text. 1,632 images: 1,252, 188 and 192.

| Their result, test set | Printed | Hand-drawn |
|---|---:|---:|
| Column F1 at overlap above 0.5 | 98.0 | 96.1 |
| Row F1, same | 97.5 | 93.6 |
| Pages with the right number of tables and columns | 100 of 192, both kinds together | |

- **Not comparable with ours.** An overlap of 0.5 forgives a line that is off by a quarter of a column; we ask for 2% of the table width.
- The last row shows the same gap that we see: single columns look nearly solved while half of the pages are not. Their errors: missed outer columns, wide columns split, narrow ones joined.
- Not stated: training time, input size, whether the weights were pretrained, agreement between annotators.

## Architectures

| Source | What it says | Meaning here | Read |
|---|---|---|---|
| [U-Net](https://arxiv.org/abs/1505.04597), [U-Net++](https://arxiv.org/abs/1912.05074) | Skip connections keep detail; U-Net++ adds nested ones | Fits thin lines. U-Net++ costs more, and no comparison on small historical data was found | Known; not read again |
| [Newspaper segmentation, 2020](https://arxiv.org/abs/2004.07317) | 11 pretrained encoders with U-Net and FPN: small differences. Separators best with EfficientNet-B1. 24 to 41 pages gave 99% of the full score | Encoder choice matters little. Some hundred pages can be enough | Half |
| [dhSegment](https://arxiv.org/abs/1804.10371) | One pretrained U-shaped network for many historical tasks, few pages each | Transfer from photographs works for documents | Abstract |
| [SegFormer](https://arxiv.org/abs/2105.15203) | Transformer encoder, light decoder that works at a quarter of the input size | Its output is coarse for lines 2 pixels wide. **NVIDIA's weights are for non-commercial research only** | Abstract, licence |
| [Table Transformer](https://github.com/microsoft/table-transformer) | Detects tables, rows and columns as boxes. Weights under MIT | Boxes cannot lean. Trained on modern articles | Repository, licence |
| [TSRFormer](https://arxiv.org/abs/2208.04921), [SEMv3](https://arxiv.org/abs/2405.11862) | Regress separators as lines. SEMv3 reaches 89.3 on historical tables from 600 images | The closest competitors. Four to eight V100 cards, so not for a pilot | Method, tables |

## Thin lines, topology and loss

| Source | Idea | Use here | Read |
|---|---|---|---|
| [clDice](https://arxiv.org/abs/2003.07311) | Overlap of skeletons, so that a broken line costs more. Gains of about one point; 10% more time | Not used. Our lines are fitted over the whole height, which bridges breaks already | First half |
| [Skeleton Recall](https://arxiv.org/abs/2404.03010) | The same aim, with a skeleton made beforehand; much cheaper | First choice if breaks become a problem | Extract |
| Dice with cross-entropy | Standard against rare classes; used for separators in the newspaper study | **Used** | As above |
| Soft targets | A line as a smooth ridge instead of a hard mask. The annotation is itself unsure by some pixels | **Used**, spread 2 pixels. Compared with hard masks in [0017](../experiments/0017-m6-pilot.md#targets-and-augmentation) | Own reasoning |

## Retrieval inside a network

| Source | Reported | What is missing | Read |
|---|---|---|---|
| [J-RAS, 2025](https://arxiv.org/abs/2510.09953) | Retrieved image and mask as extra input channels, medical images: U-Net Dice 0.859 to 0.903, SegFormer 0.871 to 0.912 | No test with a wrong retrieval on purpose. 9 of 100 cases got worse | Method, results |
| [Atlas-aware ConvNet, 2021](https://arxiv.org/abs/2102.01256) | An atlas of where organs usually lie corrects the output; more robust against damaged scans | One fixed atlas for all; ours changes with each page | Abstract, introduction |
| [Atlas-ISTN](https://arxiv.org/abs/2012.10533) | Learns segmentation and placement of an atlas together | Same | Extract |

No source was found that trains with deliberately wrong templates. That is a statement about a short search, not a claim of novelty.

## Recommendation, before the experiments

1. **U-Net with a ResNet-18 encoder**, and the same shape from scratch as its control. Reasons: about 1,000 pages, lines 1 to 3 pixels wide, encoder size of little importance in the literature, and minutes instead of days on one GPU.
2. **Not SegFormer now.** Weights whose licence does not fit a freely licensed project, and a coarse output. A freely licensed transformer encoder may be tried later, if the encoder turns out to limit the result.
3. **Not SEMv3 or TSRFormer.** Larger models with their own code. They are what M6 should be compared with if this becomes a publication.
4. **No topology loss at first.** The path search asks for whole lines.

## Pretrained weights

| | |
|---|---|
| Used | [`timm/resnet18.a1_in1k`](https://huggingface.co/timm/resnet18.a1_in1k), revision `491b427b`, 11.7 million weights, **Apache-2.0** by its model card |
| SHA-256 | `80c49dee3da4822c009c5a7fe591e9223c5a2cfcf95a4067ca4dfb5a7b89c612`, checked before every use |
| Uncertain | It was trained on ImageNet-1k, whose images have terms of their own. That page could not be read (timeout). The common reading is that weights are not covered; it is a reading, not advice. **M6a, from scratch, has no such question** |

## Searches

Historical table structure recognition; separator segmentation in newspapers; U-Net with small historical data; SegFormer licence; clDice; skeleton recall; synthetic historical tables; retrieval-augmented segmentation; atlas priors in networks; few-shot text line segmentation. Search engine and arXiv, 2026-12-23.
