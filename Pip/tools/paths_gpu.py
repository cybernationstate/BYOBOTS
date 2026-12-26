"""Review-only paths for the eight flat parts. No heaters, spindle or homing."""
from pathlib import Path
import csv
import trimesh
import paths

root=Path(__file__).resolve().parents[1]/'mechanical/gpu'
paths.dir=root/'paths'
paths.dir.mkdir(exist_ok=True)
with (root/'toolpaths.csv').open('w') as csvfile:
    writer=csv.writer(csvfile)
    writer.writerow(['part','width_mm','height_mm','thickness_mm','interior_paths','cnc_tool_d_mm'])
    for dxf in sorted((root/'DXF').glob('*.dxf')):
        t=trimesh.load_mesh(root/'STL'/(dxf.stem+'.stl'))
        assert t.is_volume and t.is_watertight and abs(t.extents[2]-4)<1e-3
        section=paths.section(t,2)
        paths.cnc(dxf.stem,section)
        writer.writerow([dxf.stem,*t.extents,len(section.interiors),2])
        print(dxf.stem, len(section.interiors))
