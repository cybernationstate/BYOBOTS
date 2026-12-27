from pathlib import Path
import hashlib,tempfile,sys,io
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import weights
blob=b'GGUF'+bytes(range(255))*3
meta=dict(bytes=len(blob),digest=hashlib.sha256(blob).hexdigest())
class Response(io.BytesIO):
 def __init__(self,offset=0):
  self.status=206 if offset else 200
  self.headers={'Content-Range':f'bytes {offset}-{len(blob)-1}/{len(blob)}'}
  super().__init__(blob[offset:])
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'weights.gguf'
 p.with_suffix('.gguf.part').write_bytes(blob[:77])
 def resume(row,offset):
  assert offset==77
  return Response(offset)
 weights.fetch(meta,p,resume)
 assert weights.check(p,meta)
 weights.fetch(meta,p,lambda *_:sys.exit('unexpected network'))
 p.write_bytes(bytes(len(blob)))
 assert not weights.check(p,meta)
 try:weights.fetch(meta,p)
 except ValueError:pass
 else:raise RuntimeError('clobbered other data')
 print('Range resume, SHA-256, existing-file protection and cache passed')
