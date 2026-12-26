"""Publish only the tagged source bundle to a NEW private repository of the signed-in gh user."""
import json,subprocess,tempfile,pathlib
p=pathlib.Path(__file__).resolve().parents[1]
name='sotabots-'+json.loads((p/'product.json').read_text())['name'].lower()
def run(*args):subprocess.run(args,check=True)
if __name__=='__main__':
 run('gh','auth','status')
 owner=subprocess.check_output(['gh','api','user','--jq','.login'],text=True).strip()
 with tempfile.TemporaryDirectory() as tmp:
  run('git','clone','--branch','main',str(p/'source.bundle'),tmp)
  run('git','-C',tmp,'remote','remove','origin')
  run('gh','repo','create',owner+'/'+name,'--private','--source',tmp,'--remote','origin','--push')
  run('git','-C',tmp,'push','origin','--tags')
  print('https://github.com/'+owner+'/'+name)
