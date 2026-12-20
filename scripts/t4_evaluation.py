"""One full GPU evaluation before any optional repeated timing experiment."""
import csv
import json
from pathlib import Path
from backend.bench import launch,evaluate
from backend.dataset import manifest,local
from backend.settings import REV,DF_REV

def main():
    import torch
    from sklearn.metrics import roc_curve
    if not torch.cuda.is_available() or "T4" not in torch.cuda.get_device_name():
        raise SystemExit("The final evaluation requires an NVIDIA T4")
    rows=manifest()
    if len(rows)!=200:raise ValueError("Prepare the pinned 200-video selection first")
    result=launch([local(r) for r in rows],"CUDA GPU",1,16,
                  lambda stage,i,n:print(stage,i,n,flush=True),True)
    complete=[]
    for ground,scored in zip(rows,result["rows"]):
        scored["video_path"]=ground["video_path"];scored["label"]=ground["label"]
        if "score" in scored:complete.append(scored)
    auc,roc=evaluate(complete,[r["label"]=="fake" for r in complete]) if complete else (None,[])
    out=dict(kind="evaluation",schema=1,model_revision=REV,dataset_revision=DF_REV,
             device=torch.cuda.get_device_name(),mode="CUDA GPU",batch=16,expected=200,
             completed=len(complete),auroc=auc,roc=roc,seconds=result["seconds"],rows=result["rows"])
    folder=Path("artifacts/t4-evaluation");folder.mkdir(parents=True,exist_ok=True)
    (folder/"evaluation.json").write_text(json.dumps(out,indent=2))
    with (folder/"videos.csv").open("w") as f:
        writer=csv.writer(f);writer.writerow(["video","ground_truth","mean_score","error"])
        for r in out["rows"]:writer.writerow([r["video_path"],r["label"],r.get("score"),r.get("error")])
    print("Scored",len(complete),"of 200 videos; video-level AUROC",auc)
if __name__=="__main__":main()
