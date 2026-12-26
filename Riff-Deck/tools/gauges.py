"""Verify the nominal closed-box cells and driver insertion volumes against the STEP solids."""

from pathlib import Path
import cadquery as q, json

P = Path(__file__).resolve().parents[1]
a = q.importers.importStep(str(P / "mechanical/Riff-Deck.step")).val()
S = [(s, s.BoundingBox()) for s in a.Solids()]


def intersects(g):
    b = g.BoundingBox()
    result = []
    for s, v in S:
        if (
            min(b.xmax, v.xmax) <= max(b.xmin, v.xmin) + 0.0001
            or min(b.ymax, v.ymax) <= max(b.ymin, v.ymin) + 0.0001
            or min(b.zmax, v.zmax) <= max(b.zmin, v.zmin) + 0.0001
        ):
            continue
        if g.intersect(s).Volume() > 0.01:
            result.append([round(i, 2) for i in [v.xlen, v.ylen, v.zlen]])
    return sorted(result)


report = {}
for i in [-1, 1]:
    combined = intersects(
        q.Workplane("XY").box(366, 194, 376).translate((0, i * 103, 380)).val()
    )
    assert combined == [[282, 92, 282]], combined
    report["cell" + str(i)] = combined
    for x in [-261, 261]:
        ls = intersects(q.Solid.makeCylinder(35.9, 42, (x, 212 * i, 501), (0, -i, 0)))
        assert ls == [[71.2, 42, 71.2]], ls
        report[f"high{i}_{x}"] = ls
    ls = intersects(
        q.Workplane("YZ", origin=(380 * i, 0, 394))
        .ellipse(109, 75.15)
        .extrude(-82 * i)
        .val()
    )
    assert ls == [[82, 216, 148]], ls
    report["oval" + str(i)] = ls
print(
    "Only the intended driver envelopes occupy both chambers and all six other driver pockets"
)
(P / "verification/gauges.json").write_text(json.dumps(report, indent=1))
