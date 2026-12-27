"""Lossless repeater memory compiler. Preserve source sequence and duplicates."""
import json, zipfile, sys, hashlib, collections
from pathlib import Path
from decimal import Decimal
assets=Path(__file__).resolve().parents[1]/'assets'
f=assets/'radio_frequency_bands.zip'
def hz(x):
 n=Decimal(x or '0')*1000000
 assert int(n)==n and 0<=n<10**10
 return int(n)
def make(z):
 rows=[]; sources=[]
 for file in sorted(i for i in z.namelist() if i.endswith('.json')):
  j=json.loads(z.read(file));assert int(j['count'])==len(j['results'])
  sources.append([file,len(rows)+1,len(j['results'])])
  for x in j['results']:
   modes=[k for k in ('FM Analog','D-Star','DMR','M17','NXDN','APCO P-25','System Fusion','Tetra') if x.get(k)=='Yes']
   rows.append([len(rows)+1,'GMRS' if 'rbgmrs-' in file else 'Amateur',*[str(x.get(k) or '') for k in ('Country','State','Nearest City','Callsign')],hz(x['Frequency']),hz(x['Input Freq']),*[str(x.get(k) or '') for k in ('PL','TSQ','Operational Status','Use')],', '.join(modes),x['Rptr ID'],x.get('FM Bandwidth',''),x.get('Last Update',''),x.get('State ID',''),x.get('DMR Color Code','')])
 return rows,sources
rows,sources=make(zipfile.ZipFile(f))
dump=json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()
info=dict(files=len(sources),records=len(rows),source_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),memory_sha256=hashlib.sha256(dump).hexdigest(),fields='memory service country region city callsign outputHz inputHz PL TSQ status access modes repeaterID fmBandwidth updated stateID dmrColor'.split(),banks=sources,status=collections.Counter(x[10] for x in rows),access=collections.Counter(x[11] for x in rows),service=collections.Counter(x[1] for x in rows))
for dst,content in [('channels.json',dump),('banks.json',json.dumps(info,indent=2).encode())]:
 if '--check' in sys.argv:assert (assets/dst).read_bytes()==content
 else:(assets/dst).write_bytes(content)
print(info['files'],info['records'],info['status'],info['access'],info['service'])
