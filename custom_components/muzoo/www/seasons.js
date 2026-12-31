"use strict";
// Which season it is, for the clothes of the pet. Everything is off until a family chooses it.
const Season=(()=>{
// First days of the feasts that move. The Muslim ones follow the calculated Umm al-Qura calendar; the moon can differ by a day, so people can move them.
const DATES={ramadan:'260218 270208 280128 290116 300105 301226 311216 321204 331123 341112 351101 361021',eid:'260320 270309 280226 290214 300204 310124 320114 330103 331223 341212 351201 361119',adha:'260527 270516 280505 290424 300413 310402 320322 330312 340301 350219 360208',
 // Diwali in India (Lakshmi Puja)
 diwali:'261108 271029 281017 291105 301026 311114 321102 331022 341110 351030',
 lunar:'260217 270206 280126 290213 300203 310123 320211 330131 340219 350208 360128 370215 380204 390124 400212'};
const DAY=864e5,num=s=>Date.UTC(+s.slice(0,4),+s.slice(5,7)-1,+s.slice(8,10)),text=n=>new Date(n).toISOString().slice(0,10);
const list=k=>DATES[k].split(' ').map(d=>Date.UTC(2000+ +d.slice(0,2),+d.slice(2,4)-1,+d.slice(4)));
// Easter Sunday: east is the Orthodox one
const easter=(y,east)=>{if(east){const d=(19*(y%19)+15)%30,e=(2*(y%4)+4*(y%7)-d+34)%7,n=d+e+114;return Date.UTC(y,Math.floor(n/31)-1,n%31+1)+13*DAY}
 const a=y%19,b=Math.floor(y/100),c=y%100,h=(19*a+b-(b>>2)-Math.floor((b-Math.floor((b+8)/25)+1)/3)+15)%30,l=(32+2*(b%4)+2*(c>>2)-h-c%4)%7,m=Math.floor((a+11*h+22*l)/451),n=h+l-7*m+114;return Date.UTC(y,Math.floor(n/31)-1,n%31+1)};
const LIST=['christmas','newyear','lunar','ramadan','eid','easter','diwali','halloween'],FIRST=['newyear','eid','lunar','diwali','easter','halloween','christmas','ramadan']; // in this order when two meet
// all times from last year on: [first day, last day, clothes]
function times(k,s,y){const m=(s.moon||0)*DAY,each=f=>[y-1,y,y+1].map(f);
 if(k==='ramadan')return list(k).map((d,i)=>[d+m,list('eid')[i]+m-DAY,k]);
 if(k==='eid')return[...list('eid').map(d=>[d+m,d+m+2*DAY,'eid']),...list('adha').map(d=>[d+m,d+m+3*DAY,'adha'])].sort((a,b)=>a[0]-b[0]);
 if(k==='lunar')return list(k).map(d=>[d-3*DAY,d+6*DAY,k]);
 if(k==='diwali')return list(k).map(d=>[d-2*DAY,d+2*DAY,k]);
 if(k==='easter')return each(y=>{const d=easter(y,s.easter==='east');return[d-7*DAY,d+DAY,k]});
 if(k==='halloween')return each(y=>[Date.UTC(y,9,24),Date.UTC(y,9,31),k]);
 if(k==='newyear')return each(y=>[Date.UTC(y,11,31),Date.UTC(y+1,0,1),k]);
 return each(y=>{const d=s.xmas==='jan'?Date.UTC(y,0,7):Date.UTC(y,11,25);return[d-24*DAY,d+DAY,k]})}
const born=(b,day)=>b.d===day.slice(5)||b.d==='02-29'&&day.slice(5)==='02-28'&&new Date(Date.UTC(+day.slice(0,4),1,29)).getUTCMonth()!==1;
return{LIST,
 today(){const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`},
 // what the pet wears on this day, and whose birthday it is
 of(s,day=this.today()){const who=(s.bday||[]).filter(b=>born(b,day)).map(b=>b.n);if(who.length)return{suit:'birthday',who};const t=num(day);
  for(const k of FIRST)if(s.season?.[k]){const hit=times(k,s,+day.slice(0,4)).find(([a,b])=>a<=t&&t<=b);if(hit)return{suit:hit[2],who}}return{suit:'',who}},
 sunday(e,day=this.today()){const y=+day.slice(0,4),s=y=>text(easter(y,e==='east'));return s(y)<day?s(y+1):s(y)},
 // the time that is on now or comes next: first and last day
 next(k,s,day=this.today()){const t=num(day),hit=times(k,s,+day.slice(0,4)).find(([,b])=>b>=t);return hit?[text(hit[0]),text(hit[1]),hit[2]]:null}}})();
if(typeof module!=='undefined')module.exports=Season;
