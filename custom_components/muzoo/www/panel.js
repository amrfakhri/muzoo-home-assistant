// The Muzoo page in the sidebar: setup the first time, settings afterwards.
import './screen.js';
const at=new URL('.',import.meta.url).href;
if(!customElements.get('muzoo-panel'))customElements.define('muzoo-panel',class extends HTMLElement{
 set hass(h){this.h=h}
 set narrow(n){this.n=n;if(this.b)this.b.hidden=!n}
 connectedCallback(){window.muzoo.panel=true;window.muzoo.refresh();
  this.style.cssText='display:block;position:relative;height:100vh;height:100dvh;background:#17494a'; // Home Assistant gives a panel no height of its own
  const f=document.createElement('iframe');f.allow='autoplay';f.title='Muzoo';f.style.cssText='border:0;position:absolute;inset:0;width:100%;height:100%;color-scheme:normal';
  f.muzooHome={tab:new URLSearchParams(location.search).get('tab'),screen:window.muzoo.id,kids:()=>window.muzoo.kids(),newer:()=>!!window.muzoo.newer?.(),fresh:()=>location.reload(),lang:()=>this.h?.locale?.language||this.h?.language,about:()=>this.h?.config?.version,state:e=>this.h?.states[e]?.state,call:async m=>{for(let i=0;!this.h&&i<100;i++)await new Promise(r=>setTimeout(r,50));return this.h.callWS(m)}};f.src=at+'setup.html';
  f.addEventListener('load',()=>f.focus()); // so that the remote of a TV reaches it
  const b=this.b=document.createElement('button');b.setAttribute('aria-label',{de:'Menü öffnen',ar:'فتح القائمة',es:'Abrir el menú',fr:'Ouvrir le menu',nl:'Menu openen',it:'Apri il menu',pl:'Otwórz menu'}[document.documentElement.lang?.slice(0,2)]||'Open the menu');b.hidden=!this.n;b.textContent='☰';b.style.cssText='position:absolute;inset-inline-start:10px;top:max(10px,env(safe-area-inset-top));width:48px;height:48px;border:0;border-radius:50%;background:#0f343699;color:#fff;font-size:22px;cursor:pointer';
  b.onclick=()=>this.dispatchEvent(new CustomEvent('hass-toggle-menu',{bubbles:true,composed:true}));
  this.replaceChildren(f,b)}
 disconnectedCallback(){window.muzoo.panel=false;window.muzoo.refresh();this.replaceChildren()}});
