import './stage.js';
const $=id=>document.getElementById(id),canvas=document.querySelector('canvas');
const presets=[...document.querySelectorAll('[data-angle]')];
const rad=Math.PI/180;
const clamp=(x,l,h)=>Math.max(l,Math.min(x,h));
const reduce=matchMedia('(prefers-reduced-motion:reduce)').matches;
let yaw=2*rad,tilt=0,zoom=1,spin=false,frame=0,transition=null,last=0;
let touch=new Map();
function paint(){
 const narrow=innerWidth/innerHeight<.68;
 const fit=narrow?1.08:innerHeight<550?.86:1;
 const base=narrow?-.003:innerHeight<550?.004:0;
 studio.draw(yaw,tilt,zoom*fit,base);
}
function tick(now){
 frame=0;
 if(transition){
  const t=clamp((now-transition.t)/440,0,1),e=t*t*(3-2*t);
  yaw=transition.y+transition.d*e;
  tilt=transition.p*(1-e);zoom=1+(transition.z-1)*(1-e);
  if(t===1){
   // Snap to the prescribed angle after interpolating around the shortest
   // arc. Floating-point drift otherwise depends on the previous preset.
   yaw=transition.target;tilt=0;zoom=1;transition=null;
  }
 }else if(spin)yaw+=Math.min(90,now-last)*.00037;
 last=now;paint();
 if(transition||spin)request();
}
function request(){if(!frame)frame=requestAnimationFrame(tick)}
function select(btn){
 spin=false;transition=null;$('spin').setAttribute('aria-pressed','false');
 presets.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
 $('note').style.opacity=0;
}
function go(b){
 select(b);
 const angle=Number(b.dataset.angle)*rad-yaw;
 transition={t:performance.now()-(reduce?500:0),y:yaw,p:tilt,z:zoom,d:Math.atan2(Math.sin(angle),Math.cos(angle)),target:Number(b.dataset.angle)*Math.PI/180};
 request();
}
presets.forEach(b=>b.onclick=()=>go(b));
$('spin').onclick=()=>{
 const on=!spin;select(null);spin=on;
 $('spin').setAttribute('aria-pressed',String(on));last=performance.now();request();
};
function magnify(factor){
 transition=null;zoom=clamp(zoom*factor,.91,2.8);$('note').style.opacity=0;request();
}
$('in').onclick=()=>magnify(1.16);
$('out').onclick=()=>magnify(1/1.16);
$('expand').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
if(!document.fullscreenEnabled)$('expand').hidden=true;
$('background').onchange=()=>{
 canvas.dataset.bg=$('background').value;
 studio.backdrop(Number(canvas.dataset.bg));
};
function decodeBase64(raw){
 const bytes=new Uint8Array(raw.length);
 for(let i=0;i<bytes.length;i++)bytes[i]=raw.charCodeAt(i);
 return bytes;
}
$('photo').onclick=()=>{
 if(!window.ready)return;
 const active=presets.find(b=>b.getAttribute('aria-pressed')==='true');
 const view=active&&active!==presets[0]?' '+(active.getAttribute('aria-label')||active.textContent).toLowerCase():'';
 const filename='Kai'+view+['',' studio',' cutout'][Number($('background').value)]+'.png';
 // Use the same PNG readback for automated captures and the download.
 // On partially transparent pixels Chrome's other encoder rounds RGB
 // differently even on two consecutive reads of the same canvas.
 // Read the displayed frame directly. Redrawing on download can advance
 // a turntable or change the last bit of a fragment on a different GPU.
 const raw=atob(canvas.toDataURL('image/png').split(',')[1]);
 const blob=new Blob([decodeBase64(raw)],{type:'image/png'});
 const link=document.createElement('a');
 link.href=URL.createObjectURL(blob);link.download=filename;link.click();
 setTimeout(()=>URL.revokeObjectURL(link.href),15000);
};
const gap=()=>{const [a,b]=touch.values();return Math.max(1,Math.hypot(a.x-b.x,a.y-b.y))};
canvas.onpointerdown=e=>{
 canvas.setPointerCapture(e.pointerId);touch.set(e.pointerId,e);select(null);
};
canvas.onpointermove=e=>{
 const prev=touch.get(e.pointerId);if(!prev)return;
 if(touch.size===2){
  const dist=gap();touch.set(e.pointerId,e);magnify(gap()/dist);return;
 }
 yaw+=(e.x-prev.x)*.007;tilt=clamp(tilt+(e.y-prev.y)*.004,-.38,.38);
 touch.set(e.pointerId,e);request();
};
canvas.onlostpointercapture=canvas.onpointercancel=canvas.onpointerup=e=>touch.delete(e.pointerId);
canvas.ondblclick=()=>go(presets[0]);
canvas.addEventListener('wheel',e=>{e.preventDefault();magnify(Math.exp(-.001*e.deltaY))},{passive:false});
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey||e.target.tagName==='SELECT')return;
 if(e.key==='Home')go(presets[0]);
 else if(e.key==='+'||e.key==='=')magnify(1.12);
 else if(e.key==='-')magnify(.89);
 else if(e.key.startsWith('Arrow')){
  select(null);yaw+=.1*((e.key==='ArrowRight')-(e.key==='ArrowLeft'));
  tilt=clamp(tilt+.05*((e.key==='ArrowDown')-(e.key==='ArrowUp')),-.38,.38);request();
 }else return;
 e.preventDefault();
});
window.addEventListener('resize',()=>{studio.resize();request()});
if(matchMedia('(pointer:coarse)').matches)$('note').textContent='Drag to rotate   ·   Pinch to zoom';
async function init(){
 const bytes=$('bytes'),raw=atob(bytes.textContent);
 bytes.remove();
 await studio.load(decodeBase64(raw).buffer);paint();
 if($('background').value!=='0')$('background').onchange();
 $('loading').remove();
 setTimeout(()=>$('note').style.opacity=0,4800);
}
init().catch(e=>{$('loading').textContent='Unable to load this portrait. Open it in a WebGL 2 browser.';console.error(e)});
