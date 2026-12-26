# Documentation

## Use the software

1. [Run the archival quickstart](../README.md#quickstart) or choose a [focused example](../examples/README.md).
2. [Install the library and use the Python API](api.md) to detect cells, supply geometry and export results.
3. [Check schemas, write modes and batch recovery](exchange.md).
4. [Configure personal data detection and redaction](redaction.md) for sensitive records and images.
5. [Connect HTRflow](htrflow-cells.md) and check what survives each format.
6. [Trace two actual records](person-records.md) or open [the interactive viewer](ledger.html) in a browser from a local checkout. [Integration notes](integration.md) distinguish working code from possible extensions.

## Inspect the evidence

| Question | Sources |
|---|---|
| Which results motivate the design? | [Research report](research/report.md), [limitations and audit](research/review.md), [prior work](research/related-work.md) |
| What failed? | [Experiments and deviations](experiments/README.md), [model selection](models/model-selection.md), [failure taxonomy](models/failure-taxonomy.md) |
| What do the metrics mean? | [Evaluation](evaluation.md), [cell matching](cell-evaluation.md), [frozen protocol](experiments/protocol-v1.md) |
| What can I reproduce? | [Results](../results/README.md), [models and cards](models/README.md), [datasets and rights](datasets/registry.md), [acquisition notes](datasets/acquisitions.md) |

## Maintain the repository

[Contributing](../CONTRIBUTING.md) covers verification and file ownership. See [architecture](architecture.md), [library boundary](adr/0025-library-and-studies.md), [decisions](adr/README.md), [engineering](engineering.md), [resources](resources.md) and [cloud controls](cloud.md). The [sprints](sprints/README.md) and [history](history.md) preserve earlier designs and commands.
