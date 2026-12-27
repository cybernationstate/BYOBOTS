import hashlib,json,math,collections
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'assets'
deck=json.loads((p/'deck.json').read_text())
axes=json.loads((p/'axes.json').read_text())
for i,d in enumerate(deck):
 identical=collections.defaultdict(list)
 for k,item in d.items():
  f=item['frames']
  assert item['fps']>0 and len(f)>1
  assert all(len(frame)==len(axes[i]) and all(math.isfinite(x) and abs(x)<=1 for x in frame) for frame in f)
  identical[hashlib.sha256(json.dumps(f).encode()).digest()].append(k)
 duplicates=[set(g) for g in identical.values() if len(g)>1]
 assert all(group in [{'bittle-calib','bittle-zero'},{'bittle-up','bittle-balance'}] for group in duplicates),duplicates
 print(i,'menu',len(d),'distinct trajectories',len(identical),'aliases',duplicates)
for k in ('trot','paw','crawl','bow'):
 f=deck[1][k]['frames']
 assert max(abs(a) for row in f for a in row[10:22])>.01
 assert len({tuple(row[10:22]) for row in f})>=5
assert len(deck[2])==13 and .4<1.35*sum(x[3] for x in deck[2]['mat-hover']['frames'])/20<1
assert len(deck[0])==28 and len(deck[1])==65

assert [len(t) for t in axes] == [28,32,16,10]
for key in ['rink-step','toe-jam','slalom']:
 f=deck[0][key]['frames']
 assert all(any(abs(row[j])>.1 for row in f) for j in range(22,28))
 assert not any(f[0]+f[-1])
assert len({tuple(r[23:]) for r in deck[1]['fan-wave']['frames']})>50
