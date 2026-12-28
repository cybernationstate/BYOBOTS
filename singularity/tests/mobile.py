"""Mobile browser with artificial capture devices and disposable local identities."""
import os,sys,subprocess,tempfile,wave
from pathlib import Path
from contextlib import ExitStack
from playwright.sync_api import sync_playwright
from links import root,port

def demo(exe):
 with ExitStack() as stack:
    tmp=stack.enter_context(tempfile.TemporaryDirectory())
    chromium=stack.enter_context(sync_playwright()).chromium
    browser=chromium.launch(executable_path=os.getenv("CHROMIUM_PATH","/usr/bin/chromium"),
        args=["--enable-unsafe-swiftshader","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
    stack.callback(browser.close)
    errors=[]
    def phone(name):
        p=subprocess.Popen([str(Path(exe).resolve()),"--root",root/name,"--port",str(port()),"--station-dir",tmp+"/"+name],stdout=subprocess.PIPE,text=True)
        stack.callback(p.wait,10)
        stack.callback(p.terminate)
        assert "BYOBOTS" in p.stdout.readline()
        url=p.stdout.readline().strip()
        view=browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True)
        view.set_default_timeout(25000)
        view.on("pageerror",lambda e:errors.append(e.name+": "+e.message[:80]))
        view.goto(url)
        view.wait_for_function("document.getElementById('link').textContent==='Paired'")
        view.click("#apps")
        view.click("#sg-launch")
        assert view.inner_text("#sg-create")=="Create key pair"
        view.click("#sg-create")
        fingerprint=view.inner_text("#sg-fp")
        view.wait_for_function("document.getElementById('sg-public')?.value.length>1000")
        assert len(fingerprint)==64
        assert view.evaluate("document.querySelector('#popup').scrollWidth<=document.querySelector('#popup').clientWidth+1")
        print(name,"created keys",flush=True)
        return view,view.input_value("#sg-public"),fingerprint
    a,pa,ida=phone("Derby")
    b,pb,idb=phone("FoxyBot")
    for view,who,pub,fp in ((a,"Forest",pb,idb),(b,"Rink",pa,ida)):
        view.fill("#sg-alias",who)
        view.fill("#sg-key",pub)
        view.click("#sg-inspect")
        view.wait_for_selector("#sg-trustbox",state="visible")
        assert view.inner_text("#sg-theirs")==fp
        view.check("#sg-match")
        view.click("#sg-trust")
        view.wait_for_selector("#sg-body")
    def transfer(open_first=True):
        with a.expect_download() as event:a.click("#sg-export")
        letter=event.value.path().read_text()
        assert "See you on the trail!" not in letter
        b.click("#sg-Links")
        b.fill("#sg-import",letter)
        b.click("#sg-open")
        if open_first:b.locator("#sg-mail button").first.click()
    a.fill("#sg-body","See you on the trail!")
    transfer()
    assert b.inner_text("#sg-detail")=="See you on the trail!"
    print("Two phones verified contacts and signed mail",flush=True)
    a.select_option("#sg-kind","sstv")
    a.set_input_files("#sg-photo",str(root/"images"/"BYOBOTS-Party.jpg"))
    a.wait_for_selector("#sg-preview",state="visible")
    a.wait_for_function("document.getElementById('sg-meter')?.innerText.includes('81920')")
    transfer()
    with b.expect_download(timeout=30000) as event:b.click("#sg-wave")
    with wave.open(str(event.value.path())) as f:
        assert (f.getnchannels(),f.getsampwidth(),f.getframerate())==(2,3,96000)
        assert f.getnframes()==round(96000*(.91+256*.446446))
    print("RGB332 scan and Martin M1 WAV export passed",flush=True)
    for kind,control in (("video","#sg-pause"),("voice","#sg-play")):
        a.select_option("#sg-kind",kind)
        a.click("#sg-record")
        a.wait_for_function("document.getElementById('sg-meter')?.textContent.startsWith('Ready')")
        transfer()
        b.click(control)
        if kind=="video":
            assert b.inner_text(control)=="Play"
            assert b.locator('#sg-canvas').evaluate('e => e.width === 64 && e.height === 48')
        print(kind,"capture, encrypted transfer and playback controls passed",flush=True)
    a.select_option("#sg-kind","location")
    a.fill("#sg-lat","41")
    a.fill("#sg-lon","-72")
    transfer(False)
    b.click("#sg-activity")
    assert "FN41aa" in b.text_content("#sg-sites")
    b.select_option("#sg-filter","location")
    assert b.locator("#sg-events button").count()==1
    b.click("#sg-events button")
    assert "FN41aa" in b.inner_text("#sg-detail")
    print("Verified offline station log, shared position and filters",flush=True)
    a.click("#close")
    a.click("#radio")
    a.click("#stationInbox")
    a.wait_for_selector("#sg-activity")
    a.click("#close")
    a.click("#radio")
    a.fill("#outbox","On the trail")
    a.check("#txOK")
    a.click("#tx")
    assert a.input_value("#sg-body")=="On the trail"
    print("Private inbox and radio draft handoff passed",flush=True)
    a.close()
    b.close()
    c,pc,idc=phone("Riff-Deck")
    c.click("#sg-Links")
    assert "RF-03" in c.inner_text("#sg")
    assert not errors,errors

if __name__=="__main__":demo(sys.argv[1])
