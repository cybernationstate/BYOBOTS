"""Pip P1G parametric layout. mm. X right on front view, Y rear, Z up from floor."""
import cadquery as cq, csv, json, sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'mechanical'/'gpu'
for d in ['STEP','STL','reference','DXF']: (P/d).mkdir(parents=True,exist_ok=True)
white='E8F0EB'; dark='142E42'; ocean='117C82'; mint='41D7BE'; coral='FF8054'; ice='A6FFF0'; screen='15394A'
items={}; assembly=cq.Assembly(name='Kabosu_P1G_R3'); rows=[]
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
 raw_add(name,s.translate((0,0,155)),col,kind,orientation)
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
gauge=cube(125,0,335,76,350,160).val()
obstructions={k:round(gauge.intersect(t).Volume(),4) for k,(t,c,mode) in items.items() if not k.startswith(('RTX','Power_'))}
assert max(obstructions.values())<.01,obstructions
for name,(t,col,kind) in items.items():
 if not name.startswith(('G02','G03','G04','G06','G07')):continue
 plane='XY' if name.startswith(('G02','G06','G07')) else ('XZ' if name.startswith('G03') else 'YZ')
 sec=cq.Workplane(plane,origin=t.Center()).add(t).section()
 cq.exporters.export(sec,str(P/'DXF'/(name+'.dxf')))
# A1-D: standing Shiba. All dimensions in mm. The skin is an industrial-design
# study. Overlapping trim and undercuts are intentional in this styling envelope.
def skin(name,s,col):
 raw_add('D_'+name,s,col,'styling')
def oval(x,y,z,a,b,c):
 transform=cq.Matrix([[a,0,0,0],[0,b,0,0],[0,0,c,0],[0,0,0,1]])
 return cq.Workplane('XY').add(cq.Workplane('XY').sphere(1).val().transformGeometry(transform)).translate((x,y,z))
def badge(tag,x,y,z,side,r):
 # Circular ear module or leg pivot. Outer ring on the lateral face.
 for i,(width,rad,color) in enumerate([(18,1,ink),(7,.91,gold),(6,.8,amber),(7,.68,ink),(3,.58,brass)]):
  skin(tag+'_ring'+str(i),cyl(x+side*(0,11,16,21,25)[i],y,z,r*rad,width,'X'),color)
def curve(name,pts,r,color):
 path=cq.Edge.makeSpline([cq.Vector(*p) for p in pts])
 plane=cq.Plane(origin=pts[0],normal=path.tangentAt(0))
 s=cq.Workplane(plane).circle(r).sweep(cq.Workplane('XY').add(path),isFrenet=True)
 skin(name,s,color)
def symbol(tag,x,y,z,s=1):
 # Solid D with bar. Front-facing XZ plane.
 arc=cyl(x,y,z,20*s,3).cut(cyl(x,y,z,14*s,7)).cut(cube(x-13*s,y,z,26*s,8,44*s))
 u=arc.union(cube(x-5*s,y,z,12*s,3,40*s)).union(cube(x-12*s,y,z,19*s,3,5*s))
 skin(tag,u,glow)
def plate(tag,pts,depth,y,col):
 skin(tag,cq.Workplane('XZ',origin=(0,y,0)).polyline(pts).close().extrude(depth).edges('|Y').fillet(5),col)
ink='191C2A';onyx='121421';silver='BCC8DF';pearl='E8EFFA';gold='F6A20C';brass='CD6C0B'
amber='FFB817';glow='FFF0A0';ginger='E99533';cream='FFEDCA';charcoal='221B20';aqua='53E6FF'
# Docked body, front armor and quick access cowl.
skin('Cowl',cube(0,0,524,439,398,18,9,'Z'),brass)
skin('Backplate',cube(0,18,534,414,346,13,6,'Z'),gold)
for side,tag in [(-1,'L'),(1,'R')]:
 x=side*206
 skin('Edge_'+tag,cube(x,-204,380,29,18,263,8),gold)
 skin('Corner_'+tag,cube(side*219,0,502,18,400,22,8,'X'),brass)
 plate('Breast_'+tag,[(side*a,b) for a,b in [(5,483),(194,494),(193,405),(116,268),(10,249)]],13,-211,silver)
 plate('Yoke_'+tag,[(side*a,b) for a,b in [(2,475),(186,513),(174,463),(61,420),(4,420)]],16,-227,ink)
 plate('Stripe_'+tag,[(side*a,b) for a,b in [(9,467),(178,506),(168,486),(33,448)]],4,-244,amber)
 plate('Flank_'+tag,[(side*a,b) for a,b in [(129,358),(190,435),(185,386),(135,314)]],9,-227,brass)
 skin('FlankLight_'+tag,cube(side*150,-239,381,13,6,48,6).rotate((side*150,-239,381),(side*150,-238,381),side*31),aqua)
# Actual 5-inch LCD reserve and nested bezel. Air inlet is behind an offset chest fairing.
for i,(w,h,col,y) in enumerate([(222,149,ink,-238),(211,140,gold,-246),(201,130,brass,-251),(191,121,onyx,-255)]):
 ring=cube(0,y,340,w,12,h,21).cut(cube(0,y,340,146,20,94,8))
 skin('Bezel_'+str(i),ring,col)
raw_add('LCD_5in',cube(0,-253,340,143.5,16,91.5,5),screen,'envelope')
for side,tag in [(-1,'L'),(1,'R')]:
 for n in range(3):
  skin('LED_'+tag+str(n),cube(side*84,-262,327+n*13,6,4,8,2),aqua if n==2 else gold)
# Neck with camera and removable collar jewel
skin('Neck',cyl(0,-142,535,114,109,'Z'),cream)
for i,(r,z,h,c) in enumerate([(137,519,24,brass),(144,539,29,ink),(142,559,13,gold)]):
 skin('Collar_'+str(i),cyl(0,-145,z,r,h,'Z'),c)
for i,(r,y,c) in enumerate([(57,-278,ink),(51,-289,brass),(46,-299,amber),(40,-306,gold)]):
 skin('Medallion_'+str(i),cyl(0,y,506,r,14),c)
symbol('Coin',3,-315,506,1.36)
skin('Camera_surround',cyl(0,-261,423,11,12),ink)
skin('Camera_glass',cyl(0,-269,423,7,5),aqua)
# Layered canine head. Broad cheeks, short snout, upright tapering ears.
skin('Head',oval(0,-177,702,203,165,162),ginger)
skin('Chin',oval(0,-201,647,185,142,101),cream)
for side,tag in [(-1,'L'),(1,'R')]:
 def ear(name,profiles,c):
  w=cq.Workplane('XY')
  old=0
  for z,x,y,a,b in profiles:
   w=w.workplane(offset=z-old).center(side*x,y).ellipse(a,b).center(-side*x,-y)
   old=z
  skin(name+tag,w.loft(),c)
 ear('Ear_',[(766,122,-158,75,58),(827,126,-158,66,47),(896,147,-156,39,30),(941,157,-151,17,16),(951,157,-151,4,5)],ginger)
 ear('Velvet_',[(812,126,-202,46,9),(850,135,-197,41,10),(899,148,-181,23,8),(930,156,-169,4,4)],'683827')
 ear('Inner_',[(819,124,-211,32,3),(849,134,-207,29,4),(895,146,-189,12,4),(915,151,-179,3,3)],'E99075')
 skin('Cheek_'+tag,oval(side*95,-276,652,80,60,60),cream)
 skin('Muzzle_'+tag,oval(side*39,-337,640,73,67,48),cream)
 skin('Brow_'+tag,oval(side*85,-311,768,33,14,17).rotate((side*85,-311,768),(side*85,-310,768),side*16),cream)
 for j,(x,y,z,a,b,c,col) in enumerate([(80,-326,712,38,20,38,charcoal),(80,-336,713,32,18,34,'67381B'),(78,-345,715,25,13,29,onyx),(86,-355,730,9,5,10,'FFFFFF'),(68,-357,705,4,2,4,'FFFFFF')]):
  skin('Eye_'+tag+str(j),oval(side*x,y,z,a,b,c),col)
 for j,(x,y,z) in enumerate([(61,-400,650),(76,-394,643),(62,-399,633)]):
  skin('Freckle_'+tag+str(j),oval(side*x,y,z,2.4,2,2.4),brass)
 curve('Smile_'+tag,[(0,-398,621),(side*25,-395,613),(side*54,-387,611),(side*76,-382,623)],4,charcoal)
 badge('Headset_'+tag,side*201,-160,691,side,83)
 # inset marked circular comms module
 emblem=cyl(side*229,-160,691,31,3,'X').cut(cyl(side*229,-160,691,22,8,'X')).cut(cube(side*229,-181,691,8,42,70))
 emblem=emblem.union(cube(side*229,-168,691,3,18,62)).union(cube(side*229,-180,691,3,29,8))
 skin('HeadsetMark_'+tag,emblem,glow)
 skin('EarLight_'+tag,cube(side*198,-241,691,25,9,44,4),aqua)
skin('Nose',oval(0,-401,661,45,27,29),charcoal)
skin('NoseTip',oval(0,-420,665,27,10,11),'4E4240')
for j in [-1,1]:skin('Nostril_'+str(j),oval(24*j,-420,661,11,8,7),onyx)
skin('Philtrum',cube(0,-404,635,7,7,31,3),charcoal)
# Four armored, planted paws with lateral disc joints and separate soft pads.
for side,tag in [(-1,'L'),(1,'R')]:
 for end,y in [('F',-134),('B',132)]:
  x=side*267
  pre=end+tag+'_'
  dy=-48 if end=='F' else 48
  angle= -13 if end=='F' else 13
  skin(pre+'Drive',cyl(side*241,y,399,90,48,'X'),ink)
  skin(pre+'Thigh',oval(x,y,361,74,110,133),silver)
  skin(pre+'Band',cyl(side*275,y,397,98,100,'X'),ink)
  badge(pre+'Shoulder',side*326,y,397,side,89)
  for i,(offset,z,col) in enumerate([(-19,419,glow),(0,431,glow),(19,419,glow),(0,390,glow)]):
   skin(pre+'PawMark'+str(i),cyl(side*354,y+offset,z,9 if i<3 else 19,3,'X'),col)
  def shin(n,a,b,c,z,col):
   s=cube(x,y+dy,z,a,b,c,min(30,a*.25),'Z')
   skin(pre+n,s.rotate((x,y+dy,220),(x+1,y+dy,220),angle),col)
  shin('Servo',88,100,270,220,ink)
  shin('Shell',106,121,177,202,pearl)
  shin('Cuff',116,126,30,122,gold)
  shin('BandLow',114,124,13,142,ink)
  shin('BandHigh',114,125,14,274,brass)
  badge(pre+'Knee',side*321,y+dy,238,side,47)
  if end=='F':
   skin(pre+'Strut',cube(x,y+dy-62,212,42,16,131,7).rotate((x,y+dy,220),(x+1,y+dy,220),angle),ink)
   skin(pre+'StrutLight',cube(x,y+dy-71,212,11,6,91,3).rotate((x,y+dy,220),(x+1,y+dy,220),angle),aqua)
  py=y+dy*1.62-16
  skin(pre+'Rubber',cube(x,py,12,139,180,24,55,'Z'),ink)
  skin(pre+'Foot',oval(x,py+8,55,70,92,50),ginger)
  skin(pre+'Boot',cyl(x,py+19,89,66,31,'Z'),ink)
  skin(pre+'Rim',cyl(x,py+19,91,68,10,'Z'),amber)
  for toe in [-1,0,1]:
   skin(pre+'Toe'+str(toe),oval(x+toe*42,py-58+abs(toe)*9,42,27,48,29),cream)
# Curl opens towards the shoulder. Discrete cream tip, dark ring at the tail base.
skin('TailBase',cyl(0,220,453,62,65),ink)
skin('TailRing',cyl(0,252,453,57,14),gold)
curve('Tail',[(0,250,453),(0,339,474),(0,386,591),(0,343,687),(0,247,697),(0,195,629)],54,ginger)
curve('TailTip',[(0,195,629),(0,217,588),(0,268,591),(0,279,618)],43,cream)
skin('TailEnd',oval(0,279,618,43,43,43),cream)
# Reserve Pi and interlock in the upper front body, on opposed standoffs.
raw_add('Pi5_reserve',cube(-131,-173,451,90,36,58,3),ocean,'envelope')
raw_add('P1_board',cube(-138,-193,379,60,1.6,40,2),ocean,'envelope')
raw_add('MotionController',cube(-54,-168,449,56,35,46,3),dark,'envelope')
raw_add('TailServo',cube(-71,150,462,65,40,52,3),ocean,'envelope')
skin('HeadStereo',cube(0,-397,720,94,22,18,7),ink)
for i in [-1,1]:skin('Depth'+str(i),cyl(i*33,-411,720,7,7),aqua)
with (P/'parts.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['part','kind','hex','X_mm','Y_mm','Z_mm','solid_cm3','bed_face_default_bottom']);w.writerows(rows)
assembly.export(str(P/'Kabosu_P1G_R3.step'))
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
