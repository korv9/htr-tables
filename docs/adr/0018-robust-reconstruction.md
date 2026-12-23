# ADR 0018: The aim is robust reconstruction of historical tables

- **Status:** Accepted, 2026-12-23, by the owner.
- **Context:** The project began with one question: do retrieved reference pages improve columns on unseen volumes? The answer is yes for printed forms and no for hand-drawn tables. A network without references then did better than all methods with them on the pilot's fold.
- **Decision:** The overarching aim is robust reconstruction of historical tabular documents. Retrieval becomes one way among several. The original hypothesis, protocol v1, the frozen extensions and all negative findings stay as they were written. Earlier success rules are not redefined: M3 is still judged by protocol v1, and M6 by its own rules, frozen before its results. The [list of hypotheses](../research/hypotheses.md) shows both lines.
- **Alternatives considered:** Keep retrieval as the only aim: it would mean ignoring the better method. Drop retrieval: it would hide a real result, and references may still help with the division into tables. Rewrite protocol v1: it would make a later test on sealed data worthless.
- **Evidence:** [0004](../experiments/0004-m1.md), [0010](../experiments/0010-m3-router.md), [0014](../experiments/0014-m4-fusion.md), [0017](../experiments/0017-m6-pilot.md), [0018](../experiments/0018-m6-five-folds.md).
- **Consequences:** Rows, cells and handwriting recognition become relevant steps. A test on the sealed split needs a protocol v2 for the main method, while v1 still holds for the retrieval question. Reports must say which line a result belongs to.
- **Limitations:** The change came after results were seen. It is a change of direction, not a prediction that came true, and must be told that way. All evidence is from one collection.
