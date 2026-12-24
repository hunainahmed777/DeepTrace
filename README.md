# DeepTrace

A local workstation for studying **Parallel and Distributed Deepfake Video Detection**, an Air University Parallel and Distributed Computing project by Abdullah Ehsan (231162) and Hunain Ahmed, supervised by Dr Tahir Akram.

DeepTrace measures the cost of decoding, aligning and scoring talking-head videos. Its analysis screen links each GenD frame score to the source video. A higher score indicates stronger model evidence for the generated class. The score has no empirical calibration as a probability.

![A completed analysis in the DeepTrace workstation](docs/screenshots/completed-1440.png)

The screenshot uses a short playback fixture made from the US Navy portrait of Grace Hopper distributed with Matplotlib. Its 16 scores came from GenD. Only actual DF26 clips enter the reported academic experiments.

## Project scope

This academic project investigates both detection behavior and computational performance. The workstation visualizes model evidence; it cannot establish whether a particular video is authentic. The two-video CPU pilot and the larger GPU evaluation answer different experimental questions. Consult the recorded methodology, sample coverage and limitations before drawing conclusions.

## Run locally

Linux, Python 3.12, Node 22, npm and curl are required. The workstation serves the built React interface and FastAPI API from one loopback port. SQLite, uploads and job logs live in the ignored `data/` directory.

```sh
./setup.sh
./scripts/model_setup.sh
./start.sh
./stop.sh
```

The default address is http://127.0.0.1:8000. Startup selects a free port and records it in `.runtime/url`. Open **New analysis**, choose one or more talking-head videos, select the execution mode and start. Click a score marker to seek. Focus the player and use Space or the left and right arrows for playback. Results provides a per-video JSON, CSV and Word report. Import a Colab benchmark JSON there as well.

## Data and model

DF26 requires an authenticated Hugging Face account that has accepted its evaluation license. Authenticate with `.venv/bin/hf auth login` or set `HF_TOKEN` in the process environment. Use **Dataset → Prepare dataset → Validate files** or run:

```sh
.venv/bin/python -m backend.dataset
.venv/bin/python -c 'from backend.dataset import validate; print(validate())'
```

The downloader pins the dataset revision, sorts official metadata paths, samples 100 real clips and 100 open-weight fakes using the downloader’s fixed seed, and preserves official source metadata and labels. Hub caching supports resumption. Size checks, SHA-256 digests and sampled decoding detect incomplete or changed files. The manifest at `data/df26.json` identifies every selected clip. Redistribution of the source clips is restricted. [Official DF26 dataset card](https://huggingface.co/datasets/DF26/DF26)

GenD-CLIP-L/14 uses the authors’ checkpoint, five-point face alignment, bicubic 224-pixel preprocessing, CLIP RGB normalization, pooled vision features, L2 normalization and a two-class linear probe. DeepTrace memory-maps the vision weights and probe directly from safetensors. The upstream code’s unused projection and text encoder are unnecessary for the forward pass. The model setup script pins and verifies its three downloaded assets. InsightFace weights are for non-commercial research. [GenD implementation](https://github.com/yermandy/GenD) · [GenD model card](https://huggingface.co/yermandy/GenD_CLIP_L_14)

## System architecture

```mermaid
flowchart LR
    UI[React workstation] --> API[FastAPI]
    API --> Job[Isolated job]
    Upload[User video] --> Sample
    DF26[DF26 manifest] --> Sample
    Job --> Sample[16 frame positions]
    Sample --> Align[Detect and align face]
    Align --> GenD[GenD CPU or CUDA]
    GenD --> Mean[Mean of 16 scores]
    Mean --> DB[(SQLite)]
    DB --> UI
    Mean --> Bench[Consistency, timing and AUROC]
```

| Execution mode | Work distribution |
|---|---|
| Sequential | One video at a time, one frame per CPU forward pass. |
| Multiprocessing | Spawned processes decode and align videos. Bounded futures preserve order, and the parent owns one detector network for scoring. |
| MPI Static | Coordinator assigns a fixed round-robin partition to each preprocessing rank and gathers prepared frames. |
| MPI Dynamic | The coordinator gives the next video to whichever rank has completed its previous assignment. |
| CUDA GPU | One PyTorch model consumes batches of 1, 8, 16 or 32 frames, including across video boundaries. OOM errors identify the CPU option explicitly. |

MPI worker counts exclude rank zero. For multiple hosts, use a shared project, environment, input and work directory. The launcher defaults to the locally installed MPICH. GPU batch size counts frames. It is never used as a processor count.

## Experiments

```sh
./run_tests.sh
./run_benchmarks.sh --subset 2 --mode Multiprocessing --workers 2 --output artifacts/pilot/benchmark.json
./scripts/cpu_study.sh
```

The revised CPU study uses the first 10 real and 10 generated clips in the seeded manifest. It compares 1, 2, 4, 6 and 12 multiprocessing workers and two matched MPI workers per scheduler. The original 100 + 100 selection remains intact for final T4 detection evaluation. See [the fixed CPU selection](artifacts/cpu-selection.json).

Each experiment includes a same-host sequential baseline and three or more repetitions. Sample endpoints are included. Rounding the 16 frame indices may repeat frames in a short clip. OpenCV supplies timestamps after decoding each actual frame. A missing face or decoding error is recorded against the video. Benchmarks require complete coverage for their selected videos. A failed clip stops the comparison and leaves completed CLI trials checkpointed.

Wall time includes the processing pipeline and worker pool lifecycle after model initialization. A synthetic forward pass warms the model before a timed benchmark. MPI launch and rank creation occur outside the measured interval. Stage totals represent worker service time and may overlap. MPI receive timing excludes waiting for worker readiness. The monitoring thread samples coordinator and child process RSS and CPU time. MPI peer processes may be outside this process tree. RSS can count shared pages more than once. The CPU metric is expressed in core-percent where 100 corresponds to one fully occupied logical CPU.

Speedup divides mean sequential time by mean configuration time. Parallel efficiency divides that speedup by preprocessing worker count; the coordinator also consumes resources. Amdahl’s estimate uses the first sequential trial’s measured decoding and alignment fraction. Frame-level agreement must meet absolute tolerance 0.00001 and relative tolerance 0.0001, allowing modest floating-point differences between PyTorch backends. AUROC uses the independent video as its unit. A two-video pilot verifies mechanics and cannot estimate population accuracy.

See [experimental artifacts](artifacts) and the [completion audit](FINAL_PROJECT_AUDIT.md) for actual coverage. Open [the T4 notebook](notebooks/DeepTrace_T4.ipynb) in Colab and upload the submission ZIP to use the same code with a GPU. Future work includes true multi-host measurements, host-wide MPI accounting and confidence intervals across independently sampled scenes.

## Implementation and references

The backend uses FastAPI, PyTorch, OpenCV, NumPy, mpi4py, scikit-learn, psutil and SQLite. The frontend uses TypeScript, React, Vite, Lucide and Recharts. Pytest and Playwright cover core behavior and responsive browser interactions.

- Yermakov, Cech, Matas and Fritz. *Deepfake Detection that Generalizes Across Benchmarks*. WACV 2026. [Paper](https://arxiv.org/abs/2508.06248)
- Shykula and colleagues. *DF26: We Cannot Tell Fake From Real Anymore*. 2026. [Paper](https://arxiv.org/abs/2609.07369)
- Amdahl. *Validity of the single processor approach to achieving large scale computing capabilities*. AFIPS 1967. [Paper](https://doi.org/10.1145/1465482.1465560)

### Measured local pilot

On the same two selected DF26 clips, sequential execution took **62.78 ± 2.42 s**, and two multiprocessing workers took **61.45 ± 3.38 s** (mean ± sample standard deviation, three trials each). The observed speedup was **1.02×**, with identical frame scores. The small mean difference is within the run-to-run variation. AUROC was **0.00** because the generated clip ranked below the real clip; two videos are insufficient for a detection-quality conclusion.

![Measured two-video CPU runtimes with standard deviations](artifacts/pilot-Multiprocessing/Runtime-%28s%29.png)

A single MPI Dynamic pilot on the same two clips took 62.48 seconds and matched the sequential frame scores exactly. Its raw trial is in `artifacts/pilot-MPI-Dynamic/trial.json`.

The completed Kaggle Tesla T4 evaluation scored 200 of 200 DF26 videos at batch size 16 with video AUROC 0.7127 in 1,434.72 s. The evaluation JSON and matching CSV are archived in `artifacts/t4-evaluation/`. The export preserves 93 negative decoder timestamps. Kaggle produced no separate repeated GPU benchmark. The 20-video CPU study has three sequential trials (701.77 ± 206.91 s), with parallel configurations pending.
