'use strict';
// The pet is its own progress: a sleeping shadow that fills with colour as its parts really arrive, then opens its eyes.
const Wake=(()=>{
const TALL={fluffy:430,astronaut:429,cat:406,puppy:342,bunny:513,panda:397,dino:401,robot:439,lantern:461,jelly:389,dragon:421,fox:421,owl:421,crane:405,shadow:493,mira:452,radio:424,detective:452,stones:430,armour:452,cactus:448,espresso:444}; // how high each one stands in its picture of 640
const STEPS=[[0,'I’m moving in…'],[55,'Stretching my arms and legs…'],[75,'Trying my voice…'],[92,'Opening my eyes…']];
const PAW='<svg viewBox="0 0 40 40" aria-hidden="true"><ellipse cx="20" cy="26" rx="10" ry="8.5"/><ellipse cx="7.5" cy="17" rx="3.8" ry="5"/><ellipse cx="15.5" cy="9.5" rx="3.9" ry="5.2"/><ellipse cx="24.5" cy="9.5" rx="3.9" ry="5.2"/><ellipse cx="32.5" cy="17" rx="3.8" ry="5"/></svg>';
let styled=false;
const style=()=>{if(styled)return;styled=true;const s=document.createElement('style');s.textContent=`
.wk{position:fixed;inset:0;z-index:4;background:#17494a url(room.png) 0 0/100% 100%;transition:opacity .45s;overflow:hidden;color:#fff6ee;touch-action:none}.wk.off{opacity:0;pointer-events:none}
.wk-pet{position:absolute;left:0;top:0;width:640px;height:640px;transform-origin:0 0}.wk-fur{position:absolute;inset:0;animation:wk-breathe 3.6s ease-in-out infinite;transform-origin:50% 95%}
.wk img,.wk-mini img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
.wk-shade{filter:brightness(0);opacity:.3}.wk-coat{-webkit-mask-image:linear-gradient(to top,#000 calc(var(--at,0%) - 3%),transparent calc(var(--at,0%) + 3%));mask-image:linear-gradient(to top,#000 calc(var(--at,0%) - 3%),transparent calc(var(--at,0%) + 3%))}
.wk-z{position:absolute;left:66%;font:700 58px/1 "Baloo 2",ui-rounded,system-ui,sans-serif;opacity:0;animation:wk-z 3s ease-out infinite}.wk-z:nth-child(2){animation-delay:1s;font-size:44px}.wk-z:nth-child(3){animation-delay:2s;font-size:34px}.wk.up .wk-z{display:none}
.wk.up .wk-fur{animation:wk-hop .5s cubic-bezier(.3,.6,.4,1)}
.wk-say{position:absolute;inset-inline:0;bottom:max(26px,var(--cut-bottom,env(safe-area-inset-bottom,0px)));text-align:center;font:600 clamp(19px,3.2vmin,30px)/1.35 "Baloo 2",ui-rounded,system-ui,sans-serif;padding-inline:16px}.wk-say b{font-variant-numeric:tabular-nums;font-weight:600;opacity:.8;margin-inline-start:.4em}
.wk-paws{display:flex;justify-content:center;gap:16px;margin-bottom:8px}.wk-paws svg{width:34px;height:34px;fill:#fff6ee;opacity:.24;transition:opacity .3s,fill .3s;rotate:-12deg}.wk-paws svg:nth-child(even){rotate:12deg;translate:0 7px}.wk-paws svg.on{opacity:1;fill:#ffb27a}.wk-paws svg.now{animation:wk-paw 1s ease-in-out infinite}
.wk-mini{position:relative;display:inline-block;flex:none;width:52px;height:52px}
@keyframes wk-breathe{50%{transform:scale(1.018,.978)}}@keyframes wk-hop{40%{translate:0 -30px}}@keyframes wk-z{0%{opacity:0;translate:0 0}25%{opacity:.85}100%{opacity:0;translate:70px -120px}}@keyframes wk-paw{50%{opacity:.6}}
.wk.calm *{animation:none!important}@media(prefers-reduced-motion:reduce){.wk *,.wk{animation:none!important}}`;document.head.append(s)};
const at=(pet,p,all=640)=>{if(p>=(all===640?92:100))return'110%';if(all===640)p=p/.92;const t=TALL[pet]||430,from=all===640?26:20;return ((from+(t+26)*p/100)/640*100).toFixed(1)+'%'};
// big: with words and footprints, never faster than the eye. place(w,h) says where the pet stands: left, top, size
function show({pet='fluffy',src,big=false,quick=false,calm=false,place,step}){style();
 const e=document.createElement('div');e.className='wk'+(calm?' calm':'');e.setAttribute('role','progressbar');e.setAttribute('aria-label',T('I’m moving in…'));
 e.innerHTML=`<div class="wk-pet"><div class="wk-fur"><img class="wk-shade" alt=""><img class="wk-coat" alt=""></div><span></span></div>${big?`<div class="wk-say"><div class="wk-paws">${PAW.repeat(4)}</div><span></span><b></b></div>`:''}`;
 const box=e.firstChild,[shade,coat]=e.querySelectorAll('img'),paws=[...e.querySelectorAll('.wk-paws svg')],[say,num]=big?[e.querySelector('.wk-say>span'),e.querySelector('.wk-say b')]:[];
 box.lastChild.style.cssText=`position:absolute;inset:0;top:${Math.max(0,560-(TALL[pet]||430)-20)}px`;box.lastChild.innerHTML='<i class="wk-z">z</i>'.repeat(3);
 const nap=src.replace('_glad','_nap'),open=new Image();open.src=src; // asleep on the way, and awake at the end
 for(const i of [shade,coat]){i.onerror=()=>{if(i.src===open.src)i.style.visibility='hidden';else i.src=src};i.src=nap}
 const put=()=>{const [x,y,s]=place(innerWidth,innerHeight);box.style.transform=`translate(${x}px,${y}px) scale(${s})`};put();addEventListener('resize',put);
 let want=0,now=0,was=performance.now(),yes,over=false,told=-1;const full=new Promise(y=>yes=y);
 const draw=()=>{const p=Math.round(now);if(p===told)return;told=p;step?.(p);if(big&&p>=92&&open.naturalWidth&&coat.src!==open.src){coat.src=open.src;shade.style.visibility='hidden'}coat.style.setProperty('--at',at(pet,p));e.setAttribute('aria-valuenow',p);if(!big)return;const k=STEPS.filter(s=>p>=s[0]).length-1;say.textContent=T(STEPS[k][1]);num.textContent=T('{0}%',p);paws.forEach((v,i)=>{v.classList.toggle('on',i<k||p===100);v.classList.toggle('now',i===k&&p<100)})};
 const beat=setInterval(()=>{const t=performance.now(),d=Math.min(1000,t-was)/1000;was=t;now=Math.min(want,now+d*(big&&!quick?42:220));draw();if(now>=100&&!over){over=true;clearInterval(beat);e.classList.add('up');setTimeout(yes,big&&!calm&&!quick?420:0)}},40);
 draw();document.body.append(e);
 return{e,to(p){want=Math.max(want,Math.min(100,p))},full,off(){clearInterval(beat);removeEventListener('resize',put);e.classList.add('off');setTimeout(()=>e.remove(),500)}}}
// the same, small, for a list
const mini=(pet,src,p)=>{style();return `<span class="wk-mini"><img class="wk-shade" src="${src}" alt=""><img class="wk-coat" src="${src}" alt="" style="--at:${at(pet,p,52)}"></span>`};
return{show,mini,at}})();
