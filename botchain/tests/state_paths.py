"""Exercise upgrade paths in a temporary checkout without accessing a real wallet."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile

launcher = Path(__file__).resolve().parents[1] / "run.sh"


def stub(file, body):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("#!/bin/sh\nset -eu\n" + body + "\n")
    file.chmod(0o700)


def scenario(product, existing, conflict=False):
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        data = Path(tmp) / "private data"
        script = project / "botchain/run.sh"
        script.parent.mkdir(parents=True)
        (project / product).mkdir()
        shutil.copyfile(launcher, script)
        stub(project / "cmake", 'echo build >> "$XDG_DATA_HOME/log"')
        stub(project / "build" / ("botchain-" + product) / "byobots",
             'test "$1" = --root && test "$3" = --wallet-dir && echo "$4"')
        data.mkdir()
        marker = "unchanged"
        for path in existing:
            (data / path).mkdir(mode=0o700, parents=True)
            (data / path / "marker").write_text(marker)
        env = dict(PATH=str(project) + os.pathsep + os.defpath,
                   XDG_DATA_HOME=str(data), BC_INSTANCE="demo")
        run = subprocess.run(["sh", str(script), product], env=env,
                             cwd=project, capture_output=True, text=True)
        fresh = f"byobots/botchain/{product}-demo"
        if conflict:
            assert run.returncode == 2 and "Two state" in run.stderr, run
            assert not (data / "log").exists()
        else:
            expected = data / (existing[0] if existing else fresh)
            assert run.returncode == 0 and run.stdout.splitlines()[-1] == str(expected), run
            assert (expected.stat().st_mode & 0o777) == 0o700
        if existing and fresh not in existing:
            assert not (data / fresh).exists()
        assert all((data / x / "marker").read_text() == marker for x in existing)


if __name__ == "__main__":
    for product, old in (("Derby", "Pip"), ("FoxyBot", "Kabosu-P1G"), ("Riff-Deck", None)):
        scenario(product, [])
        names = [product, old] if old else [product]
        paths = [f"{root}/botchain/{name}-demo"
                 for root in ("byobots", "ssotabots") for name in names]
        for i, first in enumerate(paths):
            scenario(product, [first])
            for second in paths[i + 1:]:
                scenario(product, [first, second], conflict=True)
        print(product, "fresh, existing and ambiguous state checks passed")
