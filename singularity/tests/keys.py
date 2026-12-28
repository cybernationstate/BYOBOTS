"""Key lifecycle on a local PTY. Uses ephemeral keys and passphrases."""
import os, pty, secrets, select, subprocess, sys, tempfile
from pathlib import Path

exe = str(Path(sys.argv[1]).resolve())


def call(*args, data=b"", ok=True):
    proc = subprocess.run([exe, *args], input=data, capture_output=True, timeout=15)
    assert (proc.returncode == 0) == ok, args[0]
    return proc.stdout


def interactive(*args, replies, ok=True):
    pid, fd = pty.fork()
    if pid == 0:
        os.execv(exe, [exe, *map(str, args)])
    result = b""
    try:
        for secret in replies:
            prompt = b""
            while not prompt.endswith(b": "):
                assert select.select([fd], [], [], 10)[0], "prompt timeout"
                prompt += os.read(fd, 1024)
            os.write(fd, secret + b"\n")
        while select.select([fd], [], [], 12)[0]:
            try:
                chunk = os.read(fd, 32768)
            except OSError:
                break
            if not chunk:
                break
            result += chunk
    finally:
        os.close(fd)
        assert (os.waitpid(pid, 0)[1] == 0) == ok, args[0]
    assert all(s not in result for s in replies)
    return result.replace(b"\r\n", b"\n")


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    a, b, c = [base / x for x in ("a", "b", "restored")]
    pub_a, pub_b, sig, backup = [base / x for x in ("a.asc", "b.asc", "sig.asc", "offline.sgbackup")]
    pub_a.write_bytes(call("init", a))
    pub_b.write_bytes(call("init", b))
    assert (a / "station.skey").stat().st_mode & 0o777 == 0o600
    assert a.stat().st_mode & 0o777 == 0o700
    assert b"signature 30  encryption 35" in call("inspect", pub_a)
    call("init", a, ok=False)
    def same_owner(block):
        check = base / "again.asc"
        check.write_bytes(block.strip() + b"\n")
        assert call("inspect", check) == call("inspect", pub_a)
    same_owner(call("public", a))
    msg = os.urandom(4000)
    sig.write_bytes(call("sign", a, data=msg))
    call("verify", pub_a, sig, data=msg)
    call("verify", pub_a, sig, data=msg + b"!", ok=False)
    envelope = call("seal", a, pub_b, data=msg)
    assert call("open", b, pub_a, data=envelope) == msg
    pw = secrets.token_urlsafe(24).encode()
    interactive("backup", a, backup, replies=[pw, pw])
    assert backup.read_bytes().startswith(b"BCV1")
    assert backup.stat().st_mode & 0o777 == 0o600
    call("restore", a, backup, ok=False)
    interactive("restore", c, backup, replies=[pw + b"!"], ok=False)
    assert not (c / "station.skey").exists()
    interactive("restore", c, backup, replies=[pw])
    same_owner(interactive("public", c, replies=[pw]))
    interactive("protect", a, replies=[pw, pw])
    same_owner(interactive("public", a, replies=[pw]))
print("OpenPGP permissions, detached signatures, encrypted backup and recovery passed")
