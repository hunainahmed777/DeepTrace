"""Combine matching pilot configurations without counting a reused baseline twice."""
import json
from pathlib import Path
from backend.settings import ROOT
from backend.store import save
from .figures import figures

def main():
    files=sorted((ROOT/"artifacts").glob("pilot-*/benchmark.json"))
    reports=[json.loads(p.read_text()) for p in files]
    if not reports:raise ValueError("No pilot reports available")
    master=next((r for r in reports if "hardware" in r),reports[0]).copy()
    baseline=master["runs"][0]
    runs={}
    for report in reports:
        for k in ["selection","model_revision","dataset_revision","platform","versions"]:
            if report[k]!=master[k]:raise ValueError("Pilot protocol mismatch")
        if [t["seconds"] for t in report["runs"][0]["trials"]]!=[t["seconds"] for t in baseline["trials"]]:
            raise ValueError("Pilot baselines differ")
        for run in report["runs"]:runs[(run["mode"],run["workers"],run["batch"])]=run
    master["runs"]=[runs[key] for key in sorted(runs,key=lambda x:(x[0]!="Sequential",x))]
    folder=ROOT/"artifacts/local-pilot";folder.mkdir(exist_ok=True)
    (folder/"benchmark.json").write_text(json.dumps(master,indent=2))
    figures(master,folder)
    save("benchmark",dict(master,name="DF26 · local CPU comparison",mode="CPU comparison"))
if __name__=="__main__":main()
