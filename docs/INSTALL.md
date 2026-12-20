# Installation and experiments

Use Linux with Python 3.12 and its venv module, Node 22, npm, curl and a POSIX shell. For browser testing, set `CHROMIUM_PATH` to a Chromium-compatible executable, install Brave at the detected location, or run `cd frontend && npx playwright install chromium`. The bundled MPICH wheel supplies the local `mpiexec`. The web server binds only to loopback.

1. Run `./setup.sh` to create the local Python environment, install CPU PyTorch and the pinned project requirements, install the locked npm tree and build the TypeScript interface.
2. Run `./scripts/model_setup.sh` to retrieve the official GenD checkpoint, the authors’ pinned detector implementation and its face-localization weights. Downloads resume after interruption and are verified before use.
3. Authenticate using `.venv/bin/hf auth login` after accepting DF26’s access conditions. Start the app with `./start.sh`. On Dataset, select **Prepare dataset**, then **Validate files**. DeepTrace verifies file digests against the official LFS metadata, checks file size and decodes all sampled positions. Existing valid files can be reused.
4. Start an analysis with a supported talking-head clip. The server records the video reference, actual sample timestamps, frame scores, mode, video mean and timings. **Results** reopens the analysis and exports the data.
5. Use `./run_tests.sh` for the consolidated suite and `./stop.sh` to shut down. If startup fails, inspect `.runtime/server.log`. Detailed worker diagnostics stay in `data/last-run.log` and `data/jobs/<id>/job.log`.

## Reproducing measurements

Use `./run_benchmarks.sh --help` to list the experiment options. `--mode cpu-suite --subset 200 --workers 1 2 4 6 12` runs the sequential reference and all listed worker configurations for the three CPU parallel modes. Pass a separate output directory for each experiment. The CLI saves one atomic checkpoint after each completed trial, keyed by code, host, subset hashes and inference settings. Run the same command to resume. JSON contains per-frame scores and trial timings. CSV and figures summarize the repetitions.

For the revised academic study, run `./scripts/cpu_study.sh`. This limits local CPU measurements to 20 balanced clips. Run the complete 200-video evaluation using the T4 notebook.

The CPU package is intentional for this laptop. For NVIDIA T4 experiments use the Colab notebook with Colab’s CUDA-enabled PyTorch installation. Upload the project ZIP and authenticate in the notebook. Export its JSON through the notebook and use **Results → Import benchmark** locally. Check the recorded device and software versions before comparing results from different hosts.

The DF26 credential, raw clips, local uploads, database, virtual environment, models, run logs and Node modules are excluded from the submission.

For an MPICH cluster with shared storage and matching installations, set `DEEPTRACE_MPI_HOSTFILE` to an MPICH host file. Set `DEEPTRACE_MPIEXEC` to select your launcher. Each rank must be able to open the same absolute working paths. Local single-host MPI was tested here.
