import json
import sys
from pathlib import Path
from . import dataset, store
from .bench import launch,benchmark
from .runner import atomic

def work(request,progress):
    kind=request["kind"]
    cfg=request["config"]
    if kind=="prepare": return dataset.prepare(progress)
    if kind=="validate": return dataset.validate(progress)
    if kind=="benchmark":
        result=benchmark([cfg["mode"]],[cfg["workers"]],[cfg["batch"]],cfg["subset"],cfg["repeats"],progress)
        return [store.save("benchmark",dict(result,name="DF26 benchmark",mode=cfg["mode"]))]
    videos=[store.get(i)[1] for i in cfg["videos"]]
    result=launch([v["path"] for v in videos],cfg["mode"],cfg["workers"],cfg["batch"],progress)
    keys=[]
    for row,v,key in zip(result["rows"],videos,cfg["videos"]):
        keys.append(store.save("analysis",dict(row,name=v["name"],video=key,mode=cfg["mode"],
                       duration=v["duration"],workers=result["workers"],batch=result["batch"],job_seconds=result["seconds"])))
    return keys

if __name__=="__main__":
    path=Path(sys.argv[1])
    def progress(stage,done,total): atomic(path/"status.json",dict(stage=stage,done=done,total=total))
    try:
        result=work(json.loads((path/"request.json").read_text()),progress)
        atomic(path/"result.json",dict(result=result))
    except Exception as exc:
        atomic(path/"result.json",dict(error=str(exc) if isinstance(exc,(ValueError,FileNotFoundError)) else "Task failed. See the local job log."))
        raise
