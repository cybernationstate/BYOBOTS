from pathlib import Path
import hashlib
root=Path(__file__).resolve().parents[1]
for i,line in enumerate((root/'SHA256SUMS').read_text().splitlines(),1):
 digest,path=line.split('  ',1)
 f=(root/path).resolve()
 if root not in f.parents or not f.is_file():raise ValueError(path)
 h=hashlib.sha256()
 with f.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1048576),b''):h.update(chunk)
 if h.hexdigest()!=digest:raise ValueError(path)
print(i,'release files match')
