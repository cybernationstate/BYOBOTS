"""Loopback only. No external inference or motion hardware."""
from pathlib import Path
import http.server,threading,subprocess,os,json,time,urllib.request as u,urllib.error,tempfile,ssl
r=Path(__file__).resolve().parents[1]
exe=str(r/'bin/linux/byobots')
def command(cmd,**kwargs):return subprocess.check_output([exe]+cmd,text=True,cwd=r,**kwargs)
class LLM(http.server.BaseHTTPRequestHandler):
 def do_POST(self):
  assert self.path=='/v1/chat/completions'
  a=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  assert a['messages'][0]['content']=='hello'
  self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers()
  self.wfile.write(b'{"choices":[{"message":{"content":"received"}}]}')
server=http.server.HTTPServer(('127.0.0.1',0),LLM)
threading.Thread(target=server.serve_forever,daemon=True).start()
assert json.loads(command(['--ask','hello'],env=dict(os.environ,BYOBOTS_API_ORIGIN='http://127.0.0.1:'+str(server.server_port),BYOBOTS_API_KEY='')))['advice']=='received'
server.shutdown()
print('OpenAI-style loopback fixture passed')
def req(i,method,params):return {'jsonrpc':'2.0','id':i,'method':method,'params':params}
messages=[req(0,'initialize',{}),req(1,'tools/list',{}),req(2,'tools/call',{'name':'catalog','arguments':{}})]
a=[json.loads(line) for line in command(['--mcp'],input=''.join(json.dumps(x)+'\n' for x in messages)).splitlines()]
assert a[0]['result']['serverInfo']['name']=='byobots'
assert len(a)==3 and 'tools' in a[1]['result'] and len(json.loads(a[2]['result']['content'][0]['text']))>=12
print('MCP initialize, tools/list and tools/call passed')
with tempfile.TemporaryDirectory() as t:
 cert,key=str(Path(t)/'test.crt'),str(Path(t)/'test.key')
 subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-keyout',key,'-out',cert,'-days','1','-nodes','-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1'],check=True,capture_output=True)
 ctx=ssl.create_default_context(cafile=cert)
 p=subprocess.Popen([exe,'--port','18548','--cert',cert,'--key',key],text=True,stdout=subprocess.PIPE,cwd=r)
 try:
  p.stdout.readline();url,secret=p.stdout.readline().strip().split('#')
  def call(seq,op='state',owner='A',auth=secret,status=200,route='control',**kw):
   data={'seq':seq,'op':op,**kw} if route=='control' else kw
   try:
    ans=u.urlopen(u.Request(url+route,data=json.dumps(data).encode(),headers={'X-Pilot':owner,'Authorization':'Bearer '+auth,'Content-Type':'application/json'}),timeout=5,context=ctx);assert status==ans.status
    return json.load(ans)
   except urllib.error.HTTPError as e:assert e.code==status,(e.code,status)
  call(1,auth='wrong',status=403);call(2,'manual');call(3,'manual',owner='B',status=400)
  call(4,'patrol');call(4,'manual',status=400);call(5,'frame',axes=[],status=400)
  time.sleep(.54);assert call(6)['mode']==0
  assert call(7,route='mcp',**messages[1])['result']['tools']
  print('Authenticated TLS, two pilots, replay rejection, watchdog and HTTP MCP passed')
 finally:p.terminate();p.wait()
