'use strict';
// The remote of a TV, or a keyboard: arrows go to the nearest thing that can be pressed, OK presses it, Back goes back.
window.Remote=(()=>{
 const TV=/\b(TV|BRAVIA|AFT[A-Z]+|CrKey|SmartTV|Tizen|Web0S|Shield|Chromecast)\b|GoogleTV|Android TV/i.test(navigator.userAgent),WAY={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]};
 let on=TV,opts={};
 const use=v=>{on=v;document.documentElement.classList.toggle('remote',v)};
 const css=document.createElement('style');css.textContent='.remote :focus{outline:5px solid #ffd166!important;outline-offset:4px!important;box-shadow:0 0 0 3px #0b2b2c!important}';document.head.append(css);use(TV);
 const seen=e=>{if(e.disabled||e.closest('[hidden],[inert],[aria-hidden=true]'))return false;const r=e.getBoundingClientRect();return r.width>1&&r.height>1&&getComputedStyle(e).visibility!=='hidden'};
 const all=()=>[...(document.querySelector('dialog[open]')||document).querySelectorAll('button,a[href],input:not([type=file]),select,textarea,summary')].filter(seen);
 const active=()=>{const a=document.activeElement;return a&&a!==document.body&&a.matches('button,a,input,select,textarea,summary')&&seen(a)?a:null};
 const calm=matchMedia('(prefers-reduced-motion:reduce)');
 const to=e=>{if(!e)return false;e.focus({preventScroll:true});e.scrollIntoView({block:'center',inline:'nearest',behavior:calm.matches?'auto':'smooth'});return true};
 const start=()=>to((opts.first?.()||[]).find(e=>e&&seen(e))||all()[0]);
 // the nearest one that way: things in the same row or column win
 const next=(from,[x,y])=>{const a=from.getBoundingClientRect();let best=null,least=1/0;for(const e of all()){if(e===from)continue;const b=e.getBoundingClientRect(),gap=x?(x>0?b.left-a.right:a.left-b.right):(y>0?b.top-a.bottom:a.top-b.bottom),middle=x?((b.left+b.right)-(a.left+a.right))/2*x:((b.top+b.bottom)-(a.top+a.bottom))/2*y;
   if(middle<=1||gap<-Math.min(x?a.width:a.height,x?b.width:b.height)/2)continue;
   const side=x?Math.max(0,b.top-a.bottom,a.top-b.bottom):Math.max(0,b.left-a.right,a.left-b.right),off=x?Math.abs(b.top+b.bottom-a.top-a.bottom)/2:Math.abs(b.left+b.right-a.left-a.right)/2;
   if(x&&side>0)continue; // left and right stay in the row
   const far=Math.max(0,gap)+side*2.5+off*.3;if(far<least){least=far;best=e}}return best};
 const scroll=(from,y)=>{for(let e=from;e&&e!==document.documentElement;e=e.parentElement)if(e.scrollHeight>e.clientHeight+4&&/auto|scroll/.test(getComputedStyle(e).overflowY)){e.scrollBy({top:y*e.clientHeight*.6,behavior:calm.matches?'auto':'smooth'});return}};
 const press=e=>{if(e.defaultPrevented||e.altKey||e.ctrlKey||e.metaKey)return;const k=e.key,a=active(),way=WAY[k];
  if(/^(GoBack|BrowserBack)$/.test(k)||k==='Escape'&&opts.escape){if(opts.back?.()!==false)e.preventDefault();return}
  if(k!=='Enter'&&k!=='Select'&&!way)return;const text=a?.matches('textarea,input:not([type=range]):not([type=checkbox])');
  if(way&&a&&(text||a.type==='range')&&way[0])return; // inside a text or on a slider
  if(opts.key?.(k,a)){e.preventDefault();use(true);return}
  if(!way){if(!a){e.preventDefault();use(true);start()}else if(!e.isTrusted||k==='Select'){e.preventDefault();a.click()}return}
  if(!document.documentElement.classList.contains('remote'))use(true);e.preventDefault();
  if(!a){start();return}const n=next(a,way);if(n)to(n);else if(way[1])scroll(a,way[1])};
 addEventListener('keydown',press);addEventListener('pointerdown',()=>use(false),true);
 return{tv:TV,get on(){return on},set(o){opts=o},
  aim(){if(on)requestAnimationFrame(()=>{if(on&&!active())start()})}, // something new is on the screen: show where the remote is
  key(k){(document.activeElement||document.body).dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true,cancelable:true}))}}})();
