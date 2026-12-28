"""Validate the public identity in standalone products, downloaded media and launchers."""
from pathlib import Path
import json
import re
import zipfile
import xml.etree.ElementTree as ET


def read(p):
    return Path(p).read_text(encoding="utf-8")


brand = "BYOBOTS"
tagline = "Build Your Own Bots"
master = read("brand/BYOBOTS.svg")
ET.fromstring(master)
assert brand in master and tagline in master
assert "brand/BYOBOTS.svg" in read("README.md")
for path in ("README.md", "images/README.md", "docs/BYOBOTS.md", "botchain/README.md"):
    assert not re.search(r"(?i)s?sotabots", read(path)), path
for name in ("Derby", "FoxyBot", "Riff-Deck"):
    root = Path(name)
    profile = json.loads(read(root / "product.json"))
    assert (profile["brand"], profile["tagline"]) == (brand, tagline)
    assert (root / "README.md").read_text(encoding="utf-8").find(tagline) >= 0
    assert ET.parse(root / "package.xml").findtext("name") == "byobots"
    console = read(root / "Console.html")
    assert f"<title>{name} · BYOBOTS™ | {tagline}</title>" in console
    signature = read(root / "web/wordmark.svg").strip()
    ET.fromstring(signature)
    assert signature in console and "@@WORDMARK@@" not in console
    assert "BYOBOTS" in read(root / "hardware/Radio/Radio.kicad_sch")
    assert "BYOBOTS" in read(root / "hardware/Radio/Radio.kicad_pcb")
    assert "bin/linux/byobots" in read(root / "run.sh")
    assert "byobots_ros" in read(root / "ros.sh")
    assert r"bin\windows\BYOBOTS.exe" in read(root / "Start.cmd")
    assert "/byobots/axes" in read(root / "docs/Build.md")
    assert "byobots/axes" in read(root / "src/ros.cpp")
    print(name, "identity and launch paths verified")
with zipfile.ZipFile("packages/hosts-r4.zip") as z:
    assert set(z.namelist()) == {"bin/linux/byobots", "bin/linux/byobots-pgp", "bin/ros/byobots_ros",
                                "bin/windows/BYOBOTS.exe"}
    for filename in z.namelist():
        app = z.read(filename)
        assert b"BYOBOTS" in app and b"SOTABOTS" not in app
