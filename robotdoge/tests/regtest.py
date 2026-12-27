"""Exercise the optional stock Core path on an isolated loopback regtest wallet."""

from swarm import ExitStack, Host, Path, port, sp, stop, sys, tempfile, until


def run(exe, bindir):
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        base = Path(tmp)
        rpc = port()
        host = Host(stack, exe, base, "Pip", ["--core-port", rpc])
        host.enroll()
        core = host.dir / "core"
        core.mkdir(mode=0o700)
        common = ["-regtest", "-datadir=" + str(core), "-rpcport=" + str(rpc)]
        proc = sp.Popen(
            [
                str(bindir / "dogecoind"),
                *common,
                "-server=1",
                "-listen=0",
                "-dnsseed=0",
                "-connect=0",
                "-discover=0",
                "-rpcbind=127.0.0.1",
                "-printtoconsole=0",
            ],
            stdout=sp.DEVNULL,
        )
        stack.callback(stop, proc)

        def cli(*args):
            return sp.check_output(
                [str(bindir / "dogecoin-cli"), *common, *args], timeout=30, text=True
            ).strip()

        until(lambda: (core / "regtest/.cookie").is_file(), 15)
        cli("-rpcwait", "generate", "105")
        data = host.call("regtest")
        assert data["balance"] > 0 and data["blocks"] == 105
        recipient = cli("getnewaddress")
        host.call("review", policy="m", to=recipient, amount="2", fail=400)
        host.call(
            "review",
            policy="core",
            to=host.call("status")["address"],
            amount="2",
            fail=400,
        )
        transfer = host.send(recipient, "2.5", "core")
        cli("generate", "1")
        import json

        assert json.loads(cli("gettransaction", transfer["txid"]))["confirmations"] == 1
        assert host.call("status")["balance"] == "1000.00000000"
        cli("stop")
        assert proc.wait(timeout=10) == 0
        print(
            "Regtest confirmed one Core transfer, no PQ balance change, both mixed networks rejected."
        )


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]).resolve())
