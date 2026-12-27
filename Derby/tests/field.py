"""Simulated RX rig, paired serial PTY and prize claim cycle. Never transmits RF."""
import time,os,sys,subprocess,urllib.request as u,urllib.error,json,threading,socketserver,tempfile,select
from pathlib import Path
r=Path(__file__).resolve().parents[1];exe=r/'bin/linux/byobots'
master,slave=os.openpty()
class Rig(socketserver.StreamRequestHandler):
 def handle(self):
  cmd=self.rfile.readline()
  assert cmd.startswith(b'F ') and self.rfile.readline()==b'f\n'
  self.wfile.write(b'RPRT 0\n'+cmd[2:])
s=socketserver.TCPServer(('127.0.0.1',0),Rig)
threading.Thread(target=s.serve_forever,daemon=True).start()
port=s.server_address[1]
p=subprocess.Popen([str(exe),'--profile','2','--port','18545','--modem',os.ttyname(slave),'--rx-port',str(port)],cwd=r,text=True,stdout=subprocess.PIPE)
try:
 p.stdout.readline();url,key=p.stdout.readline().strip().split('#')
 seq=0
 def call(op='prize',ok=True,pilot='A',**params):
  global seq
  seq+=1
  try:
   resp=json.load(u.urlopen(u.Request(url+'control',data=json.dumps(dict(op=op,seq=seq,**params)).encode(),headers={'Authorization':'Bearer '+key,'X-Pilot':pilot,'Content-Type':'application/json'}),timeout=8))
   assert ok,resp
   return resp
  except urllib.error.HTTPError as e:
   assert (not ok) and e.code==400,e.read()
 def agent(tool,**params):
  data={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':tool,'arguments':params}}
  return json.load(u.urlopen(u.Request(url+'mcp',data=json.dumps(data).encode(),headers={'Authorization':'Bearer '+key,'X-Pilot':'AI','Content-Type':'application/json'})))['result']
 rows=json.loads((r/'assets/channels.json').read_text());assert len(rows)==24693
 for i in (1,145,24023,len(rows)):
  assert call('radio',action='lookup',memory=i)==rows[i-1]
  assert call('radio',action='select',memory=i,vfo=1)['vfo'][1]==i
 call('radio',action='select',memory=0,ok=False)
 assert not agent('radio',action='draft',message='peer text').get('isError')
 assert agent('radio',action='send',message='peer text',confirm=True)['isError']
 assert call('radio')['draft']=='peer text'
 call('radio',action='send',message='+++',confirm=True,ok=False)
 call('radio',action='send',message='peer text',confirm=False,ok=False)
 call('radio',action='send',message='peer text',confirm=True)
 assert select.select([master],[],[],1)[0] and os.read(master,90)==b'SOTA3|peer text\n'
 os.write(master,b'SOTA3|manual\nNOTAFRAME\n')
 time.sleep(.02);assert call('radio')['inbox']==['manual'] and call('state')['mode']==0
 print('RX recall with readback, all memory boundaries, MCP draft, operator confirmation and PTY round trip passed')
 call('manual')
 code=call(action='issue',packet='gift')['code']
 call(action='verify',code=code+'a',ok=False)
 call(action='verify',code=code,ok=False,pilot='B')
 assert call(action='verify',code=code)['verified']
 def release(ok=False,clear=True):return call(action='release',code=code,clear=clear,ok=ok)
 release()
 call('pattern',id='mat-hover')
 for i in range(25):time.sleep(.09);state=call('heartbeat')
 assert .4<state['v'][2]<1,state['v'][2]
 assert agent('prize',action='release',code=code,clear=True)['isError']
 release(clear=False)
 assert release(True)['released']
 release();call(action='verify',code=code,ok=False)
 call(action='issue',packet='gift',ok=False)
 call('stop')
 print('Ground lock, wrong owner, invalid claim, AI denial, no clearance, valid airborne simulation, replay lock and reload lock passed')
finally:
 p.terminate();p.wait();s.shutdown();os.close(master);os.close(slave)
