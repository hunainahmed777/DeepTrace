import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from importlib.metadata import version
from pathlib import Path
from statistics import mean, stdev
import numpy as np
from .settings import DATA, ROOT, REV, DF_REV
from .dataset import manifest, local

def launch(paths,mode,workers,batch,progress,warmup=False):
    import fcntl
    DATA.mkdir(exist_ok=True,parents=True)
    with (DATA/"inference.lock").open("a") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            progress("Waiting for local inference slot",0,16*len(paths))
            fcntl.flock(lock,fcntl.LOCK_EX)
        return _launch(paths,mode,workers,batch,progress,warmup)

def _launch(paths,mode,workers,batch,progress,warmup=False):
    DATA.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        work=Path(tmp)
        cfg=dict(paths=list(map(str,paths)),mode=mode,workers=workers,batch=batch,warmup=warmup)
        (work/"config.json").write_text(json.dumps(cfg))
        cmd=[sys.executable,"-m","backend.runner",tmp]
        if mode.startswith("MPI"):
            exe=os.environ.get("DEEPTRACE_MPIEXEC") or shutil.which("mpiexec") or shutil.which("mpirun") or str(Path(sys.executable).parent/"mpiexec")
            hostfile=os.environ.get("DEEPTRACE_MPI_HOSTFILE")
            hosts=["-f",hostfile] if hostfile else []
            cmd=[exe,*hosts,"-n",str(workers+1),*cmd]
        env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
        with (DATA/"last-run.log").open("w") as log:
            p=subprocess.Popen(cmd,cwd=ROOT,stdout=log,stderr=log,env=env)
            try:
                while p.poll() is None:
                    status=work/"progress.json"
                    if status.exists():
                        d=json.loads(status.read_text())
                        progress(d["stage"],d["done"],d["total"])
                    time.sleep(.35)
            finally:
                if p.poll() is None:
                    p.terminate()
                    p.wait()
        if p.returncode:
            err=work/"error.json"
            raise ValueError(json.loads(err.read_text())["message"] if err.exists() else "Worker stopped. Check data/last-run.log and available memory.")
        return json.loads((work/"output.json").read_text())

def statistics(times, baseline, workers, fraction):
    speed=baseline/mean(times)
    return dict(seconds=mean(times),sd=stdev(times) if len(times)>1 else None,
                speedup=speed,efficiency=speed/workers if workers else None,
                amdahl=1/(1-fraction+fraction/workers) if workers else None)

def evaluate(rows, labels):
    from sklearn.metrics import roc_auc_score,roc_curve
    scores=[r["score"] for r in rows]
    if len(set(labels))<2: return None,[]
    fpr,tpr,_=roc_curve(labels,scores)
    return float(roc_auc_score(labels,scores)),list(map(list,zip(fpr,tpr)))

def benchmark(modes, workers, batches, count, repeats, progress, checkpoint=None):
    rows=manifest()
    per=count//2
    chosen=[r for label in ("real","fake") for r in [x for x in rows if x["label"]==label][:per]]
    if len(chosen)!=count: raise ValueError("Prepare the balanced DF26 subset first")
    paths=[local(r) for r in chosen]
    configs=[("Sequential",1,1)]
    for m in modes:
        if m=="Sequential": continue
        configs.extend([(m,1,b) for b in batches] if m=="CUDA GPU" else [(m,w,1) for w in workers])
    if checkpoint:
        import hashlib
        protocol = hashlib.sha256()
        for name in ["frames.py","model.py","pipeline.py","mpi.py","runner.py"]:
            protocol.update((ROOT/"backend"/name).read_bytes())
        protocol.update(json.dumps([REV, DF_REV, [r["sha256"] for r in chosen], platform.node(), platform.platform(),
                                    version("torch"), os.environ.get("DEEPTRACE_THREADS","3")]).encode())
        checkpoint=Path(checkpoint)/protocol.hexdigest()[:16]
        checkpoint.mkdir(parents=True,exist_ok=True)
    runs=[]
    reference=None
    for mode,w,b in configs:
        group=[]
        for rep in range(repeats):
            def update(stage,done,total):
                progress(f"{mode} · run {rep+1}/{repeats} · {stage}",len(runs)*repeats*count*16+rep*count*16+done,len(configs)*repeats*count*16)
            trial=checkpoint/f"{mode}-{w}-{b}-{rep}.json" if checkpoint else None
            if trial and trial.exists():
                out=json.loads(trial.read_text())
            else:
                out=launch(paths,mode,w,b,update,True)
                if trial:
                    from .runner import atomic
                    atomic(trial,out)
            if any("error" in r for r in out["rows"]):
                raise ValueError("Incomplete video coverage: "+next(r["error"] for r in out["rows"] if "error" in r))
            matrix=np.array([r["scores"] for r in out["rows"]])
            if reference is None: reference=matrix
            err=float(np.max(np.abs(matrix-reference)))
            if not np.allclose(matrix,reference,rtol=1e-4,atol=1e-5):
                raise ValueError(f"Sequential consistency check failed (max error {err:g})")
            out["max_abs_error"]=err
            group.append(out)
        times=[g["seconds"] for g in group]
        if not runs:
            baseline=mean(times)
            fraction=min(1,sum(r["extraction"]+r["preprocessing"] for r in group[0]["rows"])/times[0])
        metrics=statistics(times,baseline,None if mode=="CUDA GPU" else w,fraction)
        auc,roc=evaluate(group[0]["rows"],[r["label"]=="fake" for r in chosen])
        runs.append(dict(mode=mode,workers=w,batch=b,throughput=count/mean(times),auroc=auc,roc=roc,
                         **metrics,trials=group))
    import psutil
    cpu_file=Path("/proc/cpuinfo")
    cpu_name=next((line.split(":",1)[1].strip() for line in cpu_file.read_text().splitlines()
                   if line.startswith("model name")),platform.processor()) if cpu_file.exists() else platform.processor()
    hardware=dict(processor=cpu_name,physical_cores=psutil.cpu_count(logical=False),
                  logical_cpus=psutil.cpu_count(),ram_bytes=psutil.virtual_memory().total)
    if "CUDA GPU" in modes:
        import torch
        hardware["gpu"]=torch.cuda.get_device_name()
        hardware["cuda_runtime"]=torch.version.cuda
    for run in runs:
        for trial in run["trials"]:
            trial["stage_seconds"]={stage:sum(row[stage] for row in trial["rows"])
                                    for stage in ["extraction","preprocessing","inference"]}
            trial["communication_seconds"]=sum(a["receive_seconds"] for a in trial["activity"])
            trial["worker_utilization"]={
                str(rank):sum(a["busy"] for a in trial["activity"] if a["worker"]==rank)/trial["seconds"]
                for rank in sorted({a["worker"] for a in trial["activity"]})}
    return dict(schema=1,hardware=hardware,conditions=dict(warmup="one unscored forward pass",dtype="float32",
                threads=int(os.environ.get("DEEPTRACE_THREADS","3")),rtol=1e-4,atol=1e-5),model_revision=REV,dataset_revision=DF_REV,platform=platform.platform(),
                cpu=platform.processor(),versions={k:version(k) for k in ["torch","opencv-python-headless","mpi4py","transformers"]},
                selection=[r["video_path"] for r in chosen],parallel_fraction=fraction,runs=runs)
