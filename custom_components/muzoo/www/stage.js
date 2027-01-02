'use strict';
// The live Muzoo behind the setup and settings: it fills the page and moves aside for the sheet.
const Stage=(()=>{
const cv=document.getElementById('c'),N=24,MOST=700,keep=(s,k,v)=>{try{if(v===undefined)return JSON.parse(s[k]||'null');s[k]=JSON.stringify(v)}catch{}return null};
// a graphics chip that gave up three times in ten minutes is left alone: then there is a still picture instead
const lost=(keep(globalThis.sessionStorage,'muzooLost')||[]).filter(t=>Date.now()-t<6e5);let gl=lost.length>2?null:cv.getContext('webgl2',{alpha:false,antialias:false,depth:false,powerPreference:'high-performance'});if(gl&&gl.getParameter(gl.MAX_TEXTURE_SIZE)<4096)gl=null;
const body=new Uint8Array(N*MOST*4),head=new Uint8Array(64),F=new Float32Array(body.buffer),Hd=new Float32Array(head.buffer);
let art,thing=null,thing1=[1,1],scale=1,half=false,rest=0,mean=16,seenN=0,before=0,sharp=1,ac,gain,node,snd={},room,P,Q,buf,vao,none,now=null,goal=null,place=(w,h)=>({a:[0,0,1],b:[0,0,1],words:1}),volume=.8,mute=false,seen='idle',last=0,times=null;
const VS=`#version 300 es
precision highp float;
layout(location=0) in vec4 box;layout(location=1) in vec4 a;layout(location=2) in vec4 b;layout(location=3) in vec4 d;layout(location=4) in vec4 cell;layout(location=5) in vec4 way;
uniform vec3 view[2];uniform vec2 full;uniform float show,turn;
out highp vec2 p;flat out highp vec4 A;flat out highp vec4 B;flat out highp vec4 D;flat out highp vec4 C;flat out highp vec3 Y;
void main(){vec2 k=vec2(gl_VertexID&1,gl_VertexID>>1);p=mix(box.xy,box.zw,k);vec3 v=view[int(way.z)];
vec2 s=(v.xy+(p+vec2(way.w>.5?turn:0.,0))*v.z)/full*2.-1.;gl_Position=vec4(s.x,-s.y,0,1);A=a;B=b;D=d;C=cell;Y=vec3(way.x*(way.z<.5?show:1.),way.yw);}`;
const FS=`#version 300 es
precision highp float;uniform sampler2D art,own;uniform vec2 art1,own1;uniform float px;
in highp vec2 p;flat in highp vec4 A;flat in highp vec4 B;flat in highp vec4 D;flat in highp vec4 C;flat in highp vec3 Y;out vec4 o;
void main(){
 if(Y.y>.5){vec2 d=p-A.xy;vec2 e=abs(vec2(d.x*A.z+d.y*A.w,d.y*A.z-d.x*A.w));vec2 f=clamp((B.xy-e)/px+.5,0.,1.);o=vec4(B.zw,D.x,1)*(f.x*f.y*Y.x);return;}
 float x=p.x,y=p.y;
 vec2 t=vec2(A.x+A.y*x+A.w*x*x+(A.z+B.x*x)*y+B.y*y*y,B.z+B.w*x+D.y*x*x+(D.x+D.z*x)*y+D.w*y*y);
 vec2 dx=dFdx(t),dy=dFdy(t);
 if(t.x<.5||t.y<.5||t.x>C.z-.5||t.y>C.w-.5){o=vec4(0);return;}
 o=(Y.z>.5?textureGrad(own,(t+C.xy)*own1,dx*own1*.8,dy*own1*.8):textureGrad(art,(t+C.xy)*art1,dx*art1*.8,dy*art1*.8))*Y.x;}`;
const BV=`#version 300 es
void main(){gl_Position=vec4(vec2(gl_VertexID&1,gl_VertexID>>1)*4.-1.,0,1);}`;
const BF=`#version 300 es
precision highp float;uniform sampler2D room;uniform vec2 full,size;uniform float glow;uniform vec4 crop;uniform vec3 tint;uniform vec4 sky;out vec4 o;
float bayer(ivec2 q){int x=q.x&3,y=q.y&3;int m[16]=int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5);return (float(m[y*4+x])+.5)/16.;}
vec3 at(ivec2 q){return texelFetch(room,clamp(q,ivec2(0),ivec2(size)-1),0).rgb;}
void main(){vec2 u=gl_FragCoord.xy/full;u.y=1.-u.y;u=clamp(u*crop.xy+crop.zw,0.,1.);vec2 q=u*size-.5,f=fract(q);ivec2 i=ivec2(floor(q));
 vec3 c=mix(mix(at(i),at(i+ivec2(1,0)),f.x),mix(at(i+ivec2(0,1)),at(i+ivec2(1,1)),f.x),f.y);
 vec3 m=min(vec3(1),dot(c,vec3(.3,.6,.1))*1.15*tint);c=mix(mix(c,c*sky.rgb,sky.a),m,glow);
 o=vec4(floor(c*255.+bayer(ivec2(gl_FragCoord.xy)))/255.,1);}`;
const link=(v,f)=>{const p=gl.createProgram();for(const [t,s] of [[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(h));gl.attachShader(p,h)}gl.linkProgram(p);const u={p};return new Proxy(u,{get:(_,k)=>u[k]??=gl.getUniformLocation(p,k)})};
const once=async(f,...a)=>{try{return await f('',...a)}catch{return f('?again='+Date.now(),...a)}}; // and once more past every cache
const picture=src=>once(async q=>{const i=new Image();i.crossOrigin='anonymous';i.src=q&&/^data:/.test(src)?src:q&&src.includes('?')?src+q.replace('?','&'):src+q;await i.decode();return i});
// The movements cut their pictures out of one sheet, each at its own places. Those of a Plus download can be older than this page: they say which sheet they mean, and the first ones say nothing.
const SHEET=2,sheetOf=a=>a.sheet===SHEET?'core.webp':`core${a.sheet||1}.webp`;let sheet='core.webp',skin=null,cloth=null; // skin, cloth: the pet and the outfit that lie on the sheet now
const sheets=gl&&Promise.all([picture('core.webp'),picture('room.png')]);sheets?.catch?.(()=>{});
const tex=(t,i,mip)=>{t??=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,mip);gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,i);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
 for(const [k,v] of [[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_MAG_FILTER,mip?gl.LINEAR:gl.NEAREST],[gl.TEXTURE_MIN_FILTER,mip?gl.LINEAR_MIPMAP_LINEAR:gl.NEAREST]])gl.texParameteri(gl.TEXTURE_2D,k,v);
 if(mip){gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAX_LEVEL,2);gl.generateMipmap(gl.TEXTURE_2D)}return t};
// each alert's own thing is a picture of its own: small files that wait here, and only the one that is shown is unpacked
const files={};let shown='';
const file=n=>files[n]??=once(async q=>{const r=await fetch(`prop/${n}.webp${q}`);if(!r.ok)throw Error('missing');return URL.createObjectURL(await r.blob())}).catch(()=>{delete files[n];return''});
async function bring(n){if(!gl||n===shown||!art.props.includes(n))return;const u=await file(n);if(!u)return;const i=new Image();i.src=u;try{await i.decode()}catch{return}
 if(host.scene()!==n||n===shown)return;thing=tex(thing,i,true);thing1=[1/i.width,1/i.height];shown=n;host.have(n)}
async function later(){for(const n of art.props){await new Promise(r=>setTimeout(r,400));await file(n)}}
function setup([core,back]){
 P=link(VS,FS);Q=link(BV,BF);air=globalThis.Air?.(gl,link);breeze();
 art.t=tex(null,core,true);room=tex(null,back,false);
 vao=gl.createVertexArray();none=gl.createVertexArray();gl.bindVertexArray(vao);buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,body.length,gl.DYNAMIC_DRAW);
 for(let i=0;i<6;i++){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,4,gl.FLOAT,false,N*4,i*16);gl.vertexAttribDivisor(i,1)}
 gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA)}
let dpr=1,air,calm=false,outside=['',false],peek=null; // the weather all over the room, see air.js. peek: one that is only tried out
const breeze=()=>air?.set(...(peek||outside));
function fit(jump){
 const w=innerWidth,h=innerHeight;dpr=Math.min(devicePixelRatio||1,Math.sqrt(4.1e6/(w*h)))*scale;
 const W=Math.round(w*dpr),H=Math.round(h*dpr);if(cv.width!==W||cv.height!==H){cv.width=W;cv.height=H}
 const v=place(w,h),t=v.t||[v.a[0]+74*v.a[2],v.a[1]+322*v.a[2]];host.room?.(Math.min((v.b[0]+924*v.b[2]),w-v.b[0]-924*v.b[2])>=350*v.b[2]);goal=[...v.a,...v.b,v.words,(v.b[0]+art.feetX*v.b[2])/w-.725,...t];if(jump||!now)now=[...goal]}
// ---- the wallpaper. A colour fills the screen. A scene keeps its shape: its light stays behind the character, and its ground under the feet
let paper={id:''},pinned=0;
const OWN=/^(mine$|art-)/,SCENERY=['night','hills','dunes','sea','aurora','city'],WALLS=['','blue','plum','berry','clay','stone',...SCENERY];
function framed(now1=now){const own=OWN.test(paper.id);if(!own&&!SCENERY.includes(paper.id))return[1,1,-now1[7],0];
 const w=cv.width/dpr,h=cv.height/dpr,a=w/h;if(own){const r=paper.w/paper.h,x=Math.min(1,a/r),y=Math.min(1,r/a);return[x,y,(1-x)/2,(1-y)*.4]} // the middle of a photo, a little above it
 const x=Math.min(1,a/1.6),y=Math.min(1,1.6/a),at=.725+now1[7],feet=(now1[4]+art.feetY*now1[5])/h;
 return[x,y,Math.min(1-x,Math.max(0,.725-at*x)),Math.min(.3,Math.max(0,.9-feet*y))]}
async function hang(id,src=''){id=WALLS.includes(id)||OWN.test(id)&&src?id:'';if(!OWN.test(id))src='';const my=++pinned;if(id===paper.id&&src===paper.src){toned();return true}
 let i;try{i=await picture(src||(id?`wall/${id}.webp`:'room.png'))}catch{return false} // then the last one stays
 if(my!==pinned)return true;paper={id,src,w:i.width,h:i.height};if(gl&&room)room=tex(room,i,false);else if(!gl)cv.style.background=`#17494a url("${i.src}") 50% 100%/cover`;host.walled?.(id);look1(id&&i);return true}
// ---- what lies on the wallpaper takes its colour from there: a darker shade of the part behind it, or a lighter one where that is dark already. How light each one is never depends on the picture, so words stay easy to read. The green one has the colours of the page itself
let bits=null;const MAP=[40,25];
const look1=i=>{bits=null;if(i)try{const c=document.createElement('canvas');[c.width,c.height]=MAP;const x=c.getContext('2d');x.drawImage(i,0,0,...MAP);bits=x.getImageData(0,0,...MAP).data}catch{}toned()};
const lab=(r,g,b)=>{const f=v=>(v/=255)<.04045?v/12.92:((v+.055)/1.055)**2.4;[r,g,b]=[f(r),f(g),f(b)];const l=Math.cbrt(.4122*r+.5363*g+.0514*b),m=Math.cbrt(.2119*r+.6807*g+.1074*b),s=Math.cbrt(.0883*r+.2817*g+.63*b);return[.2105*l+.7936*m-.0041*s,1.978*l-2.4286*m+.4506*s,.0259*l+.7828*m-.8087*s]};
const rgb=(L,C,h)=>{for(;;C-=.005){const a=Math.max(0,C)*Math.cos(h),b=Math.max(0,C)*Math.sin(h),l=(L+.3963*a+.2158*b)**3,m=(L-.1056*a-.0639*b)**3,s=(L-.0895*a-1.2915*b)**3,v=[4.0767*l-3.3077*m+.231*s,-1.2685*l+2.6097*m-.3413*s,-.0042*l-.7034*m+1.7076*s];if(C<=0||v.every(x=>x>-.002&&x<1.002))return v.map(x=>Math.round(255*Math.min(1,Math.max(0,x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055))))}};
function toned(){const put=(k,v)=>{const s=document.documentElement.style;v?s.setProperty('--wall-'+k,v):s.removeProperty('--wall-'+k)};
 if(!bits||!goal){for(const k of ['veil','deep','tone','ink','soft','pale','over','glow'])put(k);api.toned?.('');return}
 const plain=!OWN.test(paper.id)&&!SCENERY.includes(paper.id),[cx,cy,ox,oy]=plain?[1,1,.225,0]:framed(goal),tall=!plain&&innerWidth<innerHeight*1.05,bins=Array.from({length:12},()=>[0,0,0]);let n=0,light=0; // the lists lie on the left, or at the top of a phone, and the buttons along the bottom. A plain colour gives the same everywhere
 for(let y=0;y<MAP[1];y++)for(let x=0;x<MAP[0];x++){const u=(x+.5)/MAP[0],v=(y+.5)/MAP[1];if(!(v>.8||(tall?v<.5:T.rtl&&!plain?u>.42:u<.58)))continue;
  const at=(t,m)=>Math.min(m-1,Math.max(0,Math.floor(t*m))),p=4*(at(v*cy+oy,MAP[1])*MAP[0]+at(u*cx+ox,MAP[0])),[L,a,b]=lab(bits[p],bits[p+1],bits[p+2]),c=Math.hypot(a,b);n++;light+=L;const k=bins[Math.floor((Math.atan2(b,a)/Math.PI+1)*5.9999)];k[0]+=a;k[1]+=b;k[2]+=c}
 light/=n;let best=0;const sum=i=>[11,0,1].reduce((t,d)=>{const k=bins[(i+d)%12];return[t[0]+k[0],t[1]+k[1],t[2]+k[2]]},[0,0,0]);for(let i=1;i<12;i++)if(sum(i)[2]>sum(best)[2])best=i; // the colour there is most of, not a mix of all
 const [a,b]=sum(best),h=Math.atan2(b,a),c=Math.hypot(a,b)/n,deep=light<.26?light+.13:Math.min(.27,Math.max(.16,light-.14)),C=(k,most)=>Math.min(c*k,most),css=(v,o='')=>'#'+v.map(x=>x.toString(16).padStart(2,'0')).join('')+o;
 put('deep',css(rgb(deep,C(1,.07),h)));put('tone',css(rgb(.42,C(1.3,.1),h)));put('ink',css(rgb(.28,C(1,.05),h)));put('soft',css(rgb(.46,C(.7,.04),h)));put('pale',css(rgb(.88,C(.4,.03),h)));const veil=rgb(.2,C(.7,.045),h);put('veil',css(veil,'d9'));put('over',light>.62?css(rgb(.28,C(1,.05),h)):'');put('glow',light>.62?'#ffffffcc':css(veil,'d9'));api.toned?.(css(veil,'99'))}
addEventListener('resize',()=>setTimeout(toned,400)); // once the page has its new shape
function draw(n,dt=0){
 if(!gl)return;const sky=air?.room(dt,calm)||[1,1,1,0];
 gl.viewport(0,0,cv.width,cv.height);gl.disable(gl.BLEND);gl.useProgram(Q.p);gl.bindVertexArray(none);gl.bindTexture(gl.TEXTURE_2D,room);
 gl.uniform2f(Q.full,cv.width,cv.height);gl.uniform2f(Q.size,paper.w||art.roomW,paper.h||art.roomH);gl.uniform1f(Q.glow,Hd[1]);gl.uniform4f(Q.crop,...framed());gl.uniform3f(Q.tint,Hd[2],Hd[3],Hd[4]);gl.uniform4f(Q.sky,...sky);gl.drawArrays(gl.TRIANGLES,0,3);
 if(air&&sky[3]>0){const w=cv.width/dpr,h=cv.height/dpr,[x,y,s]=now;air.draw(w,h,now[6]>.5?[x+70*s,y+186*s,x+596*s,y+346*s]:[-9e3,0,-9e3,0],now[4]+694*now[5],now[3]+924*now[5]<w*.45,calm)}
 gl.enable(gl.BLEND);gl.useProgram(P.p);gl.bindVertexArray(vao);gl.bindTexture(gl.TEXTURE_2D,art.t);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferSubData(gl.ARRAY_BUFFER,0,F,0,n*N);
 gl.uniform2f(P.full,cv.width,cv.height);gl.uniform2f(P.art1,1/art.w,1/art.h);gl.uniform1f(P.px,1/(now[5]*dpr));gl.uniform1f(P.show,now[6]);gl.uniform1f(P.turn,T.rtl?288:0); // in Arabic an alert's own thing stands over the right end of the words

 gl.uniform1i(P.own,1);gl.uniform2f(P.own1,...thing1);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,thing||art.t);gl.activeTexture(gl.TEXTURE0);
 gl.uniform3fv(P['view[0]'],now.slice(0,6).map(v=>v*dpr));gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,n)}
let lent=null,plus=null,opened=null; // where the voices and outfits of Plus are, null without it. opened: the pets a key opened, and where they are
const SPEAKS=['en','de','ar','es','fr','nl','it','pl'];let mum=false,talks='voice',words1=''; // a language without a voice would get sounds, never a voice in a wrong language
const SOFT=['purr','tickle','stuck','warm','air','raining','left','morning','soon','dose','praise','room','guard','silent','sun','rain','storm','snow','wind','hot','cold','music','worry','sleepy','home','timer','party','treat','suit','habit','look','fine']; // the pet's own sound where the voice has nothing for these
// ---- every pet has an instrument, and every moment a small melody: [half steps, start, length] of each note
const TUNE={door:[[7,0,.3],[3,.2,.5],[7,.75,.3],[3,.95,.7]],battery:[[7,0,.4],[5,.28,.4],[2,.56,.4],[0,.84,.9]],washer:[[0,0,.3],[4,.13,.3],[7,.26,.3],[12,.42,.9]],camera:[[9,0,.8],[5,.42,1.1]],
 welcome:[[0,0,.3],[4,.12,.3],[7,.24,.3],[4,.4,.3],[7,.52,.3],[12,.68,1]],hello:[[0,0,.3],[7,.17,.3],[9,.34,.7]],relief:[[4,0,.4],[7,.2,.4],[12,.45,.9]],night:[[7,0,.8],[4,.45,.8],[0,.9,1.3]],
 stuck:[[0,0,.2],[1,.16,.2],[0,.32,.2],[1,.48,.2],[0,.64,.6]],warm:[[12,0,.4],[8,.24,.4],[4,.48,.9]],air:[[0,0,.7],[5,.35,.7],[9,.7,1.1]],raining:[[12,0,.2],[7,.14,.2],[10,.34,.2],[5,.46,.2],[9,.66,.5]],
 left:[[0,0,.3],[7,.16,.5],[0,.6,.3],[7,.76,.7]],sent:[[4,0,.2],[9,.15,.3],[4,.45,.2],[9,.6,.3],[16,.9,.9]],coming:[[7,0,.2],[7,.18,.25],[4,.45,.25],[7,.62,.25],[12,.8,.8]],parcel:[[0,0,.25],[0,.18,.25],[7,.36,.4],[4,.62,.25],[12,.8,1]],mishap:[[7,0,.4],[3,.3,.4],[1,.6,.5],[0,.95,1]],hug:[[7,0,.25],[12,.13,.5]],purr:[[-12,0,.7],[-10,.45,.7],[-12,.9,.7],[-10,1.35,.7]],tickle:[[12,0,.12],[14,.12,.12],[12,.24,.12],[16,.42,.12],[14,.54,.2]],okay:[[0,0,.2],[7,.12,.4]],win:[[7,0,.2],[7,.14,.2],[12,.28,.8]],
 morning:[[0,0,.5],[4,.25,.5],[7,.5,.5],[12,.8,1.1]],soon:[[7,0,.3],[12,.2,.6],[7,.75,.3],[12,.95,.8]],dose:[[0,0,.3],[4,.16,.3],[7,.32,.3],[12,.5,.6],[7,.95,.8]],praise:[[7,0,.2],[7,.13,.2],[12,.26,.3],[16,.5,.3],[19,.72,.9]],room:[[7,0,.5],[6,.35,.5],[3,.75,1]],guard:[[0,0,.2],[6,.18,.2],[0,.5,.2],[6,.68,.2],[0,1,.2],[6,1.18,.5]],silent:[[7,0,.3],[7,.4,.3],[1,.9,1]],
 sun:[[0,0,.3],[4,.15,.3],[7,.3,.3],[9,.45,.3],[12,.62,.9]],rain:[[12,0,.15],[7,.17,.15],[14,.3,.15],[9,.5,.15],[12,.68,.15],[5,.85,.15],[9,1.02,.5]],storm:[[-12,0,.6],[-11,.3,.6],[-12,.65,.6],[7,1.1,.2],[6,1.28,.6]],snow:[[19,0,.5],[16,.3,.5],[21,.6,.5],[14,.9,.5],[19,1.2,1.1]],wind:[[0,0,.9],[7,.3,.9],[12,.7,.9],[5,1.15,1.1]],hot:[[9,0,.3],[9,.35,.3],[4,.7,.4],[2,1.05,.4],[-3,1.4,.75]],cold:[[12,0,.1],[13,.1,.1],[12,.2,.1],[13,.3,.1],[12,.4,.1],[13,.5,.1],[7,.75,.7]],
 music:[[0,0,.25],[7,.25,.25],[4,.5,.25],[7,.75,.25],[9,1,.25],[7,1.25,.25],[12,1.5,.7]],worry:[[3,0,.6],[2,.45,.6],[0,.95,.9]],sleepy:[[7,0,.5],[4,.4,.5],[2,.8,.5],[0,1.2,.7]],home:[[0,0,.2],[4,.12,.2],[7,.24,.2],[12,.38,.3],[7,.62,.2],[12,.76,.9]],timer:[[12,0,.2],[16,.15,.2],[12,.3,.2],[16,.45,.2],[12,.6,.2],[16,.75,.9]],party:[[0,0,.2],[4,.14,.2],[7,.28,.2],[12,.44,.3],[9,.7,.2],[12,.86,.2],[16,1.02,1]],
 treat:[[12,0,.2],[14,.1,.2],[16,.2,.2],[19,.3,.2],[24,.42,.9]],suit:[[4,0,.2],[9,.14,.2],[14,.28,.2],[18,.44,.8]],habit:[[0,0,.2],[2,.13,.2],[4,.26,.2],[7,.4,.3],[12,.66,.6]],look:[[7,0,.4],[3,.28,.8]],fine:[[12,0,.2],[9,.18,.2],[14,.36,.2],[12,.6,.7]]};
// what is said while the weather, a mood, an outfit or a surprise is shown
const WORDS={sky:v=>v,mood:v=>({night:'sleepy'})[v]||v,way:v=>v,wear:()=>'suit',treat:()=>'treat'};
// root, wave, its overtones, how each note slides (from, to), tone filter, length, trembling (speed, depth), loudness
const SOUND={fluffy:[523.25,'sine',[[1,1],[2,.25]],1,1,6e3,1,0,0,.27],cat:[587.33,'triangle',[[1,1],[2,.2]],.84,.94,2600,1,5.5,9,.33],puppy:[392,'triangle',[[1,1],[1.5,.3]],1.22,.86,1900,.6,0,0,.36],bunny:[783.99,'sine',[[1,1],[3,.12]],.9,1.09,7e3,.5,0,0,.35],
 panda:[349.23,'sine',[[1,1],[4,.32],[9.2,.06]],1,1,8e3,.65,0,0,.31],dino:[220,'sawtooth',[[1,1],[.5,.5]],1.1,.95,1100,.9,17,14,.34],robot:[440,'square',[[1,1],[2.01,.25]],1,1,2300,.55,0,0,.26],
 lantern:[659.25,'sine',[[1,1],[2.76,.3],[5.4,.1]],1,1,9e3,1.2,0,0,.27],
 jelly:[698.46,'sine',[[1,1],[2,.12]],.72,1.16,5200,.7,7,14,.3],dragon:[329.63,'triangle',[[1,1],[2,.3],[3,.12]],.9,1,1700,.9,0,0,.36],
 fox:[293.66,'triangle',[[1,1],[2,.18],[4,.06]],.94,1.04,2100,1,0,0,.35],owl:[246.94,'sine',[[1,1],[2,.22],[3,.05]],1.05,.92,1500,1.1,5,7,.27],
 crane:[554.37,'triangle',[[1,1],[2,.12],[3.98,.3]],1.05,1,5200,.65,0,0,.36],
 astronaut:[415.3,'sine',[[1,1],[2,.1],[4,.05]],1,1,3600,.7,0,0,.3], // one clear, calm tone
 mira:[466.16,'sine',[[1,1],[2,.14],[3,.04]],1,1,4200,.7,0,0,.3],radio:[349.23,'triangle',[[1,1],[2,.2],[3,.08]],1,1,1900,.85,0,0,.34],
 detective:[311.13,'sine',[[1,1],[3,.4],[5,.16],[7,.06]],1,1,2400,.95,4.2,4,.3],stones:[196,'sine',[[1,1],[2.76,.3],[5.4,.07]],1,1,2600,.5,0,0,.42],
 armour:[261.63,'triangle',[[1,1],[2.4,.34],[4.1,.14]],1,.97,3000,.8,0,0,.32],cactus:[392,'triangle',[[1,1],[3,.1]],.96,1.05,2000,.5,0,0,.36],espresso:[523.25,'sine',[[1,1],[2.3,.3],[3.9,.12]],1,1.03,4600,.45,11,9,.3],
 shadow:[369.99,'sine',[[1,1],[1.5,.22],[2.99,.14]],.8,1.1,3200,1.15,4.5,10,.32]};
const LOUD=/^(smoke|leak|gas)$/,ALARM=[0,.9,1.8].flatMap(d=>[[988,d],[1318.5,d+.16],[988,d+.32]]);
// ---- every pet has a voice of its own: how high it is, and whether it hums like a machine. All are made from the same recordings, with the same length, so the mouth still fits.
const VOICE={fluffy:[1],cat:[1.14],puppy:[.87],bunny:[1.3],panda:[.79],dino:[.68],robot:[.95,1],lantern:[.92],jelly:[1.22],dragon:[.74],fox:[.83],owl:[.71],crane:[1.07],shadow:[1.035]};
// the grown-up characters speak like people: a woman or a man, as somebody chose. In a language without these recordings they have their sounds
const ALONE=['astronaut','mira','radio','detective','stones','armour','cactus','espresso'],CLEAR=['en','ar'],BORN={radio:'m',detective:'m',armour:'m',espresso:'m'};let talker='',clear=null,calmOn=false;
const whose=id=>talker||BORN[id]||'w',tape=(id,lang)=>ALONE.includes(id)?CLEAR.includes(lang)?`${lang}_${whose(id)}`:'':SPEAKS.includes(lang)?lang:'';
const quietOne=()=>ALONE.includes(pet)!==calmOn; // the voice that is here is not its own
// shape changes the voice in v (24 kHz) and keeps its length: read faster or slower, then put together again from pieces that fit each other
function shape(v,up,hum){const N=v.length;if(up!==1){const M=Math.floor(N/up),x=new Float32Array(M+1200),H=360,W=720,S=216,o=new Float32Array(N+W),near=j=>j>=0&&j<x.length?x[j]:0;
  for(let i=0;i<M;i++){const a=i*up,j=a|0,f=a-j,q=v[j-1]||0,r=v[j]||0,s=v[j+1]||0,t=v[j+2]||0;x[i]=r+.5*f*(s-q+f*(2*q-5*r+4*s-t+f*(3*(r-s)+t-q)))}
  let at=0;for(let k=0;k*H<N;k++){const want=Math.round(k*H/up);let to=want;if(k){const go=at+H;let loud=0;for(let i=0;i<W;i+=8)loud+=Math.abs(near(go+i));
    if(loud>.09){let top=-9;const try1=d=>{let c=0,e=1e-6;for(let i=0;i<W;i+=3){const a=near(want+d+i);c+=a*near(go+i);e+=a*a}c/=Math.sqrt(e);if(c>top){top=c;to=want+d}};for(let d=-S;d<=S;d+=4)try1(d);const m=to-want;for(let d=m-3;d<=m+3;d++)try1(d)}}
   for(let i=0;i<W;i++)o[k*H+i]+=near(to+i)*(.5-.5*Math.cos(2*Math.PI*(i+.5)/W));at=to}v=o.subarray(0,N)}
 if(hum){const o=new Float32Array(N);for(let i=0;i<N;i++){const e=i>190?v[i-190]:0;const q=(v[i]*1.1+e*.58)*(.78+.32*Math.sin(i*2*Math.PI*62/24000)),b=Math.abs(q);o[i]=b<.7?q:Math.sign(q)*(.7+.25*Math.tanh((b-.7)/.25))}v=o}
 return v}
// voiced makes the sounds of one pet from the tracks of a language, beside the page, so that the pet keeps moving
let maker=null,jobs=new Map(),jobN=0;
const SOONER=['hello','door','welcome','okay','hug'],row=raw=>Object.keys(raw).sort((a,b)=>(SOONER.indexOf(b)>=0)-(SOONER.indexOf(a)>=0));
function voiced(raw,id,each){const [up,hum]=VOICE[id]||[1],c=new (window.OfflineAudioContext||window.webkitOfflineAudioContext)(1,1,24000),one=(n,done)=>{const [v,t]=raw[n],b=c.createBuffer(1,v.length,24000),o=b.getChannelData(0),w=done||v,k=done?1:1/32768;for(let i=0;i<o.length;i++)o[i]=Math.max(-1,Math.min(1,w[i]*k+(t?t[i]/32768:0)));p[n]=b;each?.(n,b)},p={};
 const plain=()=>{for(const n in raw)if(!p[n])one(n);return p};if(up===1&&!hum||!Object.values(raw).some(r=>r[1]))return Promise.resolve(plain());
 return new Promise(end=>{try{if(!maker){maker=new Worker(URL.createObjectURL(new Blob([shape+';onmessage=e=>{const{k,raw,up,hum}=e.data,o={};for(const n in raw){const f=new Float32Array(raw[n].length);for(let i=0;i<f.length;i++)f[i]=raw[n][i]/32768;const v=shape(f,up,hum).slice();postMessage({k,n,v},[v.buffer])}postMessage({k})}'],{type:'text/javascript'})));
   maker.onmessage=e=>{const{k,n,v}=e.data,f=jobs.get(k);if(n)return f?.one(n,v);jobs.delete(k);f?.(1)};maker.onerror=()=>{for(const f of jobs.values())f(null);jobs.clear();maker=null}}
  if(maker.busy&&jobs.size&&![...jobs.values()].some(f=>f.id===id)){maker.terminate();const old=[...jobs.values()];jobs.clear();maker=null;for(const f of old)f(0);voiced(raw,id,each).then(end);return} // nobody waits for the one before any more
  const k=++jobN,f=o=>end(o===0?{}:o?p:plain());f.id=id;f.one=one;jobs.set(k,f);maker.busy=true;maker.postMessage({k,up,hum,raw:Object.fromEntries(row(raw).map(n=>[n,raw[n][0]]))})}catch{end(plain())}})}
const kept={pack:null,snd:null};let unready=false; // unready: its voice is being made. What is not there yet is told with its sound, never with the voice of another
async function revoice(id){if(ALONE.includes(id)||calmOn){if(spoken&&(!calmOn||!ALONE.includes(id)||clear?.k!==plus+tape(id,tongue)))await api.speak(tongue);return}if(kept.pack)pack={};snd={};unready=true;for(const w of ['pack','snd']){const raw=kept[w];if(!raw)continue;const p=await voiced(raw,id,(n,b)=>{if(pet===id&&kept[w]===raw)(w==='pack'?pack:snd)[n]=b});if(pet!==id||kept[w]!==raw)return;if(w==='pack')pack=p;else snd=p}unready=false}
// notes plays one melody and returns how to stop it
function notes(c,out,id,n){const t=c.currentTime+.05,bus=c.createGain();bus.connect(out);const stop=()=>{try{bus.gain.cancelScheduledValues(0);bus.gain.setTargetAtTime(0,c.currentTime,.015);setTimeout(()=>bus.disconnect(),200)}catch{}};
 const one=(to,wave,f0,f1,at,len,v,rate,deep)=>{const o=c.createOscillator(),g=c.createGain();o.type=wave;o.frequency.setValueAtTime(f0,at);if(f1!==f0)o.frequency.exponentialRampToValueAtTime(f1,at+len*.6);let w;if(rate){w=c.createOscillator();const k=c.createGain();w.frequency.value=rate;k.gain.value=deep;w.connect(k);k.connect(o.frequency);w.start(at);w.stop(at+len+.05)}
  g.gain.setValueAtTime(0,at);g.gain.linearRampToValueAtTime(v,at+.012);g.gain.exponentialRampToValueAtTime(.0008,at+len);o.connect(g);g.connect(to);o.start(at);o.stop(at+len+.05)};
 if(LOUD.test(n)){for(const[f,d]of ALARM)for(const[k,v]of[[1,.36],[2,.09]])one(bus,'sine',f*k,f*k,t+d,.9,v);return{stop}} // the same loud alarm for every pet
 const [root,wave,parts,from,to,cut,long,rate,deep,loud]=SOUND[id]||SOUND.fluffy,low=c.createBiquadFilter();low.frequency.value=cut;low.connect(bus);
 for(const[h,at,len]of TUNE[n]||[])for(const[k,v]of parts){const f=root*2**(h/12)*k;one(low,wave,f*from,f*to,t+at,Math.max(.12,len*long),v*loud,rate,deep*f/root)}
 return{stop}}
function say(n){if(node){try{node.stop()}catch{}node=null}if(talks==='silent'&&!LOUD.test(n))return;const b=mum||quietOne()?null:pack[n]||(calmOn?null:snd[n]);if(!b&&ac&&!mute&&(SOFT.includes(n)||LOUD.test(n)||(plus===null||mum||quietOne()||calmOn||unready)&&TUNE[n])){if(ac.state==='running')node=notes(ac,gain,pet,n);return}if(!ac||!b||mute)return;node=ac.createBufferSource();node.buffer=b;node.connect(gain);node.start();if(ac.state!=='running'){const n=node;setTimeout(()=>{if(ac.state!=='running')try{n.stop()}catch{}},600)}} // not allowed to speak yet: stay silent instead of speaking late
const tone=k=>{if(!ac||mute||talks==='silent'||ac.state!=='running')return;const t=ac.currentTime+.01,o=ac.createOscillator(),g=ac.createGain();o.frequency.value=k>1?523.3*2**([0,2,4,7,9,12,14,16][k-2]/12):k?784:523.3;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.2,t+.012);g.gain.exponentialRampToValueAtTime(.0008,t+.42);o.connect(g);g.connect(gain);o.start(t);o.stop(t+.45)}; // a low and a high one for its hands
const lag=()=>ac?Math.min(.3,ac.outputLatency||ac.baseLatency||0):0,sec=()=>performance.now()/1000;
let pack={},spoken=0,tune=[false,false];
// ---- words in other languages, or with letters the pictures do not have, are written by the browser
const css=document.createElement('style');css.textContent=`@font-face{font-family:"Baloo 2";font-weight:400 500;font-display:swap;src:url(font/regular.ttf)}@font-face{font-family:"Baloo 2";font-weight:600 800;font-display:swap;src:url(font/bold.ttf)}@font-face{font-family:"Baloo 2";font-weight:400 500;font-display:swap;src:url(font/arabic.woff2);unicode-range:U+0600-06FF,U+0750-077F,U+08A0-08FF,U+FB50-FDFF,U+FE70-FEFF}@font-face{font-family:"Baloo 2";font-weight:600 800;font-display:swap;src:url(font/arabic-bold.woff2);unicode-range:U+0600-06FF,U+0750-077F,U+08A0-08FF,U+FB50-FDFF,U+FE70-FEFF}
#words{position:fixed;left:0;top:0;width:500px;transform-origin:0 0;pointer-events:none;z-index:2;font:700 88px/1.07 "Baloo 2",ui-rounded,system-ui,sans-serif;color:#fff6ee;overflow-wrap:break-word}#words[lang=ar]{line-height:1.28}#words p{margin:0}#words p+p{font-size:48px;line-height:1.15;color:#ffd9c4;margin-top:22px}#words[lang=ar] p+p{line-height:1.35;margin-top:14px}
#words i{font-style:normal;display:inline-block;opacity:0;transform:scale(0)}#words.in i{opacity:1;transform:none;transition:transform .5s cubic-bezier(.3,1.9,.5,1) calc(var(--n)*90ms),opacity .12s calc(var(--n)*90ms)}#words.out{opacity:0;translate:0 -26px;transition:opacity .25s,translate .25s}
@media(prefers-reduced-motion:reduce){#words i{transform:none!important;transition:opacity .2s!important}}`;document.head.append(css);
const box=document.createElement('div');box.id='words';box.hidden=true;document.body.append(box);
const drawn=/^[\x20-\x7e·€£’–é]*$/; // the letters there are pictures of
let hearts=0;const GAME={hide:'Watch the heart!',guess:'Which hand?',win:'You found it!',miss:'The other hand!',watch:'Watch my hands!',repeat:'Your turn!',right:'Just like me!',wrong:'Not quite!',champ:'You win!',lost:'I win!',catch:'Catch the hearts!',caught:'You caught {0}!',groove:'Dance with me!',quick:'You got me!',late:'Too slow!',early:'I was still dancing!'}; // a small game, in the pet's own movements
const turnWords=s=>{const [r,w]=host.score();if(s==='catch')return[T(GAME[s]),T('Hearts: {0}',w)];if(s==='caught'){const old=+keep(globalThis.localStorage,'muzooHearts')||0;if(w>old)keep(globalThis.localStorage,'muzooHearts',w);return[w?T(GAME[s],w):T('Let’s try again!'),w>old?T('A new record!'):T('Your record: {0}',old)]}if(s==='groove')return[T(GAME[s]),T('Tap when I stop!')];return[T(GAME[s]),/hide|watch/.test(s)?T('Round {0} of 3',r):s==='guess'?T('Tap a hand'):s==='repeat'?T('Tap them in the same order'):T('You {0} · Me {1}',w,r-w)]};
const own=(n,head,detail)=>{const c=!head&&ALONE.includes(pet)&&CALM[n],h=c?T(c):head||(HEADS[n]?T(HEADS[n]):'');return c||!gl||T.lang!=='en'||!drawn.test(h+detail)?[h,T.rtl?detail.replace(/, /g,'، '):detail]:null};
function write(w){box.hidden=!w;box.className='';if(!w)return;box.lang=T.lang;box.dir=T.rtl?'rtl':'ltr';let n=0;
 box.replaceChildren(...w.filter(Boolean).map(t=>{const p=document.createElement('p');let to=p; // inside Arabic, the words of a Latin name stay in their own order
  t.split(/[^\S\u00a0]+/).forEach((x,k)=>{const i=document.createElement('i');i.textContent=x;i.style.setProperty('--n',n++);p.append(k&&to===p?' ':'');
   if(T.rtl){const latin=/\p{Script=Latin}/u.test(x),arab=/\p{Script=Arabic}/u.test(x);if(arab&&to!==p){to=p;p.append(' ')}else if(latin&&!arab&&to===p){to=document.createElement('bdi');to.dir='ltr';p.append(to)}else if(to!==p)to.append(' ')}
   to.append(i)});return p}));
 for(const [k,p] of [...box.children].entries()){let s=w[0]&&!k?88:48;p.style.fontSize=s+'px';if(!w[0])p.style.margin=0;const most=()=>s*(w[0]&&!k?2:3)*parseFloat(getComputedStyle(p).lineHeight)/s*1.05; // smaller until it fits
  while(s>22&&(p.offsetHeight>most()||[...p.querySelectorAll('i')].some(i=>i.offsetWidth>500))){s*=.94;p.style.fontSize=s+'px'}}}
function lead(){if(box.hidden)return;const t=Hd[5],s=now[2];box.style.transform=`translate(${now[8]}px,${now[9]}px) scale(${s})`;box.style.visibility=now[6]>.5?'':'hidden';box.classList.toggle('in',t>=Hd[7]);box.classList.toggle('out',t>=Hd[6]-.05)}
function loop(ts){
 requestAnimationFrame(loop);if(half&&ts-last<30)return;const dt=Math.min(100,ts-last);
 if(times&&last&&ts-last<1500)times.push(ts-last);
 // too slow for three seconds: fewer dots. If that does not help, the dots were not the reason (power saving, for example) and they come back.
 // At last thirty pictures a second, because an even pace looks calmer than a hurried one.
 if(ts>rest&&!half&&gl&&!document.hidden&&ts-last<250){mean+=(ts-last-mean)*.03;if(++seenN>100){if(mean<=22)seenN=before=0;else{
  if(before&&mean>before*.93){scale=sharp;half=true}else if(scale>.56){before=mean;sharp=scale;scale=Math.max(.55,scale*.8)}else half=true;
  seenN=0;fit();keep(globalThis.localStorage,'muzooPace',[scale,half,Date.now()])}}}
 last=ts;const k=1-Math.exp(-dt/110);for(let i=0;i<10;i++)now[i]+=(goal[i]-now[i])*k;
 draw(host.frame(ts/1000,lag()),dt);
 lead();const s=host.scene();if(s==='catch'&&seen===s){const n=host.score()[1],p=box.lastChild;if(n!==hearts&&p){hearts=n;const i=document.createElement('i');i.textContent=T('Hearts: {0}',n);i.style.setProperty('--n',0);p.replaceChildren(i)}}else hearts=0;if(s!==seen){const was=seen;seen=s;if(s==='idle'){write();if(!looking)api.ended(was)}else{if(GAME[s]){write(turnWords(s));if(/win|champ|right|quick|caught/.test(s)&&!mute&&talks!=='silent'&&ac?.state==='running')notes(ac,gain,pet,'win')}else write(own(s,'',''));bring(s);api.began(s)}}}
const at=e=>[(e.clientX-now[3])/now[5],(e.clientY-now[4])/now[5]],hand=k=>e=>host.touch&&now&&host.touch(k,...at(e),sec());
cv.addEventListener('pointerdown',e=>{api.wake();hand('down')(e)});addEventListener('pointermove',hand('move'));for(const k of ['pointerup','pointercancel'])addEventListener(k,hand('up'));
addEventListener('keydown',e=>{if(host.scene?.()==='catch'&&/^Arrow(Left|Right)$/.test(e.key)){e.preventDefault();const h=host.hearts().filter(([x])=>x<924===(e.key==='ArrowLeft')).pop();if(h){host.touch('down',h[0],h[1],sec());host.touch('up',0,0,sec())}} // the lowest heart on that side
 if(/^(guess|repeat|groove)$/.test(host.scene?.())&&/^Arrow(Left|Right)$/.test(e.key)){e.preventDefault();host.touch('down',924+(e.key==='ArrowLeft'?-250:250),480,sec());host.touch('up',0,0,sec())}});
cv.addEventListener('contextmenu',e=>e.preventDefault());addEventListener('resize',()=>now&&fit(true));
let yes,no;// ---- the pets: other pictures on the same bones, so every movement stays the same
const FREE=['fluffy','astronaut','cat','puppy'],den=id=>(FREE.includes(id)?'':opened?.[id]??(plus||''))+'pet/'+id; // the other pets come with a key
let pet='fluffy',tall=370,asked=0;
function onto(x,w,i){const c=document.createElement('canvas');c.width=w;c.height=776;c.getContext('2d').drawImage(i,0,0); // clears what was there before
 gl.bindTexture(gl.TEXTURE_2D,art.t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);gl.texSubImage2D(gl.TEXTURE_2D,0,x,0,gl.RGBA,gl.UNSIGNED_BYTE,c);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);gl.generateMipmap(gl.TEXTURE_2D)}
async function wear(id){if(!gl)return plain(id); // the page keeps the old one until the new one is completely here
 if(id===pet){asked++;return true}const my=++asked,base=den(id),get=async again=>{const r=await fetch(base+'.json'+again);if(!r.ok)throw Error('missing');const text=await r.text(),i=new Image();i.crossOrigin='anonymous';i.src=base+'.webp'+again;await i.decode();return[text,i]};
 let v;try{v=await get('')}catch{try{v=await get('?again='+Date.now())}catch{return false}}
 if(my!==asked)return true;const [text,i]=v,o=JSON.parse(text);if(i.width>4096||i.height>776)return false;
 if(host.wear(text)===false)return false; // the picture only together with its parts
 onto(0,1536,skin=i);pet=id;tall=o.tall;if(suit)host.clothe(sized());fit();await Promise.race([revoice(id),new Promise(r=>setTimeout(r,900))]);return true}
// ---- the clothes of a season, in the same way
// how a hat sits on each pet: aside, up, size, turn, and whether there is room for a bow tie
const FIT={fluffy:[0,0,1,0,1],cat:[0,0,1,0,0],puppy:[0,0,1,0,0],bunny:[0,0,1,0,0],panda:[0,0,1,0,1],dino:[0,0,1,0,1],robot:[0,0,1,0,1],lantern:[0,-30,1,0,0],jelly:[0,14,.82,0,0],dragon:[0,0,1,0,0],fox:[0,-50,.74,0,0],owl:[0,-60,.84,0,0],crane:[0,-86,.46,0,0],shadow:[-16,18,.86,-.05,0],astronaut:[0,-102,.82,0,0],mira:[0,-131,.64,0,0],radio:[0,-98,.8,0,0],detective:[0,-118,.57,0,0,26],stones:[3,-103,.68,.05,0],armour:[0,-132,.57,0,0,22],cactus:[0,-108,.6,0,0,26],espresso:[0,-118,.74,0,0,34]};
let suit='',worn=null,wish=0;
const sized=()=>{const f=FIT[pet]||FIT.fluffy;return JSON.stringify({...worn,fit:[f[0]+(worn.suit==='lunar'&&f[5]||0),...f.slice(1,4)],bow:!!f[4]})};
async function dress(id){if(plus===null)id='';if(!gl){suit=id;return true}if(id===suit){wish++;return true}const my=++wish;if(!id){suit='';worn=null;host.clothe('');fit();return true}
 const get=async again=>{const r=await fetch(`${plus}season/${id}.json${again}`);if(!r.ok)throw Error('missing');const o=await r.json(),i=new Image();i.crossOrigin='anonymous';i.src=`${plus}season/${id}.webp${again}`;await i.decode();return[o,i]};
 let v;try{v=await get('')}catch{try{v=await get('?again='+Date.now())}catch{return false}}
 if(my!==wish)return true;const [o,i]=v;if(i.width>1024||i.height>776)return false;onto(1536,1024,cloth=i);
 suit=id;worn=o;host.clothe(sized());fit();return true}
const high=()=>{if(!worn?.parts.cap)return tall;const f=FIT[pet]||FIT.fluffy,a=worn.parts.cap.at;return Math.max(tall,568.6-a[3]-f[1]+(a[3]-a[1])*f[2]+38)};
const voices=lang=>once(async q=>{const r=await fetch(`${plus}voice/${lang}.json${q}`);if(!r.ok)throw Error('missing');const all=await r.json(),c=new (window.OfflineAudioContext||window.webkitOfflineAudioContext)(1,1,24000),p={};
 for(const n in all){const b=await c.decodeAudioData(Uint8Array.from(atob(all[n].sound),x=>x.charCodeAt(0)).buffer),q=[];for(let k=0;k<Math.min(2,b.numberOfChannels);k++){const f=b.getChannelData(k),t=new Int16Array(f.length);for(let i=0;i<t.length;i++)t[i]=Math.max(-1,Math.min(1,f[i]))*32767;q.push(t)}p[n]=q;delete all[n].sound}return[p,JSON.stringify(all)]});let first=null,tongue='en'; // one after the other, so the pet keeps moving
let looking=null; // a mood, the weather, an outfit or a surprise that is being shown
const api={
 // k: sky, mood, way, wear or treat. back puts everything as it was
 look({k,v,quiet=false},back,long=7000){api.unlook();api.stop();mute=quiet;const my=looking={back,t:[]},soon=(f,ms=60)=>my.t.push(setTimeout(f,ms));
  if(k==='sky'){peek=[{hot:'sun',cold:''}[v]??v,false];breeze()}
  if(k==='sky'||k==='mood'){api[k](v);soon(()=>api.habit(k))}else if(k==='way')soon(()=>api.habit(v==='home'?'home':-1));else if(k==='treat')Treat.show(v);
  else if(k==='wear')api.dress(v).then(ok=>{if(looking===my&&ok)api.play('okay',{bare:true,quiet,voice:'suit'})},()=>{});
  if(k!=='wear'){api.wake();soon(()=>host.tell?.(WORDS[k](v),sec()),450)}
  soon(()=>{api.unlook();api.ended('look')},long)},
 unlook(){if(!looking)return;const l=looking;looking=null;for(const t of l.t)clearTimeout(t);Treat.stop();if(peek){peek=null;breeze()}l.back?.()},
 // the pet alone in the middle, with room for the buttons below
 alone(w,h){const s=Math.min(w/api.broad(640),(h-110)/620)*api.tall();return{a:[-3000,0,s],b:[w/2-924*s,(h-90)/2+262*s-694*s,s],words:0}},
 pet:async id=>{await api.ready;return wear(id)},dress:async id=>{await api.ready;return dress(id||'')},suit:()=>suit,wears:()=>pet,
 tall:()=>Math.min(1,392/high()),broad:n=>worn?.parts.beside?Math.max(n,712):n, // how much room it needs with its hat, and with what stands beside it
 ready:new Promise((a,b)=>{yes=a;no=b}),ended(){},began(){}, // began: by a touch, not by the page
 loading(){},knows:n=>knows(n),
 layout(f){place=f;if(now)fit()},
 wake(){ // sound needs a first touch
  if(ac){if(ac.state!=='running')ac.resume();return}if(!art||!(window.AudioContext||window.webkitAudioContext))return;ac=new (window.AudioContext||window.webkitAudioContext)();ac.resume();gain=ac.createGain();gain.gain.value=volume;gain.connect(ac.destination)},
 volume(v){volume=v;if(gain)gain.gain.value=v},
 play(n,{head='',detail='',bare=false,quiet=false,tune='',voice=''}={}){if(!host.play)return;if(/^(morning|suhoor|eid)$/.test(n))n='hello'; // these three have no pictures here
  if(!knows(n)){const o={head,detail,bare,quiet,tune,voice},my=++late;if(coming){coming.then(()=>{if(my===late&&host.scene()==='idle')api.play(n,o)});return}if(/^(game|copy|hearts|freeze)$/.test(n))return;head=head||(HEADS[n]?T(HEADS[n]):'');n='hello'}else late++; // a scene of Plus: wait for it, or say the words with a wave
  api.wake();mute=quiet;host.way?.(!!T.rtl);seen=n;const w=own(n,head,detail);write(w);if(/^(game|copy|hearts|freeze)$/.test(n)){write();host.play(n,sec(),' ','','1');return}host.play(n,sec(),w?' ':head,w?'':detail,bare?'1':'',voice);if(!bare)bring(n);const older=voice&&!host.tell; // the movements of an older download know no other words: then the page itself says them
  if(tune&&(!voice||older)&&!mute&&talks!=='silent'&&ac?.state==='running'&&TUNE[tune])node=notes(ac,gain,pet,tune);else if(older&&!mute)say(voice)},
 async wall(id,src){await api.ready;return hang(id||'',src||'')},papers:WALLS,wall1:()=>paper.id,
 sky(v){host.sky?.(v||'')}, // what the weather outside is like
 air(v,dark){outside=[v||'',!!dark];breeze()}, // and how it looks behind the clock
 mood(v){host.mood?.(v||'')}, // how things are at home
 stop(){mute=false;write();if(host.play)host.play('idle',sec());seen='idle'},
 tune(quiet,h24){calm=!!quiet;tune=[quiet,h24];host.tune&&host.tune(quiet,h24,sec(),T.lang!=='en')},
 async talk(v){v=/^(sounds|silent)$/.test(v)?v:'voice';if(v===talks)return;talks=v;lent=null;if(v!=='voice')mum=true;if(spoken){await api.speak(T.lang);await first}},speaks:(l,id=pet)=>!!tape(id,l),grown:id=>ALONE.includes(id),whose, // who speaks for a grown-up one: w, m, or nothing for its own
 async talker(v){v=/^[wm]$/.test(v)?v:'';if(v===talker)return;talker=v;lent=null;if(spoken&&ALONE.includes(pet)){await api.speak(tongue)}}, // voice, sounds, or silent: then only smoke and leaks are heard
 // the voice for somebody who only tries it: the same as talk, but it is there when this ends
 lend(){const k=plus+tape(pet,T.lang);if(lent?.k===k)return lent.p;talks='voice';lent={k,p:api.speak(T.lang).then(()=>first)};return lent.p},
 notes,moments:Object.keys(TUNE),
 // the voice of a language: until it is here, and if it does not come, the first one speaks
 plus(at,pets,more){opened=pets||null;if(gl&&(more||null)!==moves){moves=more||null;keep(globalThis.localStorage,"muzooMoves",moves);if(moves&&moves!==runs)coming=grow(moves).finally(()=>{coming=null})}at??=null;if(at===plus)return;plus=at;lent=null;first=null;words1='';snd={};pack={};kept.pack=kept.snd=null;if(plus===null)api.dress('');if(spoken)api.speak(T.lang)},
 async speak(lang){const my=++spoken;tongue=lang;await api.ready;api.tune(...tune);let p={},m='';const grown=ALONE.includes(pet),f=tape(pet,lang);mum=talks!=='voice'||!f;const was=calmOn;calmOn=grown;if(plus===null||mum){pack={};kept.pack=null;host.speak('');api.voice='';return}
  if(grown){pack={};kept.pack=null;const k=plus+f;try{const c=clear?.k===k?clear:{k,v:await voices(f)};if(my!==spoken)return;clear=c;pack=await voiced(c.v[0],pet);if(my!==spoken)return;host.speak(c.v[1]);api.voice=f}catch{if(my===spoken){mum=true;host.speak('');api.voice=''}}return} // an older package has none: then its sounds
  if(lang!=='en')try{[p,m]=await voices(lang)}catch{}
  if(!m){const at=plus;first??=voices('en').then(async v=>{if(at!==plus)return;kept.snd=v[0];words1=v[1];await revoice(pet)},()=>{first=null})};
  if(my!==spoken)return;if(m){let id;do{id=pet;const o=await voiced(p,id);if(my!==spoken)return;pack=o}while(id!==pet);kept.pack=p}else{pack={};kept.pack=null}host.speak(m);api.voice=m?lang:'en';if(was&&first){await first;if(kept.snd&&my===spoken){const o=await voiced(kept.snd,pet);if(my===spoken)snd=o}}if(!m){await first;if(my===spoken&&words1)host.speak(words1)}},voice:'en',
 // the whole scene. In Arabic it is the other way round: words on the right, the pet on the left
 wide(v){const [x,y,s]=v;return T.rtl?{a:[x+632*s,y,s],b:[x-568*s,y,s],words:1}:{a:v,b:v,words:1}},
 scene:()=>host.scene(),habit:n=>host.habit?host.habit(n):-1, // begins one, or tells which one it is doing
 still:()=>!gl,pace:()=>[+scale.toFixed(2),half],
 async measure(ms){if(!host.play)return{fps:0,ok:0};times=[];await new Promise(r=>setTimeout(r,ms));const l=times;times=null;const t=l.reduce((a,b)=>a+b,0);return{fps:l.length/t*1000||0,ok:l.filter(v=>v<=33.8).length/Math.max(1,l.length)}}};
// ---- the movements: the free ones come with the page, all of them with a key. The page says everything again to new ones, so nothing changes on the screen
const SAYS=['room','tune','wear','clothe','speak','have','sky','mood'],told={},zip=typeof DecompressionStream==='function'&&typeof TransformStream==='function';let moves,runs='',coming=null,late=0;
const knows=n=>!host.knows||host.knows({game:'hide',hearts:'catch',freeze:'groove',copy:'watch'}[n]||n);
const listen=()=>{for(const k of SAYS){const f=host[k];host[k]=(...v)=>{told[k]=v;return f(...v)}}};
const host=globalThis.zuzuHost={head,body,say,note:tone,assets(a){art=a},ready(){listen();if(runs)sheet=sheetOf(art);Promise.all([sheets,sheet==='core.webp'?null:picture(sheet)]).then(([v,c])=>{setup([c||v[0],v[1]]);begin()}).catch(no)}};
async function unpack(r,on){if(!zip)return r.arrayBuffer();let have=0;const all=+r.headers.get('content-length')||1000000,count=new TransformStream({transform(d,o){have+=d.length;on?.(Math.min(99,Math.round(have/all*100)));o.enqueue(d)}});return new Response(r.body.pipeThrough(count).pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()}
// grow takes over with all movements, in a quiet moment
async function grow(at){try{await api.ready;const r=await fetch(at+(zip?'engine.bin':'engine.wasm'));if(!r.ok)return;const go=new Go(),made=await WebAssembly.instantiate(await unpack(r),go.importObject);
  const quiet=async()=>{while(host.scene()!=='idle'||looking)await new Promise(f=>setTimeout(f,300));return at===moves};if(!await quiet())return;
  let its={};const next={head,body,say,note:tone,assets(a){its=a}};await new Promise((ok,bad)=>{next.ready=ok;globalThis.zuzuHost=next;go.run(made.instance).then(bad,bad)}).finally(()=>{globalThis.zuzuHost=host});
  const other=sheetOf(its);if(other!==sheet){const i=await picture(other);if(!await quiet())return;tex(art.t,i,true);art.w=its.w;art.h=its.h;sheet=other;if(skin)onto(0,1536,skin);if(cloth)onto(1536,1024,cloth)}
  for(const k in next)if(!/^(head|body|say|note|assets|ready)$/.test(k))host[k]=next[k];if(!next.tell)delete host.tell;const was={...told};listen();for(const k of SAYS)if(was[k])host[k](...(k==='tune'?[was[k][0],was[k][1],sec(),was[k][3]]:was[k]));runs=at}catch(e){console.warn('the other movements did not come:',e?.message)}}
function begin(){const p=keep(globalThis.localStorage,'muzooPace');if(p&&Date.now()-p[2]<864e5){scale=Math.min(1,Math.max(.55,+p[0]||1));half=!!p[1]}
 fit(true);draw(host.frame(sec(),0));rest=performance.now()+3000;requestAnimationFrame(loop);yes();setTimeout(()=>{if(!spoken)api.speak('en');if(gl)later()},1200)}
// ---- where the pet cannot be drawn: a picture that breathes, the same words, voices and lengths
const LONG={hug:3.8,okay:2.3,hello:6,camera:4.5,night:6,relief:5},SAD={door:'#c56a1f',battery:'#5a7396',smoke:'#c2281b',leak:'#1c5fa8',stuck:'#b5631f',warm:'#2b6f96',raining:'#2f5688',mishap:'#8a5a34'},HUE={...SAD,camera:'#2f5fae',night:'#1c2f7a'};
let img,plain=async id=>{const my=++asked;try{const l=await Promise.all(['glad','sad'].map(m=>picture(`${den(id)}_${m}.webp`)));if(my===asked){pet=id;img.src=l[0].src;img.sad=l[1].src;img.glad=l[0].src;await revoice(id)}return true}catch{return false}};
async function still(){gl=null;art={feetX:924,feetY:694,props:[]};
 const s=document.createElement('style'),d=document.createElement('div'),veil=document.createElement('div'),time=document.createElement('b');img=new Image();img.alt='';d.id='still';d.append(img);
 s.textContent=`#c{background:#17494a url(room.png) 0 0/100% 100%}#still,#veil,#clock{position:fixed;left:0;top:0;pointer-events:none;transform-origin:0 0}#veil{inset:0;opacity:0;transition:opacity .6s}#still{width:640px;height:640px}#still img{width:100%;height:100%;transform-origin:50% 95%;animation:breathe 4s ease-in-out infinite}#still.hop{animation:hop .5s cubic-bezier(.3,.6,.4,1)}#clock{font:700 88px/1 "Baloo 2",ui-rounded,system-ui,sans-serif;color:#fff6ee;transition:opacity .4s}
@keyframes breathe{50%{transform:scale(1.012,.985)}}@keyframes hop{40%{translate:0 -26px}}@media(prefers-reduced-motion:reduce){#still,#still img{animation:none!important}}`;document.head.append(s);veil.id='veil';time.id='clock';cv.after(veil,d,time);
 let name='idle',t0=sec(),calm=false,h24=false,end=1e9,word=()=>{};
 const set=(n,t)=>{name=n;t0=t;end=n==='idle'?1e9:LONG[n]||9.5;const c=HUE[n];if(c)veil.style.background=c;veil.style.opacity=c?.72:0;const src=SAD[n]?img.sad:img.glad;if(src&&img.src!==src)img.src=src;d.className='';if(n!=='idle'&&!calm){void d.offsetWidth;d.className='hop'}};
 Object.assign(host,{scene:()=>name,play(n,t,a,b,bare){set(n,t);say(n!=='idle'&&!bare?n:'')},tune(c,h){calm=c;h24=h;img.style.animation=c?'none':''},wear(){},have(){},clothe(){},room(){},speak(){},
  touch(k,x,y){if(k==='down'&&name==='idle'&&Math.hypot(x-924,y-480)<230){host.play('hug',sec());seen='hug';write(own('hug','',''));api.began('hug')}},
  frame(t){Hd[5]=t-t0;Hd[6]=end;Hd[7]=.4;if(t-t0>end+.8){set('idle',t)}
   const [x,y,z]=now.slice(3,6);d.style.transform=`translate(${x+604*z}px,${y+84*z}px) scale(${z})`;veil.parentNode&&(d.style.opacity=getComputedStyle(cv).opacity);
   const w=new Date(),h=w.getHours();time.textContent=(h24?h:h%12||12)+':'+String(w.getMinutes()).padStart(2,'0');time.style.transform=`translate(${now[0]+77*now[2]}px,${now[1]+200*now[2]}px) scale(${now[2]})`;time.style.opacity=name==='idle'&&now[6]>.5?1:0;return 0}});
 if(!await plain('fluffy'))throw Error('A file is missing.');begin()}
(async()=>{try{if(!gl){await still();return}cv.addEventListener('webglcontextlost',()=>{keep(globalThis.sessionStorage,'muzooLost',[...lost,Date.now()]);location.reload()});
 const go=new Go(),old=keep(globalThis.localStorage,'muzooMoves');let r;if(typeof old==='string'&&/^\/[a-z_]+\/plus\/[0-9a-f]+\/$/.test(old)&&!location.search)try{r=await fetch(old+(zip?'engine.bin':'engine.wasm'));if(r.ok)runs=old}catch{} // all movements at once, where they were here last time
 if(!runs)r=await fetch((zip?'home.bin':'home.wasm')+location.search); // the larger one for browsers that cannot unpack
 if(!r.ok&&!location.search){location.replace('?again='+Date.now());return}if(!r.ok)throw Error('A file is missing.');
 const b=await unpack(r,api.loading);
 let made;try{made=await WebAssembly.instantiate(b,go.importObject)}catch{await still();return} // too old for this kind of code
 go.run(made.instance)}catch(e){no(e)}})();
return api})();
