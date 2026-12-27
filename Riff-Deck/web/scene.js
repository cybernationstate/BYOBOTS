const $=k=>document.getElementById(k),type=cfg.type, flight=type===2, panda=type===1, axes=cfg.axes;
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
let sceneTick=()=>{},viewMode='whole',camReset=()=>{},orbit=.50,tilt=.25,zoom=1;
async function scene(){
 const T=THREE,stage=$('stage'),renderer=new T.WebGLRenderer({antialias:devicePixelRatio<1.5,alpha:true,powerPreference:'low-power'});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.3));stage.appendChild(renderer.domElement);
 const s=new T.Scene(),c=new T.PerspectiveCamera(36,1,2,140000),root=new T.Group(),body=new T.Group(),j={},all=[];
 c.up.set(0,0,1);s.add(root);root.add(body);
 const node=(key,x,y,z,parent=body)=>{const g=new T.Group;g.userData.home=new T.Vector3(x,y,z);g.position.copy(g.userData.home);if(parent.userData.home)g.position.sub(parent.userData.home);parent.add(g);return j[key]=g};
 const shade=parseInt(cfg.theme[2],16);
 s.add(new T.HemisphereLight(0xf7faff,0xc7cbdf,flight?1.52:1.05));
 for(const [x,y,z,w,col] of [[-3,-5,5,2.1,0xfff6e5],[4,-2,3,1.0,0xcbe6ff],[0,2,4,1.5,shade]]){
  const l=new T.DirectionalLight(col,w);l.position.set(x,y,z);s.add(l);
 }
 const grid=new T.GridHelper(30000,60,shade,0x7494ab);grid.rotation.x=Math.PI/2;grid.material.transparent=true;grid.material.opacity=.15;s.add(grid);
 const fguard=new T.Group;s.add(fguard);
 for(let k=0;k<12;k++){
  const ring=new T.Mesh(new T.TorusGeometry(650,33,8,40),new T.MeshBasicMaterial({color:k%2?shade:0xf1efe2}));
  ring.rotation.x=Math.PI/2;ring.position.set((k%3-1)*1350,-(k+1)*2700,1450);fguard.add(ring);
 }
 const mat=new T.MeshBasicMaterial({color:shade,transparent:true,opacity:.38,side:T.DoubleSide});
 const rad=flight?2250:panda?490:355;
 const ground=new T.Mesh(new T.RingGeometry(rad,rad+rad*.009,96),mat);ground.position.z=1;s.add(ground);
 const canvas=document.createElement('canvas');canvas.width=canvas.height=128;const a=canvas.getContext('2d'),grad=a.createRadialGradient(64,64,0,64,64,64);grad.addColorStop(0,'#010715ec');grad.addColorStop(1,'#01071500');a.fillStyle=grad;a.fillRect(0,0,128,128);
 const shadow=new T.Mesh(new T.PlaneGeometry(flight?1900:rad*2.5,flight?1600:rad*2.5),new T.MeshBasicMaterial({map:new T.CanvasTexture(canvas),transparent:true,depthWrite:false}));s.add(shadow);shadow.position.z=1;
 if(!flight){
  for(const [key,[pos,parent]] of Object.entries(cfg.rig)){
   node(key,...pos,parent==='body'?body:j[parent]);
  }
  grid.visible=false;ground.material.opacity=.09;
  const viewport=$('view');
  viewport.classList.add('ground');
  viewport.style.setProperty('--setting','url("'+cfg.setting+'")');
 }else{
  node('gimbal',0,-277,626);node('gear',0,0,88);
  cfg.rotors.forEach(([x,y,z],i)=>node('rotor'+String(i+1).padStart(2,'0'),x,y,z));
 }
 const data=await new Response(new Blob([bytes(blob)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 let pos=0;
 for(const [name,hex,kind,n,count] of cfg.index){
  const v=new Int16Array(data,pos,n*3);pos+=6*n;const ind=new Uint16Array(data,pos,count);pos+=2*count;
  const geo=new T.BufferGeometry;geo.setAttribute('position',new T.BufferAttribute(Float32Array.from(v,x=>x*.1),3));geo.setIndex(new T.BufferAttribute(ind,1));geo.computeVertexNormals();
  const glow=kind.startsWith('glow')||/Eye_|Scanner|Light|LED|Trim_|smile/.test(name);
  const color=parseInt(hex,16),m=new T.MeshStandardMaterial({color,metalness:glow?.1:.23,roughness:glow?.3:.5,emissive:glow?color:0,emissiveIntensity:glow?.7:0,side:T.DoubleSide});
  let parent=body;
  if(!flight){
   parent=kind==='body'?body:j[kind];
   if(!parent)throw Error('Missing joint '+kind);
  }
else if(kind.startsWith('rotor'))parent=j[kind];
  else if(/^(Gimbal|Lens)/.test(name))parent=j.gimbal;
  else if(kind==='wheels'||name.startsWith('L_wheel'))parent=j.gear;
  const mesh=new T.Mesh(geo,m);parent.add(mesh);
  if(parent.userData.home)mesh.position.copy(parent.userData.home).multiplyScalar(-1);
  if(name==='Badge_Face'){
   const texture=new T.TextureLoader().load(cfg.badge,()=>{last=-1});
   if(T.SRGBColorSpace)texture.colorSpace=T.SRGBColorSpace;
   const decal=new T.Mesh(new T.CircleGeometry(panda?72:57,72),
       new T.MeshBasicMaterial({map:texture}));
   decal.rotation.x=Math.PI/2;
   decal.position.set(0,panda?-368:-157,panda?400:654);
   mesh.add(decal);
  }
  let inner=flight?kind==='electronics'||/bridge|Amp|bus/.test(name):/^(G0[567]|G02_floor|RTX|SFX|PCIe|Mini|CPU_|DIMM|DC_|Fan_|Rotor_|GPU_rail|Power_|Motion|P1_board|Pi5|TailServo)/.test(name);
  all.push({mesh,name,inner:inner||name.startsWith('RF_'),arm:/^rig|^rotor|^glowarm/.test(kind)});
 }
 $('loading').hidden=true;
 let drag=null,prior='',last=-1,az=0,el=0;
 stage.onpointerdown=e=>{drag=[e.clientX,e.clientY];stage.setPointerCapture(e.pointerId)};
 stage.onpointermove=e=>{if(!drag)return;orbit-=(e.clientX-drag[0])*.009;tilt=Math.max(-.05,Math.min(1.48,tilt+(e.clientY-drag[1])*.007));drag=[e.clientX,e.clientY]};
 stage.onlostpointercapture=()=>drag=null;
 stage.onwheel=e=>{e.preventDefault();zoom=Math.min(2.6,Math.max(.42,zoom*Math.exp(e.deltaY*.001)))};
 camReset=()=>{orbit=flight?.45:.44;tilt=flight?.40:.12;zoom=1};camReset();
 function resize(){renderer.setSize(stage.clientWidth,stage.clientHeight,false);c.aspect=stage.clientWidth/stage.clientHeight;c.updateProjectionMatrix();last=-1}
 new ResizeObserver(resize).observe(stage);resize();
 sceneTick=(v,dt)=>{
  const hatch=viewMode==='hatch',fpv=viewMode==='fpv',cut=viewMode==='cut',detail=viewMode==='detail';
  if(prior!==viewMode){all.forEach(({mesh,inner,arm})=>mesh.visible=cut?inner:!(arm&&(detail||hatch)));prior=viewMode}
  if(viewMode==='camera')return;
  const q=v.slice(10,42),d=v.slice(42);
  const x=v[0]*1000,y=-v[1]*1000,z=v[2]*1000;
  root.position.set(x,y,z);root.rotation.z=v[3];shadow.position.set(x,y,1);ground.position.set(x,y,2);
  body.rotation.x=flight?-v[4]:panda?v[4]:0;body.rotation.y=type?v[5]:0;
  if(type===0){
   j.torso.rotation.set(v[4],v[5],q[6]*.54);
   j.head.rotation.set(-q[5]*.5,0,q[4]*1.15);
   for(const [tag,k,sig,i] of [['L',7,-1,22],['R',12,1,25]]){
    j['arm'+tag].rotation.set(-q[k]*1.2,-sig*q[k+1]*1.7,0);
    j['elbow'+tag].rotation.x=-q[k+2]*1.15;
    j['wrist'+tag].rotation.z=q[k+3]*1.5;
    j['grip'+tag].rotation.x=-q[k+4]*.8;
    // Two equal links, with pitch cancelled at the ankle to level the truck.
    const stride=-.34*q[i],flex=.63*q[i+1];
    j['hip'+tag].rotation.x=stride-flex;
    j['knee'+tag].rotation.x=2*flex;
    j['boot'+tag].rotation.set(-stride-flex,0,.46*q[i+2]);
   }
   ;['LF','RF','LB','RB'].forEach((k,i)=>j[k].rotation.x+=d[i]*dt*.82/.034);
  }else if(panda){
   j.head.rotation.set(-q[5]*.39,0,q[4]*.79);j.tail.rotation.set(q[9]*.25,0,q[6]*.56);
   for(let i=0;i<9;i++)j['tail'+i].rotation.x=.27*q[23+i];
   ;['FL','FR','BL','BR'].forEach((l,i)=>{j[l].rotation.set(-q[11+3*i]*.87,q[10+3*i]*.48,0);j[l+'k'].rotation.x=-q[12+3*i]*1.35;});
  }else{
   cfg.rotors.forEach((p,i)=>j['rotor'+String(i+1).padStart(2,'0')].rotation.z+=dt*24*d[i]*p[3]);
   j.gimbal.rotation.set(q[5]*.9,0,q[4]*1.25);j.gear.position.z=88+q[14]*68;
  }
  if(flight){
    const sec=(performance.now()-releaseTime)/1000;
    for(const {mesh,name} of all){
     if(name==='PrizeShutter')mesh.position.x=dispensed?155*Math.min(1,sec/.55,Math.max(0,(2-sec)/.55)):0;
     if(name==='PrizeParcel'){
       if(!dispensed){if(mesh.parent!==body)body.add(mesh);mesh.position.set(0,0,0);mesh.rotation.z=0}
       else if(releasePose){
        const [px,py,pz,th]=releasePose;
        if(mesh.parent!==s)s.add(mesh);
        mesh.rotation.z=th;
        mesh.position.set(px*1000,-py*1000,Math.max(-92,pz*1000-4905*Math.pow(Math.max(0,sec-.55),2)));
       }
       mesh.visible=!fpv&&!cut;
     }
    }
  }
  const h=hatch?(dispensed?-z*.34:110):cut?(flight?788:panda?420:597):flight?510:panda?488:495;
  const radius=(hatch?(dispensed?Math.max(1550,z*2.2):1200):cut?(flight?1540:1140):flight?(detail?2520:7440):panda?2760:2350)*zoom*Math.max(1,flight&&!detail&&!cut&&!hatch?1.17/c.aspect:.85/c.aspect);
  root.visible=!fpv;fguard.visible=fpv;ground.visible=!fpv;shadow.visible=!fpv;
  if(fpv){az=v[3]+q[4]*1.24;el=(q[5]||0)*.9-.09;c.position.set(x,y,z+(flight?620:panda?699:869));c.lookAt(x+1000*Math.sin(az),y-1000*Math.cos(az),c.position.z+1000*Math.tan(el));}
  else{
   let a=orbit,t=hatch?-.31:cut?Math.max(.64,tilt):tilt;
   c.position.set(x+radius*Math.sin(a)*Math.cos(t),y-radius*Math.cos(a)*Math.cos(t),z+h+radius*Math.sin(t));
   c.lookAt(x,y,z+h-((stage.clientHeight<480)?.041:.012)*radius);
  }
  const signature=[viewMode,orbit,tilt,zoom,...v.slice(0,7),...q,...d].join('|');
  if((dispensed&&performance.now()-releaseTime<2400)||last!==signature||d.some(t=>t!==0)){renderer.render(s,c);last=signature}
 };
}
