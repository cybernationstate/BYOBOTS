"""Trace planar CNC profiles and metric FFF bodies. No machine setup or heater commands."""
import csv,math,os
from pathlib import Path
import numpy as np,trimesh,shapely as sh
from shapely import affinity
from concurrent.futures import ProcessPoolExecutor
p=Path(__file__).resolve().parents[1]/'mechanical'
dir=p/'paths'
def section(t,z):
 e=trimesh.intersections.mesh_plane(t,[0,0,1],[0,0,z])[:,:,:2].round(5)
 rings=sh.polygonize(sh.linestrings(e))
 # Build area respects nested holes. Cross-section must close.
 a=sh.build_area(sh.node(sh.multilinestrings(e)))
 assert a.area>0 and a.is_valid and abs(a.length-sh.length(sh.multilinestrings(e)))<.2,(z,a.area,a.length)
 return a.simplify(.022)
def loops(poly):
 for a in sh.get_parts(poly):
  for h in list(a.interiors)+[a.exterior]:
   if not h.is_empty and h.length>.05:yield list(h.coords)
def cnc(name,a):
 # Stock held across entire underside. 2 mm tool, 4 mm material on spoil board.
 paths=list(loops(affinity.translate(a,5,5).buffer(1.,quad_segs=12)))
 assert len(paths)==1+len(a.interiors)
 with (dir/(name+'_CNC.gcode')).open('w') as f:
  f.write('(REVIEW ONLY / XY zero 5mm outside profile / Z zero stock top / 2mm tool)\nG21 G90 G17 G94\nG0 Z6\n')
  for path in paths:
   f.write('G0 X%.3f Y%.3f\n'%path[0])
   for z in [-1,-2,-3,-4.1]:
    f.write('G1 Z%.3f F65\n'%z)
    for x,y in path[1:]: f.write('G1 X%.3f Y%.3f F300\n'%(x,y))
   f.write('G0 Z6\n')
  f.write('M5\nM30\n')
def make(src):
 t=trimesh.load_mesh(src)
 assert t.is_volume and t.is_watertight and t.is_winding_consistent
 x,y,h=t.extents; n=round(h/.2); dz=h/n; w=.44
 fixed=np.max(abs(t.face_normals[:,2])*(1-abs(t.face_normals[:,2])))<1e-7 and np.unique(t.vertices[:,2].round(4)).size==2
 a=section(t,h*.5) if fixed else None
 name=src.stem; mill=name.startswith(('T3_','T4_','H3_','H4_','C4_','C5_'))
 if mill:cnc(name,a)
 fil=0;out=dir/(name+'_FFF.gcode')
 with out.open('w') as f:
  f.write('; P1 REVIEW BODY ONLY. No homing, heaters, supports or purge. 220 x 220 / PLA 1.75 / nozzle 0.40\nG21\nG90\nM83\nG92 E0\n')
  for i in range(n):
   if not fixed:a=section(t,(i+.5)*dz)
   s=affinity.translate(a,110-x/2,110-y/2)
   z=(i+1)*dz
   f.write(';LAYER:%d\nG0 Z%.4f F480\n'%(i,z))
   paths=[]
   for j in [2,1,0]:paths.extend(loops(s.buffer(-(j+.5)*w,quad_segs=3).simplify(.03)))
   inner=s.buffer(-3.22*w,quad_segs=3)
   if not inner.is_empty:
    gap=w if i<4 or i>=n-4 else 2.35
    grid=np.arange(0,220,gap)
    lines=np.array([[[0,k],[220,k]] for k in grid])
    if i%2:lines=lines[:,:,::-1]
    for idx,line in enumerate(sh.intersection(sh.linestrings(lines),inner)):
     spans=[list(l.coords) for l in sh.get_parts(line) if l.length>.36]
     paths.extend([q[::-1] for q in spans[::-1]] if idx%2 else spans)
   assert paths, (name,i,n)
   speed=1050 if i==0 else 2100
   for line in paths:
    xx,yy=line[0];f.write('G0 X%.3f Y%.3f F7200\n'%(xx,yy))
    for u,v in line[1:]:
     length=math.hypot(u-xx,v-yy)
     if length<.002:continue
     e=length*dz*(w-dz*(1-math.pi/4))/(math.pi*.875**2)
     f.write('G1 X%.3f Y%.3f E%.5f F%d\n'%(u,v,e,speed))
     fil+=e;xx,yy=u,v
  f.write('M400\n; End body. Machine-specific shutdown required.\n')
 print(name,round(fil),flush=True)
 return [name,round(t.volume,1),n,round(dz,5),round(fil),mill, 'planar' if fixed else 'review bridges / support']
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as pool:rows=list(pool.map(make,sorted((p/'STL').glob('*.stl'))))
 with (p/'toolpaths.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['solid','mesh_mm3','FFF_layers','layer_mm','filament_mm','CNC','setup']);w.writerows(rows)
