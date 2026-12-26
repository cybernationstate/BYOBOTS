from brain.runtime import Encoder, Student
from brain.transfer import align
import torch,numpy as np,json,sys
from pathlib import Path
torch.manual_seed(748)
p=Path(sys.argv[1]);a=np.load(sys.argv[2]);q=p/'policy'
stu=Student(p/'xtiny',p/'run3/student.npz')
e=Encoder(p/'xtiny',32);e.widen()
x=a['x'];pos=a['positions']
k,h=[i.clone() for i in e.measure(x,pos)]
tr=a['split']==0; d={};labels=[];targets=[]
for name in stu.names:
 r=stu.a;sl,n=r[name+'_slice'];y=torch.tensor(a[name],dtype=torch.float32)
 target,back=align(y[tr],h[tr],int(n))
 print(name,np.max(abs(back.numpy()-r[name+'_back'])))
 d[name]={suffix:r[name+'_'+suffix].tolist() for suffix in ('center','back','mean','slice')}
 labels.append(y.numpy());targets.append(target.numpy())
idx=a['split'].argsort(kind='stable')
np.concatenate([k,h,np.hstack(labels)],axis=1)[idx].astype('<f4').tofile(q/'pairs.f32')
np.hstack(targets).astype('<f4').tofile(q/'targets.f32')
stu.a['delta'].astype('<f4').tofile(q/'delta.f32')
(q/'heads.json').write_text(json.dumps(dict(names=stu.names,heads=d,positions=pos.tolist())))
np.savez(q/'../run3/training.npz',**{f:a[f] for f in a})

