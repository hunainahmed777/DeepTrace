"""Audit DF26 face coverage before starting the multi-day CPU timing matrix.

Only failed detections are recorded. No frames or face crops are written.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from backend.dataset import manifest,local
from backend.frames import sample
from backend.settings import ROOT

def check(row):
    try:
        sample(local(row))
        return None
    except ValueError as error:
        return {"video":row["video_path"],"error":str(error)}

def main():
    rows=manifest()
    if len(rows)!=200:raise ValueError("Prepare the full DF26 subset first")
    issues=[]
    done=0
    with ProcessPoolExecutor(2) as pool:
        for issue in pool.map(check,rows):
            done+=1
            if issue:issues.append(issue)
            print(f"{done}/200 checked, {len(issues)} incomplete clips",flush=True)
    out=dict(checked=len(rows),complete=len(rows)-len(issues),incomplete=issues)
    (ROOT/"artifacts"/"face-coverage.json").write_text(json.dumps(out,indent=2))
if __name__=="__main__":main()
