import csv
import os
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def figures(doc,folder):
    folder=Path(folder)
    runs=doc["runs"]
    fields=["mode","workers","batch","seconds","sd","throughput","speedup","efficiency","amdahl","auroc"]
    with (folder/"summary.csv").open("w") as f:
        writer=csv.DictWriter(f,fields,extrasaction="ignore")
        writer.writeheader();writer.writerows(runs)
    def plot(name,y,items):
        if not items:return
        fig,ax=plt.subplots(figsize=(7,3.8),layout="constrained")
        labels=[r["mode"]+(" B"+str(r["batch"]) if r["mode"]=="CUDA GPU" else " ×"+str(r["workers"])) for r in items]
        ax.bar(labels,[r[y] for r in items],color="#367963",yerr=[r["sd"] for r in items] if y=="seconds" else None)
        if y=="speedup" and name=="CPU scaling":
            ax.plot(labels,[r["amdahl"] for r in items],"o--",label="Amdahl estimate");ax.legend()
        ax.set_ylabel(name);ax.set_title(f"DF26 · {len(doc['selection'])} videos · {len(items[0]['trials'])} repetitions")
        ax.tick_params(axis="x",labelrotation=25)
        fig.savefig(folder/(name.replace(" ","-")+".png"),dpi=180);plt.close(fig)
    for label,key in [("Runtime (s)","seconds"),("Throughput (videos per second)","throughput"),("Speedup","speedup"),("Parallel efficiency","efficiency")]:
        plot(label,key,[r for r in runs if r[key] is not None])
    plot("CPU scaling","speedup",[r for r in runs if r["mode"]=="Multiprocessing"])
    plot("MPI scheduling","seconds",[r for r in runs if r["mode"].startswith("MPI")])
    plot("GPU batch size","seconds",[r for r in runs if r["mode"]=="CUDA GPU"])
    fig,ax=plt.subplots(figsize=(4,4),layout="constrained")
    coords=runs[0]["roc"]
    ax.step(*zip(*coords),where="post",label=f"AUROC {runs[0]['auroc']:.3f}")
    ax.plot([0,1],[0,1],"--",color="gray");ax.set(xlabel="False-positive rate",ylabel="True-positive rate",title=f"DF26 · {len(doc['selection'])} videos");ax.legend()
    fig.savefig(folder/"ROC.png",dpi=180);plt.close(fig)
