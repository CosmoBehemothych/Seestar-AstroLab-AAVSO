
'use strict';
// Executable DOM-contract test, not a substitute for the real Playwright entrypoint.
// Uses the exact seasonal module with deliberately minimal event, DOM and clock semantics.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../Source_and_Build/pwa_mobile_and_electron/astrolab_ux_seasonal.js'),'utf8');
class Target {
  constructor(){this.listeners={};}
  addEventListener(n,f){(this.listeners[n]??=[]).push(f);}
  dispatchEvent(e){for(const f of this.listeners[e.type]||[])f(e);return true;}
}
class Element extends Target{
  constructor(tag='div'){super();this.tagName=tag.toUpperCase();this.id='';this.className='';this.dataset={};this.attributes={};this.children=[];this.parentElement=null;this.textContent='';this.style={setProperty:()=>{}};this.paused=true;this.playCalls=0;this.pauseCalls=0;this.loadCalls=0;}
  append(n){n.remove();this.children.push(n);n.parentElement=this;}
  prepend(n){n.remove();this.children.unshift(n);n.parentElement=this;}
  after(n){if(!this.parentElement)return;const p=this.parentElement;n.remove();p.children.splice(p.children.indexOf(this)+1,0,n);n.parentElement=p;}
  remove(){if(this.parentElement){let p=this.parentElement;p.children.splice(p.children.indexOf(this),1);this.parentElement=null;}}
  get firstElementChild(){return this.children[0]??null;}
  get nextElementSibling(){if(!this.parentElement)return null;return this.parentElement.children[this.parentElement.children.indexOf(this)+1]??null;}
  setAttribute(k,v){this.attributes[k]=String(v);if(k==='id')this.id=String(v);if(k==='class')this.className=String(v);}
  getAttribute(k){if(k==='id')return this.id||null;if(k.startsWith('data-'))return this.dataset[k.slice(5)]??null;return this.attributes[k]??null;}
  removeAttribute(k){delete this.attributes[k];}
  canPlayType(){return this.tagName==='VIDEO'?'probably':'';}
  play(){this.playCalls++;this.paused=false;this.dispatchEvent({type:'playing'});return Promise.resolve();}
  pause(){this.pauseCalls++;this.paused=true;this.dispatchEvent({type:'pause'});}
  load(){this.loadCalls++;}
  querySelector(sel){return this.querySelectorAll(sel)[0]??null;}
  querySelectorAll(sel){
    const matches=n=>sel.startsWith('#')?n.id===sel.slice(1):sel.startsWith('.')?n.className.split(/\s+/).includes(sel.slice(1)):n.tagName===sel.toUpperCase();
    const out=[];const walk=n=>{for(const c of n.children){if(matches(c))out.push(c);walk(c);}};walk(this);return out;
  }
}
function harness(time,opts={}){
  let wall=+time,mono=0,hidden=false,lang='ru',observers=[],io=[],timers=new Map(),sequence=0;
  const document=new Target(),window=new Target();
  document.documentElement=new Element('html');document.documentElement.lang='ru';document.body=new Element('body');document.documentElement.append(document.body);
  document.createElement=t=>new Element(t);document.createElementNS=(_n,t)=>new Element(t);document.getElementById=id=>document.documentElement.querySelector('#'+id);
  Object.defineProperty(document,'hidden',{get:()=>hidden});
  const mk=(tag,id,parent,cls='')=>{let e=new Element(tag);e.id=id;e.className=cls;parent.append(e);return e;};
  const home=mk('section','uxRoute-home',document.body),hero=mk('div','uxCurrentSession',home),info=mk('div','',hero,'ux-hero-info');
  const route=mk('section','uxSessionWorkspace',document.body),rail=mk('div','uxSessionSteps',route),header=mk('div','uxRouteHeader',document.body);
  const buttons=Array.from({length:5},(_,i)=>mk('button','uxStep-'+i,rail,'ux-step'));
  const storage=new Map();
  if(opts.legacy)storage.set('astrolab_seasonal_mode_v1',opts.legacy);
  if(opts.lastYear)storage.set('astrolab_seasonal_newyear_year_v1',String(opts.lastYear));
  const motion=new Target();motion.matches=!!opts.reduce;
  const shell={currentRoute:opts.route||'home'};
  window.AstroLabUXShell=shell;window.AstroLabUX={lang:()=>lang};window.safeGetStorage=(k,d)=>storage.get(k)??d;window.safeSetStorage=(k,v)=>storage.set(k,String(v));
  const localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,String(v))};
  class FakeDate extends Date{constructor(...a){super(...(a.length?a:[wall]));}static now(){return wall;}}
  const performance={now:()=>mono};
  const setTimeout=(f,delay)=>{const id=++sequence;timers.set(id,{f,at:mono+Number(delay)});return id;};
  const clearTimeout=id=>timers.delete(id);
  class MutationObserver{constructor(f){this.f=f;}observe(){observers.push(this.f);}}
  class IntersectionObserver{constructor(f){this.f=f;io.push(f);}observe(){}}
  const context=vm.createContext({window,document,Date:FakeDate,performance,localStorage,matchMedia:()=>motion,MutationObserver,IntersectionObserver,setTimeout,clearTimeout,queueMicrotask:f=>f(),console});
  vm.runInContext(src,context,{filename:'astrolab_ux_seasonal.js'});
  const advance=ms=>{const target=mono+ms;let steps=0;while(true){let next=[...timers].filter(([,v])=>v.at<=target).sort((a,b)=>a[1].at-b[1].at||a[0]-b[0])[0];if(!next)break;const [id,v]=next;timers.delete(id);wall+=v.at-mono;mono=v.at;v.f();assert(++steps<2000,'timer loop');}wall+=target-mono;mono=target;};
  const navigate=r=>{shell.currentRoute=r;window.dispatchEvent({type:'astrolab:routechange'});};
  const setDate=d=>{wall=+d;document.dispatchEvent({type:'visibilitychange'});};
  const setLang=l=>{lang=l;document.documentElement.lang=l;for(const f of observers)f([{attributeName:'lang'}]);};
  const setReduce=b=>{motion.matches=b;motion.dispatchEvent({type:'change'});};
  const setHidden=b=>{hidden=b;document.dispatchEvent({type:'visibilitychange'});};
  const $=id=>document.getElementById(id);
  const ordinary=()=>{assert.equal(rail.children.length,5);assert.deepEqual(rail.children,buttons);assert.equal(rail.dataset.season,undefined);assert.equal(rail.dataset.seasonal,undefined);assert.equal(rail.querySelector('#uxSeasonalStepArt'),null);};
  return {advance,navigate,setDate,setLang,setReduce,setHidden,ordinary,$,rail,hero,info,route,header,home,buttons,storage,document,window,io,wall:()=>wall};
}
const d=(y,m,day,h=12,min=0,s=0,ms=0)=>new Date(y,m-1,day,h,min,s,ms);
const rows=[];const check=(name,f)=>{f();rows.push(name);};
check('winter-through-february-and-leapday',()=>{
  let h=harness(d(2027,2,28,23,59,59,750));assert.equal(h.hero.dataset.season,'winter');h.ordinary();h.advance(300);assert.equal(h.hero.dataset.season,'spring');h.ordinary();
  h=harness(d(2028,2,29,23,59,59,750));assert.equal(h.hero.dataset.season,'winter');h.ordinary();h.advance(300);assert.equal(h.hero.dataset.season,'spring');h.ordinary();
});
check('live-may31-june1-and-nov30-dec1',()=>{
  let h=harness(d(2027,5,31,23,59,59,650));assert.equal(h.hero.dataset.season,'spring');h.advance(400);assert.equal(h.hero.dataset.season,'summer');assert(h.$('uxSeasonalSummerArt'));h.ordinary();
  h=harness(d(2027,11,30,23,59,59,650));assert.equal(h.hero.dataset.season,'autumn');h.advance(400);assert.equal(h.hero.dataset.season,'winter');h.ordinary();
});
check('jan15-and-february-ordinary-winter',()=>{
  let h=harness(d(2027,1,15,23,59,59,750));h.advance(1000);assert.equal(h.hero.dataset.season,'winter');h.ordinary();
  h.setDate(d(2027,2,15));assert.equal(h.hero.dataset.season,'winter');h.ordinary();
});
check('approved-spring-hero-only-and-eight-locales',()=>{
 const h=harness(d(2027,3,1),{legacy:'off'});assert.equal(h.hero.dataset.season,'spring');
 assert.equal(h.$('uxSeasonalSpringArt').querySelector('img').src,'assets/seasonal_scene_spring_r8.webp');
 assert.equal(h.$('uxSeasonalSpringArt').querySelector('video').getAttribute('src'),'assets/seasonal_scene_spring_r8.webm');
 const labels=new Set();
 for(const l of ['ru','en','de','fr','es','zh','cs','ber']){
   h.setLang(l);const label=h.$('uxSeasonalPromo').querySelector('.ux-seasonal-season').textContent;assert(label.includes('2027'));labels.add(label);h.ordinary();
 }
 assert.equal(labels.size,8);assert.equal([...labels].filter(v=>v.includes('English')).length,1);
 h.setLang('ru');assert.equal(h.$('uxSeasonalPromo').querySelector('.ux-seasonal-title-a').textContent,'Новый сезон');
});
check('winter-eight-locales-and-home-pause-offhome',()=>{
 const h=harness(d(2027,2,28),{legacy:'static'});assert.equal(h.$('uxSeasonalCozyArt').dataset.running,'true');assert.equal(h.$('uxSeasonalCozyArt').querySelector('video').getAttribute('src'),'assets/seasonal_scene_winter_r8.webm');
 const labels=new Set();for(const l of ['ru','en','de','fr','es','zh','cs','ber']){h.setLang(l);labels.add(h.$('uxSeasonalPromo').querySelector('.ux-seasonal-season').textContent);}
 assert.equal(labels.size,8);assert.equal([...labels].filter(v=>v.includes('English')).length,1);h.navigate('session');assert.equal(h.$('uxSeasonalCozyArt').dataset.running,'false');h.ordinary();
});
check('all-five-step-node-identities-and-old-decoration-cleanup',()=>{
 const h=harness(d(2027,4,10));h.navigate('session');
 const legacy=new Element();legacy.id='uxSeasonalStepArt';h.rail.append(legacy);h.rail.dataset.seasonal='on';h.rail.dataset.season='spring';h.navigate('session');h.ordinary();
 for(const i of [3,0,4,2,1,4,0]){h.buttons.forEach((v,j)=>v.setAttribute('aria-current',j===i?'step':'false'));h.navigate('session');h.ordinary();assert.equal(h.buttons[i].getAttribute('aria-current'),'step');}
 for(const r of ['lab','radar','settings','home','session','home']){h.navigate(r);h.ordinary();assert.equal(h.$('uxSeasonalSpringArt').dataset.running,String(r==='home'));}
});
check('reduced-motion-visibility-and-intersection',()=>{
 const h=harness(d(2027,3,1),{reduce:true});assert.equal(h.$('uxSeasonalSpringArt').dataset.running,'false');assert.equal(h.$('uxSeasonalSpringArt').dataset.running,'false');
 h.setReduce(false);assert.equal(h.$('uxSeasonalSpringArt').dataset.running,'true');h.setHidden(true);assert.equal(h.$('uxSeasonalSpringArt').dataset.running,'false');h.setHidden(false);assert.equal(h.$('uxSeasonalSpringArt').dataset.running,'true');
 h.io[0]([{target:h.hero,isIntersecting:false,intersectionRatio:0}]);assert.equal(h.$('uxSeasonalSpringArt').dataset.running,'false');
 h.io[0]([{target:h.hero,isIntersecting:true,intersectionRatio:1}]);assert.equal(h.$('uxSeasonalSpringArt').dataset.running,'true');h.ordinary();
});
check('new-year-live-while-working-original-global-greeting',()=>{
 const h=harness(d(2026,12,31,23,59,59,850),{route:'session'});h.advance(300);
 let g=h.$('uxSeasonalGreeting');assert(g);assert.equal(g.parentElement,h.route);assert.equal(g.dataset.motion,'play');assert.equal(h.storage.get('astrolab_seasonal_newyear_year_v1'),'2027');h.ordinary();
 h.navigate('home');assert.equal(h.$('uxSeasonalGreeting'),g);assert.equal(g.parentElement,h.home);assert.equal(g.dataset.motion,'static');
 h.navigate('session');assert.equal(g.parentElement,h.route);h.$('uxSeasonalDismiss').dispatchEvent({type:'click'});assert.equal(h.$('uxSeasonalGreeting'),null);h.ordinary();
});
check('new-year-home-reduced-motion-and-no-catchup',()=>{
 let h=harness(d(2026,12,31,23,59,59,850),{reduce:true});h.advance(300);assert.equal(h.$('uxSeasonalGreeting').dataset.motion,'static');assert.equal(h.$('uxSeasonalGreeting').parentElement,h.home);
 h=harness(d(2027,1,1,0,0,10));assert.equal(h.$('uxSeasonalGreeting'),null);
 h=harness(d(2026,12,31,23,59,59,850),{lastYear:2027});h.advance(300);assert.equal(h.$('uxSeasonalGreeting'),null);
});
check('resume-clock-jump-no-art-leak-no-greeting-replay',()=>{
 const h=harness(d(2027,12,30));h.setDate(d(2028,3,1));assert.equal(h.hero.dataset.season,'spring');assert.equal(h.$('uxSeasonalCozyArt'),null);assert.equal(h.$('uxSeasonalGreeting'),null);h.ordinary();
 h.setDate(d(2028,6,1));assert.equal(h.$('uxSeasonalSpringArt'),null);assert.equal(h.hero.dataset.season,'summer');h.ordinary();
 h.setDate(d(2028,9,1));assert(h.$('uxSeasonalAutumnArt'));assert.equal(h.hero.dataset.season,'autumn');h.ordinary();
});
check('all-four-season-media-races-home-only-and-language',()=>{
 const h=harness(d(2027,6,1),{route:'session',legacy:'off'});const old=h.$('uxSeasonalSummerArt'),v=old.querySelector('video');
 assert.equal(v.getAttribute('src'),null);assert.equal(v.paused,true);assert.equal(old.dataset.playing,'false');
 h.navigate('home');assert.equal(v.getAttribute('src'),'assets/seasonal_scene_summer_r8.webm');assert.equal(v.paused,false);assert.equal(old.dataset.playing,'true');
 const playCount=v.playCalls;h.navigate('home');assert.equal(v.playCalls,playCount);h.navigate('lab');assert.equal(v.paused,true);assert.equal(old.dataset.playing,'false');
 v.dispatchEvent({type:'playing'});assert.equal(v.paused,true);assert.equal(old.dataset.playing,'false');
 h.navigate('home');assert.equal(v.paused,false);h.setDate(d(2027,9,1));
 assert.equal(v.paused,true);assert.equal(v.getAttribute('src'),null);assert.equal(v.loadCalls,1);const scene=h.$('uxSeasonalAutumnArt'),v2=scene.querySelector('video');assert.equal(v2.paused,false);
 v.dispatchEvent({type:'playing'});assert.equal(v.paused,true);assert.equal(v2.paused,false);
 for(const [m,id,season] of [[12,'uxSeasonalCozyArt','winter'],[3,'uxSeasonalSpringArt','spring'],[6,'uxSeasonalSummerArt','summer'],[9,'uxSeasonalAutumnArt','autumn']]){
  h.setDate(d(2027,m,15));assert.equal(h.hero.dataset.season,season);assert.equal(h.hero.querySelectorAll('.ux-seasonal-scene').length,1);
  const a=h.$(id),vv=a.querySelector('video');assert.equal(a.getAttribute('aria-hidden'),'true');assert.equal(a.getAttribute('inert'),'');assert.equal(vv.muted,true);assert.equal(vv.loop,true);assert.equal(vv.playsInline,true);
  const lab=new Set();for(const lang of ['ru','en','de','fr','es','zh','cs','ber']){h.setLang(lang);lab.add(h.$('uxSeasonalPromo').querySelector('.ux-seasonal-season').textContent);}
  assert.equal(lab.size,8);assert.equal([...lab].filter(x=>x.includes('English')).length,1);
  h.setReduce(true);assert(vv.paused);assert.equal(a.dataset.playing,'false');h.setReduce(false);assert(!vv.paused);h.setHidden(true);assert(vv.paused);h.setHidden(false);assert(!vv.paused);
  vv.dispatchEvent({type:'error'});assert.equal(a.dataset.playing,'false');h.navigate('session');h.ordinary();assert(vv.paused);h.navigate('home');assert(!vv.paused);
 }
 h.window.dispatchEvent({type:'pagehide'});const a=h.$('uxSeasonalAutumnArt'),vv=a.querySelector('video');assert(vv.paused);h.window.dispatchEvent({type:'pageshow',persisted:true});assert(!vv.paused);
});
check('live-august31-september1-no-stale-video',()=>{
 const h=harness(d(2027,8,31,23,59,59,650));const prev=h.$('uxSeasonalSummerArt').querySelector('video');h.advance(400);assert.equal(h.hero.dataset.season,'autumn');assert.equal(prev.paused,true);assert.equal(prev.getAttribute('src'),null);assert(h.$('uxSeasonalAutumnArt'));h.ordinary();
});
console.log(JSON.stringify({result:'PASS',type:'mock DOM contract, no Chromium or actual app runtime',cases:rows.length,rows,locales:8,tz:Intl.DateTimeFormat().resolvedOptions().timeZone}));
