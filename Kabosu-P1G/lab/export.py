"""Export CPU models to ONNX. Pass the supplied models folder, synthetic data and the original brain package via PYTHONPATH."""
from pathlib import Path
import torch,sys,json,numpy as np,onnxruntime as rt
p=Path(sys.argv[1]); out=p/'policy'
out.mkdir(exist_ok=True)
class Go(torch.nn.Module):
 def __init__(self):
  super().__init__()
  self.z=torch.jit.load(str(p/'quadrunners/adaptation_module_latest.jit'),map_location="cpu")
  self.head=torch.jit.load(str(p/'quadrunners/body_latest.jit'),map_location="cpu")
 def forward(self,x):
  return self.head(torch.cat([x,self.z(x)],dim=1))
def export(name,op,x):
 dst=out/(name+'.onnx')
 op.eval();expected=op(x).detach().cpu().numpy();print(name,expected.shape,flush=True)
 with torch.no_grad():torch.onnx.export(op,(x,),str(dst),dynamo=False,opset_version=18,input_names=['obs'],output_names=['out'],external_data=False)
 import onnx
 m=onnx.load(dst)
 for n in m.graph.node:
  if n.op_type=='Transpose':
   for attr in n.attribute:
    if attr.name=='perm':
     p=list(attr.ints);attr.ints[:]=[i%len(p) for i in p]
 onnx.save(m,dst)
 opt=rt.SessionOptions();opt.intra_op_num_threads=2
 net=rt.InferenceSession(str(dst),opt,providers=['CPUExecutionProvider'])
 y=net.run(None,{'obs':x.detach().cpu().numpy()})[0]
 print('Max diff',name,np.max(np.abs(expected-y)),flush=True)
 np.testing.assert_allclose(expected,y,atol=3e-4,rtol=2e-4)
torch.manual_seed(17)
if '--quad' in sys.argv:
 op=Go().eval();x=torch.randn(1,2100)
 export('go1',torch.jit.trace(op,x),x)
 export('himloco',torch.jit.load(str(p/'quadrunners/himloco.pt'),map_location="cpu"),torch.randn(1,270))
if '--eeg' in sys.argv:
 from brain.runtime import Student
 torch.nn.functional.rms_norm=lambda input,normalized_shape,weight=None,eps=None: (input*torch.rsqrt(input.square().mean(dim=-1,keepdim=True)+(eps if eps is not None else torch.finfo(input.dtype).eps)))*(weight if weight is not None else 1.)
 stu=Student(p/'xtiny',p/'run3/student.npz')
 a=np.load(sys.argv[2],allow_pickle=False)
 print(stu.encoder.net,flush=True)
 class Brain(torch.nn.Module):
  def __init__(self):
   super().__init__();self.net=stu.encoder.net;self.register_buffer('pos',torch.tensor(a['positions'],dtype=torch.float32)[None]);self.out=[]
   def collect(mod,args,r):self.out.append(r)
   stu.encoder.block.register_forward_hook(collect)
  def forward(self,x):
   self.out.clear()
   self.net(x=x,channel_positions=self.pos)
   return self.out[-1].reshape(1,-1,128).mean(1)
 b=Brain().eval()
 x=torch.tensor(a['x'][a['split']==2][:1],dtype=torch.float32)
 x.numpy().tofile(out/'demo.f32')
 export('student',b,x)

