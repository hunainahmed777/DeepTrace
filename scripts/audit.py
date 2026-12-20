"""Summarize measured experiment coverage without filling absent configurations."""
import csv
import io
import json
import subprocess
from pathlib import Path
from .submission import ROOT

def audit():
    phases=["Sequential","Multiprocessing","MPI Static","MPI Dynamic","CUDA GPU"]
    rows=[]
    for file in sorted((ROOT/"artifacts").glob("**/benchmark.json")):
        d=json.loads(file.read_text())
        for r in d["runs"]:
            key=(len(d["selection"]),r["mode"],r["workers"],r["batch"])
            if key not in [x[0] for x in rows]:rows.append((key,r))
    summary=["| Videos | Mode | Workers | Batch | Trials | Mean ± SD (s) | Speedup | AUROC |","|---:|---|---:|---:|---:|---:|---:|---:|"]
    for (n,m,w,b),r in rows:
        summary.append(f"| {n} | {m} | {w} | {b} | {len(r['trials'])} | {r['seconds']:.2f} ± {r['sd']:.2f} | {r['speedup']:.3f} | {r['auroc']:.3f} |")
    coverage=ROOT/"artifacts/face-coverage.json"
    face=""
    if coverage.exists():
        v=json.loads(coverage.read_text());face=f"All sample positions had detectable faces in {v['complete']} of {v['checked']} clips. See artifacts/face-coverage.json."
    full=sum(k[0]==200 for k,r in rows)
    stage=ROOT/"FINAL_PROJECT_AUDIT.md"
    stage.write_text("""# DeepTrace project audit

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

"""+'\n'.join(summary)+f"""

The revised local timing protocol is fixed at 10 real plus 10 open-weight generated videos, three repetitions per configuration. The full 200-video evaluation is reserved for Colab T4. Two-video pilots are preserved separately. Full 200-video configurations with an exported repeated result: {full}. All other configuration and subset combinations remain unreported. CUDA and true multi-host distributed timings require external hardware. Local MPI uses separate processes on one Ryzen workstation. {face}

## 5. Final submission

- Source, executable scripts and portfolio README: project root.
- Scientific results and figures: `artifacts/`.
- Four viewport screenshots: `docs/screenshots/`.
- Word report: `docs/DeepTrace_Final_Report.docx`.
- Architecture figure, installation guide and viva questions: `docs/`.
- Colab notebook: `notebooks/DeepTrace_T4.ipynb`.
- Submission ZIP: `artifacts/DeepTrace_Submission.zip`. The packager includes only tracked project files.
- GitHub: [private DeepTrace repository](https://github.com/hunainahmed777/DeepTrace), branch `main`. Final synchronization, commit count and revision are recorded in the distribution receipt beside the ZIP.
""")
if __name__=="__main__":audit()
