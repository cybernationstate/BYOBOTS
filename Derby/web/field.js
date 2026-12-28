// Local station memory and operator-supervised peer traffic
let memories=null,peer={modem:false,receiver:false,inbox:[],vfo:[1,1],slot:0,draft:''};
async function bank(){
 if(!memories){
  const stream=new Blob([bytes(channelPack)]).stream().pipeThrough(new DecompressionStream('gzip'));
  memories=await new Response(stream).json()
 }
 return memories
}
function bind(id,f,output='result'){
 $(id).onclick=async()=>{
  try{await f()}catch(e){if($(output))$(output).textContent=e.message;else toast(e.message)}
 }
}
async function radioTool(){
 modal('Radio · off-grid','<p>Loading station memories…</p>');
 const rows=await bank();
 if(online)try{peer=await send('radio',{action:'status'})}catch(e){modal('Radio','<p>Could not synchronize. Check pairing.</p>');return}
 const mhz=n=>(n/1e6).toFixed(6).replace(/0{1,3}$/,'');
 modal('Radio · off-grid',`<div class=field>
 <small>Receiver / ${rows.length.toLocaleString('en-US')} memories</small>
 <div class=twos><input id=searchRadio placeholder="City, callsign, MHz, #ID" aria-label="Search memories"><select id=service aria-label="Radio service"><option value="">All services</option><option>Amateur</option><option>GMRS</option></select></div>
 <div class=twos><button id=openOnly>All listings</button><button id=slot>VFO A</button></div>
 <select id=mem aria-label="Channel memory"></select><div class=twos><button id=prevMem>Previous</button><button id=nextMem>Next</button></div>
 <p id=channel></p><button id=tune class=on>${peer.receiver?'Tune RX and check frequency':'Store in virtual VFO'}</button>
 <p id=tuned></p>
 <details><summary>Receiver lab · simulated IF</summary><p>Test synthetic 48 kHz I/Q in the paired C++ host. These settings leave the radio hardware unchanged.</p>
 <div class=twos><select id=rxmode aria-label="Mode"><option>USB</option><option>LSB</option><option>CW</option><option>NBFM</option></select><select id=rxwidth aria-label="Bandwidth"><option value=2400>2.4 kHz</option><option value=1800>1.8 kHz</option><option value=500>500 Hz</option><option value=250>250 Hz</option></select></div>
 <div class=twos><select id=rxagc aria-label="AGC"><option value=slow>Slow AGC</option><option value=fast>Fast AGC</option><option value=off>AGC off</option></select><label><input id=rxpad type=checkbox>20 dB pad</label></div>
 <label>Passband ±1500 Hz<input id=pbt type=number min=-1500 max=1500 value=0></label><label>RIT ±9900 Hz<input id=rit type=number min=-9900 max=9900 value=0></label><label>Notch in Hz<input id=notch min=0 max=8000 type=number value=0></label>
 <button id=rxrun>Run receiver test</button><p id=rxresult></p></details>
 <small>Message draft</small>
 ${window.openStation?'<button id=stationInbox>Open private inbox</button>':'<p>Pair with the Linux station for private messages. Offline messages stay here.</p>'}
 <p>Channel recall never transmits.</p>
 <input id=outbox maxlength=64 placeholder="Message · 64 ASCII characters" aria-label="Peer message">
 <div class=twos><button id=compose>AI draft</button><button id=refreshPeer>Refresh draft</button></div>
 <button id=acceptDraft hidden>Use draft</button><p id=proposed></p>
 <label><input type=checkbox id=txOK> I reviewed this draft</label>
 <button class=on id=tx>${window.openStation?'Review in The Singularity':'Test local message'}</button><p id=result role=status></p><pre id=inbox></pre></div>`);
 if($('stationInbox'))bind('stationInbox',()=>window.openStation());
 let start=0,filtered=rows,openOnly=false,slot=peer.slot;
 function detail(){
  const r=rows[Number($('mem').value)-1];$('tune').disabled=!r;
  $('channel').textContent=r?[r[4]+', '+r[3]+' · '+r[2],r[10]+' · '+(r[11]||'Unlisted access')+' · '+r[1], 'RX '+mhz(r[6])+' MHz / input '+(r[7]?mhz(r[7]):'—'), 'PL '+(r[8]||'—')+'   TSQ '+(r[9]||'—')+'   '+(r[12]||'Mode unknown')+' '+(r[14]||''), 'Updated '+(r[15]||'unknown')].join('\n'):'No matches'
 }
 function view(){
  $('mem').replaceChildren(...filtered.slice(start,start+90).map(r=>new Option('#'+r[0]+' · '+mhz(r[6])+' · '+r[5]+' / '+r[4],r[0])));
  $('prevMem').disabled=start===0;$('nextMem').disabled=start+90>=filtered.length;
  $('nextMem').textContent='Next · '+filtered.length;detail()
 }
 function filter(){
  const t=$('searchRadio').value.trim().toLowerCase(),service=$('service').value;
  filtered=rows.filter(r=>(!service||r[1]===service)&&(!openOnly||r[10]==='On-air'&&r[11].toLowerCase()==='open')&&(!t||(t.startsWith('#')?r[0]===Number(t.slice(1)):[r[2],r[3],r[4],r[5],mhz(r[6]),r[12]].join(' ').toLowerCase().includes(t))));
  start=0;view()
 }
 function sync(){
  $('slot').textContent='VFO '+(slot?'B':'A')+' · #'+peer.vfo[slot];
  $('tuned').textContent='A  '+mhz(rows[peer.vfo[0]-1][6])+'   /   B  '+mhz(rows[peer.vfo[1]-1][6])+'   MHz';
  $('inbox').textContent=peer.inbox.slice().reverse().join('\n')||(window.openStation?'Private messages are in The Singularity.':'No local messages');
  $('proposed').textContent=peer.draft?'Draft · '+peer.draft:'';$('acceptDraft').hidden=!peer.draft;
 }
 $('searchRadio').oninput=$('service').onchange=filter;$('mem').onchange=detail;
 bind('prevMem',()=>{start=Math.max(0,start-90);view()});bind('nextMem',()=>{start+=90;view()});
 bind('slot',()=>{slot=1-slot;sync();$('searchRadio').value='#'+peer.vfo[slot];$('service').value='';openOnly=false;$('openOnly').textContent='All listings';filter()});
 bind('openOnly',()=>{openOnly=!openOnly;$('openOnly').textContent=openOnly?'Open · on-air':'All listings';filter()});
 bind('tune',async()=>{const n=+$('mem').value;if(online)peer=await send('radio',{action:'select',memory:n,vfo:slot});else if(!ctx){peer.vfo[slot]=n;peer.slot=slot}else throw Error('Pair first');sync()});
 bind('refreshPeer',async()=>{if(online)peer=await send('radio',{action:'status'});sync()});
 bind('acceptDraft',()=>{$('outbox').value=peer.draft;$('txOK').checked=false});
 $('outbox').oninput=()=>$('txOK').checked=false;
 bind('compose',async()=>{
  if(!online)throw Error('Pair with a running robot to prepare a draft.');
  const output=$('result'),prompt=$('outbox').value;
  output.textContent='Composing locally…';
  let msg='',source='Local model';
  try{
   const r=await send('infer',{model:'qwen',prompt:'Write one plain English robot status message under 55 ASCII characters without plus signs. '+cfg.theme[0]+' simulation '+$('status').textContent+' '+prompt});
   msg=String(r.reply||'').replace(/[^ -~]|[+]/g,' ').trim().slice(0,64)
  }catch(e){ /* Drafts can also be made from the local status with no model installed. */ }
  if(!output.isConnected)return;
  if(!msg){
   source='Model unavailable. Using a status template';
   msg=(cfg.theme[0]+' simulation - '+$('status').textContent).replace(/[^ -~]|[+]/g,' ').trim().slice(0,64)
  }
  peer=await send('radio',{action:'draft',message:msg});
  if(output.isConnected){sync();output.textContent=source+'. Review before sending.'}
 });
 bind('tx',async()=>{
  const message=$('outbox').value.trim();
  if(!message||/[^ -~]|[+]/.test(message)||!$('txOK').checked)throw Error('Review and confirm up to 64 ASCII characters without +.');
  $('txOK').checked=false;
  if(window.openStation)return window.openStation(message);
  if(online)peer=await send('radio',{action:'send',confirm:true,message});
  else if(!ctx){peer.inbox.push('LOOP | '+message);peer.inbox=peer.inbox.slice(-16)}
  else throw Error('Pair first');
  $('result').textContent='Loopback only · no RF';sync()
 });
 $('rxmode').onchange=()=>{$('rxwidth').disabled=$('rxmode').value==='NBFM';$('rxwidth').value=$('rxmode').value==='CW'?500:2400};
 bind('rxrun',async()=>{
  if(!online)throw Error('Open the console through the C++ executable for this test.');
  const r=await send('skill',{receiver:{mode:$('rxmode').value,width:+$('rxwidth').value,rit:+$('rit').value,pbt:+$('pbt').value,notch:+$('notch').value,pad:$('rxpad').checked,agc:$('rxagc').value}});
  $('rxresult').textContent=r.width+' Hz · RMS '+r.rms.toFixed(4)+' · peak '+r.peak.toFixed(4)+' · TX locked'
 },'rxresult');
 sync();filter()
}
let ticket='',scanned='',deadline=0,dispensed=false,releaseTime=-1,releasePose=null,hoverSince=0;
function insideMat(){
 return mode===1&&!active&&v[6]===1&&v[2]>=.4&&v[2]<=1&&Math.hypot(v[0],v[1])<=.3&&Math.abs(v[4])<=.04&&Math.abs(v[5])<=.04&&u.every((a,i)=>i===4||i===5||Math.abs(a)<=.001)
}
function fieldTick(now){
 if(!flight)return;
 if(!insideMat())hoverSince=0;else if(!hoverSince)hoverSince=now;
 if($('heightRead')){
  const ready=hoverSince&&now-hoverSince>=850;
  $('heightRead').textContent=v[2].toFixed(2)+' m · '+(ready?'Hover stable':'Hold still over the origin');
  $('drop').disabled=!(ready&&scanned&&$('empty').checked&&ticket&&!dispensed&&now<deadline);
  $('lift').disabled=mode!==1||v[2]>.001||!scanned||dispensed||now>=deadline||!!active;
 }
}
async function captureQR(file){
 if(!file||file.size>10000000)throw Error('Choose a QR image under 10 MB');
 const img=await createImageBitmap(file);let canvas=document.createElement('canvas'),s=Math.min(1,1400/Math.max(img.width,img.height));
 canvas.width=img.width*s;canvas.height=img.height*s;
 const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0,canvas.width,canvas.height);img.close();
 const qr=jsQR(ctx.getImageData(0,0,canvas.width,canvas.height).data,canvas.width,canvas.height);
 if(!qr)throw Error('No QR found. Centre one ticket and retry.');
 return qr.data
}
function prizeTool(){
 modal('Prize hatch · simulation',`<div class=field>
 <small>01 / Load on the ground</small>
 <div class=twos><select id=packet aria-label="Packet"><option value=prize>Soft prize</option><option value=gift>Soft gift</option><option value=confetti>Sealed confetti</option></select><button id=issue>Issue QR</button></div>
 <p>One soft packet up to 50 g. Issue a five-minute claim and give the image to the guest. Keep guests outside the flight area.</p><div id=qrPic></div>
 <small>02 / Verify the presented ticket</small>
 <input id=scanfile type=file accept="image/*" aria-label="Scan ticket photo">
 <div class=twos><button id=photo>Phone camera</button><button id=onboard>Onboard frame</button></div>
 <input type=file id=camfile accept="image/*" capture=environment hidden>
 <p role=status id=result></p>
 <small>03 / Empty drop mat • manual only</small>
 <p>Close this panel, select Manual and reopen Prize hatch to climb from the origin. Keep everyone clear until the aircraft has left and landed. This exercise has no hardware output.</p>
 <button id=lift>Hover over mat</button><p id=heightRead></p>
 <label><input type=checkbox id=empty> Empty mat and perimeter checked</label>
 <button id=drop disabled class=on>Open bottom hatch once</button><button id=abortDrop>Stop simulation</button></div>`);
 function display(){
  if(!ticket||dispensed||performance.now()>=deadline)return;
  const q=qrcode(0,'M');q.addData(ticket);q.make();
  $('qrPic').innerHTML=q.createImgTag(5,20);
  const a=document.createElement('a');a.href=$('qrPic').firstChild.src;a.download='Riff-claim.gif';a.textContent='Save ticket image';$('qrPic').appendChild(a)
 }
 display();$('result').textContent=dispensed?'Redeemed':scanned?'Verified · '+scanned.split('.')[1]:'Waiting for scan';
 bind('issue',async()=>{
  const packet=$('packet').value;
  if(v[2]>.00001||mode===2||active)throw Error('Load only on ground, outside autopilot');
  if(ctx&&!online)throw Error('Pair first');
  ticket=online?(await send('prize',{action:'issue',packet})).code:'RIFF3.'+packet+'.'+Array.from(crypto.getRandomValues(new Uint8Array(20)),n=>n.toString(16).padStart(2,'0')).join('');
  deadline=performance.now()+300000;scanned='';dispensed=false;releaseTime=-1;releasePose=null;
  $('empty').checked=false;$('qrPic').replaceChildren();display();$('result').textContent='Issued · scan the presented image'
 });
 async function check(f){
  scanned='';$('empty').checked=false;
  try{
   let code=await captureQR(f);
   if(!ticket||ticket!==code||performance.now()>=deadline||dispensed)throw Error('Unknown, expired or redeemed claim');
   if(online)await send('prize',{action:'verify',code});
   scanned=code;$('result').textContent='Verified · '+code.split('.')[1];$('qrPic').replaceChildren()
  }catch(e){$('result').textContent=e.message}
 }
 for(let i of ['scanfile','camfile'])$(i).onchange=()=>{check($(i).files[0]);$(i).value=''};
 bind('photo',()=>$('camfile').click());
 bind('onboard',async()=>{
  if(!online)throw Error('Pair a host with camera input');
  let r=await fetch('/camera',{method:'POST',headers:{Authorization:'Bearer '+key},signal:AbortSignal.timeout(1800)});
  if(!r.ok)throw Error('Fresh camera image unavailable');await check(await r.blob())
 });
 bind('lift',()=>{if(mode!==1||v[2]>.001||Math.hypot(v[0],v[1])>.3)throw Error('Start in Manual at the origin');play('mat-hover')});
 bind('abortDrop',stop);
 bind('drop',async()=>{
  const ok=$('empty').checked;$('empty').checked=false;
  if(!ok||!ticket||ticket!==scanned||dispensed||performance.now()>=deadline||!insideMat()||!hoverSince||performance.now()-hoverSince<850)throw Error('Release blocked');
  if(online)await send('prize',{action:'release',code:scanned,clear:true});else if(ctx)throw Error('Pair first');
  dispensed=true;ticket=scanned='';releaseTime=performance.now();releasePose=v.slice(0,4);
  $('popup').close();visual('hatch');toast('Released once • simulator')
 });
 fieldTick(performance.now())
}
