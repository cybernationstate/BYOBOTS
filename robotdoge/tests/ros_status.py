"""Run from a sourced ROS 2 environment with rclpy. No robot or network services required."""

import os
import time
import rclpy
from std_msgs.msg import String
from swarm import Path, ROOT, port, stop, sys, tempfile, sp, json


def check(exe, product):
    received = []
    node = rclpy.create_node("test_wallet_liveness")
    node.create_subscription(
        String,
        "sota/robotdoge/status",
        lambda msg: received.append(json.loads(msg.data)),
        1,
    )
    try:
        with tempfile.TemporaryDirectory() as d:
            proc = sp.Popen(
                [
                    str(Path(exe).resolve()),
                    "--console",
                    "--port",
                    str(port()),
                    "--wallet-dir",
                    d,
                ],
                cwd=ROOT / product,
                stdout=sp.DEVNULL,
            )
            try:
                timeout = time.monotonic() + 15
                while time.monotonic() < timeout and not received:
                    assert proc.poll() is None, "ROS console exited early"
                    rclpy.spin_once(node, timeout_sec=0.2)
                assert received and received[-1] == {
                    "network": "robotdoge-test",
                    "height": 0,
                    "pending": 0,
                    "healthy": True,
                }, received
                print(product, "read-only status topic verified")
            finally:
                stop(proc)
            assert proc.returncode == 0, "console did not shut down cleanly"
    finally:
        node.destroy_node()


if __name__ == "__main__":
    os.environ.setdefault("ROS_AUTOMATIC_DISCOVERY_RANGE", "LOCALHOST")
    rclpy.init(args=[])
    try:
        check(sys.argv[1], sys.argv[2])
    finally:
        rclpy.shutdown()
