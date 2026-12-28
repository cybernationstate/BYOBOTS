"""Offline check using the RFC's public examples. No secret keys needed."""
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

    # Verify all other public certificates and detached signatures with
    # the same command-line program included in the Linux release.
    cli = Path(sys.argv[1]).resolve().parent / "byobots-pgp"
    pairs = [
        ("371a9962671e78ef38f928b897492de9e394a76adef210609dc712b125f0a7a4",
         "87fdd846d6181dc7ee83c667d486c5dce21d1d7ae26a1b8875fc5765855c170d"),
        ("71de4b90e92d5bd53d76cc0ed42805ffcc8bdc0d4277e2e526d85876b26cc8c4",
         "0a69dc22d1ea99d5256db11d14101a5ccdc10f43f95cf7ffc45b4bfa9e7a7a81"),
        ("dd5d13b9161fa70bd77c23bf3717b34ce8a91603d880cde31d4e8104e0934fcb",
         "d4c08e2bd5547b2d3256d24be52e3442cd0c0656fad36001a851ebd750547631"),
        ("b06cd29d8ab9f0695e308ff8eb14fe0b38c47c96c96031ca200720cd03467d6a",
         "7b0e2311548c09ffb89e445d8d996e554847f20e26f879950feb49c6795d9c2a"),
    ]
    expected = {digest for pair in pairs for digest in pair}
    files = {}
    for label in ("PUBLIC KEY BLOCK", "SIGNATURE"):
        start, end = ("-----" + tag + " PGP " + label + "-----" for tag in ("BEGIN", "END"))
        for match in re.finditer(start + r"([\sA-Za-z0-9+/=]+?)" + end, doc):
            raw = "".join(match.group(1).split())
            arm = start + "\n\n" + "\n".join(raw[i:i+64] for i in range(0, len(raw), 64)) + "\n" + end + "\n"
            digest = sha256(arm.encode()).hexdigest()
            if digest in expected:
                files[digest] = Path(tmp) / (digest + ".asc")
                files[digest].write_text(arm)
    for n, (cert, signature) in enumerate(pairs, 4):
        if cert not in files or signature not in files:
            raise SystemExit(f"Missing expected A.{n} public vectors")
        result = subprocess.run([cli, "verify", files[cert], files[signature]],
                                input=b"Testing\n", capture_output=True)
        if result.returncode:
            raise SystemExit(f"Failed A.{n} signature test")
        print(f"RFC 9980 A.{n} certificate and detached signature OK")
