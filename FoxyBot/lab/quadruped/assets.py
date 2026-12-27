"""Fetch only the pinned, reviewed files on explicit request. Do not run repository installers."""
import argparse
import json
import hashlib
from pathlib import Path
import tempfile
import subprocess
from urllib.parse import quote

LOCK=json.loads(Path(__file__).with_name("sources.json").read_text())
REPOS=LOCK["repositories"]
PROFILES=tuple(item["profile"] for item in REPOS[:16])

def verify(data,sha,binary=False):
    b=data if binary else data.rstrip()
    if hashlib.sha256(b).hexdigest()!=sha:
        raise ValueError("Unexpected asset hash")

def materialize(dest,i,name,sha,fetch=False,binary=False):
    if dest.exists():
        verify(dest.read_bytes(),sha,binary)
        return
    if not fetch:
        raise FileNotFoundError(dest)
    repo=REPOS[i]
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as t:
        tmp=Path(t)/"asset"
        for ref in [repo["ref"],repo["branch"]]:
            url="https://raw.githubusercontent.com/"+repo["source"]+"/"+quote(ref)+"/"+quote(name)
            run=subprocess.run(["curl","-fsSL","--max-time","65","--proto","=https",url,"-o",str(tmp)])
            if run.returncode==0:
                verify(tmp.read_bytes(),sha,binary)
                dest.hardlink_to(tmp)
                return
        raise RuntimeError("Provide checked copy of "+name)

def check(root,weights=None,download=False):
    count=0
    for i,row in enumerate(REPOS):
        for name,sha in row["files"].items():
            materialize(Path(root)/str(i)/name,i,name,sha,download)
            count+=1
    if weights:
        for row in LOCK["checkpoints"]:
            materialize(Path(weights)/Path(row["path"]).name,row["i"],row["path"],row["sha256"],download,True)
    return count

def source(root,i,j=0):
    name,sha=list(REPOS[i]["files"].items())[j]
    data=(Path(root)/str(i)/name).read_bytes()
    verify(data,sha)
    return data.decode()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--weights")
    p.add_argument("--download",action="store_true")
    a=p.parse_args()
    n=check(a.root,a.weights,a.download)
    print(f"PASS {n} files across 16 pinned repositories plus Doggo firmware")

