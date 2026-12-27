"""Local-only integration test. Uses disposable wallet state and private enrollment cards."""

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

    def send(self, to, amount, policy="m", route="auto"):
        r = self.call("review", policy=policy, to=to, amount=amount, route=route)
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


def provision(base, paths):
    daemon = Path(paths[0]).resolve().with_name("botchaind")
    passwords = []
    cards = []
    for name in PRODUCTS:
        password = secrets.token_hex(22)
        sp.run(
            [daemon, "enroll", name, base / name],
            check=True,
            input=password + "\n",
            text=True,
            stdout=sp.DEVNULL,
        )
        passwords.append(password)
        cards.append(base / name / "robot.card")

    def gen(outfile, files):
        return sp.run([daemon, "genesis", base / outfile, *files], capture_output=True)

    assert gen("duplicate.bin", [cards[0], cards[0]]).returncode != 0
    assert gen("genesis.bin", cards).returncode == 0
    return daemon, passwords


def run(paths, link=None):
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        base = Path(tmp)
        daemon, passwords = provision(base, paths)
        p = port()
        net = base / "genesis.bin"
        flags = [["--network", net] for _ in PRODUCTS]
        for i in range(3):
            if i == 1 and link:
                continue
            flags[i] += ["--peer-port", p]
            if i:
                flags[i] += ["--peer-host", "127.0.0.1"]
        if link:
            pair = link(stack)
            for i in (0, 1):
                flags[i] += pair.options(i)

        def host(i):
            h = Host(stack, paths[i], base, PRODUCTS[i], flags[i])
            h.pw = passwords[i]
            return h

        a = host(0)
        x = a.enroll()
        b = host(1)
        y = b.enroll()
        c = host(2)
        z = c.enroll()
        assert (
            len({r["robot"] for r in (x, y, z)}) == 3
            and x["chain"] == y["chain"] == z["chain"]
        )
        assert (
            x["quorum"] == 2 and x["members"] == 3 and x["balance"] == "1000.00000000"
        )
        assert y["balance"] == z["balance"] == "0.00000000"
        for group in ("X25519", "X25519MLKEM768"):
            res = sp.run(
                [
                    "openssl",
                    "s_client",
                    "-connect",
                    "127.0.0.1:" + str(p),
                    "-tls1_3",
                    "-groups",
                    group,
                    "-quiet",
                ],
                input=b"",
                capture_output=True,
                timeout=9,
            )
            assert res.returncode != 0 and not res.stdout
        until(lambda: b.call("status")["rf" if link else "ip"] >= 1, 32)
        until(lambda: c.call("status")["ip"] >= 1, 12)
        if link:
            assert not b.call("status")["internet"] and b.call("status")["ip"] == 0
        a.call("review", policy="m", to="invalid", amount="2", fail=400)
        import hashlib

        body = "botc1-" + x["chain"][:16] + "-" + "0" * 64
        alien = body + "-" + hashlib.sha256(body.encode()).hexdigest()[:10]
        a.call("review", policy="m", to=alien, amount="2", fail=400)
        receipt = a.send(y["reserve"], "2")
        assert receipt["txid"] != receipt["wtxid"]
        print(
            "Authenticated fleet and rejected a non-member address. Waiting for block 1.",
            flush=True,
        )
        until(lambda: b.call("status")["backupBalance"] == "2.00000000", 90)
        b.call(
            "review",
            policy="s",
            to=z["address"],
            amount="1",
            route="internet" if link else "radio",
            fail=400,
        )
        if link:
            pair.lose_next = True
        b.send(z["address"], "1.25", "s", "radio" if link else "internet")
        until(lambda: a.call("status")["pending"] == 1, 35)
        print("Received the reserve spend. Waiting for block 2.", flush=True)
        until(lambda: c.call("status")["balance"] == "1.25000000", 95)
        until(lambda: b.call("status")["height"] == 2, 35)
        assert len({h.call("status")["tip"] for h in (a, b, c)}) == 1
        assert b.call("status")["backupBalance"] == "0.74999000"
        if link:
            assert pair.lost and pair.duplicated and pair.data_frames > 50
            assert pair.clean, "unexpected plaintext or framing"
            print(
                "Data radio",
                pair.label,
                "recovered a missing packet and ignored duplicates",
                flush=True,
            )
        for h in (a, b, c):
            audit = json.loads(sp.check_output([daemon, "verify", net, h.dir]))
            assert audit["transactions"] == 2 and audit["BotCoin"] == "999.99998000"
        old = c.code
        stop(c.proc)
        c = host(2)
        c.call("pair", owner=old, fail=400)
        assert c.enroll()["balance"] == "1.25000000"
        c.call("lock")
        c.call("status", fail=400)
        print(
            "Three matching tips. Offline replay, restart, owner-code rotation and lock passed.",
            flush=True,
        )


if __name__ == "__main__":
    assert len(sys.argv) == 4
    run(sys.argv[1:])
