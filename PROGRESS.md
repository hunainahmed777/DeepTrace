# DeepTrace progress

1. **Setup and data integration.** Complete. All 200 original DF26 clips match their official hashes. All 3,200 selected frames decoded. The fixed CPU selection is recorded in `artifacts/cpu-selection.json`.
2. **Detection and parallel computing.** Official GenD scoring works. Sequential and multiprocessing pilot scores agree exactly. Both real MPI schedulers are implemented. CUDA code and the T4 notebook are prepared; this laptop has no CUDA device.
3. **Frontend and backend.** The reference-based workstation, history, dataset and benchmark pages are functional. Four viewport screenshots inspected. Startup and stop verified. End-to-end upload, scoring, play/pause, export, history reopening and marker seeking verified with a separate portrait fixture (16 genuine scores; selected marker sought to 1.75 s). Two actual DF26 pilot results can also be reopened from local history.
4. **Testing and benchmarking.** 15 backend tests and four browser tests passed. Existing two-video pilots and raw checkpoints are retained. The revised CPU study uses **20 fixed videos**, three trials, 1/2/4/6/12 multiprocessing workers and two matched MPI workers per scheduler. The **full 200-video evaluation is reserved for Colab T4**.
5. **Final submission.** README, viva guide, Word report, architecture, figures, receipt generator and ZIP exist. Refresh the academic results and ZIP after the revised runs.

Next: finish the current real-data checks and three-repetition CPU measurements; update the concise report and private GitHub release. No further feature expansion is planned.
