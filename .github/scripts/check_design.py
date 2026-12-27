"""Verify the actual packaged console against the model and motion sources."""

import base64
import csv
import gzip
import json
from pathlib import Path


def check(directory, index):
    p = Path(directory)
    meta = json.loads((p / "product.json").read_text())
    page = (p / "Console.html").read_text()
    data, mesh = page.split("const cfg=", 1)[1].split(",blob='", 1)
    cfg = json.loads(data)
    assert meta["name"] == cfg["theme"][0] == directory
    assert meta["profile"] == cfg["type"] == index
    assert base64.b64decode(cfg["core"]) == (p / "web/core.wasm").read_bytes()
    for key in ("deck", "axes"):
        assert (
            cfg[key] == json.loads((p / "assets" / (key + ".json")).read_text())[index]
        )
    assert len(cfg["axes"]) == (28, 32, 16)[index]
    assert len(cfg["deck"]) == (28, 65, 13)[index]
    with (p / "docs/Maneuvers.csv").open() as f:
        assert [row["id"] for row in csv.DictReader(f)] == list(cfg["deck"])
    if index == 2:
        return
    for field, stem in (
        ("badge", "CyberNation"),
        ("setting", meta["scene"]),
        ("sheet", "Character"),
    ):
        url = cfg[field]
        assert url.startswith("data:image/jpeg;base64,")
        assert (
            base64.b64decode(url.split(",")[1])
            == (p / "design" / (stem + ".jpg")).read_bytes()
        )
    mechanical = p / "mechanical"
    step = (mechanical / (directory + ".step")).read_bytes()
    assert step.startswith(b"ISO-10303-21;") and step.rstrip().endswith(
        b"END-ISO-10303-21;"
    )
    assert cfg["rig"] == json.loads((mechanical / "joints.json").read_text())
    raw = base64.b64decode(mesh.split("'", 1)[0])
    assert raw == (mechanical / "mesh.gz").read_bytes()
    assert len(gzip.decompress(raw)) == sum(
        6 * row[3] + 2 * row[4] for row in cfg["index"]
    )
    with (mechanical / "parts.csv").open() as f:
        assert cfg["index"] == [
            [r["part"], r["hex"], r["joint"], int(r["vertices"]), int(r["indices"])]
            for r in csv.DictReader(f)
        ]
    part = {r[0]: r[2] for r in cfg["index"]}
    assert "Badge_Face" in part and "RTX3060" in part
    dimensions = json.loads((p / "verification/step.json").read_text())
    assert dimensions["valid"] and dimensions["solids"] == len(part)
    if index == 0:
        assert dimensions["xyz_mm"][2] == meta["height_mm"] == 1000
        assert dimensions["height_in"] >= 36
        assert {n for n in part if n.startswith("Wheel_")} == {
            f"Wheel_{axle}_{side}"
            for axle in ("LF", "RF", "LB", "RB")
            for side in ("in", "out")
        }
        assert {"rink-step", "slalom", "toe-jam"} <= cfg["deck"].keys()
    else:
        assert {n for n in part if n.startswith("Paw_")} == {
            "Paw_FL",
            "Paw_FR",
            "Paw_BL",
            "Paw_BR",
        }
        assert {part[n] for n in part if n.startswith("Tip_tail")} == {
            f"tail{i}" for i in range(9)
        }
        assert meta["species"] == "Ailurus fulgens" and meta["tails"] == 9
        assert {"fan-wave", "fan-bloom"} <= cfg["deck"].keys()
    print(directory, dimensions["xyz_mm"], "mm,", len(part), "parts verified")


for i, name in enumerate(("Derby", "FoxyBot", "Riff-Deck")):
    check(name, i)
