"""Exercise a non-local-console bind on loopback only."""
import subprocess
import sys
import tempfile
from pathlib import Path
from links import port, root

with tempfile.TemporaryDirectory() as d:
    cert, key = Path(d)/"test.crt", Path(d)/"test.key"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ed25519", "-nodes",
                    "-keyout", key, "-out", cert, "-subj", "/CN=station.invalid",
                    "-addext", "subjectAltName=IP:127.0.0.2", "-days", "1"], check=True,
                   capture_output=True)
    addr = "127.0.0.2"
    n = str(port())
    host = subprocess.Popen([sys.argv[1], "--root", root/"Derby", "--port", n,
                             "--station-dir", Path(d)/"robot", "--bind", addr,
                             "--key", key, "--cert", cert], stdout=subprocess.PIPE)
    try:
        assert b"BYOBOTS" in host.stdout.readline()
        for group, expected in (("X25519MLKEM768", True), ("X25519", False)):
            r = subprocess.run(["openssl", "s_client", "-brief", "-tls1_3",
                                "-groups", group, "-verify_return_error", "-CAfile", cert,
                                "-verify_ip", addr, "-connect", addr + ":" + n],
                               input=b"", capture_output=True, timeout=10)
            assert (r.returncode == 0) == expected, group
            if expected:
                assert b"TLSv1.3" in r.stderr and b"Verification: OK" in r.stderr
    finally:
        host.terminate()
        host.wait(10)
print("Verified hybrid phone TLS and refusal of a classical-only group")
