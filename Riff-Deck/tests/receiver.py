import json,subprocess,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[1]
def test(mode="USB",**options):
 with tempfile.TemporaryDirectory() as t:
  f=Path(t)/'rx.json'
  f.write_text(json.dumps(dict(op='skill',receiver=dict(mode=mode,agc='off',**options))))
  j=json.loads(subprocess.check_output([str(r/'bin/linux/byobots'),'--job',str(f)],cwd=r))
  assert not j['tx'] and 0<=j['peak']<=1
  return j
a=test();b=test('LSB')
assert abs(a['rms']-b['rms'])<1e-7 and a['high_side_hz']-b['high_side_hz']==3000
assert abs(test(pad=True)['rms']/a['rms']-.1)<1e-6
assert test(notch=1000)['rms']<.22*a['rms']
assert test('CW',width=250)['rms']>.1
assert test('NBFM')['width']==15000
assert test(iq=[4,0]*256)['blanked']==256
print('C++ IF bench passed • sideband symmetry, LO, pad, notch, CW, FM, blanker')
