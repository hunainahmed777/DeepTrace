"""Generate a report from retained measurements and package only versioned project files."""
import json
import platform
import subprocess
import zipfile
from pathlib import Path
from datetime import date
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from backend.settings import ROOT

def report():
    d=Document()
    d.core_properties.title="Parallel and Distributed Deepfake Video Detection"
    d.core_properties.author="Abdullah Ehsan and Hunain Ahmed"
    normal=d.styles["Normal"];normal.font.name="Calibri";normal.font.size=Pt(11)
    for sty in ("Title","Heading 1","Heading 2"):
        d.styles[sty].font.color.rgb=RGBColor.from_string("245746")
    docfiles=sorted((ROOT/"artifacts").glob("**/benchmark.json"))
    experiments=[(p,json.loads(p.read_text())) for p in docfiles]
    experiments.sort(key=lambda pair:(len(pair[1]["selection"]),len(pair[1]["runs"])))
    evaluation_path=ROOT/"artifacts/t4-evaluation/evaluation.json"
    evaluation=json.loads(evaluation_path.read_text()) if evaluation_path.exists() else None
    runs={}
    for p,experiment in experiments:
        for r in experiment["runs"]:
            runs[len(experiment["selection"]),r["mode"],r["workers"],r["batch"]]=r
    d.add_paragraph("AIR UNIVERSITY").alignment=WD_ALIGN_PARAGRAPH.CENTER
    d.add_paragraph("DeepTrace",style="Title").alignment=WD_ALIGN_PARAGRAPH.CENTER
    d.add_heading("Parallel and Distributed Deepfake Video Detection",1).alignment=WD_ALIGN_PARAGRAPH.CENTER
    for line in ["Parallel and Distributed Computing","Abdullah Ehsan — 231162","Hunain Ahmed — 231156","Submitted to Dr Tahir Akram",date.today().isoformat()]:
        d.add_paragraph(line).alignment=WD_ALIGN_PARAGRAPH.CENTER
    d.add_page_break()
    sections={
      "Abstract":"DeepTrace measures how parallel preprocessing and batched inference change the cost of scoring talking-head videos. The fixed evaluation subset contains 100 authentic DF26 videos and 100 videos produced by open-weight generators. Every clip contributes 16 sample positions. This report distinguishes validation of the input data from measured detection and performance results.",
      "Introduction":"A video detector performs several kinds of work. Decoding compressed media depends on the input codec and storage. Locating facial landmarks and normalizing crops produces predictable tensors, while the vision transformer performs most of its arithmetic on those tensors. Separating these operations makes the proposal’s parallel computing question measurable.",
      "Problem statement":"Can independent video preprocessing, MPI task distribution or larger CUDA frame batches reduce total processing time while preserving the sequential model outputs? The comparison fixes video identities, model weights, sample positions and aggregation. The revised local timing study uses the first 10 real and first 10 generated clips from the seeded manifest. The full 100 + 100 subset is reserved for the T4 detection evaluation. This adjustment limits CPU time while retaining balanced comparisons.",
      "Literature review":"Yermakov and colleagues developed GenD to study generalization across manipulation benchmarks. Their method adapts a pretrained vision backbone and applies a classifier to normalized features. Shykula and colleagues introduced DF26 to investigate generated talking-head video across multiple sources and generators. Neither paper’s published accuracy is a measurement of this project’s subset.",
      "Dataset description":"The preparation script reads official video metadata at a pinned DF26 revision. Within the two eligible classes, seeded sampling selects videos without replacement. The resulting set includes exactly 200 files. All local file hashes were checked against the official repository, and all 3,200 selected sample positions decoded successfully. Files remain outside the submission package.",
      "Methodology":"Sixteen rounded indices span the first through last decoded frames. Repeated indices are permitted for short clips. The face detector supplies five landmarks for similarity alignment with scale 1.3. Bicubic resizing and CLIP channel normalization precede the pretrained GenD-CLIP-L/14 encoder. The model runs in evaluation mode with gradients disabled. Its fake-class softmax scores are averaged in arithmetic space.",
      "System architecture":"React communicates with the FastAPI service over one local origin. The API persists uploads and results in SQLite and runs one cancellable background job at a time. A separate process owns the scoring network. The web interface can display history and accept input while analysis runs.",
      "Sequential implementation":"The baseline samples and preprocesses one video, then scores its frames individually. The order of decoded samples and their presentation timestamps are retained in each result. Baseline outputs are the reference for later numerical comparisons.",
      "CPU multiprocessing":"Spawned preprocessing workers own their video decoders and face-localization models. A bounded queue limits pending videos to one per worker. GenD’s larger vision encoder resides only in the parent, which consumes ordered results and scores the prepared frames. The configuration supports 1, 2, 4, 6 and 12 workers.",
      "MPI static scheduling":"Rank zero distributes paths to fixed round-robin partitions, including uneven partitions. Worker ranks return the processed frame arrays with their original video index. Rank zero owns the inference model and records each worker’s busy time. Running two workers requires three ranks.",
      "MPI dynamic scheduling":"The coordinator waits for a completed message from any source and immediately assigns the next available video to that rank. Backpressure limits outstanding work per worker. Sorting by input index restores the scientific comparison order. Receive timing measures coordinator-side data transfer after a message becomes available.",
      "CUDA implementation":"The same aligned inputs can be transferred to a CUDA device in batches. Batch boundaries can span two videos. Synchronization brackets inference timing, and the worker records peak allocated device memory. A T4 notebook runs all four requested batch sizes and exports a local-importable result. This host has no CUDA device.",
      "Experimental setup":"The local workstation is an AMD Ryzen 5 7430U with six physical cores, twelve logical CPUs and about 7.2 GiB of usable RAM. The CPU path sets three PyTorch intra-operation threads by default. Each trial warms the vision model with one unscored tensor. Startup time is excluded from the processing interval. The desktop is shared, so memory pressure and background work can vary between repetitions.",
      "Correctness verification":"The backend suite exercises deterministic class selection, file handling, exact sample count, repeated frame timestamps, RGB preprocessing, score aggregation, process-pool ordering, both MPI schedulers, API behavior, database persistence and exports. Browser tests exercise the navigation and configuration dialog at four viewport sizes. Genuine benchmark trials compare every scored frame with the corresponding sequential value using absolute tolerance 1e−5 and relative tolerance 1e−4.",
      "Detection evaluation":"Only complete, labeled videos enter an AUROC calculation. The ROC curve plots true-positive rate against false-positive rate while the video score threshold varies. Experiments below identify their sample size; estimates based on one video per class can take extreme values and have little inferential value.",
      "Performance benchmarking":"Two-video rows are engineering pilots. The revised local CPU timing selection is 20 videos with 320 samples, while the final T4 evaluation uses 200 videos and 3,200 samples. Each row below represents three or more completed repetitions on its stated selection. Runtime is wall-clock processing time. Throughput counts videos per second. Speedup uses the mean time for the same-host sequential baseline. A missing row indicates an unreported configuration.",
      "Amdahl’s law analysis":"Let P be the fraction of baseline time spent extracting and preprocessing frames. For N preprocessing workers, ideal speedup is 1 / ((1 − P) + P / N). Model inference remains serial in the CPU design. The empirical estimate assumes uniform costs and negligible communication. Comparing the estimate with the measured speedup reveals the combined effect of scheduling, contention and transfer overhead.",
      "Discussion":"Scheduling mainly affects the part of the pipeline before GenD scoring. A worker completing a complicated video can delay static execution while another worker is idle. Dynamic assignment can reduce this imbalance across a sizeable batch. Small pilots provide little opportunity to observe load balancing. GPU batch comparisons must use the same host baseline to avoid confounding device behavior with different CPUs.",
      "Limitations":"Sixteen temporal samples can miss short manipulations. A missed face makes the affected clip unsuitable for the fixed 16-score protocol. Selecting the strongest detection assumes the target speaker dominates the frame. Evaluation on the sampled open-weight generators cannot establish generalization to every commercial model. Process-tree RSS can double-count shared pages, and MPI peers may fall outside the coordinator’s process tree.",
      "Conclusion":"DeepTrace connects a verified DF26 selection to reproducible GenD inference and an interactive video-level inspection workflow. The accompanying artifacts identify which configurations actually ran and preserve the experimental conditions needed to extend the comparisons.",
      "Verified references":"Yermakov, A., Cech, J., Matas, J., and Fritz, M. (2026). Deepfake Detection that Generalizes Across Benchmarks. WACV. https://arxiv.org/abs/2508.06248\nShykula, S., et al. (2026). DF26: We Cannot Tell Fake From Real Anymore. https://arxiv.org/abs/2609.07369\nOfficial dataset: https://huggingface.co/datasets/DF26/DF26\nOfficial detector: https://github.com/yermandy/GenD\nAmdahl, G. M. (1967). Validity of the single processor approach to achieving large scale computing capabilities. https://doi.org/10.1145/1465482.1465560"}
    d.add_heading("Table of contents",0)
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    for i,title in enumerate(sections,1):
        p=d.add_paragraph()
        p.paragraph_format.space_after=Pt(1)
        link=OxmlElement("w:hyperlink")
        link.set(qn("w:anchor"),f"section_{i}")
        link.append(p.add_run(f"{i:02d}     {title}")._r)
        p._p.append(link)
    d.add_page_break()
    for i,(title,body) in enumerate(sections.items(),1):
        heading=d.add_heading(f"{i}. {title}",1)
        anchor=OxmlElement("w:bookmarkStart")
        anchor.set(qn("w:id"),str(i));anchor.set(qn("w:name"),f"section_{i}")
        heading._p.insert(1,anchor)
        end=OxmlElement("w:bookmarkEnd");end.set(qn("w:id"),str(i));heading._p.append(end)
        for para in body.splitlines():d.add_paragraph(para)
        if title=="System architecture":
            d.add_picture(str(ROOT/"docs/architecture.png"),width=Inches(6.1))
            d.add_paragraph("Figure 1. Local data flow and ownership of inference.",style="Caption")
            path=ROOT/"docs/screenshots/completed-1440.png"
            if not path.exists():path=ROOT/"docs/screenshots/analysis-1440.png"
            d.add_picture(str(path),width=Inches(6.1))
            d.add_paragraph("Figure 2. Actual local Analysis workspace.",style="Caption")
        if title=="Performance benchmarking" and runs:
            table=d.add_table(rows=0,cols=7);table.style="Light Shading Accent 1"
            def add(values):
                for cell,value in zip(table.add_row().cells,values):cell.text=str(value)
            add(["Videos","Mode","Workers / batch","Mean (s)","SD (s)","Videos/s","Speedup"])
            for (n,mode,w,b),r in runs.items():add([n,mode,b if mode=="CUDA GPU" else w,f"{r['seconds']:.2f}",f"{r['sd']:.2f}",f"{r['throughput']:.3f}",f"{r['speedup']:.3f}"])
            p=experiments[-1][0].parent/"Runtime-(s).png"
            if p.exists():d.add_picture(str(p),width=Inches(5.7))
        if title=="Detection evaluation":
            if evaluation:
                e=evaluation
                negatives=sum(t < 0 for row in e["rows"] for t in row.get("timestamps", []))
                d.add_paragraph(
                    f"The Kaggle {e['device']} evaluation scored {e['completed']} of "
                    f"{e['expected']} videos at batch size {e['batch']}. Video AUROC "
                    f"was {e['auroc']:.4f} across 100 real and 100 generated videos."
                )
                d.add_paragraph(
                    f"The single evaluation took {e['seconds']:.2f} s. The repeated CUDA "
                    "benchmark and same-host CPU baseline are unavailable, so GPU speedup "
                    "and timing variance cannot be estimated."
                )
                if negatives:
                    d.add_paragraph(
                        f"The raw export preserves {negatives} negative decoder timestamps. "
                        "Video scores are computed from frame scores independently of timestamps."
                    )
            for n in sorted({k[0] for k in runs}):
                r=next(v for k,v in runs.items() if k[0]==n)
                d.add_paragraph(f"Measured sequential AUROC for the {n}-video selection: {r['auroc']:.4f}.")
            if experiments:
                p=experiments[-1][0].parent/"ROC.png"
                if p.exists():d.add_picture(str(p),width=Inches(3.5))
    d.save(ROOT/"docs/DeepTrace_Final_Report.docx")

def package():
    target=ROOT/"artifacts/DeepTrace_Submission.zip"
    files=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0")
    with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED) as z:
        for name in filter(None,files):
            p=ROOT/name
            if p.exists() and not name.endswith(".zip"):z.write(p,name)
    with zipfile.ZipFile(target) as z:assert z.testzip() is None
    return target

if __name__=="__main__":
    import sys
    if "--package" in sys.argv:print(package())
    else:report()
