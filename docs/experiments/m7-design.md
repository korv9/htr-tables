# Design of M7: segmentation with retrieved references

**Status:** proposal, 2026-12-23. **Nothing is built.** Needs the owner's approval and a frozen plan of its own.

![Design](../figures/m7_design.png)

## What the pilot says about it

| Observation in [0017](0017-m6-pilot.md) | Consequence |
|---|---|
| M6 alone beats every method with references | The network, not the reference, must be the base |
| Votes of references added **after** the network did not help: M6b+R − M6b is −0.007 printed and −0.015 hand-drawn, both intervals across 0 | A template must help the network *see*, not outvote it |
| Remaining errors are mostly lines slightly out of place, and at the sides of tables | A template says where a table usually ends. **That is the best argument for M7** |
| On pages drawn without error, references allowed to vote on sides broke right answers | Protection against wrong templates is not optional |

**Expected gain: small, and only on known forms.** On known printed forms M6b has 75.8% whole pages against a ceiling of about 84% for all candidates. Unknown and hand-drawn forms have no template to use.

## Input

| Channel | Content |
|---|---|
| 1 to 3 | The page, as in M6 |
| 4 | Lines of the five best references, placed on the page by M1; each as a soft line, weighted by its similarity |
| 5, 6 | Their left and right sides, in the same way |

The first layer gets extra weights that begin at **zero**. At the start M7 is therefore exactly the trained M6, and a template can only earn influence. This also makes training short: M6 is the start.

The retrieved *image* is not used at first. J-RAS uses it, but our references are found by geometry, and their image would add handwriting that has nothing to do with the page.

## Protection against wrong templates

1. **In training,** the template is right in half of the cases, removed in a quarter, and **wrong on purpose** in a quarter: another form, or the right one shifted by one column. The target never changes, so the network learns to check the template against the page.
2. **Gate.** Agreement between the template and the first maps of M6: share of template lines with a trace on the page, and the reverse. The channels are multiplied by it. Below a threshold the page is read by M6 alone.
3. **Fallback.** If M7 and M6 differ on the number of columns and the gate is low, the answer of M6 is kept.
4. **No leakage.** The template of a training page never comes from its own source group, and never from the outer or inner fold. Otherwise the network learns to copy.

## Tests that decide

| Test | Pass |
|---|---|
| M7 against M6, known printed forms, whole structure | At least +3 points, interval above 0 |
| M7 against M6, absent and hand-drawn forms | Not worse by more than 0.01 F1 |
| **M7 with a wrong template on purpose** against M6 | Loss of at most 0.01 F1. If it fails, M7 is dropped, whatever the first test says |
| M7 with no template against M6 | Same limit |
| Share of the gain that a simple rule reaches: moving the sides of M6 to those of the template | M7 must be better, or the rule is used |

The last row should be tried **first**. It costs nothing.

## Cost, calculated from the pilot

Placing references exists for the nested folds and runs here. Training from M6 for 10 epochs: about $0.20 per fold; five folds about $1, booked $2.

## When

Only after five folds of M6, and only if the errors at the sides of known forms remain.
