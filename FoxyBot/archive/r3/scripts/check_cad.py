import json,csv,sys,itertools,cadquery as c
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
d=p/'mechanical';k=not (d/'gpu').exists()
if not k:d=d/'gpu'
rows=list(csv.DictReader((d/'parts.csv').open()))
top=next(d.glob('*.step'))
a=c.importers.importStep(str(top)).val();bb=a.BoundingBox()
parts=a.Solids()
solids=len(parts)
if k:parts=list(a)
s=dict(assembly=top.name,solids=solids,parts=len(parts),xyz_mm=[round(x,2) for x in [bb.xlen,bb.ylen,bb.zlen]],valid=a.isValid(),intersections=[])
print(s,flush=True)
assert s['valid'] and len(parts)==len(rows)
if k:
 items={r['name']:t for r,t in zip(rows,parts)}
 for r,t in zip(rows,parts):assert abs(float(r['cm3'])-t.Volume()/1000)<.15,(r['name'],r['cm3'],t.Volume()/1000)
 for (n,v),(m,w) in itertools.combinations(items.items(),2):
  if n not in ('RTX3060','PEG_Cables','Riser','Mini_ITX','CPU','DC_ATX','Pi5','SSD','FPV_Encoder','AccessPoint','Audio_DSP','RC_Modem','FanL','FanR','GNSS','PDB','BMS') and not n.startswith(('Prize','RF_','Amp','bus','WiFi','post','bridge','face','side','Grip','lid')) and m not in ('RTX3060','PEG_Cables','Riser','Mini_ITX','CPU','DC_ATX','Pi5','SSD','FPV_Encoder','AccessPoint','Audio_DSP','RC_Modem','FanL','FanR','GNSS','PDB','BMS') and not m.startswith(('Prize','RF_','Amp','bus','WiFi','post','bridge','face','side','Grip','lid')):continue
  b1,b2=v.BoundingBox(),w.BoundingBox()
  if any(min(getattr(b1,x+'max'),getattr(b2,x+'max'))-max(getattr(b1,x+'min'),getattr(b2,x+'min'))<.001 for x in 'xyz'):continue
  volume=v.intersect(w).Volume()
  if volume>.1:s['intersections'].append([n,m,round(volume,2)])
 s['scope']='Hard packaging volumes against new electronics bridge, radio and hatch. Excludes blade sweep and elastic deformation.'
else:
 j=json.loads((p/'verification/a1/fit.json').read_text());s['intersections']=j['clashes_mm3'];s['scope']=j['checked']
print(str(s)[:760])
(p/'verification/step.json').write_text(json.dumps(s,indent=2))
