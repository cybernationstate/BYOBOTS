"""Stand-alone Python 3 probe for DigiPi 2.0-1 and a read-only host adapter."""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess
import time
import urllib.request

REVISION="c2d19022582d8bd64efb53b8ab50e327a3a378d4"
NAMES=("openwebrx-digipi","rtlsdr-igate","uhf-node","uhf-tnc","pcsi","mmbr","xastir","varafm","varahf")
STATES=("active","inactive","activating","failed","absent","unknown")
REPORTS=("wwv","advisory-outlook","discussion","weekly","3-day-forecast",
         "3-day-geomag-forecast","3-day-solar-geomag-predictions")
HASHES={
    "launchers/openwebrx.conf": "d845e0d731133147c84bc936a5778ddf87b39fce2096b55332cce1224694e4eb",
    "node/space.py": "0fa806ca348ead5993d744de56dba6c18a720b379d0760c7c4b307f9105978ca",
    "services/mmbr.service": "5e394ac9660e8010623deec5839c63db8710258ac8adbfc588391947142d7414",
    "services/openwebrx-digipi.service": "142ee6dda129efb6e3ce435682fb24453656e6f03cc7904249c3b3f6f870e500",
    "services/pcsi.service": "f094537f95de8bdf6bcbce9fc7b0ed0e8f0623da012df8665b616b532ee3775d",
    "services/rtlsdr-igate.service": "36a61fefb2640e315c5fe92ff4e116de3fb700bc962ba8488cb71fee6aa1da1d",
    "services/uhf-node.service": "db4459037202a7238b09cfa2e35a3a472334fae53bc290dd972ed274d5ca9a26",
    "services/uhf-tnc.service": "5a7f9f4136776aad1aa620b8606c2e67a1e19fb37a3098628841ebfe1fa6bf1b",
    "services/varafm.service": "0ed38f53f9da13af97bb882a84c5ed64af6fc1fa257665ef56ee26ebb609601b",
    "services/varahf.service": "46bbd718bfab8b6fdcb3a81b06a2c95d76e485261b534cd33fe9f08b673a5800",
    "services/xastir.service": "006d3880db5219c9d240b25aa205f36b54cecd9ef00dcec9ae9550a02d3e2338"
}

def inspect_checkout(root):
    for name,expected in HASHES.items():
        if hashlib.sha256((Path(root)/name).read_bytes().rstrip()).hexdigest()!=expected:
            raise ValueError("Review DigiPi Plus checkout changes before enabling the bridge")
    conf=configparser.ConfigParser()
    conf.read(Path(root)/"launchers/openwebrx.conf")
    return conf.getint("web","port")

def state(name):
    if name not in NAMES:
        raise ValueError("Unknown unit")
    r=subprocess.run(["systemctl","show",name+".service","--property=LoadState,ActiveState"],
                      timeout=2,capture_output=True,text=True)
    info=dict(s.split("=",1) for s in r.stdout.splitlines() if "=" in s)
    if info.get("LoadState")=="not-found":
        return "absent"
    val=info.get("ActiveState")
    return val if val in STATES else "unknown"

def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1",port),timeout=.5):
            return True
    except OSError:
        return False

def probe(root,read=state,reachable=port_open):
    port=inspect_checkout(root)
    units={name:read(name) for name in NAMES}
    return dict(revision=REVISION,units=units,web=bool(reachable(port)),
                weather=list(REPORTS),timestamp=int(time.time()))

def clean(obj):
    if (obj.get("revision")!=REVISION or set(obj["units"])!=set(NAMES) or
        any(s not in STATES for s in obj["units"].values()) or
        type(obj["web"])!=bool or abs(int(obj["timestamp"])-time.time())>65 or
        obj.get("weather")!=list(REPORTS)):
        raise ValueError("Untrusted, incomplete or stale receiver report")
    return dict(revision=REVISION,units={k:obj["units"][k] for k in NAMES},web=obj["web"],
                shared_sdr_warning=all(obj["units"][k]=="active" for k in NAMES[:2]),
                weather=list(REPORTS),timestamp=int(obj["timestamp"]),transmit_control=False)

def snapshot(host):
    # Endpoint is a local SSH config alias, never a caller-supplied command or destination.
    if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,50}",host):
        raise ValueError("Invalid SSH alias")
    data=subprocess.run(["ssh","-T","-oBatchMode=yes","-oStrictHostKeyChecking=yes",
        "-oClearAllForwardings=yes","-oConnectTimeout=4",host,
        "python3 /home/pi/ssotabots_probe.py --root /home/pi/digipi_plus"],
        capture_output=True,timeout=12,check=True).stdout
    if len(data)>8192:
        raise ValueError("Bad receiver response")
    return clean(json.loads(data))

def weather(topic,opener=None):
    # Same seven SWPC text products as DigiPi Plus node/space.py.
    if topic not in REPORTS:
        raise ValueError("Invalid product")
    url="https://services.swpc.noaa.gov/text/"+topic+".txt"
    if opener is None:
        class Direct(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args):
                return None
        opener=urllib.request.build_opener(Direct).open
    with opener(url,timeout=6) as f:
        raw=f.read(16384)
    return dict(source=url,report=raw.decode("utf-8","replace"),truncated=len(raw)==16384,
                external_data=True)

class Radio:
    def __init__(self,host=None,weather_enabled=False):
        self.host=host
        self.weather_enabled=weather_enabled
        self.current=None
        self.last_weather=-1e6

    def poll(self):
        self.current=snapshot(self.host)

    def read(self,topic="status"):
        if not self.host:
            return {"radio":"disabled"}
        try:
            info=clean(self.current)
        except Exception:
            return {"radio":"unavailable"}
        if topic=="status":
            return {"radio":"ready",**info,"weather_enabled":self.weather_enabled}
        if not self.weather_enabled or time.monotonic()-self.last_weather<10:
            return {"radio":"weather disabled or rate limited"}
        self.last_weather=time.monotonic()
        return weather(topic)

    def monitor(self,report=None):
        while True:
            try:
                self.poll()
                if report:
                    report(self.current)
            except Exception:
                self.current=None
            time.sleep(25)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=Path("/home/pi/digipi_plus"))
    print(json.dumps(probe(p.parse_args().root)))
