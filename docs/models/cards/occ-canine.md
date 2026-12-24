# OccCANINE: occupations to HISCO codes

`Christianvedel/OccCANINE_s2s_mix`, revision `cdfe2356`, with the makers' program at commit `c29b7f82`. Text in, code out: it never sees a picture. **Not trained by us.**

**Evidence:** exploratory, rules frozen first. Held-out test: **not evaluated**, the sealed split has no Swedish occupations.

- **Research hypothesis:** A model that reads letter by letter bears the errors of a handwriting reader.
- **Problem addressed:** Occupations are spelled in many ways and cannot be counted before they are coded.
- **Architecture or algorithm:** CANINE, a transformer over single characters, with two decoders: one that writes the code digit by digit, one that judges all 1,919 codes at once. 606 MB.
- **Design rationale:** The only open model for historical Swedish occupations we found ([earlier research](../../research/earlier-text-research.md)).
- **Inputs and outputs:** A title and a language in; up to five HISCO codes with probabilities out. We use the first.
- **Dataset and splits:** By its makers: 15.8 million pairs in 13 languages, 1.79 million of them from SwedPop, which can therefore not test it. Here: 1,432 strikes of 1859 to 1902 with codes by people, and 302 titles in lines read by `fin`.
- **Training procedure:** None by us. The makers spoiled one text in ten on purpose, which fits the robustness seen here.
- **Hyperparameters:** The makers' limit for Swedish, 0.26.
- **Preprocessing and postprocessing:** Small letters, outer marks taken off. `å`, `ä` and `ö` become `a` and `o` inside the program.
- **Evaluation methodology:** [Extension 1.5.19](../../experiments/extension-1.5.19.md).
- **Quantitative results:** Five digits right for 79.7% of the strikes on correct text, 76.4% with one letter in ten wrong (simulated), 64.0% with one in five.

<!-- generated: results -->
| Letters wrong | 5 digits right | 1 digit right |
|---|---|---|
| correct text | 79.7% [70.1, 86.9] | 91.8% [86.6, 95.2] |
| 2.5% (simulated) | 77.2% [67.7, 84.5] | 90.5% [85.0, 94.1] |
| 5% (simulated) | 78.2% [68.4, 85.5] | 89.8% [84.4, 93.5] |
| 10% (simulated) | 76.4% [66.5, 83.9] | 88.5% [82.8, 92.4] |
| 20% (simulated) | 64.0% [54.6, 72.2] | 76.4% [69.3, 82.4] |
| 30% (simulated) | 52.4% [44.0, 60.1] | 63.8% [58.0, 69.1] |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from 10,000 draws of titles, about 8 points to each side, since a few titles are many strikes.
- **Baseline comparisons:** The makers report 89.6% on the same source; the difference is not explained. No other coder was tried.
- **Ablations:** Both decoders, 79.7 and 79.8%. Mending with a list first: no sure gain, great harm if the title is missing from it.
- **Failure analysis:** Neighbouring codes (`stenhuggare`), abbreviations (`skoarb`), and clean wrong words from the reader (*rector* read as *actor*).
- **Known limitations:** No Finnish. Workers only in our test. Many titles will have been seen in other sources.
- **Generalization evidence:** One source outside its training, by its makers' word.
- **Training and inference cost:** 6,668 strings in about five minutes on a shared laptop, no graphics card.
- **Hardware requirements:** About 1.5 GB of memory.
- **Reproducibility:** `occupation_study.py`, revision and hash of the weights checked at each load; weights are held in memory and not stored.
- **Licensing:** Apache-2.0, weights and program.
- **Experiment and commit references:** [0047](../../experiments/0047-occupations-to-codes.md). Sprint 1.5.19.
- **Model-selection decision:** **Suitable as a suggestion** beside the text. The frozen limit of 80% on correct text was missed by 0.3 points.
- **Lessons learned:** For counting occupations, a few wrong letters matter little; a wrong word that looks right matters.
