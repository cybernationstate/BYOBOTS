"""Two real hosts, only PTYs, local KISS emulation and loopback UDP. No RF."""
import base64, json, os, pty, select, socket, subprocess, sys, tempfile, threading, time, tty
from contextlib import ExitStack
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler

root=Path(__file__).resolve().parents[2]
http=build_opener(ProxyHandler({}))

def port(kind=socket.SOCK_STREAM):
    with socket.socket(type=kind) as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]

def start(stack,exe,tmp,i,flags):
    product=("Derby","FoxyBot","Riff-Deck")[i]
    p=subprocess.Popen([str(Path(exe).resolve()),"--root",root/product,
        "--station-dir",Path(tmp)/product,"--port",str(port()),*map(str,flags)],
        stdout=subprocess.PIPE,text=True)
    def end():
        p.terminate()
        p.wait(5)
    stack.callback(end)
    assert "BYOBOTS" in p.stdout.readline()
    host,token=p.stdout.readline().strip().split("/#")
    def api(action,fail=0,bad=False,**data):
        headers={"X-Pilot":"test-pilot","Authorization":"Bearer "+token,
                 "Origin":host if not bad else "https://invalid.example","Content-Type":"application/json"}
        req=Request(host+"/station",json.dumps(dict(action=action,**data)).encode(),headers)
        try:
            with http.open(req,timeout=30) as resp:
                assert not fail,action
                return json.load(resp)
        except HTTPError as e:
            if e.code!=fail:raise RuntimeError(e.read()) from None
    api("status",fail=403,bad=True)
    return api

def restart(exe):
    with tempfile.TemporaryDirectory() as d:
        pw=os.urandom(24).hex()
        with ExitStack() as stack:
            owner=start(stack,exe,d,2,[])
            fingerprint=owner("generate",passphrase=pw)["id"]
        with ExitStack() as stack:
            operator=start(stack,exe,d,2,[])
            assert not operator("status")["unlocked"]
            operator("generate",fail=400)
            operator("public",fail=400)
            operator("unlock",passphrase=pw+"!",fail=400)
            time.sleep(2.1)
            assert operator("unlock",passphrase=pw)["id"]==fingerprint
        print("Locked restart and passphrase recovery passed",flush=True)

def exercise(exe,medium):
    with ExitStack() as stack:
        tmp=stack.enter_context(tempfile.TemporaryDirectory())
        serial,listeners,raw=[],[],bytearray()
        options=[[],[]]
        if medium in ("ip","priority","fallback"):
            a,b=port(socket.SOCK_DGRAM),port(socket.SOCK_DGRAM)
            while a==b:b=port(socket.SOCK_DGRAM)
            for i,(s,d) in enumerate(((a,b),(b,a))):
                options[i]+=["--sg-listen",f"127.0.0.1:{s}","--sg-peer",f"127.0.0.1:{d}"]
        if medium in ("uart","priority"):
            for i in range(2):
                m,s=pty.openpty()
                tty.setraw(s)
                stack.callback(os.close,m)
                stack.callback(os.close,s)
                serial.append(m)
                options[i]+=["--modem",os.ttyname(s),"--allow-data-radio","yes"]
        if medium in ("kiss","fallback"):
            for i in range(2):
                s=stack.enter_context(socket.socket())
                s.bind(("127.0.0.1",0))
                if medium=="kiss":
                    s.listen(1)
                    s.settimeout(15)
                    listeners.append(s)
                options[i]+=["--sg-kiss-port",s.getsockname()[1],"--sg-from",f"BOT{i}","--sg-to",f"BOT{1-i}","--allow-data-radio","yes"]
        a,b=[start(stack,exe,tmp,i,options[i]) for i in range(2)]
        if medium=="kiss":serial=[stack.enter_context(s.accept()[0]).fileno() for s in listeners]
        stop=threading.Event()
        def bridge():
            while not stop.is_set():
                for fd in select.select(serial,[],[],.05)[0]:
                    chunk=os.read(fd,8192)
                    raw.extend(chunk)
                    while chunk:chunk=chunk[os.write(serial[1-serial.index(fd)],chunk):]
        if serial:
            t=threading.Thread(target=bridge,daemon=True)
            t.start()
            stack.callback(t.join,1)
            stack.callback(stop.set)
        assert not a("status")["created"]
        ia=a("generate")["id"]
        ib=b("generate",sign=31,kem=36,passphrase=os.urandom(18).hex())["id"]
        a("generate",fail=400)
        assert os.stat(Path(tmp)/"Derby"/"station.skey").st_mode&0o777==0o600
        for own,peer,fp in [(a,b,ib),(b,a,ia)]:
            block=peer("public")["block"]
            assert own("inspect",block=block)["id"]==fp
            own("trust",block=block,fingerprint=fp,verified=False,name="peer",fail=400)
            own("trust",block=block,fingerprint=fp,verified=True,name="peer")
        data={"kind":"chat","body":"a private note 🛰","to":ib}
        a("send",confirm=False,fail=400,**data)
        a("send",confirm=True,fail=400,route="invalid",**data)
        if medium=="ip":a("send",confirm=True,fail=400,**data)
        if medium=="offline":
            a("send",confirm=True,allowIP=True,fail=400,**data)
            for kind,size in [("chat",0),("location",0),("voice",8000),("file",131072),("sstv",320*256),("video",64*48*4),("image",160*120)]:
                body=base64.b64encode(os.urandom(size)).decode() if size else ('{"lat":41,"lon":-72}' if kind=="location" else data["body"])
                envelope=a("export",kind=kind,body=body,to=ib)["block"]
                assert "a private note" not in envelope
                b("import",block=envelope[:160]+"!"+envelope[161:],fail=400,**{"from":ia})
                for _ in range(2):b("import",block=envelope,**{"from":ia})
                result=b("read",**b("status")["inbox"][-1])
                assert result["kind"]==kind and result["body"]==body
            assert len(b("status")["inbox"])==7
            log=b("activity")
            assert len(log["log"])==7 and log["skipped"]==0 and log["links"]=={"Offline":7}
            assert log["sites"][0]["grid"]=="FN41aa"
            assert b"a private note" not in (Path(tmp)/"FoxyBot"/"received.json").read_bytes()
            print(medium,"verified replay protection, packet authentication and seven payloads",flush=True)
            return
        task=a("send",**data,confirm=True,allowIP=True)
        assert task["first"]=={"priority":"RF-03","uart":"RF-03","ip":"IP fallback","kiss":"Local KISS","fallback":"Local KISS"}[medium]
        deadline=time.monotonic()+75
        while time.monotonic()<deadline:
            report=a("status")
            if report["sent"][0]["state"].startswith("Delivered"):break
            time.sleep(.15)
        assert report["sent"][0]["state"].startswith("Delivered"),report["sent"][0]["state"]
        letter=b("status")["inbox"]
        assert len(letter)==1 and b("read",**letter[0])["body"]==data["body"]
        assert letter[0]["via"]==("IP fallback" if medium=="fallback" else task["first"])
        if serial:assert len(raw)>8000 and b"a private note" not in raw and b"PRIVATE" not in raw
        print(medium,report["sent"][0]["state"],flush=True)

if __name__=="__main__":
    restart(sys.argv[1])
    for mode in sys.argv[2:] or ("offline","ip","fallback","kiss","priority"):
        exercise(sys.argv[1],mode)
