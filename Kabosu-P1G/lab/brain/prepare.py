"""Prepare the five measured donor assets and XTiny outside the source tree."""
import argparse
from pathlib import Path
import zipfile
import hashlib
import subprocess
import tempfile

UB="https://huggingface.co/facebook/universal-brain-xtiny/resolve/8730d15302be0622e2bd12c3c2ffb52c26cddf1f/"
ASSETS={
 "xtiny/config.json":("4216eee2d228796e5fb1a997e6bd32ad3995369b46a2864a93559e411a5667fb",UB+"config.json"),
 "xtiny/model.safetensors":("57b0999d1c163b94de88ecc70562335cf16bbb06eb00045925e2d22d3e54a304",UB+"model.safetensors"),
 "donors/g1_moves.onnx":("d8b841f7dfe8d22ae8193ac2f1f3435cfa66d17e52977dcbbee3cd55039ed426",
 "https://huggingface.co/datasets/exptech/g1-moves/resolve/9ed267dcd6d1938e31eb4068dfead483b76f817c/dance/B_DadDance/policy/B_DadDance_policy.onnx"),
 "donors/sonic_k1.onnx":("5166065099985c0de4fe791a489e7177d3a8574f7aaa3c5dce086d0013c30781",
 "https://huggingface.co/Kyry10/sonic-k1/resolve/2464d19a531e9de2937477790552a415ff6c09bb/onnx/policy_g1.onnx"),
 "donors/microduck.onnx":("d93a33878e028c79deadf3f50fef4602a6b601acb700f81b5a4c0a06cc6c1b75",
 "microduck-main/duck-control/models/pickup_detector.onnx"),
 "donors/g1_deploy.onnx":("51151b2caa62204f3769b5cdc9fee3ef967e5af128fb655c442c8d2fb3446854",
 "G1_deploy-main/pretrain/dance_model_170000.onnx"),
 "donors/codance.npz":("38871030175aec8666fb7505ef4ed1f85df59f1cd1a900c48736f237cf439936",
 "codance-main/data/reference_motion_edits_g1_g1_waltz/20260224_001_robot.npz")}

def verify(p,sha):
    with p.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha:
            raise ValueError("Unexpected digest for "+p.name)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("dest",type=Path)
    p.add_argument("--archives",type=Path)
    p.add_argument("--download",action="store_true",help="Fetch public models for noncommercial research")
    a=p.parse_args()
    for name,(sha,src) in ASSETS.items():
        out=a.dest/name
        out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        if not out.exists():
            with tempfile.TemporaryDirectory(dir=out.parent) as d:
                tmp=Path(d)/"input"
                if src.startswith("https://"):
                    if not a.download:
                        p.error("Review licenses and enable --download or provide "+name)
                    subprocess.run(["curl","-fsSL","--proto","=https","--max-time","600","--retry","2",
                                    src,"-o",str(tmp)],check=True)
                else:
                    if not a.archives:
                        p.error("Set --archives to the supplied ZIP directory")
                    with zipfile.ZipFile(a.archives/(src.split("/")[0]+".zip")) as z:
                        tmp.write_bytes(z.read(src))
                verify(tmp,sha)
                out.hardlink_to(tmp)
        verify(out,sha)
        print("OK",name,sha)
if __name__=="__main__":
    main()
