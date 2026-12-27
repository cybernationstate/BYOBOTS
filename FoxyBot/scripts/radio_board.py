from pathlib import Path
import sys, uuid,json,csv,math
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
product=json.loads((root/'product.json').read_text())['name']
P=root/'hardware'/'Radio'
P.mkdir(exist_ok=True,parents=True);(P/'Radio.pretty').mkdir(exist_ok=True)
# Preserve the component UUID seed for existing PCB projects.
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_OID,'sota-radio.'+s))
def out(n,data):(P/n).write_text(data+'\n')
def write(n,h,l):
 with (P/n).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(h);w.writerows(l)
def font(n=1.27,extra=''):return f'(effects (font (size {n} {n})) {extra})'
def prop(k,v,x,y,hide=False,sz=1.27):
 return f'(property "{k}" "{v}" (at {x} {y} 0) '+font(sz,'(hide yes)' if hide else '')+')'
def pin(ix,name,x,y,ang,mode='passive'):
 return f'(pin {mode} line (at {x} {y} {ang}) (length 2.54) (name "{name}" {font(1.0)}) (number "{ix}" {font(1.0)}))'
definitions={}; padmap={};defs={}
def define(key,ref,ports,w=24):
 if key=='R':
  shape='(rectangle (start -2.54 1.016) (end 2.54 -1.016) (stroke (width 0.3) (type default)) (fill (type none)))'
  pins=pin(1,'~',-5.08,0,0)+pin(2,'~',5.08,0,180);pads=[(-5.08,0),(5.08,0)];height=1.016
 elif key=='Hole':
  shape='(circle (center 0 0) (radius 1.5) (stroke (width 0.4) (type default)) (fill (type none)))';pins='';pads=[];height=1.5
 else:
  height=(len(ports)+1)*1.27
  shape=f'(rectangle (start {-w} {height}) (end -2.54 {-height}) (stroke (width 0.254) (type default)) (fill (type background)))'
  pads=[(0,(i-(len(ports)-1)/2)*2.54) for i in range(len(ports))]
  pins=''.join(pin(i+1,n,0,-pads[i][1],180) for i,n in enumerate(ports))
 defs[key]=(ref,height,w,ports);padmap[key]=pads
 definitions[key]=f'''(pin_names (offset 0.75)) (exclude_from_sim no) (in_bom yes) (on_board yes)
 {prop("Reference",ref,0,height+2)} {prop("Value",key,0,-height-2)}
 (symbol "{key}_0_1" {shape}) (symbol "{key}_1_1" {pins})'''
def lib(keys,prefix):return '\n'.join(f'(symbol "{prefix}{k}" {definitions[k]})' for k in sorted(keys))
def sch(project,title,comps,notes,paper='A4'):
 root=uid(project); bp='Radio:' if project=='Radio' else 'Harness:'
 body=f'''(kicad_sch (version 20231120) (generator "eeschema") (uuid "{root}") (paper "{paper}")
 (title_block (title "{title}") (company "BYOBOTS   /   ENGINEERING SAMPLE") (rev "A0") (comment 1 "BENCH REVIEW ONLY  -  TRANSMIT LINK OPEN"))
 (lib_symbols {lib({c[1] for c in comps},bp)})\n'''
 for ref,key,val,fp,x,y,nets in comps:
  t=uid(project+ref);_,hh,w,ports=defs[key];cx=x if key in ('R','Hole') else x-w/2-1.27
  body+=f'''(symbol (lib_id "{bp}{key}") (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (uuid "{t}")
 {prop('Reference',ref,cx,y-hh-1.9,False,1.15)}
 {prop('Value',val,cx,y+hh+1.85,False,1.05)}
 {prop('Footprint',fp,x,y,True)} {prop('Datasheet','',x,y,True)}'''
  for i in range(len(nets)):body+=f'(pin "{i+1}" (uuid "{uid(t+str(i))}"))'
  body+=f'(instances (project "{project}" (path "/{root}" (reference "{ref}") (unit 1)))))\n'
  assert len(nets)==len(padmap[key])
  for i,(dx,dy) in enumerate(padmap[key]):
   a,b=round(x+dx,5),round(y+dy,5);left=(dx<0);ex=round(a+(-5.08 if left else 5.08),5)
   if not nets[i]:
    body+=f'(no_connect(at {a} {b})(uuid "{uid(t+str(i)+chr(99))}"))';continue
   body+=f'(wire (pts (xy {a} {b}) (xy {ex} {b})) (stroke (width 0) (type default)) (uuid "{uid(t+"w"+str(i))}"))\n'
   rot,just=(180,'right') if left else (0,'left')
   body+=f'(label "{nets[i]}" (at {ex} {b} {rot}) {font(1.0,"(justify "+just+" bottom)")} (uuid "{uid(t+"l"+str(i))}"))\n'
 for j,(x,y,size,line) in enumerate(notes):body+=f'(text "{line}" (exclude_from_sim no) (at {x} {y} 0) {font(size,"(justify left bottom)")} (uuid "{uid(root+str(j))}"))\n'
 out(project+'.kicad_sch',body+'(sheet_instances (path "/" (page "1"))))')
 out(project+'.kicad_pro',json.dumps({"meta":{"filename":project+".kicad_pro","version":1},"board":{"design_settings":{"rules":{"min_clearance":0.2,"min_track_width":0.2,"min_via_diameter":0.6,"min_through_hole_diameter":0.3}}}},indent=2))

V='3V3';G='GND';RX='HOST_RX';TX='HOST_TX';DIN='MODEM_IN';A='IF_IN';B='IF_OUT'
nets=['',G,V,RX,TX,DIN,A,B]
def net(n):
 return f'(net {nets.index(n)} "{n if n.startswith("unconnected") else "/"+n}")' if n else ''

define('UART','J',['VCC','RXD','TXD','GND'],18)
define('XBee','U',['VCC','DOUT','DIN','DIO12','RESET','DIO10','DIO11','RESERVED','DTR','GND','DIO4','CTS','ON_SLEEP','VREF','ASSOC','RTS','AD3','AD2','AD1','AD0'],24)
define('Jumper','JP',['HOST','DIN'],16)
define('Port','J',['IF','GND'],13)
define('R','R',[]);define('C','C',['1','2'],15);define('Hole','H',[])
nc={i:f'unconnected-(U1-{x}-Pad{i+1})' for i,x in enumerate(defs["XBee"][3]) if i not in (0,1,2,9)}
nets+=list(nc.values())
board='''(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6)) (paper "A4")
(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (34 "B.Paste" user "B.Paste") (35 "F.Paste" user "F.Paste") (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user) (47 "F.CrtYd" user) (48 "B.Fab" user) (49 "F.Fab" user))
(setup (pad_to_mask_clearance 0) (aux_axis_origin 80 106))
(gr_rect (start 80 60) (end 155 106) (stroke (width 0.05) (type solid)) (fill no) (layer "Edge.Cuts"))
'''+'\n'.join(net(n) for n in nets[1:])
def track(n,x,y,u,v,layer='F.Cu'):
 global board
 board+=f'(segment (start {80+x:.4f} {60+y:.4f}) (end {80+u:.4f} {60+v:.4f}) (width 0.3) (layer "{layer}") (net {nets.index(n)}))\n'
def silk(s,x,y,size=.8):
 global board
 board+=f'(gr_text "{s}" (at {80+x} {60+y}) (layer "F.SilkS") (effects (font (size {size} {size}) (thickness 0.14))))\n'

parts=[];netsheet=[];libset=set()
def part(r,k,val,fp,x,y,sx,sy,ns,pads,dim,drill=0):
 global board
 parts.append((r,k,val,'Radio:'+fp,sx,sy,ns))
 assert len(pads)==len(ns)
 solder=not drill
 def build(local):
  name=fp if local else 'Radio:'+fp
  ref='REF**' if local else r
  cond='(version 20240108) (generator "pcbnew") (layer "F.Cu")' if local else f'(layer "F.Cu") (uuid "{uid("fp"+r)}") (at {x+80} {y+60})'
  xx,yy,xe,ye=dim
  refy=(4.15 if k=='Hole' and y<10 else yy-1.1)
  s=f'(footprint "{name}" {cond} (property "Reference" "{ref}" (at {(xx+xe)/2} {refy} 0) (layer "F.SilkS") (effects (font (size 0.82 0.82) (thickness 0.13)))) (property "Value" "{val}" (at 0 0 0) (layer "F.Fab")(hide yes)(effects(font(size 1 1))))'
  s+='(attr '+('smd' if solder else 'through_hole' if k!='Hole' else 'exclude_from_pos_files')+')'
  s+=f'(fp_rect(start {xx} {yy})(end {xe} {ye})(stroke(width 0.07)(type solid))(fill no)(layer "F.CrtYd")))'.rstrip()[:-1]
  if k=='Hole':return s+'(pad "" np_thru_hole circle(at 0 0)(size 3.4 3.4)(drill 3.4)(layers "*.Cu" "*.Mask")))'
  for i,(dx,dy) in enumerate(pads):
   n='' if local else net(ns[i] or nc[i])
   opt='smd rect' if solder else 'thru_hole '+('rect' if i==0 else 'circle')
   prop='(size 1.05 1.27)(layers "F.Cu" "F.Paste" "F.Mask")' if solder else f'(size {drill+.6} {drill+.6})(drill {drill})(layers "*.Cu" "*.Mask")'
   s+=f'(pad "{i+1}" {opt} (at {dx} {dy}) {prop} {n})'
  return s+')'
 if fp not in libset:out('Radio.pretty/'+fp+'.kicad_mod',build(True));libset.add(fp)
 board+=build(False)+'\n'
 for i,n in enumerate(ns):netsheet.append([r,i+1,n or 'NC',x+pads[i][0],y+pads[i][1]])
part('J1','UART','3V3 HOST','HDR_2mm_4',7,14,45.72,58.42,[V,RX,TX,G],[(0,2*i) for i in range(4)],[-1.3,-1.3,1.3,7.3],.9)
part('JP1','Jumper','TX LINK','LINK_2mm',13,18,45.72,85.09,[TX,DIN],[(0,0),(2,0)],[-1.2,-1.2,3.2,1.2],.9)
part('U1','XBee','Digi XBee 3 TH','Digi_TH_20',23,14,105.41,80.01,[V,RX,DIN]+['']*6+[G]+['']*10,[(0,2*i) for i in range(10)]+[(22,18-2*i) for i in range(10)],[-2.2,-8,24.2,26],.9)
part('C1','C','100n X7R','0805',18.5,11,45.72,109.22,[V,G],[(-1,0),(1,0)],[-1.8,-.9,1.8,.9])
part('C2','C','1u X7R','0805',13,11,45.72,130.81,[V,G],[(-1,0),(1,0)],[-1.8,-.9,1.8,.9])
for i,n in enumerate([A,B]):
 part('J'+str(i+2),'Port','50R IF '+('IN' if not i else 'OUT'),'IF_254',52+i*16,21,166.37+77.47*i,59.69,[n,G],[(0,0),(0,2.54)],[-1.4,-1.4,1.4,3.94],1)
 part('R'+str(i+1),'R','61R9 1%','0805',56+i*8,24,163.83+77.47*i,109.22,[n,G],[(-1,0),(1,0)],[-1.8,-.9,1.8,.9])
part('R3','R','249R 1%','0805',60,21,203.2,80.01,[A,B],[(-1,0),(1,0)],[-1.8,-.9,1.8,.9])
for i,(x,y) in enumerate([(4,4),(71,4),(4,42),(71,42)]):part('H'+str(i+1),'Hole','M3','NPTH',x,y,91.44+16.51*i,133.35,[],[],[-3,-3,3,3],3.4)
def via(x,y):
 global board
 board+=f'(via (at {x+80} {y+60})(size 0.8)(drill 0.4)(layers "F.Cu" "B.Cu")(net 1))\n'
def path(n,*pts,back=False):
 for a,b in zip(pts,pts[1:]):track(n,*a,*b,'B.Cu' if back else 'F.Cu')
path(V,(7,14),(12,14),(17.5,14),(23,14))
path(RX,(7,16),(23,16));path(TX,(7,18),(13,18));path(DIN,(15,18),(23,18))
for x in [12,17.5]:
 path(V,(x,14),(x,11));path(G,(x+2,11),(x+2,9.5));via(x+2,9.5)
path(A,(52,21),(55,21),(59,21));path(B,(61,21),(63,21),(68,21))
for x in [55,63]:
 path(A if x==55 else B,(x,21),(x,24));path(G,(x+2,24),(x+2,26));via(x+2,26)
board+='(zone(net 1)(net_name "/GND")(layer "B.Cu")(hatch edge 0.5)(connect_pads yes(clearance 0.3))(min_thickness 0.25)(fill yes(thermal_gap 0.4)(thermal_bridge_width 0.5))(polygon(pts(xy 80.6 60.6)(xy 154.4 60.6)(xy 154.4 105.4)(xy 80.6 105.4))))'
silk('BYOBOTS  /  '+product.upper()+'   RF-03',32,3,1.1);silk('3V3',3,14);silk('RX',3,16);silk('TX',3,18);silk('G',3,20)
silk('TX LINK',14,21);silk('DNI',14,23);silk('Digi TH   2 mm',34,21);silk('PIN 1',27,14);silk('IF   /   -20 dB',60,13,1)
silk('IN',52,27);silk('OUT',68,27);silk('RX TEST ONLY',60,31);silk('NO PA',60,33);silk('EXT ANT',34,9)
silk('BENCH SAMPLE   /   3V3 ONLY',32,43)
out('Radio.kicad_pcb',board+')')
sch('Radio',product+'   /   Peer link and 50 ohm receive pad',parts,[(17,19,3,'BYOBOTS    /    '+product+'    /    RF-03'),(17,28,1.6,'01     Transparent peer serial     /     3.3 V only'),(138,28,1.6,'02     Receive IF test pad     /     isolated signal path'),(17,153,1.45,'JP1 ships open. Never apply 5 V or PA power. J1 pin 2 goes to host RX. J1 pin 3 comes from host TX.'),(17,160,1.45,'IF pad is for terminated receive-level bench signals. U1 has a dedicated module antenna. No connection from the pad to U1.')])
out('Radio.kicad_sym','(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor") '+lib(definitions,'')+')')
for k,file,typ in [('sym','Radio.kicad_sym','sym_lib_table'),('fp','Radio.pretty','fp_lib_table')]:out(k+'-lib-table','('+typ+' (version 7) (lib (name "Radio")(type "KiCad")(uri "${KIPRJMOD}/'+file+'")(options "")(descr "RF-03")))')
write('pins.csv',['ref','pin','net','x_mm','y_mm'],netsheet)
write('bom.csv',['ref','value','footprint','population'],[(r,v,fp,'open shunt' if r=='JP1' else 'fit') for r,k,v,fp,x,y,n in parts])
y=1/61.9;z=249
den=2*(1+y*z)+z/50+(2*y+z*y*y)*50
out('pad.json',json.dumps(dict(termination_ohm=50,ideal_dB=20*math.log10(2/den),ideal_input_ohm=((1+y*z)*50+z)/((2*y+z*y*y)*50+1+y*z)),indent=2))
