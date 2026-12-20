"""Prepare only the approved DF26 evaluation selection; credentials stay in the Hub client."""
import csv
import hashlib
import json
import random
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download
from .settings import DATA, DF_REV

MANIFEST = DATA / "df26.json"

def select(rows, seed=231156):
    rng = random.Random(seed)
    rows = sorted(rows, key=lambda r: r["video_path"])
    groups = [[r for r in rows if r["label"] == "real"],
              [r for r in rows if r["label"] == "fake" and r["generator_access"] == "open"]]
    return [row for group in groups for row in rng.sample(group, 100)]

def manifest():
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else []

def local(row):
    path = (DATA / "df26" / row["video_path"]).resolve()
    if not path.is_relative_to(DATA / "df26"):
        raise ValueError("Invalid dataset path")
    return path

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def prepare(progress=lambda *args: None):
    options = dict(repo_id="DF26/DF26", repo_type="dataset", revision=DF_REV,
                   local_dir=DATA / "df26")
    metadata = hf_hub_download(filename="metadata/videos.csv", **options)
    with open(metadata) as src:
        rows = select(csv.DictReader(src))
    paths=[r["video_path"] for r in rows]
    trusted={}
    api=HfApi()
    for start in range(0,len(paths),50):
        for entry in api.get_paths_info("DF26/DF26",paths[start:start+50],repo_type="dataset",revision=DF_REV):
            if entry.lfs: trusted[entry.path]=entry.lfs.sha256
    if set(paths)!=set(trusted):
        raise ValueError("Official file digests unavailable for part of the selection")
    required = sum(int(r["file_size_bytes"]) for r in rows if not local(r).exists())
    if shutil.disk_usage(DATA).free < required + 100_000_000:
        raise ValueError("Insufficient storage for selected DF26 videos")
    def download(row):
        path = Path(hf_hub_download(filename=row["video_path"], **options))
        if path.stat().st_size != int(row["file_size_bytes"]):
            raise ValueError("Dataset file size mismatch")
        expected=trusted[row["video_path"]]
        if digest(path)!=expected:
            path=Path(hf_hub_download(filename=row["video_path"],force_download=True,**options))
            if digest(path)!=expected: raise ValueError("Official DF26 digest mismatch")
        row["sha256"] = expected
        return row
    with ThreadPoolExecutor(4) as pool:
        for i, row in enumerate(pool.map(download, rows), 1):
            progress("Downloading DF26", i, len(rows))
    pending = MANIFEST.with_suffix(".tmp")
    pending.write_text(json.dumps(rows, indent=2))
    pending.replace(MANIFEST)
    return len(rows)

def validate(progress=lambda *args: None):
    from .frames import inspect_video, sample
    rows = manifest()
    if not rows: raise ValueError("Prepare DF26 first")
    for i, row in enumerate(rows, 1):
        path = local(row)
        if not path.exists() or digest(path) != row["sha256"]:
            raise ValueError(f"Integrity check failed for {row['video_path']}")
        sample(path, transform=False)
        progress("Validating videos", i, len(rows))
    return len(rows)

if __name__ == "__main__":
    print(prepare(lambda stage, i, n: print(f"{stage} {i}/{n}", flush=True)))
