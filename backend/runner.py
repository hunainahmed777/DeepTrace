"""Isolated process entry point; MPI launches the same module on all ranks."""
import json
import os
import sys
import threading
from pathlib import Path
from time import perf_counter
import psutil
from .pipeline import execute

def atomic(path, data):
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(data,allow_nan=False))
    tmp.replace(path)

def run(config, work):
    mpi = config["mode"].startswith("MPI")
    if mpi:
        from mpi4py import MPI
        from .mpi import serve
        if MPI.COMM_WORLD.rank:
            serve()
            return
    def progress(stage, done, total):
        atomic(work/"progress.json",dict(stage=stage,done=done,total=total))
    proc = psutil.Process()
    measurements = []
    end = threading.Event()
    def monitor():
        while not end.wait(.2):
            rss = cpu = 0
            for p in [proc,*proc.children(recursive=True)]:
                try:
                    rss += p.memory_info().rss
                    t = p.cpu_times()
                    cpu += t.user+t.system
                except psutil.NoSuchProcess: pass
            measurements.append((perf_counter(),rss,cpu))
    if config.get("warmup"):
        import numpy as np
        import torch
        from .model import score
        torch.set_num_threads(int(os.getenv("DEEPTRACE_THREADS","3")))
        score(np.zeros((1,224,224,3),dtype=np.uint8),"cuda" if config["mode"]=="CUDA GPU" else "cpu")
    t=threading.Thread(target=monitor,daemon=True)
    t.start()
    try:
        out=execute(config["paths"],config["mode"],config["workers"],config["batch"],progress)
    finally:
        end.set()
        t.join()
    out["rss_bytes"]=max((x[1] for x in measurements),default=None)
    out["cpu_percent"]=None
    if len(measurements)>1:
        out["cpu_percent"]=100*sum(max(0,b[2]-a[2]) for a,b in zip(measurements,measurements[1:]))/(measurements[-1][0]-measurements[0][0])
    atomic(work/"output.json",out)

if __name__=="__main__":
    work=Path(sys.argv[1])
    try: run(json.loads((work/"config.json").read_text()),work)
    except Exception as exc:
        atomic(work/"error.json",{"message":str(exc) if isinstance(exc,ValueError) else "Inference failed. Inspect the local run log."})
        raise
