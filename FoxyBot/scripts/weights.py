"""Verified dependencies. Python 3.10+ standard library. No model code is run."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, time, urllib.request, sys
from pathlib import Path
here=Path(__file__).resolve().parent
catalog=json.loads((here/'weights.json').read_text())
plugin='https://github.com/theSharque/ComfyUI-ACE-Flash-Cpp-Q4.git'
revision='a0466dd3f1d726245a0a490f367b3263fd849527'
def check(p,r):
 if not p.is_file() or p.stat().st_size!=r['bytes']:return False
 if len(r['digest'])==64: h=hashlib.sha256()
 else:h=hashlib.sha1(('blob '+str(r['bytes'])+'\0').encode())
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()==r['digest']
def url(r):
 return 'https://huggingface.co/'+r['source']+'/resolve/'+r['revision']+'/'+r['path']
def request(r,start,end=None):
 h={'Accept-Encoding':'identity','User-Agent':'SOTABOTS-weight-installer/3'}
 if start or end is not None:h['Range']=f'bytes={start}-'+(str(end) if end is not None else '')
 return urllib.request.urlopen(urllib.request.Request(url(r),headers=h),timeout=90)
def fetch(r,p,opener=request):
 if check(p,r):return
 if p.exists():raise ValueError(f'Unexpected existing file {p}. Move it aside to continue.')
 p.parent.mkdir(parents=True,exist_ok=True)
 temp=p.with_suffix(p.suffix+'.part')
 for i in range(4):
  offset=temp.stat().st_size if temp.exists() else 0
  if offset==r['bytes'] and check(temp,r):break
  if offset>=r['bytes']:temp.unlink();offset=0
  if shutil.disk_usage(p.parent).free<r['bytes']-offset+128*1024**2:raise ValueError('Insufficient free space for '+str(p))
  try:
   with opener(r,offset) as h:
    if h.status==200:offset=0
    elif h.status!=206 or not h.headers.get('Content-Range','').startswith(f'bytes {offset}-'):raise ValueError('Server gave a different byte range')
    with temp.open('ab' if offset else 'wb') as f:
     while chunk:=h.read(1024*1024):
      if f.tell()+len(chunk)>r['bytes']:raise ValueError('Oversize download')
      f.write(chunk);print(f'\r{p.name}  {100*f.tell()/r["bytes"]:.1f}%',end='',flush=True)
   print()
   if not check(temp,r):raise OSError('Incomplete download or checksum mismatch')
   break
  except OSError:
   if i==3:raise
   time.sleep(2**i)
 if not check(temp,r):raise ValueError('Integrity check failed')
 os.replace(temp,p)
def install_plugin(c):
 target=c/'custom_nodes'/'ComfyUI-ACE-Flash-Cpp-Q4'
 if not target.exists():
  target.parent.mkdir(parents=True,exist_ok=True)
  subprocess.run(['git','clone','--no-checkout',plugin,str(target)],check=True)
  subprocess.run(['git','-C',str(target),'checkout','--detach',revision],check=True)
 if subprocess.check_output(['git','-C',str(target),'rev-parse','HEAD'],text=True).strip()!=revision:raise ValueError('Existing node revision differs. Preserved it.')
 print('ComfyUI example',target/'workflows/ace-flash-example.json')
def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('groups',nargs='*',default=['qwen','projector','ace'],help='qwen projector ace alpamayo')
 a.add_argument('--directory',type=Path,default=here.parent/'weights')
 a.add_argument('--comfy',type=Path,help='Existing ComfyUI root. Installs pinned extension unless --weights-only.')
 a.add_argument('--weights-only',action='store_true')
 a.add_argument('--accept',action='store_true',help='Accept the upstream model terms after reviewing the links.')
 mode=a.add_mutually_exclusive_group()
 for arg in ['plan','verify','probe','install']:mode.add_argument('--'+arg,action='store_true')
 o=a.parse_args()
 unknown=set(o.groups)-{r['group'] for r in catalog}
 if unknown:a.error('unknown group '+str(unknown))
 if o.install and not o.accept:a.error('Review terms with --plan, then use --install --accept')
 if o.install and 'ace' in o.groups and not o.weights_only:
  if not o.comfy or not (o.comfy/'main.py').is_file():a.error('Supply --comfy PATH to ComfyUI or use --weights-only')
  if not shutil.which('git'):a.error('Install Git for the pinned node, or use --weights-only')
 rows=[r for r in catalog if r['group'] in o.groups];print(f'{sum(r["bytes"] for r in rows)/1e9:.3f} GB in selection')
 if 'ace' in o.groups:print('ACE Music V1 Flash community terms https://huggingface.co/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE\nNode',plugin,revision)
 bad=[]
 for r in rows:
  base=(o.comfy or o.directory/'ComfyUI') if r['group']=='ace' else o.directory
  p=base/r['file'];print(r['group'],r['bytes'],'bytes',p,url(r))
  if o.probe:
   try:
    with request(r,0,1023 if r['bytes']>=1024 else r['bytes']-1) as f:
     b=f.read(1024)
     if (p.suffix=='.gguf' and b[:4]!=b'GGUF') or len(b)!=min(r['bytes'],1024):raise ValueError('invalid header')
     print('Header received. No full checksum in probe mode.')
   except Exception as exc:print(exc);bad.append(r['file'])
  if o.install:fetch(r,p)
  if o.verify and not check(p,r):bad.append(r['file'])
 if bad:raise SystemExit('Missing, invalid or unreachable files '+str(bad))
 if o.install and 'ace' in o.groups and not o.weights_only:install_plugin(o.comfy)
if __name__=='__main__':main()
