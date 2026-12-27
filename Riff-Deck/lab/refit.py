"""Reproduce the synthetic edit in C++, export to an isolated student-only directory,
then compare the ONNX predictions in a fresh C++ process with no donor directory."""
import argparse, subprocess, json, sys, os, shutil, tempfile
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('fresh',type=Path);out=p.parse_args().fresh.resolve()
if out.exists():raise FileExistsError('Choose a new directory')
exe=r/'bin/linux/byobots'
def run(*a):return json.loads(subprocess.check_output([str(exe),*map(str,a)],text=True,cwd=r))
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);(t/'models/run3').mkdir(parents=True)
 fit=run('--fit','--output',t/'delta.f32')
 assert fit['result']['eligible'] and fit['result']['synthetic']
 with np.load(r/'models/run3/student.npz',allow_pickle=False) as pack:
  a={k:v for k,v in pack.items()}
 new=np.fromfile(t/'delta.f32','<f4').reshape(128,544)
 error=float(np.max(np.abs(a['delta']-new)))
 if not error<5e-5:raise ValueError('Does not reproduce the supplied synthetic checkpoint')
 a['delta']=new;np.savez(t/'models/run3/student.npz',**a)
 shutil.copytree(r/'models/xtiny',t/'models/xtiny')
 subprocess.run([sys.executable,str(r/'lab/export.py'),str(t/'models'),str(r/'models/run3/training.npz'),'--eeg'],check=True)
 shutil.copy(r/'models/policy/heads.json',t/'models/policy')
 (t/'assets').mkdir();shutil.copy(r/'assets/deck.json',t/'assets')
 shutil.copy(r/'product.json',t)
 (t/'bin/linux').mkdir(parents=True)
 shutil.copy(r/'bin/linux/libonnxruntime.so',t/'bin/linux')
 orig=run('--infer','student');test=run('--root',t,'--infer','student')
 diff=max(float(np.max(np.abs(np.subtract(v,test['predictions'][k])))) for k,v in orig['predictions'].items())
 assert test['cue']==orig['cue'] and test['donor_sessions']==0 and diff<.001
 report=dict(fit=fit,donor_sessions=test['donor_sessions'],max_abs_weight_error=error,fixture_max_abs_error=diff,cue=test['cue'])
 out.mkdir();(out/'models').mkdir();shutil.copytree(t/'models/policy',out/'models/policy')
 for name in ['assets','bin']:shutil.copytree(t/name,out/name)
 shutil.copy(t/'product.json',out)
 (out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
