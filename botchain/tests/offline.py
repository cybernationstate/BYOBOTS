"""RF-03 only. A mobile payment cannot settle without a headless robot vote."""

import json
from radio import UART
from swarm import (
    Host,
    ExitStack,
    Path,
    PRODUCTS,
    provision,
    sp,
    stop,
    sys,
    tempfile,
    until,
)


def main(paths):
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        base = Path(tmp)
        daemon, passwords = provision(base, paths)
        net = base / "pair.bin"
        sp.run(
            [daemon, "genesis", net, *(base / p / "robot.card" for p in PRODUCTS[:2])],
            check=True,
            stdout=sp.DEVNULL,
        )
        pair = UART(stack)
        lead = Host(
            stack, paths[0], base, PRODUCTS[0], ["--network", net, *pair.options(0)]
        )
        lead.pw = passwords[0]
        first = lead.enroll()
        assert first["quorum"] == 2 and first["ip"] == 0 and not first["internet"]
        target = base / PRODUCTS[1]

        def balances():
            return json.loads(sp.check_output([daemon, "balances", net, target]))

        receiver = balances()[1]["primary"]
        lead.send(receiver, "0.75")
        assert lead.call("status")["pending"] == 1
        proc = sp.Popen(
            [daemon, "run", PRODUCTS[1], target, "--network", net, *pair.options(1)],
            stdout=sp.PIPE,
            text=True,
        )
        stack.callback(stop, proc)
        assert "ready" in proc.stdout.readline()
        until(lambda: lead.call("status")["rf"] == 1, 25)
        until(lambda: lead.call("status")["height"] == 1, 95)
        until(lambda: (target / "block-1.bin").exists(), 35)
        confirmed = balances()
        assert confirmed[1]["primaryConfirmed"] == "0.75000000"
        assert confirmed[0]["primaryConfirmed"] == "999.24999000"
        assert (target / "block-1.bin").read_bytes() == (
            lead.dir / "block-1.bin"
        ).read_bytes()
        assert lead.call("status")["ip"] == 0 and pair.clean
        print(
            "Radio-only block confirmed by a standalone validator with two signatures, including exact change."
        )


if __name__ == "__main__":
    main(sys.argv[1:])
