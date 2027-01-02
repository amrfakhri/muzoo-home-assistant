// The Muzoo page in the sidebar: setup the first time, settings afterwards.
import{covered,lay,px}from'./screen.js';
const at=new URL('.',import.meta.url).href;
if(!customElements.get('muzoo-panel'))customElements.define('muzoo-panel',class extends HTMLElement{
 set hass(h){this.h=h}
 set narrow(n){this.n=n;if(this.b)this.b.hidden=!n}
 connectedCallback(){window.muzoo.panel=true;window.muzoo.refresh();
  this.style.cssText='display:block;position:relative;height:100vh;height:100dvh;background:#17494a'; // Home Assistant gives a panel no height of its own
  const edge=this.edge=covered(this,()=>this.fit());
  const f=document.createElement('iframe');f.allow='autoplay';f.title='Muzoo';f.style.cssText='border:0;position:absolute;inset:0;width:100%;height:100%;color-scheme:normal';
  f.muzooHome={laid:()=>this.fit(),tone:c=>{if(this.b)this.b.style.background=c||'#0f343699'},tab:new URLSearchParams(location.search).get('tab'),screen:window.muzoo.id,kids:()=>window.muzoo.kids(),newer:()=>!!window.muzoo.newer?.(),fresh:()=>location.reload(),lang:()=>this.h?.locale?.language||this.h?.language,about:()=>this.h?.config?.version,state:e=>this.h?.states[e]?.state,call:async m=>{for(let i=0;!this.h&&i<100;i++)await new Promise(r=>setTimeout(r,50));return this.h.callWS(m)}};f.src=at+'setup.html';
  f.addEventListener('load',()=>f.focus()); // so that the remote of a TV reaches it
  const b=this.b=document.createElement('button');b.setAttribute('aria-label',{de:'Menü öffnen',ar:'فتح القائمة',es:'Abrir el menú',fr:'Ouvrir le menu',nl:'Menu openen',it:'Apri il menu',pl:'Otwórz menu'}[document.documentElement.lang?.slice(0,2)]||'Open the menu');b.hidden=!this.n;b.textContent='☰';b.style.cssText='position:absolute;width:48px;height:48px;border:0;border-radius:50%;background:#0f343699;color:#fff;font-size:22px;cursor:pointer';
  b.onclick=()=>this.dispatchEvent(new CustomEvent('hass-toggle-menu',{bubbles:true,composed:true}));
  this.f=f;this.prepend(f);this.append(b);this.fit()}
 // Home Assistant keeps a panel clear of the status bar and the home bar, with a padding around it. A full screen of height is then too much, and the buttons at the bottom slide off. The room at the top stays with Home Assistant, so the time and the battery can be read in every theme. The sides and the bottom are ours, and our page keeps its buttons clear of them
 fit(){if(!this.edge||!this.parentElement)return;const[top,right,bottom,left]=px(getComputedStyle(this.parentElement),'padding-'),c=this.edge.now(),s=this.style;c[0]=Math.max(0,c[0]-top);
  s.height=`calc(100vh - ${top}px)`;s.height=`calc(100dvh - ${top}px)`;s.margin=`0 ${-right}px ${-bottom}px ${-left}px`;this.b.style.top=Math.max(10,c[0])+'px';const rtl=getComputedStyle(this.b).direction==='rtl',wide=innerWidth>innerHeight,at=Math.max(10,c[rtl!==wide?1:3])+'px'; // on a phone that lies on its side, the settings are where the menu button would be
  this.b.style.insetInline=wide?`auto ${at}`:`${at} auto`;lay(this.f,c)}
 disconnectedCallback(){window.muzoo.panel=false;window.muzoo.refresh();this.edge?.end();this.edge=null;this.replaceChildren()}});
