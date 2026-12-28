"""Check local image downloads and browser decoding. Run from the repository root."""
import contextlib
import errno
import http.server
import json
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

root = Path.cwd()
images = sorted(str(p.relative_to(root).as_posix()) for p in root.rglob("*")
                if p.suffix.lower() in (".jpg", ".png") and ".git" not in p.parts
                and "build" not in p.parts)
if not images:
    raise RuntimeError("No images found")
# R3 historical snapshots remain decodable. Only current art goes in the download.
current = [path for path in images if "archive" not in Path(path).parts]
# Keep the robot, launch and reference downloads small enough to fetch separately.
# Require a complete partition. A duplicate, omission or stale member is an error.
volumes = {
    "BYOBOTS-Images.zip": [p for p in current if not p.startswith("docs/launch/")],
    "BYOBOTS-Launch.zip": [p for p in current if p.startswith("docs/launch/art/")],
    "BYOBOTS-References-A.zip": [f"docs/launch/refs/{i:02}.jpg" for i in range(1, 13)],
    "BYOBOTS-References-B.zip": [f"docs/launch/refs/{i:02}.jpg" for i in range(13, 25)],
}
assert sorted(p for group in volumes.values() for p in group) == current
for volume, files in volumes.items():
    with zipfile.ZipFile(root / "images" / volume) as archive:
        assert sorted(archive.namelist()) == files, f"Update {volume}"
        for filename in files:
            assert archive.read(filename) == Path(filename).read_bytes(), filename
for doc in ("README.md", "images/README.md"):
    text = Path(doc).read_text(encoding="utf8")
    for url in re.findall(r'\]\(([^)]+\.(?:jpg|png|zip))\)', text):
        if url.startswith("https://github.com/"):
            continue
        rel = url.split("/main/", 1)[-1]
        assert (root / rel).is_file(), url

results = queue.Queue()
page = b"""<!doctype html><meta charset=utf-8><script>
(async () => {
  const failures = [];
  for (const path of await (await fetch('/files')).json()) {
    const image = new Image();
    image.src = '/' + path;
    try {
      await image.decode();
      if (!(image.naturalWidth && image.naturalHeight)) throw Error('empty');
    } catch (e) {failures.push([path, String(e)])}
  }
  await fetch('/done', {method: 'POST', body: JSON.stringify(failures)});
})();
</script>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/":
            data, mime = page, "text/html"
        elif self.path == "/files":
            data, mime = json.dumps(images).encode(), "application/json"
        elif self.path[1:] in images:
            data = Path(self.path[1:]).read_bytes()
            mime = "image/png" if self.path.endswith(".png") else "image/jpeg"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/done":
            return self.send_error(404)
        results.put(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(204)
        self.end_headers()


@contextlib.contextmanager
def browser_profile():
    profile = tempfile.mkdtemp(prefix="byobots-images-")
    try:
        yield profile
    finally:
        # A browser helper can finish a profile write after the parent exits.
        # Retry only a racing removal. Never suppress a persistent cleanup error.
        for attempt in range(8):
            try:
                shutil.rmtree(profile)
                break
            except OSError as error:
                if error.errno == errno.ENOENT and not Path(profile).exists():
                    break
                if error.errno not in (errno.ENOTEMPTY, errno.ENOENT) or attempt == 7:
                    raise
                time.sleep(min(0.05 * 2**attempt, 0.5))


with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for browser in sys.argv[1:] or ["google-chrome", "firefox"]:
        with browser_profile() as profile:
            args = (["--headless", "--no-remote", "--profile", profile] if "firefox" in browser
                    else ["--headless", "--disable-gpu", "--user-data-dir=" + profile])
            proc = subprocess.Popen([browser, *args, f"http://127.0.0.1:{server.server_port}/"])
            try:
                failures = results.get(timeout=90)
                if failures:
                    raise RuntimeError(f"{browser} failed to decode {failures}")
                print(f"{browser} decoded all {len(images)} images", flush=True)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
    server.shutdown()
