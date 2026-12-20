import csv
import io
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, UploadFile, Request
from fastapi.responses import FileResponse,Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from . import dataset,store
from .settings import ROOT,DATA,MODEL,MODES,REV,DF_REV
from .frames import inspect_video

guard=threading.Lock()
active=None
def terminate():
    if active and active[1].poll() is None:
        try: os.killpg(active[1].pid,signal.SIGTERM)
        except ProcessLookupError: pass
@asynccontextmanager
async def lifespan(app):
    yield
    with guard: terminate()
app=FastAPI(title="DeepTrace",lifespan=lifespan)

@app.middleware("http")
async def local_writes(req:Request,call_next):
    if req.method not in ("GET","HEAD","OPTIONS") and req.headers.get("origin"):
        from urllib.parse import urlsplit
        if urlsplit(req.headers["origin"]).netloc!=req.headers.get("host"):
            return Response(status_code=403)
    return await call_next(req)

@app.get("/api/status")
def status():
    import importlib.util
    cuda=False
    if shutil.which("nvidia-smi") and importlib.util.find_spec("torch"):
        import torch
        cuda=torch.cuda.is_available()
    return dict(model=MODEL.exists(),cuda=cuda,mpi=bool(shutil.which("mpiexec") or (Path(sys.executable).parent/"mpiexec").exists()),
                dataset=len(dataset.manifest()),modes=MODES)

def get(key,kind=None):
    try: k,obj=store.get(key)
    except KeyError: raise HTTPException(404,"Record unavailable")
    if kind and k!=kind: raise HTTPException(404,"Record unavailable")
    return obj

@app.post("/api/videos")
def upload(file:UploadFile):
    name=Path((file.filename or "").replace(chr(92),"/")).name
    suffix=Path(name).suffix.lower()
    if suffix not in {".mp4",".webm",".avi",".mov",".mkv",".m4v"} or len(name)>220:
        raise HTTPException(400,"Choose a supported video file")
    folder=DATA/"uploads"; folder.mkdir(parents=True,exist_ok=True)
    path=folder/(uuid.uuid4().hex+suffix)
    try:
        with path.open("xb") as dst:
            while chunk:=file.file.read(1024*1024):
                if dst.tell()+len(chunk)>512*1024**2: raise HTTPException(413,"Maximum video size is 512 MB")
                dst.write(chunk)
        n,fps=inspect_video(path)
        id=store.save("video",dict(path=str(path),name=name,duration=n/fps))
        return dict(id=id,name=name,duration=n/fps)
    except Exception as exc:
        path.unlink(missing_ok=True)
        if isinstance(exc,ValueError): raise HTTPException(422,str(exc))
        raise

@app.get("/api/videos/{key}")
def video(key:str):
    obj=get(key,"video")
    return FileResponse(obj["path"])

class Config(BaseModel):
    videos:list[str]=Field(default_factory=list,max_length=200)
    mode:str="Sequential"
    workers:int=1
    batch:int=1
    repeats:int=Field(3,ge=3,le=20)
    subset:int=Field(200,ge=2,le=200)

@app.post("/api/jobs/{kind}")
def start(kind:str,cfg:Config):
    global active
    if kind not in ("analysis","benchmark","validate","prepare"): raise HTTPException(400,"Unknown task")
    if cfg.mode not in MODES or cfg.workers not in [1,2,4,6,12] or cfg.batch not in [1,8,16,32] or cfg.subset%2:
        raise HTTPException(400,"Invalid configuration")
    if kind=="analysis":
        if not cfg.videos: raise HTTPException(400,"Select a video")
        for key in cfg.videos: get(key,"video")
    if kind in ("analysis","benchmark") and cfg.mode=="CUDA GPU" and not status()["cuda"]: raise HTTPException(400,"CUDA unavailable")
    if kind in ("benchmark","validate") and not dataset.manifest(): raise HTTPException(409,"Prepare DF26 first")
    with guard:
        if active and active[1].poll() is None: raise HTTPException(409,"Another job is running")
        key=uuid.uuid4().hex
        path=DATA/"jobs"/key
        path.mkdir(parents=True)
        (path/"request.json").write_text(json.dumps(dict(kind=kind,config=cfg.model_dump(),started=time.time())))
        with (path/"job.log").open("w") as log:
            proc=subprocess.Popen([sys.executable,"-m","backend.tasks",str(path)],cwd=ROOT,start_new_session=True,stdout=log,stderr=log)
        active=(key,proc)
    return dict(id=key)

@app.get("/api/jobs/status/{key}")
def job(key:str):
    if len(key)!=32 or not all(c in "0123456789abcdef" for c in key): raise HTTPException(404)
    path=DATA/"jobs"/key
    if not path.is_dir(): raise HTTPException(404)
    def read(name,default):
        p=path/(name+".json")
        return json.loads(p.read_text()) if p.exists() else default
    state=read("status",dict(stage="Starting",done=0,total=0))
    end=read("result",{})
    if not end and (not active or active[0]!=key or active[1].poll() is not None):
        end={"error":"Job interrupted"}
    return dict(**state,**end,elapsed=time.time()-read("request",{})["started"])

@app.delete("/api/jobs/{key}")
def cancel(key:str):
    with guard:
        if active and active[0]==key: terminate()
    return {"cancelled":key}

@app.get("/api/dataset")
def listing():
    return [dict(index=i,name=Path(r["video_path"]).name,label=r["label"],source=r["generator_display_name"] or r["scenario"],path=r["video_path"]) for i,r in enumerate(dataset.manifest())]

@app.get("/api/dataset/{index}/video")
def dataset_video(index:int):
    rows=dataset.manifest()
    if not 0<=index<len(rows): raise HTTPException(404)
    return FileResponse(dataset.local(rows[index]))

@app.get("/api/results")
def results(): return store.history()

@app.get("/api/results/{key}")
def result(key:str):
    kind,obj=store.get(key) if any(r["id"]==key for r in store.history()) else (None,None)
    if not kind: raise HTTPException(404)
    return obj

@app.get("/api/results/{key}/export/{fmt}")
def export(key:str,fmt:str):
    obj=result(key)
    if fmt=="json": data=json.dumps(obj,indent=2); mime="application/json"
    elif fmt=="csv":
        handle=io.StringIO(); w=csv.writer(handle)
        if "runs" in obj:
            cols=["mode","workers","batch","seconds","sd","throughput","speedup","efficiency","auroc","amdahl"]
            w.writerow(cols);w.writerows([[r[c] for c in cols] for r in obj["runs"]])
        else:
            w.writerow(["frame","seconds","score"]);w.writerows(zip(obj.get("indices",[]),obj.get("timestamps",[]),obj["scores"]))
        data=handle.getvalue();mime="text/csv"
    elif fmt=="docx":
        from docx import Document
        doc=Document(); doc.add_heading("DeepTrace analysis report",0)
        doc.add_paragraph(obj.get("name","DF26 benchmark"))
        for k in ("mode","score","runtime","error","parallel_fraction"):
            if k in obj: doc.add_paragraph(f"{k.replace('_',' ').title()}   {obj[k]}")
        for r in obj.get("runs",[]): doc.add_paragraph(f"{r['mode']}   {r['seconds']:.3f} seconds   AUROC {r['auroc']}")
        for t,s in zip(obj.get("timestamps",[]),obj.get("scores",[])): doc.add_paragraph(f"{t:.3f} s    {s:.6f}")
        buf=io.BytesIO();doc.save(buf);data=buf.getvalue();mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else: raise HTTPException(400,"Unknown format")
    return Response(data,media_type=mime,headers={"Content-Disposition":f'attachment; filename="DeepTrace-{key}.{fmt}"'})

@app.post("/api/import")
def import_benchmark(file:UploadFile):
    from .bench import statistics
    try:
        raw=file.file.read(32_000_001)
        if len(raw)>32_000_000: raise ValueError()
        obj=json.loads(raw)
        assert obj["schema"]==1 and obj["model_revision"]==REV and obj["dataset_revision"]==DF_REV
        assert len(obj["selection"])>=2 and obj["runs"][0]["mode"]=="Sequential"
        for run in obj["runs"]:
            assert run["mode"] in MODES and len(run["trials"])>=3
            assert all(math.isfinite(run[k]) for k in ("seconds","sd","speedup","throughput","auroc"))
            assert all(len(t["rows"])==len(obj["selection"]) for t in run["trials"])
            for t in run["trials"]:
                assert all(len(r["scores"])==16 and all(0<=s<=1 for s in r["scores"]) for r in t["rows"])
            assert isinstance(run["roc"],list)
        key=store.save("benchmark",dict(obj,name="Imported DF26 benchmark",mode="Imported"))
    except (KeyError,ValueError,TypeError,AssertionError,IndexError):
        raise HTTPException(422,"Invalid DeepTrace benchmark export")
    return dict(id=key)

if (ROOT/"frontend/dist").exists():
    app.mount("/",StaticFiles(directory=ROOT/"frontend/dist",html=True),name="workspace")
