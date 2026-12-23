# Experiment 0013: is Modal correct, robust and worth it?

**Label:** `exploratory`. Synthetic inputs only: drawn pages and invented router inputs. Nothing here says anything about the quality of a method. Run 2026-12-23, [Sprint 1.4.1](../sprints/tables/1.4.1-modal-infrastructure.md). One run per row, so differences of 10% to 20% mean little.

## Question

Do the same jobs give the same answers on Modal, do they survive failures, and does it save time at a sensible cost?

## Short answer

1. **Same answers.** The largest difference in any number is 3e-12 pixels. No chosen method changes.
2. **Robust.** Errors, a dead machine, a hanging job, a cancelled run and a computer that is not involved were all handled.
3. **Not faster for this size.** Four local processes finished first in both workloads. Starting takes about 15 s.
4. **Cheap.** All runs, failed starts and builds together were metered at **$0.040**. Nothing was billed.

## Set-up

| | Local | Modal |
|---|---|---|
| Machine | Windows 10, 12 logical processors, other programs open | Linux containers, 1 physical core and 1 GiB, preemptible |
| Place | – | Several clouds and regions, chosen by Modal: mostly the USA and western Europe, a few in Asia |
| Threads | 1 per process | 1 per container |

`pages`: 24 jobs of 5 drawn pages each, read by M0+, M1 and M2-5. `routers`: 58 jobs, every setting of M3 on two outer folds. Python and all numerical packages have the same versions in both places.

## Time and scaling

Seconds. *Jobs* is from the first job's start to the last job's end. *All* includes starting: from the request on Modal, from the start of the run here.

| Workload | Machines | Local jobs / all | Modal, one job per call: jobs / all | **Modal, batches: jobs / all** | Batches: speed-up of jobs, efficiency |
|---|---:|---:|---:|---:|---:|
| `pages` | 1 | 24.5 / 24.9 | 56.3 / 68.7 | **34.0 / 48.2** | 1 |
| | 2 | 14.2 / 14.7 | 19.4 / 29.3 | **17.4 / 29.5** | 2.0, 98% |
| | 4 | 9.2 / 9.6 | 12.9 / 25.5 | **9.7 / 23.2** | 3.5, 88% |
| `routers` | 1 | 46.1 / 46.6 | 94.1 / 99.4 | **63.9 / 76.6** | 1 |
| | 2 | 25.3 / 25.9 | 45.9 / 56.0 | **43.2 / 53.8** | 1.5, 74% |
| | 4 | 16.3 / 16.9 | 40.1 / 58.5 | **28.9 / 40.0** | 2.2, 55% |

Local efficiency of the jobs with four processes is 67% for `pages` and 71% for `routers`: here the processes slow each other down, on Modal waiting for the last machine is what costs.

A cloud core did the work of `pages` in 22 to 26 s against 24 s here, and of `routers` in 45 to 69 s against 45 s. **It is about as fast as this computer, sometimes a good deal slower.**

## Starting

Three pairs of a job that does nothing. The second run of a pair followed at once and met machines that were still there.

| Seconds from request | Cold | Warm |
|---|---:|---:|
| To the controller | 5.0, 6.1, 10.8 | 1.1, 3.2, 4.0 |
| To the first job | 12.6, 16.5, 16.8 | 1.5, 4.8, 5.8 |
| To finished | 14.7, 17.4, 18.6 | 2.1, 6.8, 7.9 |

## Memory

Peak per process: 179 MB here and 424 MB on Modal for `pages`, 136 and 430 MB for `routers`. Even a job that does nothing takes 281 MB there. The two systems count differently, and the cloud process also holds Modal's own client. 1 GiB is enough; 512 MiB would leave little room.

## Cost

| | Dollars |
|---|---:|
| **Measured:** metered by Modal, everything in this record | **0.0403** |
| – compute of the app | 0.0376 |
| – building the image | 0.0003 |
| **Measured:** billed after credit | **0.00** |
| *Calculated* from our clocks, all runs | 0.0231 |
| *Calculated*, `pages` in batches, 1 / 2 / 4 machines | 0.0009 / 0.0009 / 0.0009 |
| *Calculated*, `routers` in batches, 1 / 2 / 4 machines | 0.0016 / 0.0017 / 0.0019 |

Modal metered **1.6 times** what our clocks see, because they miss the time before our code is loaded. Cost per run cannot be read from Modal, only per app and hour. Estimates below carry the factor 1.6. The summary showed $0.0405 for a short time when the report showed half of that, so single readings during a run are not reliable.

## Equality

| | Jobs | Exactly equal | Largest difference | Changed choices |
|---|---:|---:|---:|---:|
| `pages`, 7 runs on Modal against 1 local process | 24 each | 0 | 2.7e-12 pixels | – |
| `routers`, 7 runs on Modal against 1 local process | 58 each | 26 | 3.3e-16 | **0** |
| Local runs against each other | 82 | 82 | 0 | 0 |

The limit set beforehand was 1e-6 and no changed choice. Differences come from other mathematical libraries on Linux. **Do not mix places within one experiment** where files are compared bit by bit.

## Failures

| Tried | Result |
|---|---|
| Job raises an error | Stored with its trace, run again, right |
| Process dies without warning | Run again by Modal at once |
| Job hangs | Stopped after 20 s by the limit, run again, right |
| Run cancelled | 25 of 58 jobs stored 8 s after the cancel, and still 25 another 8 s later. After `resume`, 58 of 58, the first 25 byte for byte unchanged, answers as before |
| Nobody connected | After `resume` the local program had ended and nothing called Modal for 75 s. The run finished 54 s in |
| After the end | No container left, 0 tasks |

**A real defect was found.** The first six benchmark runs died at once. A controller that is used again sees the volume as it was before, and could not find the new plan. `status` went on saying nothing was wrong. Both are fixed, and the first has a test.

## Improvements tried

| | Effect |
|---|---|
| **Batches of 3 to 5 jobs, commit every 10 s** instead of after each job | Pause between jobs from 0.5–1.4 s to 0.02–0.07 s; one machine is 32% to 40% faster. A crash can lose up to 10 s of work |
| **Spreading slow jobs** by sorting on the hash of the job | Included above, not measured alone. The end of `routers` is still uneven |
| **Half a core** and 640 MiB for `pages` | Work takes 2.4 times longer, jobs 1.9 times; calculated cost the same ($0.0009). **One core is better** |
| **Reuse of containers** | Within a run always. Preparing 12 references costs about 2 s per machine and is done once in each: 8 s for four machines |
| **Parallel folds** | Two outer folds ran side by side without sharing anything. Folds are independent, so more would scale the same way |
| **Cached features** | [Rule and possible savings](../sprints/tables/1.4.1-modal-infrastructure.md#caching-without-leakage): 70% for M0+, 17% for M1. Not tried on Modal, as real features may not go there |

## Where should work run?

*Estimates*, except local times. Modal cost is core time × price × 1.6.

| Work | Here | Modal | Advice |
|---|---|---|---|
| Tests, development, one page | Seconds | 15 s to start | **Local** |
| M3: nested choice, quality, ablation | 65 s with 2 processes | No gain | **Local** |
| All of Sprint 1.5 | 19 min | $0.03 | **Local** |
| Grid of M0+ | 18 min with 2 processes | $0.05 | **Local**; needs the images |
| Grid of M1, or a line-combining method with many settings | 52 min with 2 processes | $0.15; perhaps 10 min with 10 machines | **Modal, if the rights allow it.** Until then local |
| Large runs on synthetic or CC BY data | Over about 10 min | Cents | **Modal**, detached |
| Learnt models on GPU | Not possible here | T4 $0.54 per hour | Modal; needs approval, and rights for real pages |

Rule of thumb: Modal pays when the work is **over ten minutes here, splits into independent jobs, and uses data that may leave**. Otherwise start-up eats the gain. Today the last condition rules out every heavy step of this project.

## Limits

- One run per row, on one day.
- The app was never tried with more than four machines.
- **Machines were in many countries.** If the rights holder allows cloud processing, ask about the region too. Keeping to one region may cost more, and is not built.
- Preemption by Modal itself was not seen. A dead process and a cancelled run stand in for it.
- The way to follow a run from a phone was checked only through its parts: the link, the log lines and the state file. Nobody has opened it on a phone.
- No GPU was used.

## Record

| | |
|---|---|
| Code | Commit `a1bb6c1` with uncommitted fixes. Each result file holds the hash of all code that made it |
| Numbers | `benchmark/results-1.4.1.json` |
| Local results | Ignored `runs/cloud/`; copies in the volume `htr-tables-experiments` |
| Seeds | In every job. Failing jobs keep theirs |
| Repeat | `python -m htr_tables.cloud start pages --on modal-cpu --workers 4`, then `measure` and `compare` |
| Budget | $0.20, set by the owner. Booked at the end: $0.055. Protocol v1 not involved |
