# DeepTrace progress

| Phase | Verified milestone | Outstanding |
|---|---|---|
| Setup and data integration | Private main branch; pinned DF26 revision; 100 real and 100 open-weight videos; all 200 SHA-256 checks and 3,200 decoded samples passed. | No further downloading required locally. |
| Detection and parallel computing | Official GenD and face weights verified. Real CPU inference produced 16 frame scores per pilot clip. Both MPI schedulers passed full-size message transport tests. | Repeated numerical comparisons, CUDA on external hardware. |
| Frontend and backend | Four connected pages; SQLite history; production build; 4 viewport interaction tests passed and screenshots inspected. | Verify a completed result in the player and startup scripts. |
| Testing and benchmarking | 14 backend tests passed. Repeated two-video DF26 pilot in progress. | Record achieved experiment coverage and graphs; Colab T4 unavailable locally. |
| Final submission | Proposal and UI reference reviewed. | Notebook, final Word report, README, viva guide, ZIP and synchronization audit. |

Next step: finish the pilot, verify result export and package genuine measurements.
The existing 200 digests also match the official LFS SHA-256 values. Raw benchmark trials now checkpoint individually for resumption after interruption. The first timed two-video sequential trial completed in 60.05 s; see the repeated measurements before interpreting scaling.
- Repeated sequential pilot complete: 62.78 ± 2.42 seconds for two DF26 videos, three repetitions. Numerical differences were within tolerance. The pilot AUROC was 0.00 (one video per class).
- Installation and stop/start passed. Final consolidated verification so far: 15 backend tests, four browser tests, TypeScript check and production build passed. Multiprocessing and MPI repetitions are running.
