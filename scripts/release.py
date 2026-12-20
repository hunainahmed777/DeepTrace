"""Record the verified private Git revision and add its receipt to the clean submission."""
import hashlib
import json
import re
import subprocess
import zipfile
from .submission import ROOT,package

def command(*args):
    return subprocess.check_output(args,cwd=ROOT,text=True).strip()

def main():
    repo=json.loads(command("gh","repo","view","hunainahmed777/DeepTrace","--json","nameWithOwner,visibility,defaultBranchRef,url"))
    if repo["nameWithOwner"]!="hunainahmed777/DeepTrace" or repo["visibility"]!="PRIVATE" or repo["defaultBranchRef"]["name"]!="main":
        raise SystemExit("Repository verification failed")
    head=command("git","rev-parse","HEAD")
    remote=command("git","ls-remote","origin","refs/heads/main").split()[0]
    if head!=remote or command("git","status","--porcelain"):raise SystemExit("Commit and synchronize outstanding work first")
    tracked=command("git","ls-files","-z").split("\0")
    forbidden={"data",".venv","node_modules","models",".aws",".codex",".git",".runtime"}
    pattern=re.compile(rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{30,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----)")
    for name in filter(None,tracked):
        p=ROOT/name
        if set(p.relative_to(ROOT).parts)&forbidden or p.suffix in {".mp4",".avi",".webm",".sqlite",".safetensors",".onnx"}:
            raise SystemExit("Excluded file is tracked: "+name)
        if p.suffix in {".md",".py",".sh",".json",".tsx",".ts",".ipynb"} and pattern.search(p.read_bytes()):
            raise SystemExit("Potential credential found in "+name)
    receipt=dict(repository=repo["url"],visibility=repo["visibility"],branch="main",revision=head,
                 remote_revision=remote,commits=int(command("git","rev-list","--count","HEAD")),
                 clean_worktree=True,tracked_file_check="passed")
    path=ROOT/"artifacts/GIT_RECEIPT.json";path.write_text(json.dumps(receipt,indent=2))
    archive=package()
    with zipfile.ZipFile(archive,"a",zipfile.ZIP_DEFLATED) as out:
        out.write(path,"artifacts/GIT_RECEIPT.json")
    with zipfile.ZipFile(archive) as out:
        assert out.testzip() is None
    print(json.dumps(receipt,indent=2))
    print(archive,archive.stat().st_size,"bytes")
if __name__=="__main__":main()
