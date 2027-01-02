// Runs on every screen that shows Home Assistant. It loads Muzoo only where Muzoo was added.
const at=new URL('.',import.meta.url).href;
const V=at.match(/\/(\d+(?:\.\d+)+)\/$/)?.[1]||''; // the version this page came with
const store={get:k=>{try{return localStorage.getItem(k)}catch{return null}},set:(k,v)=>{try{localStorage.setItem(k,v)}catch{}}};
let id=store.get('muzoo-screen');if(!id){id=[...crypto.getRandomValues(new Uint8Array(12))].map(b=>b.toString(16).padStart(2,'0')).join('');store.set('muzoo-screen',id)}
const guess=()=>{const u=navigator.userAgent,touchMac=/Macintosh/.test(u)&&navigator.maxTouchPoints>1;
 return /CrKey/.test(u)?'Google screen':/\bTV\b|BRAVIA|\bAFT[A-Z]|GoogleTV|Tizen|Web0S/i.test(u)?'TV':/iPad/.test(u)||touchMac?'iPad':/iPhone/.test(u)?'iPhone':/Android/.test(u)?(/Mobile/.test(u)?'Android phone':'Android tablet'):/Windows/.test(u)?'Windows computer':/Macintosh/.test(u)?'Mac':/Linux/.test(u)?'Linux screen':'Screen'};
// What the status bar, the camera and the home bar of a device cover. Home Assistant knows it best: a page in a frame that asks by itself counts it twice on an iPhone, and gets no answer on Android
export const SIDES=['top','right','bottom','left'];
export const px=(s,what)=>SIDES.map(k=>parseFloat(s.getPropertyValue(what+k))||0);
export function covered(host,tell){const i=document.createElement('i');i.setAttribute('aria-hidden','true');i.style.cssText='position:fixed;top:0;left:0;width:0;height:0;visibility:hidden;pointer-events:none;padding:'+SIDES.map(k=>`var(--safe-area-content-inset-${k},var(--safe-area-inset-${k},env(safe-area-inset-${k},0px)))`).join(' ');
 host.append(i);const o=window.ResizeObserver?new ResizeObserver(tell):null;try{o?.observe(i,{box:'border-box'})}catch{}addEventListener('resize',tell);
 return{now:()=>px(getComputedStyle(i),'padding-'),end:()=>{o?.disconnect();removeEventListener('resize',tell);i.remove()}}}
// tell the page in a frame how much of it is covered. It lays itself out again
export function lay(f,c){let d;try{d=f?.contentDocument?.documentElement}catch{}if(!d)return;let other=false;SIDES.forEach((k,n)=>{const v=Math.max(0,c[n])+'px';if(d.style.getPropertyValue('--cut-'+k)!==v){d.style.setProperty('--cut-'+k,v);other=true}});if(other)f.contentWindow.dispatchEvent(new Event('resize'))}
// one frame with a living Muzoo inside
export function frame(events={first:()=>Z.state}){const f=document.createElement('iframe');f.title='Your home character';if(at.startsWith(location.origin+'/'))f.src=at+'live.html';else fetch(at+'live.html').then(r=>r.text()).then(t=>{f.srcdoc=t.replace('<head>',`<head><base href="${at}">`)}).catch(e=>f.muzoo?.failed(e)); // on the page of Google screens our files come from another address
 f.allow='autoplay';f.setAttribute('scrolling','no');f.style.cssText='border:0;display:block;background:#17494a;color-scheme:normal';
 events={did:w=>Z.ask({type:'muzoo/did',screen:id,what:w}).catch(()=>{}),act:d=>Z.ask({type:'muzoo/do',do:d}),game:k=>Z.play('play',k),menu:()=>Z.play('menu'),kids:()=>Z.kids(),ask:w=>Z.ask({type:'muzoo/ask',screen:id,what:w}),todo:()=>Z.play('todo'),days:()=>Z.play('days'),orders:()=>Z.play('orders'),parcels:()=>Z.ask({type:'muzoo/orders',screen:id}),plans:()=>Z.ask({type:'muzoo/days',screen:id}),past:()=>Z.play('past'),missed:()=>Z.ask({type:'muzoo/past',screen:id}),send:()=>Z.play('send'),notes:q=>Z.ask({type:'muzoo/send',screen:id,...q}),timer:()=>Z.play('timer'),timers:q=>Z.ask({type:'muzoo/timer',screen:id,...q}),todos:()=>Z.ask({type:'muzoo/todo',screen:id}),tick:(item,done)=>Z.ask({type:'muzoo/tick',screen:id,item,done}),...events};
 f.live=new Promise((yes,no)=>{f.muzoo={...events,laid:()=>events.laid?.(f),ready:()=>yes(f.contentWindow.muzooLive),failed:no}});f.live.catch(()=>{});return f}
const Z=window.muzoo??={id,state:null,cards:new Set(),panel:false,started:false};
Z.ask??=m=>Z.conn?Z.conn.sendMessagePromise(m):Promise.reject(Error('not connected'));
if(!Z.started){Z.started=true;
 let home=false,told=-9,late,box=null,queue=[],now=null,idle=false,playing=false,which,timer;
 // the kids' corner lies over the page. Smoke and leaks end it at once, a visitor only interrupts, everything else waits until the song is over
 let kids=null,doing='',broke=false,slow,own=false,left=false;const room=()=>kids?.contentWindow?.muzooKids,holds=a=>(doing==='play'||broke)&&!a.urgent&&a.clip!=='camera';
 const bye=()=>{if(!kids)return;clearTimeout(slow);kids.remove();kids=null;doing='';broke=false;Z.ask({type:'muzoo/kids',screen:id,open:false}).catch(()=>{})};
 Z.kids=()=>{if(kids||now)return;playing=idle=false;own=!!Z.state?.kid&&!Z.panel;const f=kids=document.createElement('iframe');f.src=at+'kids.html';f.title='Kids';f.allow='autoplay; screen-wake-lock';f.style.cssText='border:0;position:fixed;inset:0;width:100%;height:100%;z-index:9990;background:#49bdf5;color-scheme:normal';
  const gone=()=>{if(kids!==f)return;left=own;bye();if(!now)next()};f.muzooKids={state:()=>own?Z.state:{...Z.state,kid:false,play:true,mins:0},ready:()=>clearTimeout(slow),close:gone,on:s=>{if(kids!==f)return;doing=s;if(!now&&s!=='play')next()}};slow=setTimeout(gone,30000);
  document.body.append(f);f.focus();show();Z.ask({type:'muzoo/kids',screen:id,open:true}).catch(()=>{})};
 // a remote only reaches the page: while the pet covers it, its keys are for the pet
 let before=null;const deep=()=>{let a=document.activeElement;while(a?.shadowRoot?.activeElement)a=a.shadowRoot.activeElement;return a},big=()=>box&&!kids&&box.style.display!=='none'&&box.style.zIndex==='10000';
 addEventListener('keydown',e=>{if(!big()||e.altKey||e.ctrlKey||e.metaKey||!/^(Arrow\w+|Enter|Select|Escape|GoBack|BrowserBack)$/.test(e.key))return;e.preventDefault();e.stopImmediatePropagation();before??=deep();box.live.then(l=>l.key(e.key),()=>{})},true);
 let edge;const laid=()=>{if(box)lay(box,box.style.zIndex==='10000'?(edge??=covered(document.body,laid)).now():[0,0,0,0])};
 const css=o=>{Object.assign(box.style,o);laid();if(before&&!big()){before.focus?.({preventScroll:true});before=null}};
 const FULL={position:'fixed',inset:'0',right:'0',bottom:'0',width:'100%',height:'100%',borderRadius:'0',zIndex:'10000',boxShadow:'none',display:'block'};
 const SMALL={position:'fixed',inset:'auto 20px 20px auto',width:'132px',height:'132px',borderRadius:'50%',zIndex:'5',boxShadow:'0 8px 28px #0005',display:'block'};
 // moving in: seen once on a screen where the pet is new, and the setup page can follow it
 const moves=()=>!!(Z.state?.on&&Z.state.new&&!home&&!Z.panel&&!document.hidden);
 const tell=at=>{if(at<100&&at>=0&&at-told<8)return;told=at;Z.ask({type:'muzoo/wake',screen:id,at}).catch(()=>{})};
 const settled=()=>{home=true;clearTimeout(late)};
 const need=()=>{if(box)return box;box=frame({laid,first:()=>({...Z.state,big:moves()}),step:tell,woke:()=>{settled();now={clip:'hello'};tell(100)},later:()=>{settled();box?.live.then(()=>tell(100),()=>{});show();arm()},ended:next,over:()=>{playing=false;show();arm()},leave:()=>{idle=false;show();arm()}});box.style.display='none';document.body.append(box);box.live.then(l=>{l.state(Z.state);show()},()=>{if(Z.state?.new)tell(-1);settled();now=null;queue=[];box?.remove();box=null});return box};
 // what should be seen at this moment?
 const show=()=>{const s=Z.state,on=s?.on;if(on&&s.kid&&!left&&!kids&&!now&&!playing&&!Z.panel&&!document.hidden&&(!s.new||home)){Z.kids();return} // a screen for the children
  if(!on){home=false;told=-9}if(!on&&!now){box?.remove();box=null;playing=false;return}
  const how=now?'alert':kids?'':moves()?'wake':playing||(idle&&s.look==='full'?'idle':s.look==='float'&&!Z.panel?'small':'');
  if(!how){if(box)css({display:'none'});return}
  need();if(how==='wake'){clearTimeout(late);late=setTimeout(()=>{if(!home){settled();show();arm()}},90000)}css(how==='small'?SMALL:FULL);if(how!=='alert')box.live.then(l=>l.mode(how,which),()=>{})};
 function next(){const slept=now?.clip==='night',i=queue.findIndex(a=>!holds(a));now=i<0?null:queue.splice(i,1)[0];if(!now){broke=false;room()?.go();if(slept&&!kids&&Z.state?.look==='full'&&!Z.panel)idle=true;show();arm();return}const a=now;playing=false;if(a.urgent)bye();else{broke||=doing==='play';room()?.pause()}need();if(Z.state?.new&&!home){settled();box.live.then(()=>tell(100),()=>{})}box.live.then(l=>{if(now!==a)return;show();l.alert(a)},()=>{})}
 const arm=()=>{clearTimeout(timer);const s=Z.state;if(s?.on&&(s.look==='full'||s.kid)&&!Z.panel)timer=setTimeout(()=>{if(now||kids||document.hidden)return arm();if(s.kid)left=false;else idle=true;show()},s.after*60000)};
 const got=m=>{
  if(m.type==='state'){Z.state=m.state;hears();if(!m.state.on)queue=queue.filter(a=>a.urgent);if(m.state.look!=='full')idle=false;if(!m.state.kid){left=false;if(kids&&own)bye()}box?.live.then(l=>l.state(m.state),()=>{});room()?.state(m.state);for(const c of Z.cards)c.state(m.state);show();if(!idle)arm()}
  else if(m.type==='moment'){if(now||kids||document.hidden)return;if(box&&box.style.display!=='none')box.live.then(l=>l.moment(m.what),()=>{});for(const c of Z.cards)c.moment(m.what)} // a small thing: seen now, or not at all
  else if(m.type==='alert'){const a=m.alert;if(a.try){queue=queue.filter(q=>!q.try);if(now?.try){queue.unshift(a);next();return}} // somebody tries out scenes: the newest one, at once
   if(queue.some(q=>q.clip===a.clip&&q.detail===a.detail)||a.again&&now?.clip===a.clip&&now.detail===a.detail)return; // the line was gone for a moment, and it is still on the screen
   if(now&&!now.urgent&&(a.urgent||now.clip==='pray'&&a.clip==='camera')){queue.unshift(a);next()}else{a.urgent?queue.unshift(a):queue.push(a);queue.length=Math.min(queue.length,8);if(!now)next()}}};
 for(const e of ['pointerdown','keydown'])addEventListener(e,()=>{touched=Date.now();finger=true;box?.live.then(l=>l.wake(),()=>{});if(!idle)arm()},{capture:true,passive:true});
 // after an update a page that stays open for weeks still runs the old version. A screen of the pet loads itself again, but only when nobody is using it, it stays signed in, and its sound does not need a finger afterwards
 let touched=Date.now(),finger=false,heard=false;const hears=()=>{if(heard||!Z.state?.on)return;heard=true;if(finger)return;try{const a=new AudioContext();setTimeout(()=>{store.set('muzoo-loud',a.state==='running'?'1':'0');a.close()},600)}catch{}};
 const stays=()=>!!(store.get('hassTokens')||window.externalApp||window.webkit?.messageHandlers?.getExternalAuth),used=()=>now||kids||playing||Z.panel||moves()||Date.now()-touched<6e5||/^\/(config|developer-tools)(\/|$)/.test(location.pathname)||/[?&]edit=1/.test(location.search);
 Z.newer=()=>!!(V&&Z.state?.v&&Z.state.v!==V&&at.startsWith(location.origin+'/'));
 Z.fresh=()=>{if(!Z.newer()||!Z.state.on||used()||!stays()||Z.state.talk!=='silent'&&store.get('muzoo-loud')!=='1')return false;try{const k='muzooFresh'+Z.state.v,n=+(sessionStorage[k]||0);if(n>1)return false;sessionStorage[k]=n+1}catch{return false}location.reload();return true}; // twice at most: the first time a browser may still show what it kept
 setInterval(Z.fresh,60000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)show()});
 Z.play=(what='play',game)=>{if(now||!Z.state?.on)return;playing=what;which=game;show()};
 Z.refresh=()=>{show();if(!idle)arm()};
 // on a page of Home Assistant the connection may come a moment after us; Google screens have none, there the card brings it
 const linked=new Promise(yes=>{Z.from=yes;let t;const look=()=>{if(!window.hassConnection)return;clearInterval(t);window.hassConnection.then(h=>yes(h.conn),()=>{})};t=setInterval(look,250);look()});
 // after every new connection we ask again, until we are heard: Home Assistant opens its door before the pet is there, and its own way of asking again gives up when it is refused once. Every 2 seconds for five minutes, then once a minute
 let bare=false,turn=0;const join=async()=>{const conn=Z.conn=await linked,my=++turn;for(let i=0;my===turn;i++){
  if(conn.connected)try{const stop=await conn.subscribeMessage(got,{type:'muzoo/listen',screen:id,name:guess(),...bare?{}:{v:V.slice(0,20)}},{resubscribe:false});if(my!==turn)stop().catch(()=>{});return}catch(e){if(e?.code==='invalid_format')bare=true}
  await new Promise(r=>setTimeout(r,i<150?2000:60000))}};
 linked.then(c=>c.addEventListener('ready',join));
 join()}
// Muzoo as a card on a dashboard
if(!customElements.get('muzoo-card')){customElements.define('muzoo-card',class extends HTMLElement{
 setConfig(c){this.full=!!c.full;this.h=Math.min(900,Math.max(120,+c.height||260))}
 connectedCallback(){Z.cards.add(this);if(this.f){this.f.remove()}const c=document.createElement('ha-card');c.style.cssText='display:block;overflow:hidden';this.f=frame({first:()=>Z.state,laid:f=>{if(!this.full)lay(f,[0,0,0,0])}});this.f.style.width='100%';this.f.style.height=this.full?'100vh':this.h+'px';c.append(this.f);this.replaceChildren(c);this.f.live.then(l=>{l.mode(this.full?'idle':'small');if(Z.state)l.state(Z.state)},()=>{c.textContent='Your character cannot start on this screen.';c.style.padding='16px'})}
 disconnectedCallback(){Z.cards.delete(this);this.replaceChildren();this.f=null}
 state(s){this.f?.live.then(l=>l.state(s),()=>{})}
 moment(n){this.f?.live.then(l=>l.moment(n),()=>{})}
 set hass(h){Z.from?.(h.connection)}getCardSize(){return Math.ceil(this.h/50)}getGridOptions(){return{columns:6,min_columns:3}}static getStubConfig(){return{}}});
 (window.customCards??=[]).push({type:'muzoo-card',name:'Muzoo',description:'Your home character, live on the dashboard',preview:false})}
