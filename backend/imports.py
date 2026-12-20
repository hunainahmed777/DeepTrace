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
