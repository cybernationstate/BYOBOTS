"""Local-only integration test. Uses disposable wallet state and a temporary peer CA."""

from contextlib import ExitStack
import json
from pathlib import Path
import secrets
import socket
import subprocess as sp
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
PRODUCTS = ("Pip", "Kabosu-P1G", "Riff-Deck")
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def stop(proc):
    proc.terminate()
    try:
        proc.wait(5)
    except sp.TimeoutExpired:
        proc.kill()
        proc.wait()


def certs(base):
    def run(*args):
        sp.run(
            ["openssl", *args],
            cwd=base,
            check=True,
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
        )

    run(
        "req",
        "-x509",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:P-256",
        "-nodes",
        "-days",
        "1",
        "-subj",
        "/CN=Temporary Test CA",
        "-keyout",
        "ca.key",
        "-out",
        "ca.pem",
    )
    (base / "usage").write_text(
        "subjectAltName=IP:127.0.0.1\nextendedKeyUsage=clientAuth,serverAuth\n"
    )
    for profile in PRODUCTS:
        run(
            "req",
            "-newkey",
            "ec",
            "-pkeyopt",
            "ec_paramgen_curve:P-256",
            "-nodes",
            "-subj",
            "/CN=" + profile,
            "-keyout",
            profile + ".key",
            "-out",
            profile + ".csr",
        )
        run(
            "x509",
            "-req",
            "-in",
            profile + ".csr",
            "-CA",
            "ca.pem",
            "-CAkey",
            "ca.key",
            "-CAcreateserial",
            "-days",
            "1",
            "-extfile",
            "usage",
            "-out",
            profile + ".pem",
        )


class Host:
    def __init__(self, stack, exe, base, product, extra=()):
        self.dir = base / product
        self.pilot = secrets.token_hex(12)
        self.pw = secrets.token_hex(16)
        self.proc = sp.Popen(
            [
                str(Path(exe).resolve()),
                "--root",
                str(ROOT / product),
                "--port",
                str(port()),
                "--wallet-dir",
                str(self.dir),
                *map(str, extra),
            ],
            stdout=sp.PIPE,
            text=True,
        )
        stack.callback(stop, self.proc)
        assert "SOTABOTS" in self.proc.stdout.readline(), product
        self.origin, self.key = self.proc.stdout.readline().strip().split("/#")
        self.code = (self.dir / "owner.code").read_text().strip()
        self.auth = {}

    def call(self, action, fail=0, pilot=None, origin=None, **kwargs):
        headers = {
            "Content-Type": "application/json",
            "Origin": origin or self.origin,
            "Authorization": "Bearer " + self.key,
            "X-Pilot": pilot or self.pilot,
        }
        body = json.dumps(dict(self.auth, action=action, **kwargs)).encode()
        try:
            with HTTP.open(
                urllib.request.Request(self.origin + "/wallet", body, headers),
                timeout=20,
            ) as r:
                assert not fail
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != fail:
                raise RuntimeError((action, e.code, e.read()[:160])) from e

    def enroll(self):
        self.call("pair", owner=self.code, origin="https://other.invalid", fail=403)
        self.call("pair", owner="invalid", fail=400)
        r = self.call("pair", owner=self.code)
        self.auth = dict(robot=r["robot"], session=r["session"])
        self.call("status", pilot="different", fail=400)
        self.call("status", robot="different", fail=400)
        if not r["enrolled"]:
            r = self.call("create", passphrase=self.pw)
        return r

    def send(self, to, amount, policy="m"):
        r = self.call("review", policy=policy, to=to, amount=amount)
        args = dict(review=r["review"], passphrase=self.pw)
        out = self.call("confirm", **args)
        self.call("confirm", fail=400, **args)
        assert len(out["txid"]) == 64
        return out


def until(fn, limit):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        if fn():
            return
        time.sleep(0.5)
    raise RuntimeError("peer convergence timed out")


def run(paths):
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        base = Path(tmp)
        certs(base)
        p = port()

        def host(i):
            name = PRODUCTS[i]
            flags = [
                "--peer-port",
                p,
                "--peer-ca",
                base / "ca.pem",
                "--peer-cert",
                base / (name + ".pem"),
                "--peer-key",
                base / (name + ".key"),
            ]
            if i:
                flags += [
                    "--wallet-join",
                    base / "Pip/network.bin",
                    "--peer-host",
                    "127.0.0.1",
                ]
            return Host(stack, paths[i], base, name, flags)

        a = host(0)
        x = a.enroll()
        b = host(1)
        y = b.enroll()
        c = host(2)
        z = c.enroll()
        assert len({r["robot"] for r in [x, y, z]}) == 3
        assert x["chain"] == y["chain"] == z["chain"]
        assert x["balance"] == "1000.00000000" and y["balance"] == "0.00000000"
        # The peer port must reject classical-only key exchange and absent client certificates.
        for group, auth in [("X25519", True), ("X25519MLKEM768", False)]:
            cmd = [
                "openssl",
                "s_client",
                "-connect",
                "127.0.0.1:" + str(p),
                "-tls1_3",
                "-groups",
                group,
                "-quiet",
                "-CAfile",
                str(base / "ca.pem"),
            ]
            if auth:
                cmd.extend(
                    ["-cert", str(base / "Pip.pem"), "-key", str(base / "Pip.key")]
                )
            res = sp.run(
                cmd, input=b"GET / HTTP/1.0\r\n\r\n", capture_output=True, timeout=8
            )
            assert res.returncode != 0 and b"HTTP/1." not in res.stdout
        a.call("review", policy="m", to="Dinvalid", amount="2", fail=400)
        receipt = a.send(y["reserve"], "2")
        assert receipt["txid"] != receipt["wtxid"]
        print(
            "Paired all profiles, checked TLS rejection, reserved the first payment",
            flush=True,
        )
        until(lambda: b.call("status")["backupBalance"] == "2.00000000", 80)
        b.send(z["address"], "1.25", "s")
        until(lambda: a.call("status")["pending"] == 1, 10)
        print("Received ML-DSA-44 payment and relayed a reserve payment", flush=True)
        until(lambda: c.call("status")["balance"] == "1.25000000", 80)
        until(lambda: b.call("status")["height"] == 2, 10)
        assert len({r.call("status")["tip"] for r in [a, b, c]}) == 1
        assert b.call("status")["backupBalance"] == "0.74999000"
        old = c.code
        old_pw = c.pw
        stop(c.proc)
        c = host(2)
        c.pw = old_pw
        c.call("pair", owner=old, fail=400)
        assert c.enroll()["balance"] == "1.25000000"
        c.call("lock")
        c.call("status", fail=400)
        print(
            "All three tips agree after two blocks. Recovery, key rotation and lock passed."
        )


if __name__ == "__main__":
    assert len(sys.argv) == 4, "swarm.py PIP_EXEC KABOSU_EXEC RIFF_EXEC"
    run(sys.argv[1:])
