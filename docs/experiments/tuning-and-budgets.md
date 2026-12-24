# How much was each method tuned, and how to compare fairly

Protocol v1 allows 50 configurations per held-out fold and says that M0+ gets as many as M3 (section 5.3). It does not say how to count informal exploration. This note keeps the count and a rule for M3, **approved by the owner on 2026-12-23**. **Protocol v1 is not changed.**

## What was tried

| Kind | M0 | M0+ | M1 | M2 | M3 | M4 |
|---|---:|---:|---:|---:|---:|---:|
| Informal variants, scored while designing | A handful | About 90 (99 score rows can be recovered from the session log, some of them repeats) | 32 | 0 | 0 | 79, logged |
| – pages used for that | Folds 0 to 2 | 251 pages of folds 0 to 2 | 251 pages of folds 0 to 2 | – | – | 251 pages of folds 0 to 2 |
| Formal configurations per held-out fold | 18 | 48 | 30 | 40 | 29 | 48 |
| – of which also serve as ablations | 0 | 14 | 10 | All | All | 0 |
| Diagnostic runs that chose nothing | – | Error statistics on all training pages, 24 pages viewed | Oracle and control runs after selection | None beyond the listed settings | 17 sets of inputs for two fixed settings, shuffled inputs, oracles | 9 ablations of one fixed setting, oracles |
| Scorings of the development split | 1, repeated when reproduced | 1, repeated when reproduced | 1, repeated when reproduced | 1 | 1 | 1 |

**Sprint 1.5.2.** M5: no informal variants, 32 formal settings per fold, nested. M6: one training setting per network and 12 ways to read each kind of answer, chosen on fold 4; the outer fold was scored once. Three short trainings with other targets chose nothing. The use of references was changed four times on maps drawn from the annotation of fold 4, before any network's output was used. The development split was not scored.

**Sprint 1.5.3.** M6b: the configuration of the pilot, one training per fold, 12 ways to read, chosen on each inner fold; every outer fold was scored once. Weaker augmentation: one variant, two networks, inner fold 4 only. Nothing was chosen on outer folds. The development split was not scored.

**Sprint 1.5.4.** No training. About 90 informal variants of dividing tables on 752 inner pages of folds 0 to 2, and of bands on 377; from scripts that are not kept. Formal, per fold: P1 5, P2 12, P3 48, P4 1, bands 8, chosen on the inner fold, each outer fold scored once. One ablation of P4 afterwards, which chose nothing. The development split was not scored.

**Sprint 1.5.5.** Rows. About 75 informal settings on 240 pages of folds 0 to 2. Formal, per fold: R0 12, R1 18, R2 24, R3 9, chosen on the inner fold, each outer fold scored once per method. Every fold chose the same settings. Judges of trust: four, one setting each. No neural training. The development split was not scored.

**Sprint 1.5.6.** R4: one training setting with two starts, 48 ways to read, chosen on fold 4; fold 3 was scored once. The way to read was tried on maps drawn from the annotation of 16 pages in folds 0 to 2. Number of columns: 18 settings, chosen for each outer fold on the four others. The development split was not scored; its transcribed cells were counted.

The informal M1 variants are logged by the script in the ignored `runs/1.3/exploration.jsonl`. The deviation for M0+ is in the [experiment index](README.md#deviations-from-a-frozen-protocol) and stands.

## What each kind can do to a result

| Kind | Effect on the reported score |
|---|---|
| Formal, nested | None in expectation: the held-out fold is absent from the choice |
| Informal, on folds 0 to 2 | Can raise scores on folds 0 to 2. Folds 3 and 4 were not scored while exploring, for either method, and are shown separately |
| Ablations and oracles, run afterwards | None, as long as nothing is changed because of them |
| Scoring from a commit | **None.** It shows that the numbers can be repeated. It removes neither selection nor earlier exposure to the data |

## Rule for M3 (Sprint 1.5), approved

1. **Primary comparison: equal formal budgets.** M3 may list at most 50 configurations, fixed before the run. M0+ keeps its 48. This is protocol v1 as it stands.
2. **Informal exploration is capped and logged.** At most 100 scored variants on the same 251-page sample, as M0+ had. Folds 3 and 4 stay unscored until the formal run. Informal variants may not be used to tune against outer folds, and the number actually tried is reported. This adds a rule where v1 is silent and changes none, so no version 2 is needed.
3. **Secondary: how much does the budget matter?** Report the expected score when only *N* of the listed settings may be used, for every method. It costs no extra runs. Results for M0+ and M1: [0004](0004-m1.md#budgets).
4. **No larger budget for M3.** An extended budget would be a second analysis under a new protocol, and only if point 3 shows that the budget matters.

A protocol v2 is needed if the cap of 50, the folds, the metric or a success rule is to change. None of that is proposed.
