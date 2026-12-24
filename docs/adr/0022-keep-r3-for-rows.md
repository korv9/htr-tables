# ADR 0022: R3 stays the row baseline, and R4 is not trained on five folds

- **Status:** Accepted by the owner on 2026-12-24.
- **Context:** Rows cost most of the cells. The owner approved a pilot of a neural row detector, R4, on one fold, with rules frozen in advance.
- **Decision:** R3 stays the automatic row baseline and R2 the fallback. R4 is kept as a documented pilot. The money for four more folds, about $1.40, is not spent. Next, find out how far two annotators agree on rows before another model is trained.
- **Alternatives considered:** Train five folds anyway: the gain is real on hand-drawn pages, but the rules say no, and 3 points do not change what the cells can be used for. Use R4 on hand-drawn pages only: the kind of page is a label, and the idea came after the result. Train longer or with larger crops: possible, since the curves were still rising, but it needs a new frozen plan and another fold.
- **Evidence:** Linked cells +3.2 points [0.5, 5.7], asked for 5; correct +3.4 [−0.1, 6.8], asked for 10; 8% of the distance closed, asked for 25%. Three quarters of R4's extra lines are in R3 too ([0029](../experiments/0029-neural-rows.md)).
- **Consequences:** Reading tests can use R3 on all folds, and R4 beside it on fold 3. Automatic cells need a margin and a check by people.
- **Limitations:** One fold, one seed. A gain of 5 points of linked cells is not ruled out.
