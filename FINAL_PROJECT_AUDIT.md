# DeepTrace project audit

## 1. Setup and data integration

- Inspected the supplied Word proposal and the supplied PNG design reference under their actual workspace filenames.
- Prepared the pinned DF26 subset with the approved Hub identity. Confirmed 100 real and 100 open-weight generated clips, 254,826,738 video bytes, 200 official SHA-256 matches and all 3,200 sampled positions decodable. The credential and media are excluded from source control.
- Retrieved and verified the published GenD-CLIP-L/14 checkpoint, pinned upstream face-detector code and its ONNX weights. The local application initializes without optional GPU hardware.
- Installation, loopback startup, shutdown and restart were executed successfully. Use `./setup.sh` followed by `./start.sh`. Check `.runtime/url` for the active port.

## 2. Detection and parallel computing

| Original proposal requirement | Implementation and evidence |
|---|---|
| 16 evenly spaced frames, pretrained GenD, arithmetic video mean | Implemented. Endpoints included, repeated indices allowed, actual decoder timestamps retained. Real CPU pilot scored all requested samples. |
| 1, 2, 4, 6 and 12 CPU preprocessing processes | Selectable bounded spawn pools with central GenD inference. Actual measured counts are listed below. |
| Static MPI | Fixed worker partitions, binary frame transport, timing and ordered aggregation. Multi-rank transport test passed. |
| Dynamic MPI | Next available worker receives the next video. Uneven partition and termination test passed. |
| CUDA batches 1, 8, 16 and 32 | Implemented with cross-video batches and synchronized timing. T4 notebook supplied. No local CUDA hardware or connected Colab runtime. |
| Compare frame and video scores with a sequential baseline | Implemented. Measured trials below passed framewise numerical checks. |
| Repeated timings, speedup, efficiency and Amdahl analysis | Implemented in the benchmark runner, JSON/CSV export, plotting scripts and report. |
| Video-level AUROC | Computed from actual completed labeled videos only. Pilot results must be interpreted at their stated sample size. |

## 3. Frontend and backend

The four-page React workstation includes video playback, synchronized frame scores, optional hardware controls, dataset preview and validation, cancellable analysis, persistent SQLite history, result export and Colab import. Styling follows the provided graphite and mint design. Empty-state browser screenshots were captured and inspected at 1920×1080, 1440×900, 1366×768 and 390×844. The mobile layout stacks the inspector below the chart.

## 4. Testing and benchmarking

The consolidated verification passed 15 backend tests, four Playwright viewport tests, TypeScript checking and the Vite production build. Backend tests include full-size real MPI message transport, deterministic inputs, corruption handling, aggregation, API routes, persistence and exports. Fixtures are separate from the DF26 runs.

| Videos | Mode | Workers | Batch | Trials | Mean ± SD (s) | Speedup | AUROC |
|---:|---|---:|---:|---:|---:|---:|---:|
| 2 | Sequential | 1 | 1 | 3 | 62.78 ± 2.42 | 1.000 | 0.000 |
| 2 | MPI Static | 2 | 1 | 3 | 63.81 ± 4.44 | 0.984 | 0.000 |
| 2 | Multiprocessing | 2 | 1 | 3 | 61.45 ± 3.38 | 1.022 | 0.000 |

The revised local timing protocol is fixed at 10 real plus 10 open-weight generated videos, three repetitions per configuration. The full 200-video evaluation was completed on Kaggle T4. Two-video pilots are preserved separately. Full 200-video configurations with an exported repeated result: 0. All other configuration and subset combinations remain unreported. CUDA and true multi-host distributed timings require external hardware. Local MPI uses separate processes on one Ryzen workstation.

## 5. Final submission

- Source, executable scripts and portfolio README: project root.
- Scientific results and figures: `artifacts/`.
- Four viewport screenshots: `docs/screenshots/`.
- Word report: `docs/DeepTrace_Final_Report.docx`.
- Architecture figure, installation guide and viva questions: `docs/`.
- Colab notebook: `notebooks/DeepTrace_T4.ipynb`.
- Submission ZIP: `artifacts/DeepTrace_Submission.zip`. The packager includes only tracked project files.
- GitHub: [private DeepTrace repository](https://github.com/hunainahmed777/DeepTrace), branch `main`. Final synchronization, commit count and revision are recorded in the distribution receipt beside the ZIP.

Final verification also completed one MPI Dynamic trial on the two-video selection in 62.48 s. All frame scores matched the sequential reference exactly. Three-run dynamic statistics were not collected. The current test run passed 15 backend tests and four browser tests, including the production build.

The completed Kaggle Tesla T4 evaluation scored 200 of 200 DF26 videos at batch size 16 with video AUROC 0.7127 in 1,434.72 s. The evaluation JSON and matching CSV are archived in `artifacts/t4-evaluation/`. The export preserves 93 negative decoder timestamps. Kaggle produced no separate repeated GPU benchmark. The 20-video CPU study has three sequential trials (701.77 ± 206.91 s), with parallel configurations pending.
