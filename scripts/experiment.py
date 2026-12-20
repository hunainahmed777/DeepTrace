"""Run reproducible experiments; atomically retain each completed configuration."""
import argparse
import json
from pathlib import Path
from backend.bench import benchmark
from backend.settings import ROOT
from backend.store import save

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--subset",type=int,choices=[2,10,20,50,200],default=20)
    p.add_argument("--mode",choices=["Sequential","Multiprocessing","MPI Static","MPI Dynamic","CUDA GPU","cpu-suite"],default="cpu-suite")
    p.add_argument("--workers",type=int,nargs="+",choices=[1,2,4,6,12],default=[1,2,4,6,12])
    p.add_argument("--batches",type=int,nargs="+",choices=[1,8,16,32],default=[1,8,16,32])
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--output",type=Path,default=ROOT/"artifacts"/"benchmark.json")
    args=p.parse_args()
    if args.repeats<3:p.error("Final benchmarks require three or more repetitions")
    modes=["Multiprocessing","MPI Static","MPI Dynamic"] if args.mode=="cpu-suite" else [args.mode]
    last=None
    def progress(stage,i,n):
        nonlocal last
        if (stage,i)!=last:print(stage,i,n,flush=True)
        last=stage,i
    result=benchmark(modes,args.workers,args.batches,args.subset,args.repeats,progress,ROOT/"data"/"benchmark-checkpoints")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=args.output.with_suffix(".partial")
    tmp.write_text(json.dumps(result,indent=2))
    tmp.replace(args.output)
    save("benchmark",dict(result,name="DF26 benchmark",mode=args.mode))
    from scripts.figures import figures
    figures(result,args.output.parent)
if __name__=="__main__":main()
