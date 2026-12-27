"""In-memory RF-03 null modem and loopback KISS modem pair. No RF hardware."""

from swarm import run, sys, socket
import os
import pty
import tty
import select
import threading


class Bridge:
    lost = duplicated = lose_next = False
    data_frames = 0
    clean = True

    def __init__(self, stack):
        self.stop = threading.Event()
        self.inputs = [b"", b""]
        self.setup(stack)
        self.worker = threading.Thread(target=self.connect, daemon=True)
        self.worker.start()
        stack.callback(self.shutdown)

    def shutdown(self):
        self.stop.set()
        self.worker.join(2)

    def pump(self, fds):
        while not self.stop.is_set():
            for fd in select.select(fds, [], [], 0.05)[0]:
                data = os.read(fd, 8192)
                if not data:
                    return
                i = fds.index(fd)
                self.inputs[i] += data
                while self.delimiter in self.inputs[i]:
                    chunk, self.inputs[i] = self.inputs[i].split(self.delimiter, 1)
                    if not chunk:
                        continue
                    frame, packet = self.unpack(chunk)
                    if not packet.startswith(b"BC1") or len(packet) > 204:
                        self.clean = False
                        continue
                    if any(
                        token in packet
                        for token in [
                            b"botc1-",
                            b"BCT1",
                            b"BCB1",
                            b"BotChain/1/",
                            b"passphrase",
                        ]
                    ):
                        self.clean = False
                    if packet[3:4] == b"D":
                        self.data_frames += 1
                        if self.lose_next and i == 1:
                            self.lose_next = False
                            self.lost = True
                            continue
                        if self.lost and not self.duplicated:
                            self.duplicated = True
                            frame = frame + frame
                    while frame:
                        frame = frame[os.write(fds[1 - i], frame) :]


class UART(Bridge):
    label = "RF-03"
    delimiter = b"\n"

    def setup(self, stack):
        self.masters = []
        self.ports = []
        for _ in range(2):
            m, s = pty.openpty()
            tty.setraw(s)
            stack.callback(os.close, s)
            stack.callback(os.close, m)
            self.masters.append(m)
            self.ports.append(os.ttyname(s))

    def connect(self):
        self.pump(self.masters)

    def unpack(self, chunk):
        assert chunk.startswith(b"BX1|") and b"+" not in chunk
        return chunk + b"\n", bytes.fromhex(chunk[4:].decode())

    def options(self, i):
        return [
            "--modem",
            self.ports[i],
            "--bot-radio",
            "uart",
            "--allow-data-radio",
            "yes",
        ]


class KISS(Bridge):
    label = "DigiPi KISS"
    delimiter = b"\xc0"

    def setup(self, stack):
        self.listeners = []
        for _ in range(2):
            sock = stack.enter_context(socket.socket())
            sock.bind(("127.0.0.1", 0))
            sock.listen(1)
            sock.settimeout(12)
            self.listeners.append(sock)

    def connect(self):
        with (
            self.listeners[0].accept()[0] as first,
            self.listeners[1].accept()[0] as second,
        ):
            self.pump([first.fileno(), second.fileno()])

    def unpack(self, chunk):
        raw = chunk.replace(b"\xdb\xdc", b"\xc0").replace(b"\xdb\xdd", b"\xdb")
        assert raw[0] == 0 and raw[15:17] == b"\x03\xf0"
        assert (raw[7] & 1) == 0 and raw[14] & 1
        return b"\xc0" + chunk + b"\xc0", raw[17:]

    def options(self, i):
        labels = ["BOT01", "BOT02-2"]
        return [
            "--bot-radio",
            "kiss",
            "--kiss-port",
            self.listeners[i].getsockname()[1],
            "--kiss-from",
            labels[i],
            "--kiss-to",
            labels[1 - i],
            "--allow-data-radio",
            "yes",
        ]


if __name__ == "__main__":
    assert len(sys.argv) == 5
    run(sys.argv[2:], {"uart": UART, "kiss": KISS}[sys.argv[1]])
