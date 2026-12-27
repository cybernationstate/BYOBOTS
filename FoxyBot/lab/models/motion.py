"""Motion reference reduction and optional ONNX CPU checks. No device interfaces."""
import argparse,io,json,zipfile,hashlib,subprocess
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
def decode(provider,data):
 with np.load(io.BytesIO(data),allow_pickle=False) as d:
  if provider=='g1-deploy':
   x=d['q'];t=d['t'].astype(float);assert x.shape==(len(t),11) and np.all(np.diff(t)>0);t-=t[0]
  else:
   x=d['qpos' if provider=='sonic-k1' else 'joint_pos']
   assert x.ndim==2 and x.shape[1]==29
   if provider=='sonic-k1':x=x[:,7:]
   fps=float(d['fps'].item()) if 'fps' in d else (60 if provider=='g1-moves' else 0)
   assert 1<=fps<=240;t=np.arange(len(x))/fps
  assert 2<=len(x)<=50000 and 0<t[-1]<=600 and np.isfinite(x).all()
  return reduce_motion(x,t)
def reduce_motion(x,t):
 # Preserve rhythm rather than joint identity. First three principal motions become visual cues.
 x=x.astype(float);x-=x.mean(axis=0)
 u,s,v=np.linalg.svd(x,full_matrices=False);result=[]
 for j,limit in enumerate([18,18,9]):
  y=u[:,j]*s[j]*np.sign(v[j,np.argmax(np.abs(v[j]))])
  y=np.clip(y/max(np.max(abs(y)),1e-4),-1,1)*limit
  result.append(np.interp(np.arange(0,t[-1],.02),t,y))
 return np.array(result).T
def infer(blob,shape,count):
 import onnxruntime as ort
 opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1
 net=ort.InferenceSession(blob,sess_options=opt,providers=['CPUExecutionProvider']);i,=net.get_inputs();assert i.shape==shape
 y=net.run(None,{i.name:np.zeros(shape,dtype=np.float32)})[0]
 assert y.size==count and np.isfinite(y).all()
 return {'input':i.name,'shape':shape,'output':net.get_outputs()[0].name,'result_shape':list(y.shape),'max_abs':float(abs(y).max()),'sha256':hashlib.sha256(blob).hexdigest()}
def run(files,core):
 report={};clips={}
 for n,provider,file in [('codance','codance','data/reference_motion_edits_g1_g1_waltz/20260224_001_robot.npz'),('G1_deploy','g1-deploy','deploy_real/high_level_traj/warmup_1.npz')]:
  with zipfile.ZipFile(files/(n+'-main.zip')) as z:
   frames=decode(provider,z.read(n+'-main/'+file))
  tmp=here/(provider+'.motion');np.savetxt(tmp,frames,fmt='%.6f')
  data=subprocess.check_output([core,'preview',tmp],text=True);tmp.unlink()
  clips[provider]=[list(map(int,r.split(',')[1:])) for r in data.splitlines()[1:]]
  report[provider]={'member':file,'preview_frames':len(frames),'max_step':int(np.abs(np.diff(clips[provider],axis=0)).max())}
 with zipfile.ZipFile(files/'G1_deploy-main.zip') as z:
  report['g1-deploy-onnx']=infer(z.read('G1_deploy-main/pretrain/dance_model_170000.onnx'),[1,380],23)
 with zipfile.ZipFile(files/'microduck-main.zip') as z:
  report['microduck-pickup']=infer(z.read('microduck-main/duck-control/models/pickup_detector.onnx'),[1,50,63],1)
  report['microduck-fixture']=infer(z.read('microduck-main/duck-control/tests/fixtures/feedforward.onnx'),[1,61],14)
 for mode in ['sonic-k1','g1-moves']:
  sample=io.BytesIO();np.savez(sample,qpos=np.arange(580).reshape(20,29),joint_pos=np.arange(580).reshape(20,29),fps=50.)
  assert decode(mode,sample.getvalue()).shape==(19,3);report[mode]='shape fixture only'
 (here/'clips.json').write_text(json.dumps(clips,separators=(',',':')))
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('provider',choices=['attachments','codance','sonic-k1','g1-deploy','g1-moves']);p.add_argument('path',type=Path);p.add_argument('target',type=Path);a=p.parse_args()
 if a.provider=='attachments':print(json.dumps(run(a.path,a.target.resolve()),indent=2))
 else:np.savetxt(a.target,decode(a.provider,a.path.read_bytes()),fmt='%.6f')
