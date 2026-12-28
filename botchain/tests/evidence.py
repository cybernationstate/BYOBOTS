"""Emit a reproducible, allowlisted report. Never traverse private robot state."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
module = root / "botchain"
build = Path(sys.argv[1]).resolve()


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def line(*cmd):
    return subprocess.check_output(cmd, text=True).splitlines()[0]


def passed(path):
    tests = ET.parse(path).findall(".//testcase")
    names = []
    for result in tests:
        if result.get("status") != "run" or any(
            result.find(e) is not None for e in ("failure", "error", "skipped")
        ):
            raise RuntimeError("CTest evidence is incomplete")
        name = result.get("name")
        if not re.fullmatch(
            "botchain_(consensus|quorum)|motion_[0-3]|station_pgp|station_frames|ros_topic_loop|ground_articulation",
            name,
        ):
            raise RuntimeError("Unexpected test name")
        names.append(name)
    if not {"botchain_consensus", "botchain_quorum"}.issubset(names):
        raise RuntimeError("Missing test suites")
    return names


files = [
    module / name
    for name in [
        "CMakeLists.txt",
        "build.cmake",
        "run.sh",
        "mobile.html",
        "wallet_page.hpp.in",
    ]
]
files += list((module / "src").glob("*.hpp")) + [module / "src/node.cpp"]
files += list((module / "tests").glob("*.cpp")) + list((module / "tests").glob("*.py"))
station = root / "singularity"
files += [p for p in station.rglob("*") if p.is_file() and p.suffix in {
    ".cpp", ".hpp", ".html", ".in", ".cmake", ".b64", ".py", ".sh"
}]
for product in ["Derby", "FoxyBot", "Riff-Deck"]:
    files.extend(
        root / product / name
        for name in [
            "src/field.hpp",
            "src/skills.cpp",
            "src/server.cpp",
            "src/main.cpp",
            "src/ros.cpp",
            "src/runtime.hpp",
            "src/common.hpp",
            "src/core.hpp",
            "CMakeLists.txt",
            "vendor/httplib/httplib.h",
            "vendor/nlohmann/json.hpp",
        ]
    )
commit = os.getenv("GITHUB_SHA", "")
report = {
    "project": "BotChain / BotCoin",
    "independent_certification": "not assessed",
    "source_commit": commit if re.fullmatch("[a-f0-9]{40}", commit) else None,
    "toolchain": {
        "compiler": line("g++", "--version"),
        "cmake": line("cmake", "--version"),
        "openssl_cli": line("openssl", "version"),
    },
    "sha256": {str(f.relative_to(root)): digest(f) for f in sorted(files)},
    "build_sha256": {
        name: digest(build / name)
        for name in ["botchaind", "byobots", "byobots-pgp", "station_frames_test", "station_pgp_test", "botchain_test", "botchain_fleet"]
    },
    "ctest_passed": passed(build / "tests.xml"),
    "scope": "Local build evidence only. Consult the corresponding CI run for multi-robot and transport results.",
}
print(json.dumps(report, indent=2, sort_keys=True))
