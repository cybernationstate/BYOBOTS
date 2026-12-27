"""Check the exported STEP, hierarchy, wheel contacts and individual tail tips."""

from pathlib import Path
import csv
import json
import gzip
import cadquery as cq

root = Path(__file__).resolve().parents[1]
meta = json.loads((root / "product.json").read_text())
m = root / "mechanical"
step = m / (meta["name"] + ".step")
solid = cq.importers.importStep(str(step)).val()
rows = list(csv.DictReader((m / "parts.csv").open()))
solids = solid.Solids()
assert solid.isValid() and len(rows) == len(solids)
box = solid.BoundingBox()
names = [r["part"] for r in rows]
assert len(names) == len(set(names))
assert abs(box.zmin) < 1e-4
groups = json.loads((m / "joints.json").read_text())
known = {"body"}
for key, (pivot, parent) in groups.items():
    assert parent in known and key not in known and len(pivot) == 3
    known.add(key)
assert all(r["joint"] in known for r in rows)
assert len(gzip.decompress((m / "mesh.gz").read_bytes())) == sum(
    6 * int(r["vertices"]) + 2 * int(r["indices"]) for r in rows
)
assert "Badge_Face" in names
# OCCT writes these leaf solids in the same order as parts.csv.
boxes = {k: s.BoundingBox() for k, s in zip(names, solids)}
gpu = boxes["RTX3060"]
assert all(
    abs(a - b) < 1e-4
    for a, b in zip(sorted((gpu.xlen, gpu.ylen, gpu.zlen)), [56, 140, 323])
)
data = dict(
    assembly=step.name,
    solids=len(rows),
    valid=True,
    legs=meta["legs"],
    xyz_mm=[round(x, 2) for x in (box.xlen, box.ylen, box.zlen)],
    scope="Neutral pose and file integrity only. Styling shells overlap. Load, clearance and stability require separate tests.",
)
if meta["profile"] == 0:
    assert abs(box.zlen - meta["height_mm"]) < 0.01 and box.zlen >= 36 * 25.4
    assert {k for k in groups if k.startswith("hip")} == {"hipL", "hipR"}
    for truck in ["LF", "RF", "LB", "RB"]:
        for suffix in ["_in", "_out"]:
            wheel = boxes["Wheel_" + truck + suffix]
            assert abs(wheel.zmin) < 0.01 and abs(wheel.zlen - 68) < 0.01
    assert sum(n.startswith("Wheel_") for n in names) == 8
    data.update(wheels=8, trucks=4, height_in=round(box.zlen / 25.4, 2))
else:
    assert {n[4:] for n in names if n.startswith("Paw_")} == {"FL", "FR", "BL", "BR"}
    assert {n for n in names if n.startswith("Tip_")} == {
        f"Tip_tail{i}" for i in range(9)
    }
    for n in ["FL", "FR", "BL", "BR"]:
        assert groups[n + "k"][1] == n and abs(boxes["Pad_" + n].zmin) < 0.01
    assert all(groups[f"tail{i}"][1] == "tail" for i in range(9))
    data.update(tails=9, paws=4)
print(data)
(root / "verification" / "step.json").write_text(json.dumps(data, indent=2) + "\n")
