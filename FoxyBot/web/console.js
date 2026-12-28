const math=bytes(cfg.math);
let api,mode=0,tab='pilot',v=Array(54).fill(0),u=axes.map(()=>0),active='',start=0,slow=.65;
const deck=cfg.deck,keys=new Set,ctx=location.protocol.startsWith('http')&&location.pathname==='/',id=Array.from(crypto.getRandomValues(new Uint32Array(3))).join('');
let key=ctx?location.hash.slice(1):'',online=false,sequence=0,busy=false,revision=0,latest=0,lastSend=0,notice='',noticeEnd=0,prior=performance.now(),cameraUrl=null,camBusy=false;
if(ctx&&location.hash)history.replaceState(null,'','/');
let streamGame=null;
function toast(s){notice=s;noticeEnd=performance.now()+3000}
function modal(t,html){$('poptitle').textContent=t;$('popbody').innerHTML=html;if(!$('popup').open)$('popup').showModal()}
$('close').onclick=()=>$('popup').close();
$('popup').onclose=()=>{if(streamGame)streamGame.terminate();streamGame=null};
$('model').textContent=cfg.theme[1];$('moves').textContent='Maneuvers · '+Object.keys(deck).length;
$('tele').innerHTML=['East','North',flight?'Altitude':panda?'Height Δ':'Lean','Heading'].map((k,i)=>'<div><small>'+k+'</small><b id="tel'+i+'"></b></div>').join('');
if(flight){$('whole').textContent='Array';$('whole').insertAdjacentHTML('afterend','<button id=detail>Deck</button><button id=hatch>Hatch</button>')}
if(!flight){
 $('whole').insertAdjacentHTML('afterend','<button id=rear>Rear</button><button id=sheet>Sheet</button>');
 $('view').setAttribute('aria-label',panda?'FoxyBot in the eastern Himalayas and southwestern China':'Derby on a rooftop skate rink');
 const badge=document.createElement('img');
 badge.src=cfg.badge;badge.alt='Cyber Nation State, Incorporated';
 $('crest').replaceWith(badge);
}
function visual(k){
 if(k==='sheet'){
  modal(cfg.theme[0]+' · Character sheet','<a href="'+cfg.sheet+'" download="'+cfg.theme[0]+'-character.jpg"><img class=sheet alt="'+cfg.theme[0]+' design, turnaround and palette" src="'+cfg.sheet+'"></a><p>Tap the sheet to save it. '+(panda?'Eastern Himalayas and southwestern China · Ailurus fulgens':'Standing height 1,000 mm · eight wheels')+'</p>');
  return;
 }
 viewMode=k;for(const b of $('visual').children)b.classList.toggle('on',b.id===k);
 $('video').hidden=k!=='camera';camReset();
 if(k==='rear'){orbit=Math.PI;tilt=.05}
 $('view').classList.toggle('technical',k==='cut'||k==='fpv');
 if(k==='fpv')toast('FPV training view');
}
for(const b of $('visual').children)b.onclick=()=>visual(b.id);
$('home').onclick=()=>{camReset();if(viewMode!=='whole')visual('whole')};
function resetUi(){
 u.fill(0);keys.clear();active='';
 document.querySelectorAll('.knob').forEach(e=>{e.style.left=e.style.top='50%'});
 document.querySelectorAll('.axis input:not(.gain)').forEach(e=>{e.value=0;e.parentElement.nextElementSibling.textContent='0'});
}
function setMode(m){
 mode=m;$('manual').classList.toggle('on',m===1);$('auto').classList.toggle('on',m===2);
 $('status').textContent=['Stopped','Manual','Autopilot'][m];$('status').style.color=m?'var(--accent)':'#ff9189';
 $('link').textContent=online?'Paired':ctx?'Pair':'Offline';
 $('camera').hidden=!online;
 document.querySelectorAll('[data-act],.axis input,.axis button').forEach(e=>e.disabled=m!==1);
 document.querySelectorAll('.pad').forEach(e=>e.style.opacity=m===1?'1':'.42');
}
async function send(op,body={},keep=false){
 const seq=++sequence;
 const res=await fetch('/control',{method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json','X-Pilot':id},body:JSON.stringify({op,seq,...body}),keepalive:keep,signal:AbortSignal.timeout(op==='infer'?150000:op==='radio'?6500:1800)});
 if(!res.ok)throw Error(res.status===403?'Pair key rejected':(await res.json()).error||'Control unavailable');
 const o=await res.json();
 if(o.v&&seq>=latest){latest=seq;v=o.v}
 return o;
}
function lost(e){revision++;busy=false;online=false;api.arm(0);resetUi();setMode(0);toast(e.message);visual('whole')}
async function pair(){
 try{const info=await send('state');if(info.profile!==type)throw Error('Product mismatch');
  online=true;api.arm(0);resetUi();setMode(0);toast('Paired • select Manual');$('popup').close()
 }catch(e){lost(e);if($('err'))$('err').textContent=e.message}
}
$('link').onclick=()=>{
 if(!ctx){modal('Local simulator','<p>This file runs the C++ control kernel offline. For remote use, launch BYOBOTS on the robot computer, then open its printed HTTPS address on your phone. Enter the pair key on that page.</p>');return}
 modal('Pair this device','<p>Use the temporary key printed by the running application. Only one pilot holds control at a time.</p><input id=token type=password placeholder="Pair key"><p id=err></p><button class=wide id=join>Pair</button>');
 $('join').onclick=()=>{key=$('token').value.trim();pair()};
};
async function select(m){
 if(m===2&&!mode){toast('Select Manual first');return}
 const rev=++revision;resetUi();busy=true;
 try{
  if(online){await send(['stop','manual','patrol'][m],{},m===0)}
  else {if(ctx&&m)throw Error('Pair before taking control');api.arm(m)}
  if(rev===revision)setMode(m);
 }catch(e){if(rev===revision)lost(e)}
 finally{if(rev===revision)busy=false}
}
function stop(){
 if(!api)return;
 revision++;busy=false;resetUi();api.arm(0);setMode(0);latest=sequence+1;
 if(online)send('stop',{},true).catch(lost);
 if($('popup').open)$('popup').close();
}
$('manual').onclick=()=>select(1);$('auto').onclick=()=>select(2);$('stop').onclick=stop;
function cancel(){if(mode!==1)return;resetUi();if(online)send('frame',{axes:u}).catch(lost)}
function override(){if(active)resetUi()}
async function play(k){
 if(mode!==1||!deck[k])return;resetUi();active=k;start=performance.now();toast('');
 if(online){
  const rev=++revision;busy=true;
  try{await send('pattern',{id:k})}catch(e){if(rev===revision)lost(e)}finally{if(rev===revision)busy=false}
 }
}
function controls(){
 const p=$('panel'),pair=flight?[[1,0],[2,3]]:[[2,0],[1,3]];
 p.innerHTML='<div class="sticks">'+[0,1].map(i=>'<div class=stick><div class=pad data-pad='+i+'><div class=knob></div></div><strong>'+cfg.theme[5+i]+'</strong></div>').join('')+'</div><div class=row>'+ (flight?'<button data-act id=rise>Take off</button><button data-act id=land>Land</button>':panda?'<button data-act id=fan-wave>Fan wave</button><button data-act id=trot>Trot</button>':'<button data-act id=rink-step>Two-step</button><button data-act id=slalom>Slalom</button>')+'<button data-act id=zero>Neutral</button></div><div class=axis><label><span>Stick gain</span><input type=range min=15 max=100 value="'+Math.round(slow*100)+'"></label><button id=gain>'+Math.round(slow*100)+'</button></div><p>'+ (flight?'Climb before a flight maneuver. ':'')+'Hold a stick to move. Release to center. Use WASD and the arrow keys, or Space to stop.</p>';
 const gain=$('gain').previousElementSibling.querySelector('input');gain.oninput=()=>{$('gain').textContent=gain.value;slow=gain.value/100};$('gain').onclick=()=>{gain.value=65;gain.oninput()};gain.className='gain';
 $('zero').onclick=cancel;
 for(let k of flight?['rise','land']:panda?['fan-wave','trot']:['rink-step','slalom'])$(k).onclick=()=>play(k);
 p.querySelectorAll('.pad').forEach((pad,i)=>{
  const [h,z]=pair[i];let finger;
  const move=e=>{if(finger!==e.pointerId||mode!==1)return;override();
   const r=pad.getBoundingClientRect(),a=(e.clientX-r.left-r.width/2)/(.37*r.width),b=(e.clientY-r.top-r.height/2)/(.37*r.height),m=Math.max(1,Math.hypot(a,b));
   u[h]=a/m*slow;u[z]=-b/m*slow;
   pad.firstChild.style.left=50+33*a/m+'%';pad.firstChild.style.top=50+33*b/m+'%';
  };
  pad.onpointerdown=e=>{if(mode!==1){toast('Choose Manual to move');return}finger=e.pointerId;pad.setPointerCapture(finger);move(e)};
  pad.onpointermove=move;pad.onlostpointercapture=e=>{if(e.pointerId===finger){finger=null;u[h]=u[z]=0;pad.firstChild.style.left=pad.firstChild.style.top='50%'}};
 });
}
function menu(){
 $('panel').innerHTML='<div class="search row"><input type=search id=filter placeholder="Find a maneuver"><button data-act id=cancel>End pattern</button></div><p>Tap to run once. Moving a stick or axis cancels the pattern. '+(flight?'Take off before horizontal passes. ':'')+'All motions are simulated.</p><div id=list></div>';
 $('cancel').onclick=cancel;
 const fill=()=>{
  const query=$('filter').value.trim().toLowerCase(),groups={};
  for(const [k,item] of Object.entries(deck)){
   if(!(item.name+' '+item.source+' '+k).toLowerCase().includes(query))continue;
   (groups[item.source]??=[]).push('<button data-act data-id="'+k+'">'+item.name+'<span>▶ &nbsp; '+(item.frames.length/item.fps).toFixed(1)+' s</span></button>');
  }
  $('list').innerHTML=Object.entries(groups).map(([k,a])=>'<small class=block>'+k+'</small><div class=cards>'+a.join('')+'</div>').join('')||'<p>No matching maneuver</p>';
  document.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>play(b.dataset.id));setMode(mode)
 };
 $('filter').oninput=fill;fill();
}
function sliders(){
 $('panel').innerHTML='<div class="row search"><button data-act id=zero>Center all axes</button><button data-act id=cancel>End pattern</button></div><p>Tap a value to zero it. Values hold until changed or stopped. '+(flight?'Rotor trims offset the eight channels.':panda?'Pose lock disables the automatic leg cycle. Tail trims run left to right as viewed from the rear.':'Axle override enables the four truck sliders.')+'</p>'+axes.map((name,i)=>'<div class=axis><label><span>'+name+'</span><input aria-label="'+name+'" type=range min="'+(/lock|override|Land/.test(name)?0:-100)+'" max=100 step="'+(/lock|override|Land/.test(name)?100:1)+'" value="'+Math.round(u[i]*100)+'"></label><button>'+Math.round(u[i]*100)+'</button></div>').join('');
 $('zero').onclick=$('cancel').onclick=cancel;
 document.querySelectorAll('.axis input:not(.gain)').forEach((e,i)=>{
  const b=e.parentElement.nextElementSibling;
  e.oninput=()=>{if(mode!==1)return;const v=+e.value;override();u[i]=v/100;e.value=v;b.textContent=v;
   if(!type&&i>=17&&i<21){u[21]=1;const k=document.querySelectorAll('.axis input')[21];k.value=100;k.parentElement.nextElementSibling.textContent='100'}
  };
  b.onclick=()=>{e.value=0;e.oninput()};
 });
}
function apps(){
 $('panel').innerHTML='<div class=cards><button id=brain>Local inference<span>Local synthetic trial</span></button><button id=story>Story shelf<span>Six fables</span></button><button id=quiz>Math practice<span>WebAssembly</span></button><button id=usb>Import game<span>Local .wasm file</span></button><button id=inspect>Motion monitor<span>All normalized axes</span></button><button id=reset>Reset position<span>Offline simulator</span></button></div><input id=file hidden type=file accept=".wasm"><p>The radio pauses motion. Use Manual for the prize exercise. Model outputs are advisory. The simulator sends no motor commands.</p>';
 document.querySelector('.cards').insertAdjacentHTML('afterbegin','<button id=radio>Radio<span>Channel memory · drafts</span></button>'+(flight?'<button id=prize>Prize hatch<span>Scan · hover · release</span></button>':''));
 if(!window.openStation)$('panel').insertAdjacentHTML('beforeend','<p><strong>The Singularity</strong> · Pair with the Linux host to exchange private messages and create OpenPGP keys. Offline drafts stay on this device.</p>');
 $('radio').onclick=()=>{if(mode)stop();radioTool().catch(e=>toast(e.message))};if(flight)$('prize').onclick=prizeTool;
 $('story').onclick=()=>{stop();modal('Story shelf',cfg.fables.map(([title,...a])=>'<details><summary style="padding:12px">'+title+'</summary>'+a.map(t=>'<p>'+t+'</p>').join('')+'</details>').join(''))};
 $('inspect').onclick=()=>{modal('Live motion','<pre id=trace></pre>')};
 $('reset').onclick=()=>{if(ctx){toast('Reset is offline only');return}stop();api.reset(type);visual('whole')};
 $('brain').onclick=async()=>{stop();modal('Local inference · four-channel fixture','<p id=cue>Open this console through the native executable for CPU inference.</p>');if(!online)return;
  try{const r=await send('infer',{model:'student'});if($('cue'))$('cue').textContent='Synthetic cue · '+r.cue+'   /   '+Object.keys(r.predictions).length+' readouts   /   '+r.donor_sessions+' donors loaded by the student. No actuator output.'}catch(e){toast(e.message)}
 };
 $('quiz').onclick=()=>game(math);$('usb').onclick=()=>$('file').click();$('file').onchange=async()=>{let f=$('file').files[0];if(f&&f.size<262144)game(new Uint8Array(await f.arrayBuffer()));else toast('Game too large')};
}
function game(bin){
 stop();modal('Math practice','<h2 id=problem>Starting…</h2><div id=answers class=cards></div><p id=feedback></p>');
 const src='onmessage=async e=>{let w=await WebAssembly.instantiate(e.data,{});for(let i=0;i<121;i++)postMessage(w.instance.exports.exercise(i))}';
 const path=URL.createObjectURL(new Blob([src],{type:'text/javascript'}));streamGame=new Worker(path);URL.revokeObjectURL(path);
 let seq=[],index=0;
 function show(){
  let r=seq[index%seq.length],a=r&255,b=(r>>8)&255,n=(r>>16)&255;
  if(!a||!b||a*b!==n){$('problem').textContent='Invalid exercise';return}
  $('problem').textContent=a+' × '+b+' = ?';
  const choices=[n,n+1,Math.abs(n-2),n+3].sort(()=>Math.random()-.5);
  $('answers').innerHTML=choices.map(j=>'<button>'+j+'</button>').join('');
  for(const t of $('answers').children)t.onclick=()=>{if(+t.textContent===n){index++;$('feedback').textContent='Correct  •  '+index;show()}else $('feedback').textContent='Try again'};
 }
 streamGame.onmessage=e=>{seq.push(e.data);if(seq.length===1)show()};
 streamGame.onerror=()=>{if($('problem'))$('problem').textContent='Unsupported game'};
 const g=streamGame;g.postMessage(bin);setTimeout(()=>{g.terminate();if(!seq.length&&$('problem'))$('problem').textContent='No valid exercise'},1500);
}
function panel(k){
 if(tab==='pilot'&&k!==tab){for(let i=0;i<4;i++)u[i]=0;keys.clear()}
 tab=k;document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.id===k));
 ;({pilot:controls,moves:menu,joints:sliders,apps})[k]();setMode(mode);$('panel').scrollTop=0;
}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>panel(b.id));
const mapping=flight?{w:[0,1],s:[0,-1],a:[1,-1],d:[1,1],arrowleft:[2,-1],arrowright:[2,1],arrowup:[3,1],arrowdown:[3,-1]}:{w:[0,1],s:[0,-1],a:[2,-1],d:[2,1],arrowleft:[1,-1],arrowright:[1,1],arrowup:[3,1],arrowdown:[3,-1]};
onkeydown=e=>{
 if(e.target.tagName==='INPUT')return;
 if(e.code==='Space'){e.preventDefault();stop();return}
 if(mode!==1||$('popup').open)return;const k=e.key.toLowerCase();if(Object.hasOwn(mapping,k)){override();e.preventDefault();keys.add(k);const [i,d]=mapping[k];u[i]=d*slow}
};
onkeyup=e=>{const k=e.key.toLowerCase();if(keys.delete(k))u[mapping[k][0]]=0};
addEventListener('pagehide',stop);addEventListener('blur',()=>{if(mode)stop()});document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
async function frameNet(){
 if(!mode||busy||!online)return;
 const rev=revision;busy=true;
 try{const r=await send(mode===2||active?'heartbeat':'frame',{axes:u});if(rev===revision&&r.mode===0)stop();if(rev===revision&&active&&!r.pattern)active=''}
 catch(e){if(rev===revision)lost(e)}
 finally{if(rev===revision)busy=false}
}
async function imagePoll(){
 if(!online||viewMode!=='camera'||camBusy)return;camBusy=true;
 try{
  let r=await fetch('/camera',{method:'POST',headers:{Authorization:'Bearer '+key},signal:AbortSignal.timeout(1200)});
  if(!r.ok)throw Error('Camera unavailable or stale');
  const url=URL.createObjectURL(await r.blob());$('video').src=url;if(cameraUrl)URL.revokeObjectURL(cameraUrl);cameraUrl=url;
 }catch(e){toast(e.message);visual('whole')}finally{camBusy=false}
}
function tick(){
 let now=performance.now(),dt=(now-prior)*.001;prior=now; if(!online&&active&&dt>.1)start+=(dt-.1)*1000;
 if(dt>.4&&mode&&!online&&document.hidden)stop();
 const item=deck[active],elapsed=(now-start)*.001;let frame=u;
 if(item){let k=Math.floor(elapsed*item.fps);if(k>=item.frames.length){active='';u.fill(0)}else frame=item.frames[Math.max(k,0)]}
 if(!online){
  if(mode===1)for(let j=0;j<u.length;j++)api.input(j,frame[j]);
  if(mode)api.beat();for(let rem=Math.min(.1,dt);rem>.000001;rem-=.025)api.step(Math.min(.025,rem));
  v=v.map((_,i)=>api.value(i));
 }
 for(const b of document.querySelectorAll('[data-id]'))b.classList.toggle('on',b.dataset.id===active);
 const deg=(Math.round(v[3]*180/Math.PI)+360)%360;
 $('arrow').style.transform='rotate('+deg+'deg)';$('degrees').textContent=deg+'°';
 const vals=[v[0].toFixed(2)+' m',v[1].toFixed(2)+' m',type?v[2].toFixed(2)+' m':Math.round(v[5]*57.29)+'°',deg+'°'];
 vals.forEach((t,i)=>$('tel'+i).textContent=t);
 $('action').textContent=active?item.name:mode===2?'Waypoint '+(1+v[9]):mode===1?'Manual control':'Choose Manual';
 $('sub').textContent=now<noticeEnd&&notice?notice:active?(Math.max(0,item.frames.length/item.fps-elapsed)).toFixed(1)+' s • End to cancel':online?'Paired simulator':ctx?'Paired control':'Local simulation';
 $('progress').style.width=(active?Math.min(100,100*elapsed*item.fps/item.frames.length):0)+'%';
 if($('trace'))$('trace').textContent=axes.map((a,i)=>a+'   '+v[i+10].toFixed(2)).join('\n')+'\nDrive outputs\n'+v.slice(42,flight?50:46).map(x=>x.toFixed(2)).join('  ');
 fieldTick(now);sceneTick(v,Math.min(.1,dt));requestAnimationFrame(tick);
}
async function boot(){
 api=(await WebAssembly.instantiate(bytes(cfg.core),{env:Math})).instance.exports;api.reset(type);if(!ctx){mode=1;api.arm(1)}
 panel('pilot');scene().catch(e=>{$('loading').textContent='3D preview needs WebGL 2 • controls remain available';console.warn(e)});
 if(key)await pair();else if(ctx)$('link').click();
 prior=performance.now();setInterval(frameNet,85);setInterval(imagePoll,150);tick();
}
boot().catch(e=>$('loading').textContent=e.message);
