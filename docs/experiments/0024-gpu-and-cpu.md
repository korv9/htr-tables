# Experiment 0024: why GPU and CPU disagree on two pages

**Label:** `post-hoc`, a diagnosis. Nothing reported earlier is changed. Run 2026-12-23, [Sprint 1.5.4](../sprints/tables/1.5.4-table-reconstruction.md). Module: `numerics`. Numbers: `benchmark/results-1.5.4.json`, "numerics".

## Short answer

1. **Two causes, one per page.** On one page it is half precision on the GPU, on the other the rounding of maps to 8 bits. Both only matter because a line sits exactly on a threshold.
2. **Nothing is random** in what could be tested: the CPU gives the same bits twice and in batches of one or two. Another number of threads changes the seventh decimal.
3. **Explained, not resolved.** Frozen condition 6 of [0018](0018-m6-five-folds.md) stays failed. A remedy is proposed below, but its GPU half was not tested.

![Two pages](../figures/m6_numerics.png)

## The two pages

| | Hand-drawn, fold 1 | Printed, fold 0 |
|---|---|---|
| GPU, half precision, 8 bits: the reported answer | 7, 5 lines | 10, 9 |
| CPU, full precision, 8 bits: the repetition | 7, **6** | **11**, 9 |
| CPU, full precision, not rounded | 7, **6** | 10, 9 |
| CPU imitating half precision, 8 bits | 7, 5 | **11**, 9 |
| CPU imitating half precision, not rounded | 7, 5 | 10, 9 |
| What tips | A line worth 0.3000 or 0.3001 where the price of a line is 0.3 | A weak second line beside a strong one, listed or not |
| **Cause** | **Half precision** | **Rounding to 8 bits** |

The imitation rounds weights, inputs and outputs of every convolution to half precision on the CPU. It is close to the GPU, not equal to it.

## Where can a difference come from?

| Suspect | Finding |
|---|---|
| Mixed precision | **Yes.** The imitation comes nearer to the GPU's maps than full precision does: 0.40% of the map's points differ by a step, against 0.69% |
| Rounding | **Yes.** On the printed page it alone changes the answer |
| Thresholds | **Yes, they turn a tiny difference into a line.** Least value of a line 0.2, price of a line 0.3 or 0.4, points brighter than 0.4 count for the ends |
| Extraction of lines | Not connected components, which M6b does not use. "Strongest first, each line takes its points away" lets one small change move the next line |
| Floating-point precision on the CPU | Only through threads: at most 0.0000003 |
| Operations that differ from run to run | Not on the CPU. **On the GPU not measured** |

## How often?

| Kind of agreement, GPU as reported against CPU, [0018](0018-m6-five-folds.md) and fold 3 | Pages |
|---|---|
| Same bits in the maps | None of the 32 looked at; 0.7% of the points differ, by 1 to 4 steps of 255 |
| Same tables and number of lines | 1,250 of 1,252 |
| – and every line within 1.6% of the table width, median 0.001 pixels | 1,250 of 1,250 |
| Same F1 and structure | 1,250 of 1,252. On the two others F1 is higher on the CPU |

For the task the two agree. Exactly, they do not.

**Independent noise does not show the problem.** 0.8% of the points of every map were moved one step at random, three times. No page of 1,252 changed. The real difference is therefore not like random specks: it hangs together along a line. This also means that the test says nothing about how often real differences tip a line; the two pages are the only measure of that.

## Remedies

| Remedy | Effect on the result | Effect on agreement |
|---|---|---|
| Smooth the maps slightly before reading | F1 0.920 from 0.922; whole pages 52.5% from 52.6% | **None:** 1, 1 and 0 pages change under the noise above |
| Vote of three noisy readings | None | None: 1 page changes |
| **Full precision and no rounding, on both machines** | The two pages would get the CPU's answers without rounding: better on one, unchanged on the other | Removes both causes found. **Not tested on a GPU** |

**Proposal:** read the network's output directly in full precision wherever the method is used for real, and compare with a stated tolerance. Do not add smoothing or votes. The reported numbers stay as they are.

A threshold can always be hit exactly by some page. No remedy makes two machines agree on every page forever.

## What was not done, and what it cost

A GPU run was planned: the same pages in half and in full precision, each twice. **It gave no result.** `maps-modal-gpu-f6dc32fa` was too slow at packing its maps and passed its time limit. `maps-modal-gpu-0968c3b1` ran out of memory. Together with their images the two had booked the $2 that one experiment may use, so there was no third attempt. Metered: $0.50 for the hour of both. Rerunning needs the owner's approval; the job must write its maps in small parts.

The limit was counted per run id, and a changed program gets a new id. The program would have allowed a third run. It now counts all runs of an experiment together, and a test covers this.

## Limits

- The cause on the hand-drawn page rests on an imitation of half precision.
- 32 pages were read in all the ways, the two known ones among them.
- Nothing is known about other GPUs.
