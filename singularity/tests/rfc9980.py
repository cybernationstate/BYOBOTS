"""Optional offline check using the RFC's public Appendix A.3 examples."""
from hashlib import sha256
from pathlib import Path
import base64
import re
import subprocess
import sys
import tempfile

digests = {
    "PUBLIC KEY BLOCK": "4880dead81e043038df20e961ab74a7c61f14245371d6a229c1888be79813764",
    "SIGNATURE": "af8689111ee427d9f78e5bca17d1d2227ae8787071adf8b1ded66e36a6058c0c",
    "MESSAGE": "dc75363621276ad6f50f16faea3f4d33da8400d4253c5bdd8dacab5d4354a976",
}
doc = Path(sys.argv[2]).read_text(encoding="utf-8")
with tempfile.TemporaryDirectory() as tmp:
    args = [sys.argv[1]]
    for label, digest in digests.items():
        start, end = ("-----" + tag + " PGP " + label + "-----" for tag in ("BEGIN", "END"))
        for match in re.finditer(start + r"([\sA-Za-z0-9+/=]+?)" + end, doc):
            raw = "".join(match.group(1).split())
            if not raw:
                continue
            base64.b64decode(raw, validate=True)
            arm = start + "\n\n" + "\n".join(raw[i:i+64] for i in range(0, len(raw), 64)) + "\n" + end + "\n"
            if sha256(arm.encode()).hexdigest() == digest:
                path = Path(tmp) / (label + ".asc")
                path.write_text(arm)
                args.append(path)
                break
        else:
            raise SystemExit("Missing expected A.3 " + label)
    subprocess.run(args, check=True)
