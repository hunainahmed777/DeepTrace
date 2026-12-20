"""Validate portable benchmark results before admitting them to local history."""
import math
from statistics import mean,stdev
from .settings import REV,DF_REV,MODES

def checked(condition):
    if not condition: raise ValueError("Invalid DeepTrace benchmark export")

def finite(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)

def validate_report(obj):
    checked(isinstance(obj,dict) and obj.get("schema")==1)
    checked(obj.get("model_revision")==REV and obj.get("dataset_revision")==DF_REV)
    selected=obj["selection"]
    checked(isinstance(selected,list) and 2<=len(selected)<=200 and len(set(selected))==len(selected))
    checked(all(isinstance(p,str) and p.startswith(("real/","fake/")) for p in selected))
    checked(finite(obj["parallel_fraction"]) and 0<=obj["parallel_fraction"]<=1)
    runs=obj["runs"]
    checked(isinstance(runs,list) and runs and runs[0]["mode"]=="Sequential")
    for run in runs:
        checked(run["mode"] in MODES and run["workers"] in (1,2,4,6,12) and run["batch"] in (1,8,16,32))
        checked(3<=len(run["trials"])<=20)
        for key in ("seconds","sd","speedup","throughput","auroc"):
            checked(finite(run[key]) and run[key]>=0)
        checked(run["seconds"]>0 and 0<=run["auroc"]<=1)
        checked(all(run[k] is None or finite(run[k]) for k in ("efficiency","amdahl")))
        checked(isinstance(run["roc"],list) and all(len(x)==2 and all(finite(v) and 0<=v<=1 for v in x) for x in run["roc"]))
        times=[]
        for trial in run["trials"]:
            checked(trial["mode"]==run["mode"] and finite(trial["seconds"]) and trial["seconds"]>0)
            times.append(trial["seconds"])
            checked(isinstance(trial["activity"],list) and len(trial["rows"])==len(selected))
            for row in trial["rows"]:
                values=row["scores"]
                checked(len(values)==16 and all(finite(s) and 0<=s<=1 for s in values))
                checked(math.isclose(mean(values),row["score"],abs_tol=1e-7))
        checked(math.isclose(mean(times),run["seconds"]) and math.isclose(stdev(times),run["sd"],abs_tol=1e-10))
    return obj

def validate_evaluation(obj):
    from .bench import evaluate
    from .dataset import manifest
    from statistics import mean
    checked(obj["schema"]==1 and obj["kind"]=="evaluation" and obj["model_revision"]==REV and obj["dataset_revision"]==DF_REV)
    checked(obj["expected"]==200 and obj["mode"]=="CUDA GPU" and "T4" in obj["device"] and obj["batch"] in (1,8,16,32))
    checked(finite(obj["seconds"]) and obj["seconds"]>0)
    rows=obj["rows"]
    checked(len(rows)==200 and len({r["video_path"] for r in rows})==200)
    checked(sum(r["label"]=="real" for r in rows)==100 and sum(r["label"]=="fake" for r in rows)==100)
    local=manifest()
    if local:checked([(r["video_path"],r["label"]) for r in rows]==[(r["video_path"],r["label"]) for r in local])
    complete=[]
    for row in rows:
        if "error" in row:
            checked(isinstance(row["error"],str) and "score" not in row)
            continue
        scores=row["scores"]
        checked(len(scores)==len(row["timestamps"])==16 and all(finite(s) and 0<=s<=1 for s in scores))
        checked(math.isclose(mean(scores),row["score"],abs_tol=1e-7))
        complete.append(row)
    checked(len(complete)==obj["completed"])
    auc,roc=evaluate(complete,[r["label"]=="fake" for r in complete]) if complete else (None,[])
    checked(obj["auroc"]==auc or (auc is not None and finite(obj["auroc"]) and math.isclose(obj["auroc"],auc)))
    obj["roc"]=roc
    return obj
