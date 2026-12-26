"""Pip RTX parametric layout. mm. X right on front view, Y rear, Z up from floor."""
import cadquery as cq, csv, json, sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'mechanical'/'gpu'
for d in ['STEP','STL','reference','DXF']: (P/d).mkdir(parents=True,exist_ok=True)
white='E8F0EB'; dark='142E42'; ocean='117C82'; mint='41D7BE'; coral='FF8054'; ice='A6FFF0'; screen='15394A'
items={}; assembly=cq.Assembly(name='Pip'); rows=[]
def cube(x,y,z,a,b,c,r=0,axis='Y'):
 s=cq.Workplane('XY').box(a,b,c)
 if r:s=s.edges('|'+axis).fillet(r)
 return s.translate((x,y,z))
def cyl(x,y,z,r,h,axis='Y'):
 v={'X':(1,0,0),'Y':(0,1,0),'Z':(0,0,1)}[axis]
 return cq.Workplane('XY').add(cq.Solid.makeCylinder(r,h,tuple(i-j*h/2 for i,j in zip((x,y,z),v)),v))
def add(name,s,col,kind='make',orientation=''):
 t=s.val()
 assert t.isValid() and t.Volume()>0 and len(t.Solids())==1,name
 bb=t.BoundingBox()
 items[name]=(t,col,kind)
 assembly.add(t,name=name,color=cq.Color(*(int(col[i:i+2],16)/255 for i in [0,2,4])))
 dims=[round(j,3) for j in [bb.xlen,bb.ylen,bb.zlen]]
 rows.append([name,kind,col,*dims,round(t.Volume()/1000,2),orientation])
 if kind=='make':
  t.exportStep(str(P/'STEP'/(name+'.step')))
  # STL in local coordinates, planned print face at Z=0
  if orientation in ('front','back'): t=t.rotate((0,0,0),(1,0,0),90 if orientation=='front' else -90)
  if orientation=='top': t=t.rotate((0,0,0),(1,0,0),180)
  if orientation in ('left','right'):t=t.rotate((0,0,0),(0,1,0),90 if orientation=='left' else -90)
  sbb=t.BoundingBox(); t=t.translate((-sbb.xmin,-sbb.ymin,-sbb.zmin))
  t.exportStl(str(P/'STL'/(name+'.stl')),tolerance=.045,angularTolerance=.12,relative=False)
 print(name,flush=True)
def ref(name,s,col):add(name,s,col,'envelope')
def frame(name,w,d,h,z,r,col):
 shell=cube(0,0,z,w,d,h,r).cut(cube(0,0,z,w-8,d+4,h-8,r-4))
 f=cube(0,-d/2-2,z,w,4,h,r); b=cube(0,d/2+2,z,w,4,h,r)
 for x in (-w/2+12,w/2-12):
  for alt in (z-h/2+12,z+h/2-12):
   boss=cyl(x,0,alt,9.5,d)
   shell=shell.union(boss).cut(cyl(x,0,alt,1.3,d+2))
   f=f.cut(cyl(x,-d/2,alt,1.8,15)); b=b.cut(cyl(x,d/2,alt,1.8,15))
 return shell,f,b
def vertical(s,x,y,z,h,r):return s.cut(cyl(x,y,z,r,h,'Z'))
def joint(s,x,z,spacing,span):
 for dx,dy in [(0,0)]+[(a*spacing,b*spacing) for a in [-1,1] for b in [-1,1]]:
  s=vertical(s,x+dx,dy,z,span,10 if dx==0 else 1.8)
 return s
raw_add=add
def add(name,s,col,kind='make',orientation=''):
 raw_add(name,s.translate((0,0,0)),col,kind,orientation)
# P1G research pedestal. Front is -Y. Upper assembly moves as a rigid set.
# Corner posts have end taps and cross drills at alternating heights.
for side in [-1,1]:
 for edge in [-1,1]:
  x,y=side*206,edge*186
  post=vertical(cube(x,y,220,20,20,272),x,y,220,282,1.65)
  for h in (105,335):post=post.cut(cyl(x,y,h,1.65,30))
  for h in (125,315):post=post.cut(cyl(x,y,h,1.65,30,'X'))
  add(f'G01_post_{side}_{edge}',post,dark)
for z,name in [(82,'floor'),(358,'lid')]:
 plate=cube(0,0,z,440,400,4,9,'Z')
 for x in (-206,206):
  for y in (-186,186):plate=vertical(plate,x,y,z,10,2.25)
 if name=='lid':
  for x in [-50,50]:plate=joint(plate,x,z,21,12)
 else:
  for x in [82,168,-196,-48]:
   for y in (-152,0,152):plate=vertical(plate,x,y,z,10,2.25)
  for x in [-145,145]:
   for y in [-140,140]:
    for a in [-14,14]:
     for b in [-15,15]:plate=vertical(plate,x+a,y+b,z,10,2.25)
 add('G02_'+name,plate,white if name=='lid' else dark)
def panelholes(s,axis,coord):
 for sig in [-1,1]:
  for z in ([105,335] if axis=='Y' else [125,315]):
   x,y=(sig*206,coord) if axis=='Y' else (coord,sig*186)
   s=s.cut(cyl(x,y,z,2.25,12,axis))
 return s
for y,tag in [(-198,'front'),(198,'rear')]:
 s=panelholes(cube(0,y,220,432,4,272),'Y',y)
 # 92 mm guarded fan apertures, nominal 82.5 mm square hole pattern
 for a in [-41.25,41.25]:
  for b in [-41.25,41.25]:s=s.cut(cyl(24+a,y,264+b,2.25,10))
 for x in range(-40,41,8):
  s=s.cut(cube(24+x,y,264,4,10,2*(44**2-x*x)**.5,1.85))
 ref('Fan92_'+tag,cube(24,183.5*(1 if y>0 else -1),264,92,25,92,6),dark)
 if tag=='rear':
  s=s.cut(cube(-120,y,129,119,10,60,3)).cut(cube(-99,y,231,62,10,36,3))
  s=s.cut(cube(125,y,174,62,10,144,3))
  for x in [-166,-32,81,169]:
   for h in [137,240]:s=s.cut(cyl(x,y,h,2.25,10))
 else:
  for x in range(-170,-35,9):s=s.cut(cube(x,y,165,4,10,62,1.9))
  for x in range(92,173,8):s=s.cut(cube(x,y,165,4,10,62,1.9))
 add('G03_'+tag,s,'1E2534' if tag=='front' else dark,orientation='front' if y<0 else 'back')
for x,tag in [(-218,'left'),(218,'right')]:
 s=panelholes(cube(x,0,220,4,392,272),'X',x)
 for y in range(-156,157,12):
  for z in [173,267]:
   s=s.cut(cube(x,y,z,14,4,70,1.9,'X'))
 add('G04_'+tag,s,'303649',orientation=tag)
# Isolated tray rails. The riser, card lock and AIB-specific brackets are vendor interfaces.
for x in [82,168,-196,-48]:
 rail=cube(x,0,90,14,344,12)
 for y in (-152,0,152):rail=vertical(rail,x,y,90,16,1.65)
 add('G05_rail_'+str(x),rail,ocean)
# Central riser slot, adjustable service ties and pilot holes
tray=cube(125,0,98,112,350,4,3,'Z').cut(cube(125,68,98,26,178,12,3,'Z'))
for x in [82,168]:
 for y in (-152,0,152):tray=vertical(tray,x,y,98,10,2.25)
 for y in (-125,-70,70,125):tray=tray.cut(cube(x,y,98,5,32,12,2.4,'Z'))
add('G06_GPU_tray',tray,coral)
tray=cube(-122,0,98,174,344,4,3,'Z')
for x in [-196,-48]:
 for y in (-152,0,152):tray=vertical(tray,x,y,98,10,2.25)
for x in [-185,-59]:
 for y in (-115,-60,60,115):tray=tray.cut(cube(x,y,98,5,32,12,2.4,'Z'))
add('G07_host_tray',tray,dark)
ref('RTX3060_323x140x56',cube(125,13.5,170,56,323,140,4,'X'),mint)
ref('Power_2x8pin_keepout',cube(125,-65,273,58,126,62),coral)
ref('PCIe_riser_keepout',cube(26,45,136,118,110,60),ocean)
ref('Mini_ITX_host',cube(-122,-82,105,170,170,10),ocean)
ref('CPU_cooler',cube(-117,-76,166,102,100,112,6,'Z'),dark)
ref('DIMMs',cube(-54,-78,139,14,131,58),mint)
ref('SFX_750',cube(-120,146,131.75,125,100,63.5,2),dark)
ref('DC_battery_reserve',cube(-125,49,137,130,72,74,5),coral)
# Keep-out proof with a full rectangular test gauge in place of the reference card.
ref('RF_Carrier',cube(-120,56,245,75,46,1.6),'0D8778')
ref('RF_Digi_TH',cube(-123,56,254,28,34,16),'29354C')
ref('RF_Header',cube(-150,56,251,6,23,10),'E8AB4B')
ref('RF_IF',cube(-94,56,251,20,32,10),'E8AB4B')
gauge=cube(125,0,180,76,350,160).val()
obstructions={k:round(gauge.intersect(t).Volume(),4) for k,(t,c,mode) in items.items() if not k.startswith(('RTX','Power_'))}
assert max(obstructions.values())<.01,obstructions
for name,(t,col,kind) in items.items():
 if not name.startswith(('G02','G03','G04','G06','G07')):continue
 plane='XY' if name.startswith(('G02','G06','G07')) else ('XZ' if name.startswith('G03') else 'YZ')
 sec=cq.Workplane(plane,origin=t.Center()).add(t).section()
 cq.exporters.export(sec,str(P/'DXF'/(name+'.dxf')))

for side,tag in [(-1,'L'),(1,'R')]:
 for end,y in [('F',-126),('B',126)]:
  label=tag+end
  ref('Drive_'+label,cyl(side*183,y,65,14,74,'X'),ocean)
  ref('Tire_'+label,cyl(side*251,y,65,65,54,'X').cut(cyl(side*251,y,65,44,64,'X')),dark)
  ref('Hub_'+label,cyl(side*251,y,65,43,54,'X'),ocean)
  ref('Cap_'+label,cyl(side*280,y,65,33,4,'X'),mint)
  ref('Axle_'+label,cyl(side*222,y,65,10,4,'X'),coral)
  add('DriveMount_'+label,cube(side*185,y,79.5,68,50,1),dark)
 ref('Trim_'+tag,cube(side*221.5,0,305,3,320,9,1),mint)
ref('FrontLidar',cube(0,-213,182,116,26,28,7),dark)
ref('Scanner',cube(0,-227,182,89,2,8,1),ice)
def add(name,s,col,kind='make',orientation=''):
 raw_add(name,s.translate((0,0,260)),col,kind,orientation)
for sign,tag in [(-1,'L'),(1,'R')]:
 x=sign*50
 leg=cube(x,0,139,72,78,78,19,'Z').cut(cube(x,0,139,64,70,70,15,'Z'))
 leg=joint(leg,x,139,21,96)
 leg=leg.cut(cube(x,38,139,45,12,48,8))
 add('C1_'+tag+'_riser',leg,white)
 add('C2_'+tag+'_shin',cube(x,-41,139,46,4,48,14),ocean,orientation='front')
 ref('Hip_'+tag+'_QDD',cyl(x,0,139,26,46,'X'),dark)
# Torso structural ring. Lower and upper interface holes, axis pilots
body,face,back=frame('torso',200,132,190,273,24,white)
for x in [-50,50]:body=joint(body,x,180,21,12)
body=joint(body,0,366,19,12).cut(cyl(0,0,321,12,220,'X'))
for y in [-19,19]:
 for z in [302,340]:body=body.cut(cyl(0,y,z,1.8,220,'X'))
add('T1_chassis',body,white,orientation='front')
# Screen clearance 116 x 68, glass 143.5 x 91.5 rotated landscape. Separate retaining rails.
face=face.cut(cube(0,-68,285,116,10,68,4))
for x in [-77,77]:
 for z in [250,320]:face=face.cut(cyl(x,-68,z,1.8,12))
 rail=cube(x,-56,285,9.5,20,86,3)
 rail=rail.union(cube(69*(1 if x>0 else -1),-47.8,285,8.5,3.6,79,1))
 for z in [250,320]:rail=rail.cut(cyl(x,-56,z,1.8,26))
 add('T2_keeper_'+('L' if x<0 else 'R'),rail,dark,orientation='front')
for x in range(-30,31,6):face=face.cut(cube(x,-68,215,3,10,20-(x/10)**2,1.45))
add('T3_LCD_bezel',face,ocean,orientation='front')
ref('LCD_5in',cube(0,-58,285,143.5,16,91.5,5),screen)
ref('Speaker',cyl(0,-55,215,24,20),dark)
# Back plate mounts 60 x 40 mm P1 interposer, header envelope and Pi fixture
for x0,z0,sx,sz,dia in [(-45,320,52,32,3.5),(22,236,58,49,2.8)]:
 for x in (x0-sx/2,x0+sx/2):
  for z in (z0-sz/2,z0+sz/2):back=back.cut(cyl(x,68,z,dia/2,14))
for x in range(8,72,7):back=back.cut(cube(x,68,319,3.5,20,42,1.6))
back=back.cut(cube(-54,68,242,18,15,10,1))
for x in (-69,-39):back=back.cut(cyl(x,68,242,1.7,12))
add('T4_service',back,white,orientation='back')
ref('Pi5_reserve',cube(29,42,236,90,36,58,3),dark)
ref('P1_board',cube(-45,54,320,60,1.6,40,2),ocean)
ref('NEMA17',cube(0,0,340,42.5,42.5,48,3,'Z'),dark)
# Head
neck=cyl(0,0,385,39,34,'Z');neck=joint(neck,0,385,19,40)
add('H1_neck',neck,dark)
head,hf,hb=frame('head',192,122,124,464,28,white)
head=joint(head,0,404,19,18)
add('H2_hood',head,white,orientation='front')
hf=hf.cut(cyl(0,-63,501,6,14))
for x in (-22,22):hf=hf.cut(cyl(x,-63,501,1.7,14))
add('H3_mask',hf,dark,orientation='front')
for x in range(-54,55,9):hb=hb.cut(cube(x,63,464,4,18,32,1.9))
add('H4_vent',hb,white,orientation='back')
ref('Camera',cyl(0,-56,501,5,15),ocean)
for side,tag in [(-1,'L'),(1,'R')]:
 x=side*40
 add('H5_eye_'+tag,cube(x,-66,467,20,2,34,9.9),ice,orientation='back')
 add('H6_cheek_'+tag,cube(side*62,-66,443,19,2,7,3.4),coral,orientation='back')
 add('H7_ear_'+tag,cyl(side*101,0,466,32,10,'X'),ocean,orientation='left')
 add('H8_earbud_'+tag,cyl(side*109,0,466,21,6,'X'),mint,orientation='left')
smile=cyl(0,-66,460,18,2).cut(cyl(0,-66,460,13.5,5)).intersect(cube(0,-66,445,40,5,17))
add('H9_smile',smile,mint,orientation='back')
# Compliant slotted U hands. Left and right symmetric. All holes are pattern proposals.
for side,tag in [(-1,'L'),(1,'R')]:
 x=side*139
 ref('Shoulder_'+tag,cyl(118*side,0,321,29,36,'X'),dark)
 drum=cyl(148*side,0,321,35,24,'X').cut(cyl(148*side,0,321,6,28,'X'))
 for y in [-14,14]:
  for z in [307,335]:drum=drum.cut(cyl(148*side,y,z,1.8,28,'X'))
 add('A1_shoulder_'+tag,drum,ocean,orientation='left')
 add('A2_badge_'+tag,cyl(side*163,0,321,23,6,'X'),mint,orientation='left')
 arm=cube(x,0,259,48,62,98,17,'Z').cut(cube(x,0,259,40,54,102,13,'Z'))
 arm=arm.cut(cyl(side*140,0,321,35.3,80,'X'))
 arm=arm.cut(cube(x,0,308,65,85,12))
 add('A3_sleeve_'+tag,arm,white)
 cuff=cube(x,0,202,50,64,16,18,'Z').cut(cube(x,0,202,17,28,20,4,'Z'))
 for y in [-20,20]:cuff=vertical(cuff,x,y,202,22,1.8)
 add('A4_cuff_'+tag,cuff,coral)
 hand=cube(x,-3,168,58,26,52,14).cut(cyl(x,-3,161,18,36)).cut(cube(x,-3,142,23,40,31,3))
 hand=hand.union(cube(x,-3,195,14,18,10,3,'Z'))
 add('A5_claw_'+tag,hand,dark,orientation='front')
with (P/'parts.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['part','kind','hex','X_mm','Y_mm','Z_mm','solid_cm3','bed_face_default_bottom']);w.writerows(rows)
assembly.export(str(P/'Pip.step'))
print('assembly exported',len(items),flush=True)
# Check positive-volume clashes for every pair whose bounding boxes overlap.
bad=[]; import itertools
for (a,(s,_,_)),(b,(t,_,_)) in itertools.combinations([(key,val) for key,val in items.items() if val[2]!='styling'],2):
 p,q=s.BoundingBox(),t.BoundingBox()
 if any(min(getattr(p,k+'max'),getattr(q,k+'max'))-max(getattr(p,k+'min'),getattr(q,k+'min'))<1e-4 for k in 'xyz'):continue
 v=s.intersect(t).Volume()
 if v>0.01:bad.append([a,b,round(v,3)])
print('clashes',bad)
(P.parents[1]/'verification'/'a1'/'fit.json').write_text(json.dumps(dict(card_gauge_LHT_mm=[350,160,76],max_other_intrusion_mm3=max(obstructions.values()),components=len(items),checked_count=sum(v[2]!='styling' for v in items.values()),clashes_mm3=bad,checked='OCCT hard parts and reserves only (styling excluded), static home. 0.01 mm3 threshold'),indent=2))
# Colored scene derived from the actual solids. No artist imagery.
for k,(s,c,t) in items.items():
 s.exportStl(str(P/'reference'/(k+'.stl')),tolerance=.34,angularTolerance=.22,relative=False)
