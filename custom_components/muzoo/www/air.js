'use strict';
// The weather outside, all over the room behind the clock and the pet: soft clouds, rain, snow, wind, fog, sun, or stars at night.
// Slow, few and pale, and paler still behind the clock, so that the time can be read from across the room. Everything follows from the time alone.
globalThis.Air=(gl,link)=>{
const MOST=260,N=16,F=new Float32Array(MOST*N),SIDE=1024,ease=x=>(x=Math.min(1,Math.max(0,x)))*x*(3-2*x),frac=x=>x-Math.floor(x),chance=(i,k)=>frac(Math.abs(Math.sin(i*12.9898+k*78.233+1.7))*43758.5453);
const VS=`#version 300 es
precision highp float;layout(location=0) in vec4 box;layout(location=1) in vec4 way;layout(location=2) in vec4 col;layout(location=3) in vec4 cell;uniform vec2 full;out vec2 t;out vec2 s;flat out vec4 c;
void main(){vec2 k=vec2(gl_VertexID&1,gl_VertexID>>1);vec2 q=(k-.5)*box.zw;s=box.xy+vec2(q.x*way.x-q.y*way.y,q.x*way.y+q.y*way.x);t=cell.xy+k*cell.zw;c=col;vec2 g=s/full*2.-1.;gl_Position=vec4(g.x,-g.y,0,1);}`;
const FS=`#version 300 es
precision highp float;uniform sampler2D art;uniform vec4 words;uniform float soft,most;in vec2 t;in vec2 s;flat in vec4 c;out vec4 o;
void main(){vec2 d=max(max(words.xy-s,s-words.zw),0.);float k=c.a*mix(most,1.,smoothstep(0.,soft,length(d)));vec4 p=texture(art,t);o=vec4(p.rgb*c.rgb,p.a)*k;}`;
// what the pictures are: where on the sheet, and how to paint them. f gives red, green, blue and how solid, for a point
const CELL={cloud:[0,0,448,224],puff:[0,224,384,192],sun:[448,0,256,256],glow:[704,0,256,256],band:[384,256,512,128],hill:[384,384,512,128],moon:[0,416,200,200],bolt:[200,416,140,220],gust:[384,512,300,90],leaf:[700,520,96,48],drop:[964,0,16,160],flake:[964,180,40,40],star:[900,420,40,40],ring:[700,600,160,60]};
function paint(){
 const c=document.createElement('canvas');c.width=c.height=SIDE;const g=c.getContext('2d');
 const fill=(n,f)=>{const [x0,y0,w,h]=CELL[n],d=g.createImageData(w,h),p=d.data;for(let y=0,i=0;y<h;y++)for(let x=0;x<w;x++,i+=4){const v=f(x+.5,y+.5,w,h);p[i]=v[0];p[i+1]=v[1];p[i+2]=v[2];p[i+3]=255*Math.min(1,Math.max(0,v[3]))}g.putImageData(d,x0,y0)};
 // a cloud is some balls that flow into each other, with light from above
 const balls=(list,k)=>(x,y)=>{let s=0,nx=0,ny=0;for(const [a,b,r] of list){const dx=(x-a)/r,dy=(y-b)/r,q=Math.exp(-k*(dx*dx+dy*dy-1));s+=q;nx+=q*dx;ny+=q*dy}const d=Math.log(s)/k,u=ny/s,l=ease(.5-.62*u-.16*nx/s),m=.84+.16*l;return[(166+89*l)*m+20*l,(196+59*l)*m+10*l,(214+41*l)*m+6*l,ease(d*7)]};
 fill('cloud',balls([[86,150,54],[150,104,66],[226,82,70],[304,108,62],[368,152,50],[230,152,62],[150,160,50],[306,162,48]],5));
 fill('puff',balls([[80,128,46],[144,88,60],[220,96,62],[296,128,48],[190,136,48]],5));
 fill('sun',(x,y)=>{const u=(x-128)/84,v=(y-128)/84,d=Math.hypot(u,v),l=ease(.62-.34*v-.22*u);return[255,176+62*l,60+96*l,(1-d)*42]});
 fill('glow',(x,y)=>[255,255,255,Math.pow(Math.max(0,1-Math.hypot(x-128,y-128)/126),2)]);
 fill('band',(x,y,w,h)=>{const u=x/w*2-1,v=y/h*2-1;return[255,255,255,Math.pow(Math.max(0,1-u*u),1.4)*Math.pow(Math.max(0,1-v*v),2)*(.82+.18*Math.sin(x/38+Math.sin(y/17)))]});
 fill('hill',(x,y,w,h)=>{const u=x/w*2-1,top=h*(1-.86*Math.pow(Math.max(0,1-u*u),.8)*(.94+.06*Math.sin(u*9))),d=y-top,l=ease(d/70);return[255-52*l,255-28*l,255-14*l,d/2]});
 fill('moon',(x,y)=>{const d=Math.hypot(x-100,y-100),e=Math.hypot(x-134,y-82),l=ease((170-x)/150);return[255,226+20*l,170+52*l,Math.min((82-d)/2,(e-70)/2)]});
 {const [X,Y]=CELL.bolt;g.save();g.translate(X,Y);g.beginPath();[[84,8],[36,112],[68,106],[40,210],[116,84],[80,90],[108,8]].forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.lineJoin='round';g.lineWidth=9;g.strokeStyle=g.fillStyle='#ffe28a';g.stroke();g.fill();g.restore()}
 fill('gust',(x,y)=>{x=(x/300*2-1)*150;y=(y/90*2-1)*45;let d=x<88?Math.abs(y-26):1e9;const a=Math.atan2(y-2,x-88);if(a<Math.PI/2&&a>-Math.PI)d=Math.min(d,Math.abs(Math.hypot(x-88,y-2)-(24-13*(Math.PI/2-a)/(1.5*Math.PI))));return[236,250,252,(4.2-d)*.8*Math.min(1,Math.max(0,(x+146)/150))]});
 fill('leaf',(x,y,w,h)=>{const u=x/w*2-1,v=y/h*2-1,b=.86*(1-u*u),l=v<0?1:.8,r=Math.abs(v-.08*Math.sin(u*3))<.07?.86:1;return[255*l*r,255*l*r,255*l*r,(b-Math.abs(v))*14]});
 fill('drop',(x,y,w,h)=>[224,242,255,(3.6-Math.abs(x-8))/2*Math.pow(y/h,1.3)*Math.min(1,(h-y)/5)]);
 fill('flake',(x,y)=>[255,255,255,Math.pow(Math.max(0,1-Math.hypot(x-20,y-20)/19),.7)*1.5]);
 fill('star',(x,y)=>{const u=Math.abs(x-20)/19,v=Math.abs(y-20)/19;return[255,250,226,(1-Math.sqrt(u)-Math.sqrt(v))*2.6+Math.max(0,.3-Math.hypot(u,v))*4]});
 fill('ring',(x,y,w,h)=>[224,242,255,1-Math.abs(Math.hypot((x-w/2)/(w/2-4),(y-h/2)/(h/2-4))-.86)*9]);
 return c}
let P,vao,buf,art,n=0,kind='',dark=false,next=['',false],k=0,t=40; // t begins late: everything is already on its way
const TINT={cloud:[.84,.95,1.02],rain:[.6,.78,1],storm:[.46,.54,.86],snow:[.78,1,1.2],wind:[.92,1.02,1.04],fog:[1.08,1.1,1.12],sun:[1.1,1.2,1.42],fair:[1.02,1.12,1.3],stars:[.5,.62,.92]};
function begin(){P=link(VS,FS);const c=paint();art=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,art);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,c);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
 for(const [a,b] of [[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR]])gl.texParameteri(gl.TEXTURE_2D,a,b);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAX_LEVEL,3);gl.generateMipmap(gl.TEXTURE_2D);
 vao=gl.createVertexArray();gl.bindVertexArray(vao);buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,F.byteLength,gl.DYNAMIC_DRAW);for(let i=0;i<4;i++){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,4,gl.FLOAT,false,N*4,i*16);gl.vertexAttribDivisor(i,1)}}
const put=(name,x,y,w,h,rot,al,col=[1,1,1])=>{if(n>=MOST||al<.004)return;const [a,b,c,d]=CELL[name],o=n++*N;F[o]=x;F[o+1]=y;F[o+2]=w;F[o+3]=h;F[o+4]=Math.cos(rot);F[o+5]=Math.sin(rot);F[o+8]=col[0];F[o+9]=col[1];F[o+10]=col[2];F[o+11]=al*k;F[o+12]=a/SIDE;F[o+13]=b/SIDE;F[o+14]=c/SIDE;F[o+15]=d/SIDE};
// two soft flickers every eleven seconds, never a fast flashing
const strike=()=>{const u=t%11-2;return u<0||u>1.2?0:Math.max(Math.exp(-u*6),.7*Math.exp(-Math.abs(u-.5)*8))*Math.min(1,u*14)};
function fillUp(w,h,floor,flip,calm){
 const q=Math.min(1.7,Math.max(.46,Math.min(w,h)/800)),side=x=>flip?w-x:x,wide=Math.min(1.8,Math.max(.6,w*h/(1024e3*q*q))),dim=dark?.62:1;
 const clouds=(al,col,speed=5,many=1)=>{const span=w+520*q,all=Math.max(2,Math.round(span/(300*q)*many));for(const far of [1,0])for(let i=0;i<all;i++){if(i%2!==far)continue;const s=(far?.62:1)*(.86+.3*chance(i,1))*q,x=((i+.35*chance(i,2))/all*span+t*speed*q*(far?.6:1))%span-260*q,y=(far?52:74)*q+34*q*chance(i,3)+5*q*Math.sin(t*.21+i);put(i%3?'cloud':'puff',x,y,440*s,220*s,0,al,col.map(v=>v*dim*(far?.72:1)))}};
 const rain=(many,fast,slant,al)=>{for(let i=0;i<many*wide;i++){const near=.7+.7*chance(i,3),c=t*fast*(.8+.4*chance(i,1))*near+chance(i,2),j=Math.floor(c),v=c-j,end=Math.min(h-6*q,floor+(-34+150*chance(i,j+.5))*q),x=chance(i,j)*(w+200*q)-60*q;if(v<.86){const u=v/.86;put('drop',x+slant*(1-u)*end,-90*q+(end+30*q)*u,9*q*near,92*q*near,Math.atan(slant),al*near*Math.min(1,u*7))}else{const u=(v-.86)/.14;put('ring',x,end+6*q,(18+62*u)*q*near,(6+20*u)*q*near,0,al*1.1*(1-u))}}};
 if(kind==='cloud')clouds(.97,[.56,.73,.77],5,1.15);
 else if(kind==='rain'){if(!calm)rain(74,.62,.1,.42);clouds(.97,[.36,.49,.6],7,1.1)}
 else if(kind==='storm'){const b=calm?0:strike(),x=side(w*.8),l=.2*b;if(b>.01){put('glow',x,120*q,1100*q,760*q,0,.42*b,[1,.93,.7]);put('bolt',x,196*q,120*q,190*q,0,b)}if(!calm)rain(92,.8,.18,.42);clouds(.97,[.29+l,.33+l,.5+l],10,1.3)}
 else if(kind==='snow'){clouds(.97,[.5,.66,.76],4);if(!calm)for(let i=0;i<84*wide;i++){const near=.5+.9*chance(i,3),c=t*.075*(.7+.6*chance(i,1))*near+chance(i,2),j=Math.floor(c),v=c-j;put('flake',chance(i,j)*w+30*q*Math.sin(t*(.4+.4*chance(i,4))+i),-20*q+(h+40*q)*v,15*q*near,15*q*near,0,.72*Math.min(1,v*12))}
  const c=[.86*dim,.95*dim,dim];put('hill',w*.12,h-14*q,w*.8,120*q,0,.8,c);put('hill',w*.86,h-10*q,w*.9,150*q,0,.8,c);put('hill',w*.5,h+4*q,w*.9,96*q,0,.95,c)}
 else if(kind==='wind'){clouds(.95,[.46,.65,.67],26,.8);if(!calm){for(let i=0;i<6;i++){const c=t*.13*(.8+.5*chance(i,1))+chance(i,2),j=Math.floor(c),v=c-j,s=(.8+.5*chance(i,3))*q;put('gust',-200*q+(w+400*q)*v,(.12+.76*chance(i,j))*h+8*q*Math.sin(v*8),300*s,90*s,0,.34*Math.sin(v*Math.PI))}
   for(let i=0;i<15*wide;i++){const near=.7+.7*chance(i,3),c=t*.15*(.8+.5*chance(i,1))*near+chance(i,2),j=Math.floor(c),v=c-j;put('leaf',-40*q+(w+80*q)*v,(.08+.8*chance(i,j))*h+(46*Math.sin(v*9+i)+90*v)*q,34*q*near,17*q*near*Math.cos(t*2.2+i),t*1.6+i,.86,[[.55,.8,.42],[.95,.68,.3],[.88,.5,.28]][i%3].map(v=>v*dim))}}}
 else if(kind==='fog')for(let i=0;i<9;i++){const s=1+.5*chance(i,1),x=w*(.5+.62*Math.sin(t*(.022+.02*chance(i,2))+i*2.4));put('band',x,h*(.1+.1*i)+10*q*Math.sin(t*.13+i),Math.max(w,h)*1.15*s,230*q*s,0,.2*(dark?.6:1),[.86,.94,.96])}
 else if(kind==='sun'||kind==='fair'&&!dark){clouds(.95,[.62,.82,.9],3,kind==='fair'?1.05:.5);const tall=h>w,x=side(w-(tall?50:104)*q),y=(tall?46:96)*q,b=1+.02*Math.sin(t*.7);put('glow',x,y,1150*q*b,1150*q*b,0,.4,[1,.86,.5]);if(!calm)for(let i=0;i<9;i++){const a=i*Math.PI*2/9+t*.035,l=(300+26*Math.sin(t*.5+i*2))*q;put('band',x+Math.cos(a)*l*.72,y+Math.sin(a)*l*.72,l,58*q,a,.2,[1,.88,.56])}put('sun',x,y,196*q*b,196*q*b,0,1);
  if(!calm)for(let i=0;i<14*wide;i++){const v=frac(t*.02*(.7+.6*chance(i,1))+chance(i,2));put('flake',chance(i,5)*w+40*q*Math.sin(t*.16+i),h*(1-v),(5+6*chance(i,3))*q,(5+6*chance(i,3))*q,0,.42*Math.sin(v*Math.PI),[1,.95,.8])}}
 else if(kind==='stars'||kind==='fair'){for(let i=0;i<54*wide;i++){const y=Math.pow(chance(i,2),1.5)*h*.8,s=(13+24*Math.pow(chance(i,3),3))*q;put('star',chance(i,1)*w,y,s,s,0,(calm?.85:.68+.32*Math.sin(t*(.5+.7*chance(i,4))+i*3))*(1-.7*y/h))}
  if(kind==='fair')clouds(.95,[.5,.6,.78],3,1.05);const x=side(w-116*q),y=108*q;put('glow',x,y,560*q,560*q,0,.26,[1,.94,.74]);put('moon',x,y,132*q,132*q,0,.96);if(!calm){const u=(t%47)/1.1;if(u<1)put('drop',side(w*(.62-.3*u)),h*(.08+.16*u),6*q,130*q,flip?-1.15:1.15,Math.sin(u*Math.PI)*.8)}}}
return{
 set(v,d){next=[TINT[v]?v:'',!!d]},
 // how the room looks in this weather: a colour, and how much of it
 room(dt,calm){const same=next[0]===kind&&next[1]===dark;k=Math.min(1,Math.max(0,k+(same&&kind?1:-1)*dt/900));if(!same&&k===0)[kind,dark]=next;if(!calm)t+=dt/1000;const c=TINT[kind]||[1,1,1],d=dark&&kind!=='stars'?.6:1;return[c[0]*d,c[1]*d,c[2]*(dark?Math.min(1,d*1.12):1),ease(k)]},
 // words: the box around the clock. floor: where the pet stands. flip: the clock is on the right
 draw(w,h,words,floor,flip,calm){if(k<=0||!kind)return;if(!P)begin();n=0;fillUp(w,h,floor,flip,calm);if(!n)return;
  gl.enable(gl.BLEND);gl.useProgram(P.p);gl.bindVertexArray(vao);gl.bindTexture(gl.TEXTURE_2D,art);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferSubData(gl.ARRAY_BUFFER,0,F,0,n*N);gl.uniform2f(P.full,w,h);gl.uniform4f(P.words,...words);gl.uniform1f(P.soft,Math.min(w,h)*(kind==='fog'?.2:.09));gl.uniform1f(P.most,kind==='fog'?.7:kind==='sun'?.5:.22);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,n)},
 now:()=>[kind,dark,+k.toFixed(2),n]}};
