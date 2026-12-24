# Model card template

Copy to `cards/<model>.md`, add the model to `MODELS` in `src/htr_tables/experiments/model_docs.py`, and run `uv run --extra neural python -m htr_tables.experiments.model_docs write`. `scripts/check_docs_workflow.py` checks that every field is there and filled.

Write what was measured. If something was not, write **not measured**. Say which kind of evidence each number is ([kinds](evaluation-methodology.md#kinds-of-evidence)), and never put an oracle beside a result without the word.

```markdown
# <Name>: <what it does>

<One or two sentences.>

**Evidence:** <kind of evidence>. Held-out test: <not evaluated, or the record>.

- **Research hypothesis:** One sentence that can turn out false.
- **Problem addressed:** What the model before it gets wrong, with a number.
- **Architecture or algorithm:** So that a reader could draw it.
- **Design rationale:** Why this and not the nearest alternative. Link the ADR.
- **Inputs and outputs:** Name references if they are used.
- **Dataset and splits:** Pages, folds, what the model has seen.
- **Training procedure:** Or: None.
- **Hyperparameters:** Listed, informal and chosen.
- **Preprocessing and postprocessing:** Everything between file and answer.
- **Evaluation methodology:** Protocol and frozen extension.
- **Quantitative results:** One sentence. The table under it is generated.

<!-- generated: results -->
<!-- end -->

- **Statistical uncertainty:** Kind of interval, number of seeds.
- **Baseline comparisons:** Difference with interval.
- **Ablations:** What carries the result.
- **Failure analysis:** Names from the [taxonomy](failure-taxonomy.md).
- **Known limitations:** What it cannot do.
- **Generalization evidence:** Unseen sources, unknown forms, folds 3 and 4.
- **Training and inference cost:** Dollars or time, and seconds per page. **Not measured** if so.
- **Hardware requirements:** For training and for use.
- **Reproducibility:** What was repeated, and how equal it was.
- **Licensing:** Weights, code, data.
- **Experiment and commit references:** Records, sprint, commit.
- **Model-selection decision:** In use, passed, rejected; by which rule.
- **Lessons learned:** What the next model should know.
```
