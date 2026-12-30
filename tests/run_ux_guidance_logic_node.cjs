/* Dependency-free controller unit tests. Real browser test is separate. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=process.argv[2]||path.join(__dirname,'..','Source_and_Build','pwa_mobile_and_electron');
class EventTarget {
  constructor(){this.handlers={};}
  addEventListener(type,fn){(this.handlers[type] ||= []).push(fn);}
  dispatchEvent(e){for(const fn of this.handlers[e.type]||[])fn(e);return true;}
}
class Node extends EventTarget {
  constructor(tag,doc){super();this.tagName=tag;this.classList={add(){},contains(){return false;}};this.style={setProperty(){}};this.doc=doc;this.children=[];this.dataset={};this.attrs={};this.hidden=false;this.disabled=false;this.value='';this.isConnected=true;}
  append(...c){for(const x of c){if(x.parentElement)x.parentElement.children=x.parentElement.children.filter(n=>n!==x);this.children.push(x);x.parentElement=this;}}
  appendChild(x){this.append(x);return x;} prepend(x){this.children.unshift(x);x.parentElement=this;}
  replaceChildren(...c){this.children=[];this.append(...c);}
  setAttribute(k,v){this.attrs[k]=String(v);} getAttribute(k){return this.attrs[k]||null;} removeAttribute(k){delete this.attrs[k];delete this[k];}
  closest(){return null;} getClientRects(){return this.hidden?[]:[{}];} getBoundingClientRect(){return {left:20,top:30,right:100,bottom:70,height:220};} scrollIntoView(){}
  focus(){this.doc.activeElement=this;}
  click(){if(!this.disabled)this.dispatchEvent({type:'click',target:this});}
  showModal(){this.open=true;} close(){this.open=false;}
  remove(){if(this.parentElement)this.parentElement.children=this.parentElement.children.filter(x=>x!==this);this.isConnected=false;}
  querySelectorAll(s){return this.children.flatMap(x=>[...((s.startsWith('#')?x.id===s.slice(1):x.tagName===s)?[x]:[]),...x.querySelectorAll(s)]).filter(Boolean);}
  querySelector(s){return this.querySelectorAll(s)[0]||null;}
  set innerHTML(html){this._html=html;for(const m of html.matchAll(/<button[^>]+id="([^"]+)"/g)){const b=new Node('button',this.doc);b.id=m[1];this.append(b);}}
  get innerHTML(){return this._html||'';}
}
function create(legacy=false,seed=[]){
  const document=new EventTarget();document.createElement=tag=>new Node(tag,document);document.documentElement=document.createElement('html');document.documentElement.lang='en';document.body=document.createElement('body');document.documentElement.append(document.body);
  for(const id of ['appShell','astrolabUxGuidanceTop','astrolabUxGuidanceBottom']){const n=document.createElement('section');n.id=id;document.body.append(n);}
  document.getElementById=id=>document.documentElement.querySelector('#'+id);document.querySelectorAll=s=>document.documentElement.querySelectorAll(s);document.querySelector=s=>document.documentElement.querySelector(s);
  const window=new EventTarget();const stored=new Map([...(legacy?[['seestar_donate_launch_count','5']]:[]),...seed]);const routes=[];const network=[];let version='';let releaseUrl='';
  window.safeGetStorage=(k,f)=>stored.get(k)??f;window.safeSetStorage=(k,v)=>stored.set(k,v);
  window.AstroLabUX={lang:()=>document.documentElement.lang};window.AstroLabUXShell={currentRoute:'home',navigate:r=>{routes.push(r);window.AstroLabUXShell.currentRoute=r;}};
  window.pywebview={api:{backend_check_github_latest_release:async()=>({ok:false})}};
  const context={window,document,CustomEvent:class{constructor(type,options={}){this.type=type;this.detail=options.detail;}},MutationObserver:class{constructor(fn){window.langObserver=fn;}observe(){}},setTimeout:()=>{},requestAnimationFrame:f=>{f();return 1;},cancelAnimationFrame:()=>{},getComputedStyle:()=>({visibility:'visible'}),innerWidth:1440,innerHeight:1000,localStorage:{setItem:(k,v)=>stored.set(k,v)},safeGetStorage:window.safeGetStorage,safeSetStorage:window.safeSetStorage,AbortSignal,fetch:async(url)=>{network.push(url);return {ok:!!version,json:async()=>({tag_name:version,html_url:releaseUrl})};},console};
  vm.createContext(context);
  const eng=fs.readFileSync(path.join(root,'astrolab_engine_bridge.js'),'utf8');const a=eng.indexOf('    const UPDATE_I18N = {'),b=eng.indexOf('    setTimeout(() => { window.checkGithubReleaseOnceOnStartup(false); }, 3500);',a);assert(a>0&&b>a);
  vm.runInContext('(function(){'+eng.slice(a,b)+'})()',context);
  vm.runInContext(fs.readFileSync(path.join(root,'astrolab_ux_guidance.js'),'utf8'),context);
  return {window,document,stored,routes,network,$:id=>document.getElementById(id),setResponse:(v,u)=>{version=v;releaseUrl=u;}};
}
(async()=>{
  const t=create(),{window:w,document:d,stored,$,routes,network}=t;
  assert.equal(w.AstroLabUXGuidance.expert,true);assert.equal(stored.get('seestar_ux_v2_detail'),'expert');assert.equal(w.AstroLabUXGuidance.tourStep,-1);assert.equal($('uxgWelcome').hidden,false);assert.equal(w.AstroLabUXGuidance.languages.length,8);
  assert.equal($('uxgBasic'),null);assert.equal($('uxgPro'),null);assert.equal($('uxgMode'),null);assert.equal(d.documentElement.dataset.astrolabUxExpert,'true');assert.deepEqual(routes,[]);
  $('uxgTourStart').click();for(let i=0;i<9;i++){assert.equal(w.AstroLabUXGuidance.tourStep,i);$('uxgTourNext').click();}
  assert.deepEqual(routes,['radar','radar','radar','radar','session','session','lab','fits','observations']);assert.equal(stored.get('seestar_ux_v3_tour'),'done');assert.equal($('uxgTour').hidden,true);
  $('uxgTourReplay').click();$('uxgTourNext').click();$('uxgTourBack').click();assert.equal(w.AstroLabUXGuidance.tourStep,0);$('uxgTourSkip').click();assert.equal($('uxgTour').hidden,true);
  for(const lane of ['en','ru','es','de','fr','cs','zh','ber']){d.documentElement.lang=lane;w.langObserver();$('uxgSearch').click();assert.equal($('uxgSearchResults').children.length,8);$('uxgSearchClose').click();}
  d.documentElement.lang='en';w.langObserver();$('uxgSearch').click();$('uxgSearchInput').value='FITS';$('uxgSearchInput').dispatchEvent({type:'input'});assert.equal($('uxgSearchResults').children.length,1);$('uxgSearch-fits').click();assert.equal(routes.at(-1),'fits');
  const expected=[undefined,'https://aavso.org/donate-now/','https://www.seestar.com/','mailto:cosmobehemothych@gmail.com'];assert.deepEqual($('uxgLinks').children.map(x=>x.href),expected);let opened=0;w.openDonateModal=()=>opened++;assert.equal($('uxgLink-support').tagName,'button');$('uxgLink-support').click();assert.equal(opened,1);assert.deepEqual(network,[]);
  let local=w.AstroLabUpdateStatus.localVersion;await w.checkGithubReleaseOnceOnStartup(true);assert.equal(w.AstroLabUpdateStatus.phase,'offline');assert($('uxgUpdateStatus').textContent.includes(local));
  t.setResponse('v'+local,'https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest');await w.checkGithubReleaseOnceOnStartup(true);assert.equal(w.AstroLabUpdateStatus.phase,'current');assert.equal($('githubUpdateBanner'),null);
  t.setResponse('v99.99.99','https://example.invalid');await w.checkGithubReleaseOnceOnStartup(true);assert.equal(w.AstroLabUpdateStatus.phase,'available');assert.equal($('uxgRelease').href,'https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest');assert($('githubUpdateBanner').innerHTML.includes(local));$('btnSkipGithubUpdate').click();assert.equal($('githubUpdateBanner'),null);await w.checkGithubReleaseOnceOnStartup(true);assert.equal($('githubUpdateBanner'),null);
  const old=create(true);assert.equal(old.window.AstroLabUXGuidance.expert,true);assert.equal(old.$('uxgTour').hidden,true);
  const reopened=create(true,[['seestar_ux_v2_detail','simple'],['seestar_ux_v3_tour','done']]);assert.equal(reopened.window.AstroLabUXGuidance.expert,true);
  const delayed=create();delayed.stored.set('seestar_donate_launch_count','7');delayed.window.__SEESTAR_DISK_STORE__={'seestar_ux_v2_detail':'expert'};delayed.window.dispatchEvent({type:'astrolab:store-restored'});assert.equal(delayed.window.AstroLabUXGuidance.expert,true);assert.equal(delayed.stored.get('seestar_ux_v2_detail'),'expert');
  const delayedOld=create();delayedOld.stored.set('seestar_donate_launch_count','7');delayedOld.window.__SEESTAR_DISK_STORE__={};delayedOld.window.dispatchEvent({type:'astrolab:store-restored'});assert.equal(delayedOld.window.AstroLabUXGuidance.expert,true);
  const delayedSkip=create();delayedSkip.$('uxgTourSkip').click();delayedSkip.window.__SEESTAR_DISK_STORE__={};delayedSkip.window.dispatchEvent({type:'astrolab:store-restored'});assert.equal(delayedSkip.window.AstroLabUXGuidance.expert,true);
  const delayedFresh=create();delayedFresh.window.__SEESTAR_DISK_STORE__={};delayedFresh.window.dispatchEvent({type:'astrolab:store-restored'});assert.equal(delayedFresh.window.AstroLabUXGuidance.expert,true);
  console.log('UX_GUIDANCE_LOGIC_NODE_PASS (controller logic, all translations accessible, route actions, data-store isolation, legitimate release status)');
})().catch(err=>{console.error(err);process.exit(1);});
