"""Envelope clearance, millimetres. Bounding volumes over the complete translation,
followed by a separate vertical exit pass. Excludes dynamics, actuator internals and loading."""
from pathlib import Path
import cadquery as cq, json, csv
p=Path(__file__).resolve().parents[1]
d=p/'mechanical'
a=cq.importers.importStep(str(d/'Riff-Deck.step')).val()
parts={k['name']:s for k,s in zip(csv.DictReader((d/'parts.csv').open()),list(a))}
def box(x,y,z,dx,dy,dz):return cq.Workplane().box(dx,dy,dz).translate((x,y,z)).val()
def clearance(vol,exceptions):
 hits=[]
 for name,v in parts.items():
  if name in exceptions:continue
  b1,b2=vol.BoundingBox(),v.BoundingBox()
  if any(min(getattr(b1,x+'max'),getattr(b2,x+'max'))-max(getattr(b1,x+'min'),getattr(b2,x+'min'))<.001 for x in 'xyz'):continue
  overlap=vol.intersect(v).Volume()
  if overlap>.01:hits.append((name,overlap))
 return hits
sweep=box(77.5,0,90,305,134,6)
drop=box(0,0,-440,104,88,1138)
moving=clearance(sweep,{'PrizeShutter'})
exit=clearance(drop,{'PrizeShutter','PrizeParcel'})
open_overlap=drop.intersect(parts['PrizeShutter'].translate((155,0,0))).Volume()
out=dict(closed_to_open_mm=155,shutter_sweep_intrusions=moving,gravity_exit_intrusions=exit,fully_open_blockage_mm3=open_overlap,cell_mm=[140,124,82],rail_throat_mm=[140,118],packet_mm=[104,88,36],min_side_clearance_mm=15,simulation_packet_g=50)
print(out)
assert not moving and not exit and open_overlap<.01
(p/'verification/hatch.json').write_text(json.dumps(out,indent=2))
