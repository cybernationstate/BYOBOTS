from pathlib import Path
import numpy as np, json,re,zipfile,io,sys,ctypes as c,math
from models.motion import reduce_motion
from quadruped.motion import Motion
from types import SimpleNamespace
from quadruped.bridge import phase,swing
import onnxruntime as ort
root=Path(__file__).resolve().parents[1];dest=root/'assets';fps=20
profiles=[
['Forward','Lean right','Turn right','Torso pitch','Head pan','Head tilt','Waist twist']+[s+' '+j for s in ['Left','Right']for j in ['swing','raise','elbow','wrist','grip']]+['FL wheel','FR wheel','RL wheel','RR wheel','Wheel override'],
['Forward','Side step','Turn right','Body height','Head pan','Head tilt','Tail wag','Body roll','Body pitch','Tail lift']+[l+' • '+j for l in ['FL','FR','RL','RR']for j in ['hip','thigh','knee']]+['Pose lock'],
['Pitch forward','Roll right','Yaw right','Climb','Camera pan','Camera tilt']+['Rotor %02d trim'%(j+1) for j in range(8)]+['Gear travel','Land'],
['Surge','Sway','Yaw','Dive','Roll','Pitch']+['Thruster '+str(j)for j in range(1,5)]]
(dest/"axes.json").write_text(json.dumps(profiles))
decks=[{} for p in profiles]
def put(i,key,label,src,frames,rate=fps):
 f=np.array(frames,dtype=float)
 assert f.shape[1]==len(profiles[i]) and np.isfinite(f).all()
 f=np.round(f.clip(-1,1),3)
 out=[[int(v) if v%1==0 else float(v) for v in row] for row in f]
 decks[i][key]=dict(name=label,source=src,fps=rate,frames=out)
def line(i,seconds):
 return np.zeros((int(seconds*fps),len(profiles[i])))
for label,key,axes in [('Wave','wave',{12:.88,13:.62,14:.56,15:0}),('Bow','bow',{3:.94,5:.64}),('Sway','sway',{1:1,6:.65}),('Reach','reach',{7:.96,12:.96,9:.67,14:.67,11:1,16:1}),('Slow spin','spin',{2:1})]:
 a=line(0,5);u=np.arange(len(a))/len(a)
 for j,x in axes.items():a[:,j]=x*np.sin(np.pi*u)**.6
 if key=='wave':a[:,15]=np.sin(u*10*np.pi)
 if key=='sway':a[:,1]*=np.sin(u*4*np.pi);a[:,6]*=np.sin(u*4*np.pi)
 put(0,key,label,'Pip · motion library',a)
for z,src in [('G1_deploy','G1 Deploy'),('codance','CoDance')]:
 a=zipfile.ZipFile('upload/'+z+'-main.zip')
 for path in a.namelist():
  if not path.endswith('.npz') or 'human' in path:continue
  d=np.load(io.BytesIO(a.read(path)))
  if 'q' in d:q=d['q'];t=d['t']-d['t'][0]
  elif 'joint_pos' in d:q=d['joint_pos'];t=np.arange(len(q))/float(d['fps'].item())
  elif 'traj' in d:q=d['traj'];t=np.arange(len(q))*float(d['dt'].item())
  else:print('skip',path);continue
  frames=reduce_motion(q,t)[::2];v=np.zeros((len(frames),22))
  v[:,7]=frames[:,0]/18;v[:,12]=frames[:,1]/18;v[:,4]=frames[:,2]/10;v[:,6]=(v[:,7]-v[:,12])*.45;v[:,8]=v[:,13]=.44;v[:,9]=v[:,14]=abs(v[:,4])*.55
  key=Path(path).stem
  put(0,key,key.replace('_robot','').replace('_',' ').title(),src+' · rhythm projection',v,25)
motion=Motion(SimpleNamespace(lib=c.CDLL(str(root/'build/gait.so'))))
for key in ['stand','bow','paw','trot','crawl']:
 motion.start(key)
 v=line(1,4);v[:,22]=1
 for j in range(len(v)):v[j,10:22]=np.array(motion.state(j/fps)['positions'])/np.tile([.48,.87,1.35],4)
 put(1,key,key.title(),'CHAMP · open_quad · SpotMiniMini',v)
src=(root/'lab/quad/0/src/InstinctBittle.h').read_text()
labels=dict(bdF='Bound',bk='Back up',bkL='Back left',crF='Crawl forward',crL='Crawl left',jpF='Jump forward',phF='Step forward',phL='Step left',trF='Trot forward',trL='Trot left',vtF='Trot in place',vtL='Pivot left',wkF='Walk forward',wkL='Walk left',hi='Say hello',sit='Sit',balance='Balance',rest='Rest',up='Stand up',str='Stretch',pu='Push-up',snf='Sniff',scrh='Scratch',hsk='Shake',nd='Nod',ang='Angry',zz='Sleep',fiv='High five',jmp='Jump')
for key,data in re.findall(r'int8_t\s+(\w+)\[\]\s+PROGMEM\s*=\s*\{([^}]+)\}',src):
 raw=[int(k) for k in re.findall(r'-?\d+',data)];n=raw[0];scale=raw[3]
 if n<0:
  fr=np.array(raw[7:]).reshape(-n,20);a,b,repeat=raw[4:7]
  if repeat>1 and 0<=a<=b<len(fr):fr=np.vstack([fr[:a],np.tile(fr[a:b+1],(min(repeat,5),1)),fr[b+1:]])
  fr=np.repeat(fr[:,:16],np.clip(4+fr[:,17]*2,3,25),axis=0)
 elif n==1:fr=np.tile(raw[4:],(40,1))
 else:fr=np.tile(np.array(raw[4:]).reshape(n,8),(max(1,round(70/n)),1))
 v=line(1,len(fr)/20+.001);v[:,22]=1
 for idx,row in enumerate(fr):
  for j,m in enumerate([0,1,3,2]):
   v[idx,11+j*3]=row[-8+m]*scale/115
   v[idx,12+j*3]=row[-4+m]*scale/105
  if len(row)==16:v[idx,4:7]=row[:3]/95
 put(1,'bittle-'+key,labels.get(key,key)+'  /  '+key if key in labels else key,'OpenCat · Bittle',v)
for i,key,n in [(0,'g1_moves',160),(0,'sonic_k1',1220),(1,'go1',2100),(1,'himloco',270)]:
 op=ort.SessionOptions();op.intra_op_num_threads=1;op.inter_op_num_threads=1
 net=ort.InferenceSession(str(root/'models'/('policy' if i else 'donors')/(key+'.onnx')),op,providers=['CPUExecutionProvider'])
 v=line(i,4)
 for j in range(len(v)):
  x=np.sin(np.arange(n)*.13+j*.17).astype('float32')[None,:]*.25
  y=net.run(None,{net.get_inputs()[0].name:x})[0].ravel()
  if i:v[j,10:22]=np.tanh(y/2);v[j,22]=1
  else:v[j,4:17]=np.tanh(y[:13]/2)
 put(i,key,dict(g1_moves='G1 Moves',sonic_k1='SONIC K1',go1='Walk These Ways',himloco='HIMLoco')[key],key+' · synthetic observations',v)
for key,label,source,secs in [('rise','Take off','PX4 · climb profile',2),('land','Land','ArduPilot · descent',18),('orbit','Orbit','MAVSDK · orbit geometry',8),('box','Square survey','QGroundControl · segments',12),('eight','Figure eight','AirSim · sinusoid',10),('yaw','Panorama','Betaflight · yaw input',5),('sweep','Gimbal sweep','OpenHD · FPV practice',5),('swerve','S-curve','EGO-Planner · spline',7),('spline','Quadratic pass','Fast-Planner · spline',7),('hover','Hover','Crazyflie · level hold',4),('crab','Lateral pass','ESP-Drone · translation',5),('roller','Gear cycle','Riff · deck',4)]:
 v=line(2,secs)
 for j,row in enumerate(v):
  t=j/fps;u=t/secs
  if key=='rise':row[3]=.64
  elif key=='land':row[15]=1
  elif key=='orbit':row[0]=.52;row[2]=2*math.pi/(secs*1.55)
  elif key=='box':row[0]=.5 if t%3<1.9 else 0;row[2]=0 if t%3<1.9 else math.pi/(2*1.55*1.1)
  elif key=='eight':row[0]=.48*math.cos(4*math.pi*u);row[1]=.58*math.cos(2*math.pi*u)
  elif key=='yaw':row[2]=2*math.pi/(secs*1.55)
  elif key=='sweep':row[4]=.95*math.sin(2*math.pi*u);row[5]=-.42
  elif key in ('spline','swerve'):
   xyz=np.array([[2,3,1],[3,8,4],[-7,18,4]],float)
   d=2*((1-u)*(xyz[1]-xyz[0])+u*(xyz[2]-xyz[1]))/(2.6*secs)
   row[1],row[0],row[3]=.75*d[0],.75*d[1],.5*d[2]
   if key=='swerve':row[1]*=math.cos(2*math.pi*u)
  elif key=='crab':row[1]=.47*math.sin(2*math.pi*u)
  elif key=='roller':row[14]=math.sin(math.pi*u)
 put(2,key,label,source,v)
v=line(3,3);v[:,3]=.6;put(3,'dive','Dive','ROV · depth',v)
decks[2]['mat-hover']=dict(name='Mat hover',source='Riff · prize exercise',fps=20,frames=[[0,0,0,.52]+[0]*12]*20+[[0]*16]*4)
(dest/'deck.json').write_text(json.dumps(decks,separators=(',',':')))
print([len(d) for d in decks])

