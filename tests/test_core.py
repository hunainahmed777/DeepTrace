import csv
import io
import json
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from backend import api,dataset,frames,store
from backend.bench import evaluate,statistics
from backend.settings import ROOT

@pytest.fixture
def fixture_video(tmp_path):
    path=tmp_path/"short.avi"
    writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*"MJPG"),5,(64,48))
    for i in range(3):writer.write(np.full((48,64,3),i*40,np.uint8))
    writer.release()
    return path

def test_selection():
    rows=[dict(video_path=f"{label}/{access}/{i}",label=label,generator_access=access)
          for i in range(115) for label,access in [("real","n/a"),("fake","open"),("fake","closed")]]
    a=dataset.select(rows)
    assert a==dataset.select(reversed(rows))
    assert sum(r["label"]=="real" for r in a)==100 and len(a)==200
    assert all(r["generator_access"]!="closed" for r in a)

def test_path_boundary():
    with pytest.raises(ValueError):dataset.local({"video_path":"../../outside"})

def test_short_video(fixture_video):
    out=frames.sample(fixture_video,False)
    assert len(out["timestamps"])==16
    assert sorted(set(out["indices"]))==[0,1,2]
    assert out["timestamps"][-1]==pytest.approx(.4)

def test_corruption(tmp_path):
    p=tmp_path/"bad.mp4";p.write_bytes(b"invalid")
    with pytest.raises(ValueError):frames.sample(p)

def test_preprocessing(monkeypatch):
    class Face:
        def detect(self,img):
            return np.array([[1,1,55,60,.9]]),np.array([[[20,22],[40,22],[30,32],[22,44],[38,44]]])
    monkeypatch.setattr(frames,"detector",lambda:Face())
    result=frames.preprocess(np.full((64,64,3),(0,0,255),np.uint8))
    assert result.shape==(224,224,3) and result[112,112].tolist()==[255,0,0]

def test_aggregation(monkeypatch):
    from backend import pipeline,model
    monkeypatch.setattr(model,"load",lambda d:None)
    monkeypatch.setattr(pipeline,"score",lambda x,d:[float(v[0,0,0])/16 for v in x])
    batch=np.arange(16,dtype=np.uint8).reshape(16,1,1,1)
    stream=[(0,dict(images=batch,preprocessing=1,extraction=2))]
    result=pipeline.consume(stream,["fixture"],8,"cpu",lambda *x:None)[0]
    assert result["score"]==pytest.approx(7.5/16) and len(result["scores"])==16

def test_pool_order(tmp_path):
    from backend.pipeline import stream_cpu
    result=list(stream_cpu([str(tmp_path/"missing.avi")]*3,2))
    assert [i for i,row in result if "error" in row]==[0,1,2]

@pytest.mark.parametrize("mode",["MPI Static","MPI Dynamic"])
def test_mpi_transport(mode):
    script=Path(__file__).with_name("mpi_fixture.py")
    cmd=[str(Path(sys.executable).parent/"mpiexec"),"-n","3",sys.executable,str(script),mode]
    import os
    proc=subprocess.run(cmd,capture_output=True,text=True,timeout=60,env=dict(os.environ,PYTHONPATH=str(ROOT)))
    assert proc.returncode==0,proc.stderr

def test_metrics():
    m=statistics([2,3,4],6,2,.5)
    assert m["speedup"]==2 and m["efficiency"]==1 and m["sd"]==1
    assert m["amdahl"]==pytest.approx(4/3)
    assert statistics([1,1,1],1,None,.5)["efficiency"] is None
    assert evaluate([{"score":.1},{"score":.9}],[0,1])[0]==1

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(api,"DATA",tmp_path)
    monkeypatch.setattr(store,"DATA",tmp_path)
    return TestClient(api.app)

def test_upload_and_reopen(client,fixture_video):
    r=client.post("/api/videos",files={"file":("../clip.avi",fixture_video.read_bytes(),"video/avi")})
    assert r.status_code==200
    v=r.json();assert v["name"]=="clip.avi"
    assert client.get("/api/videos/"+v["id"]).content==fixture_video.read_bytes()
    assert store.get(v["id"])[1]["duration"]==pytest.approx(.6)
    assert client.get("/api/results/"+v["id"]).status_code==404

def test_errors(client):
    assert client.post("/api/videos",files={"file":("bad.mp4",b"bad")}).status_code==422
    assert client.post("/api/jobs/analysis",json={}).status_code==400
    assert client.post("/api/jobs/analysis",json={},headers={"Origin":"https://example.org"}).status_code==403
    assert client.get("/api/status").json()["cuda"] in [True,False]
    assert client.post("/api/import",files={"file":("invalid.json",b"{}")}).status_code==422

def test_exports(client):
    key=store.save("analysis",dict(name="fixture",mode="Sequential",indices=[0],scores=[.25],timestamps=[0],score=.25,runtime=1))
    assert client.get("/api/results").json()[0]["id"]==key
    for fmt in ["json","csv","docx"]:
        r=client.get("/api/results/"+key+"/export/"+fmt);assert r.status_code==200
        assert "attachment" in r.headers["content-disposition"]
    assert client.get("/api/results/"+key+"/export/csv").text.splitlines()[1]=="0,0,0.25"

def test_prepared_manifest():
    rows=dataset.manifest()
    if not rows:pytest.skip("DF26 credentials and local data required")
    assert len(rows)==200 and len(set(r["video_path"] for r in rows))==200
    assert all(dataset.local(r).stat().st_size==int(r["file_size_bytes"]) for r in rows)

def test_benchmark_import(client):
    from backend.settings import REV,DF_REV
    trial={"mode":"Sequential","seconds":2,"activity":[],"rows":[dict(scores=[x]*16,score=x) for x in (.1,.9)]}
    run=dict(mode="Sequential",workers=1,batch=1,seconds=2,sd=0,speedup=1,throughput=1,auroc=1,roc=[[0,0],[0,1],[1,1]],efficiency=1,amdahl=1,trials=[trial]*3)
    report=dict(schema=1,model_revision=REV,dataset_revision=DF_REV,selection=["real/a.mp4","fake/b.mp4"],runs=[run],parallel_fraction=.2)
    assert client.post("/api/import",files={"file":("fixture.json",json.dumps(report))}).status_code==200
    run["seconds"]=8
    assert client.post("/api/import",files={"file":("fixture.json",json.dumps(report))}).status_code==422
