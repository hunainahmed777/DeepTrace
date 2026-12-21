# DeepTrace — paused checkpoint

Development and experimental jobs stopped on December 21, 2026 at the user's request. The 20-video queue was cancelled before its first run. Nine completed and distinct two-video trials remain in the local benchmark checkpoints and in the tracked pilot exports. An interrupted MPI Dynamic launch yielded no completed trial.

| Area | Status and evidence |
|---|---|
| Application | Implemented. FastAPI and SQLite support upload, jobs, history and exports. The React workstation has all four pages, custom playback, synchronized chart and hardware-aware controls. Local setup, startup and shutdown verified. |
| Dataset | Verified. The original 100 real + 100 open-weight DF26 clips matched 200 official SHA-256 digests. All 3,200 sample positions decoded. The separate fixed CPU selection contains 10 real + 10 generated clips. |
| Detector | Verified on CPU with official GenD-CLIP-L/14 weights, face alignment and 16 frame scores averaged per video. First-trial mean scores were 0.116774 on the real pilot clip and 0.070074 on the generated clip. Both can be reopened from local history. |
| Parallel execution | Sequential, two-process multiprocessing and two-worker static MPI (three ranks) verified with real GenD inference. Dynamic MPI passed multi-rank transport, scheduling and termination tests; no completed real GenD dynamic trial. CUDA batching implemented; no T4 run. |
| UI and API verification | Four viewport screenshots captured and inspected. End-to-end portrait fixture verified upload, GenD scoring, playback, chart seek to 1.75 s, JSON export and history reopening. The fixture is excluded from academic measurements. |
| Tests | Last consolidated suite: 15 backend and four Playwright tests passed, TypeScript and Vite build passed. The revised frontend also built successfully. The latest T4 evaluation/import changes were not covered by a subsequent full suite. |

## Actual DF26 pilot measurements

Same two videos, 32 samples per repetition, three distinct trials per mode. Raw scores and timings are in the respective JSON exports in `artifacts/pilot-*/`. Reused sequential comparisons in different exports count only once.

| Mode | Mean ± sample SD | Speedup | Maximum absolute frame-score difference |
|---|---:|---:|---:|
| Sequential | 62.78 ± 2.42 s | 1.000× | 0 |
| Multiprocessing, 2 workers | 61.45 ± 3.38 s | 1.022× | 0 |
| MPI Static, 2 workers | 63.81 ± 4.44 s | 0.984× | 0 |

The timing differences are small relative to the observed variation. Video AUROC was 0.00 on one real and one generated clip. A meaningful detection estimate requires the full evaluation.

## Submission and remaining work

- Private GitHub repository: https://github.com/hunainahmed777/DeepTrace, branch `main`. The pause commit includes this status and the completed static MPI measurements. The final response records its verified hash and count.
- README, report, figures, screenshots, viva guide, Colab notebook and submission ZIP exist. The ZIP is the 16-commit snapshot at `0bfed6d`. The Word report is provisional. Neither was regenerated after the pause.
- The adjusted CPU study requires three repetitions on the fixed 20 videos for the sequential baseline, 1/2/4/6/12 multiprocessing workers and matched static/dynamic MPI. No 20-video timing or full 200-video detection score has been reported.
- The full 200 videos remain reserved for Colab T4, including final AUROC, ROC and GPU batch comparisons. Actual T4 execution and reimport of a genuine GPU export are unverified. No major execution mode is missing in source.
- Estimated remaining time: about 4–6 laptop-hours for the adjusted CPU study, extrapolated from the pilots. Allow roughly 1–3 additional hours for one T4 evaluation, verification and report/ZIP refresh, subject to Colab access. A complete repeated CUDA matrix with a same-host 200-video CPU baseline would take additional, unmeasured time.
- Optional simplification: retain raw trial JSON; consolidate duplicate baseline graphs and overlapping progress/audit summaries into one comparison and one report. Nothing was removed.
- Next step requires a new instruction. No experiments are queued.

## Final checkpoint

The consolidated suite passed 15 backend tests and 4 browser tests. TypeScript checking and production build passed. One real DF26 MPI Dynamic trial completed in 62.48 s, with zero maximum frame-score difference against the sequential baseline. Its raw output is in `artifacts/pilot-MPI-Dynamic/trial.json`. Additional repetitions were stopped to honor the requested time limit.

Kaggle account authentication and notebook listing succeeded. GPU inference was not run. The gated DF26 Hugging Face credential must be made available inside a GPU runtime. The existing `notebooks/DeepTrace_T4.ipynb` prepares the dataset and runs `python -m scripts.t4_evaluation`. The 20-video CPU study can be resumed with `./scripts/cpu_study.sh`. No 20-video comparison or full 200-video AUROC is claimed.

## Kaggle results follow-up

The completed Kaggle Tesla T4 evaluation scored 200 of 200 DF26 videos at batch size 16 with video AUROC 0.7127 in 1,434.72 s. The evaluation JSON and matching CSV are archived in `artifacts/t4-evaluation/`. The export preserves 93 negative decoder timestamps. Kaggle produced no separate repeated GPU benchmark. The 20-video CPU study has three sequential trials (701.77 ± 206.91 s), with parallel configurations pending. The evaluation was imported into DeepTrace.
