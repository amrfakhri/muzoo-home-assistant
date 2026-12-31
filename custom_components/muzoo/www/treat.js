'use strict';
// The surprise of the day: the first time somebody touches the pet, something pretty floats over the screen for a few seconds. Another thing each day, the same one on every screen.
const Treat=(()=>{const KINDS=['balloons','butterflies','bubbles','planes','stars','petals','hearts'],TAU=Math.PI*2,{sin,cos,min,max,PI}=Math,C=['#ff5d73','#ffb52e','#35c987','#3f9dff','#b06cff'];
let cv,x,run=0,kind='';
const shade=(c,r,f)=>{const g=x.createRadialGradient(-r*.35,-r*.4,r*.1,0,0,r*1.15);g.addColorStop(0,'#fff');g.addColorStop(.28,c);g.addColorStop(1,f||c);return g};
const wing=(c,r)=>{x.fillStyle=c;x.beginPath();x.ellipse(r*.55,-r*.35,r*.62,r*.46,-.6,0,TAU);x.ellipse(r*.45,r*.32,r*.42,r*.34,.6,0,TAU);x.fill();x.fillStyle='#ffffffb0';x.beginPath();x.arc(r*.72,-r*.45,r*.15,0,TAU);x.fill()};
// each draws one thing of size r around the middle; t = its own seconds
const DRAW={
 balloons(r,t,c){x.strokeStyle='#ffffffa0';x.lineWidth=max(1.5,r*.05);x.beginPath();x.moveTo(0,r*1.15);x.quadraticCurveTo(r*.3*sin(t*2),r*1.9,0,r*2.6);x.stroke();x.fillStyle=c;x.beginPath();x.moveTo(-r*.16,r*1.28);x.lineTo(r*.16,r*1.28);x.lineTo(0,r*1.02);x.fill();x.save();x.scale(.88,1.08);x.fillStyle=shade(c,r);x.beginPath();x.arc(0,0,r,0,TAU);x.fill();x.restore()},
 bubbles(r){const g=x.createRadialGradient(0,0,r*.55,0,0,r);g.addColorStop(0,'rgba(200,240,255,.10)');g.addColorStop(.8,'rgba(170,225,255,.34)');g.addColorStop(1,'rgba(255,190,240,.75)');x.fillStyle=g;x.beginPath();x.arc(0,0,r,0,TAU);x.fill();x.fillStyle='#ffffffe0';x.beginPath();x.ellipse(-r*.38,-r*.45,r*.24,r*.13,-.7,0,TAU);x.fill()},
 hearts(r,t,c){const k=r*(1+.08*sin(t*7));x.fillStyle=shade(c,r);x.beginPath();x.moveTo(0,k);x.bezierCurveTo(-k*1.7,-k*.1,-k*.85,-k*1.25,0,-k*.45);x.bezierCurveTo(k*.85,-k*1.25,k*1.7,-k*.1,0,k);x.fill()},
 butterflies(r,t,c){const f=.35+.65*Math.abs(sin(t*11));for(const s of[-1,1]){x.save();x.scale(s*f,1);wing(c,r);x.restore()}x.strokeStyle='#2b2230';x.lineCap='round';x.lineWidth=r*.17;x.beginPath();x.moveTo(0,-r*.4);x.lineTo(0,r*.45);x.stroke();x.lineWidth=r*.06;x.beginPath();x.moveTo(-r*.2,-r*.8);x.quadraticCurveTo(-r*.05,-r*.7,0,-r*.42);x.quadraticCurveTo(r*.05,-r*.7,r*.2,-r*.8);x.stroke()},
 planes(r,t,c){x.fillStyle='#fff';x.beginPath();x.moveTo(r*1.25,0);x.lineTo(-r,-r*.72);x.lineTo(-r*.55,0);x.fill();x.fillStyle='#d6e4ee';x.beginPath();x.moveTo(r*1.25,0);x.lineTo(-r*.55,0);x.lineTo(-r*.8,r*.62);x.fill();x.fillStyle=c;x.beginPath();x.moveTo(r*1.25,0);x.lineTo(-r*.55,0);x.lineTo(-r*.62,r*.28);x.fill()},
 stars(r,t,c){x.rotate(t*1.6);x.fillStyle=shade('#ffd545',r,'#ffab1f');x.strokeStyle='#ffc22e';x.lineJoin='round';x.lineWidth=r*.3;x.beginPath();for(let i=0;i<10;i++){const a=i*PI/5-PI/2,q=i%2?r*.45:r*.9;x.lineTo(cos(a)*q,sin(a)*q)}x.closePath();x.stroke();x.fill()},
 petals(r,t,c){x.rotate(t*1.3);x.scale(1,.55+.45*cos(t*2.6));for(let i=0;i<5;i++){x.save();x.rotate(i*TAU/5);x.fillStyle=c;x.beginPath();x.ellipse(0,-r*.55,r*.34,r*.5,0,0,TAU);x.fill();x.restore()}x.fillStyle='#ffe27a';x.beginPath();x.arc(0,0,r*.27,0,TAU);x.fill()}};
// where a thing is after u of its way (0 to 1). i makes each one a little different
const WAY={up:(u,q)=>[q.x+sin(u*6+q.i*2)*.03,1.25-u*1.6],down:(u,q)=>[q.x+sin(u*7+q.i*2)*.05,-.15+u*1.35],across:(u,q)=>[q.i%2?1.15-u*1.3:-.15+u*1.3,q.y+.10*sin(u*8+q.i*1.7)]};
const HOW={balloons:['up',11],bubbles:['up',16],hearts:['up',14],butterflies:['across',9],planes:['across',7],stars:['down',14],petals:['down',18]};
const stop=()=>{run++;kind='';if(cv){cv.remove();cv=null}};
function show(k,{calm=false}={}){stop();if(calm||!DRAW[k])return false;const my=run,[way,n]=HOW[k],long=6.2;kind=k;cv=document.createElement('canvas');cv.id='treat';cv.setAttribute('aria-hidden','true');cv.style.cssText='position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:1';document.body.append(cv);x=cv.getContext('2d');
 const L=Array.from({length:n},(_,i)=>({i,x:.04+.92*((i*.618+.13)%1),y:.10+.62*((i*.382+.2)%1),s:.72+.5*((i*.271)%1),at:i/n*2.6,c:C[i%5]}));let t0=0;
 const step=ms=>{if(my!==run)return;t0||=ms;const t=(ms-t0)/1000;if(t>long){stop();return}const w=innerWidth,h=innerHeight,d=min(1.5,devicePixelRatio||1);if(cv.width!==Math.round(w*d)||cv.height!==Math.round(h*d)){cv.width=Math.round(w*d);cv.height=Math.round(h*d)}x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,w,h);x.globalAlpha=min(1,(long-t)*2);
  const R=Math.max(9,min(46,Math.sqrt(w*h)*.036));for(const q of L){const u=(t-q.at)/3.5;if(u<=0||u>=1)continue;const p=WAY[way](u,q),z=WAY[way](u+.01,q);x.save();x.translate(p[0]*w,p[1]*h);if(k==='planes')x.rotate(Math.atan2((z[1]-p[1])*h,(z[0]-p[0])*w));if(k==='butterflies')x.rotate((z[0]>p[0]?1:-1)*.5+.2*sin(t*3+q.i));DRAW[k](R*q.s,t+q.i,q.c);x.restore()}
  requestAnimationFrame(step)};requestAnimationFrame(step);return true}
// the day as a number, the same everywhere: '2026-12-27'
const number=day=>Math.round(Date.parse((day||'2026-01-01')+'T00:00Z')/864e5)||0;
// one of them alone, as a picture for a list
const icon=k=>{const was=x,c=document.createElement('canvas');c.width=c.height=104;x=c.getContext('2d');x.translate(52,k==='balloons'?38:52);DRAW[k](k==='balloons'?26:k==='butterflies'?30:32,.35,C[{hearts:0,petals:4,butterflies:3,planes:0}[k]??2]);x=was;return c.toDataURL()};
return{KINDS,show,stop,icon,today:day=>KINDS[number(day)%KINDS.length],trick:day=>number(day)%3,get on(){return kind},
 hello:h=>h<5?'Hello, night owl!':h<12?'Good morning!':h<18?'Good afternoon!':'Good evening!'}})();
