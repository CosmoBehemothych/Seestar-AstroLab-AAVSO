const assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs");
let frames=[],micros=[],frameSeq=0,events=[],observers=[],winListeners={},docListeners={},allCalls=[];
function runAsync(){while(micros.length||frames.length){for(const f of micros.splice(0))f();for(const [,f]of frames.splice(0))f()}}
function dataKey(k){return "data-"+String(k).replace(/[A-Z]/g,x=>"-"+x.toLowerCase())}
class Node {
  constructor(tag,attrs={},text=""){
    this.tagName=tag.toUpperCase();this.attrs={...attrs};this.ownText=text;this.children=[];this.parentNode=null;this.listeners={};this.style={};
    for(const src of String(attrs.style||"").split(";")){
      let i=src.indexOf(":");if(i<0)continue;const k=src.slice(0,i).trim(),v=src.slice(i+1).trim().split("!important")[0].trim();this.style[k]=v;
    }
    this.value=attrs.value||"";this.disabled=Object.hasOwn(attrs,"disabled");this.tabIndex=0;
    this.classList={contains:k=>this.classes().includes(k),add:(...ks)=>this.className=[...new Set([...this.classes(),...ks])].join(" "),
      remove:(...ks)=>this.className=this.classes().filter(x=>!ks.includes(x)).join(" "),
      toggle:(k,on)=>{let b=on==null?!this.classes().includes(k):Boolean(on);b?this.classList.add(k):this.classList.remove(k);return b}};
    this.dataset=new Proxy({},{
      get:(_,k)=>this.attrs[dataKey(k)],
      set:(_,k,v)=>{this.attrs[dataKey(k)]=String(v);return true;}
    });
  }
  classes(){return String(this.attrs.class||"").split(/\s+/).filter(Boolean)}
  get id(){return this.attrs.id||""}set id(v){this.attrs.id=String(v)}
  get className(){return this.attrs.class||""}set className(v){this.attrs.class=String(v)}
  get hidden(){return Object.hasOwn(this.attrs,"hidden")}set hidden(v){v?this.attrs.hidden="":delete this.attrs.hidden}
  get open(){return Object.hasOwn(this.attrs,"open")}set open(v){v?this.attrs.open="":delete this.attrs.open}
  get lang(){return this.attrs.lang||""}set lang(v){this.attrs.lang=v}
  get parentElement(){return this.parentNode}
  get textContent(){return this.ownText+this.children.map(x=>x.textContent+(x.tail||"")).join("")}
  set textContent(v){this.ownText=String(v);for(const c of this.children)c.parentNode=null;this.children=[]}
  setAttribute(k,v){this.attrs[k]=String(v)} getAttribute(k){return this.attrs[k]??null} removeAttribute(k){delete this.attrs[k]}
  attach(n,i){if(n.parentNode){let old=n.parentNode.children,where=old.indexOf(n);old.splice(where,1);if(n.parentNode===this&&where<i)i--}
    n.parentNode=this;this.children.splice(i,0,n)}
  append(...nodes){for(const n of nodes){if(typeof n==="string"){this.ownText+=n;continue}this.attach(n,this.children.length)}}
  prepend(...nodes){for(let i=nodes.length-1;i>=0;i--)this.attach(nodes[i],0)}
  insertBefore(node,ref){assert.equal(ref.parentNode,this,"reference is not child");this.attach(node,this.children.indexOf(ref));return node}
  after(node){assert(this.parentNode);this.parentNode.attach(node,this.parentNode.children.indexOf(this)+1)}
  before(node){assert(this.parentNode);this.parentNode.attach(node,this.parentNode.children.indexOf(this))}
  get nextSibling(){return this.parentNode?.children[this.parentNode.children.indexOf(this)+1]||null}
  descendants(){return this.children.flatMap(n=>[n,...n.descendants()])}
  matches(sel){
    return sel.split(",").some(s=>{s=s.trim();if(s.startsWith("#"))return this.id===s.slice(1);
      if(s.startsWith("."))return this.classes().includes(s.slice(1));
      if(s.startsWith("[")){let k=s.slice(1,-1).split("=");return Object.hasOwn(this.attrs,k[0])}
      return this.tagName===s.toUpperCase()})
  }
  querySelectorAll(s){return this.descendants().filter(n=>n.matches(s))}
  querySelector(s){return this.querySelectorAll(s)[0]||null}
  closest(s){for(let n=this;n;n=n.parentNode)if(n.matches(s))return n;return null}
  addEventListener(type,fn){(this.listeners[type]??=[]).push(fn)}
  click(){if(this.disabled)return;let ev={type:"click",target:this,stopPropagation(){},preventDefault(){}};
    for(const f of docListeners.click||[])f(ev);for(const f of this.listeners.click||[])f(ev);}
  focus(){document.activeElement=this}
  scrollIntoView(){allCalls.push(["scroll",this.id])}
  getBoundingClientRect(){return {width:500,height:300}}
}
function hydrate(spec){let n=new Node(spec.tag,spec.attributes,spec.text);n.tail=spec.tail;for(const c of spec.children)n.append(hydrate(c));return n}
const html=new Node("html",{lang:"ru"}),body=new Node("body"),root=hydrate(JSON.parse(fs.readFileSync(0,"utf8")));html.append(body);body.append(root);
const document={body,documentElement:html,activeElement:null,
  getElementById(id){return html.descendants().find(n=>n.id===id)||null},
  querySelector(s){return html.querySelector(s)},querySelectorAll(s){return html.querySelectorAll(s)},
  createElement(t){return new Node(t)},createElementNS(_,t){return new Node(t)},createComment(t){return new Node("#comment",{},t)},
  addEventListener(t,f){(docListeners[t]??=[]).push(f)}};
const $=id=>document.getElementById(id);
const snapshot=new Map(root.descendants().filter(n=>n.id).map(n=>[n.id,{node:n,text:n.ownText,parent:n.parentNode}]));
let science={mode:"aavso",data:{source:"original",rows:[1,2,3]},frame:9,blocked:true};
let proCalls=0,modeCalls=0;let opened=[];
function modal(id,open){$(id)?.classList.toggle("open",open);opened.push([id,open])}
function guide(id,tabId,n){modal(id,true);$(tabId).querySelectorAll(".beginner-slide-tab").forEach((b,i)=>b.classList.toggle("active",i===n))}
const window={
  document,getComputedStyle(el){return {display:el.hidden?"none":el.style.display||"block"}},
  scrollTo(){allCalls.push(["window-scroll"])},
  addEventListener(type,f){(winListeners[type]??=[]).push(f)},
  dispatchEvent(e){events.push(e);for(const f of winListeners[e.type]||[])f(e)},
  __normAstroLang:s=>String(s).split("-")[0], openObsTracker:()=>modal("obsTrackerModal",true),closeObsTracker:()=>modal("obsTrackerModal",false),
  openBeginnerGuideModal:n=>guide("beginnerGuidePresentationModal","beginnerSlideTabsBar",n),closeBeginnerGuideModal:()=>modal("beginnerGuidePresentationModal",false),
  openGraphGuideModal:n=>guide("graphGuideModal","graphGuideTabsBar",n),closeGraphGuideModal:()=>modal("graphGuideModal",false),
  toggleSettingsPopover:()=>$("settingsPopoverMenu").classList.toggle("open"),
  renderObsTrackerModal(){allCalls.push(["render-obs"])},
  renderUserOnlyLightCurveCard(){allCalls.push(["render-curve"])},
  renderAavsoAndContributionWidget(){allCalls.push(["render-AID"])},
  setAstrolabWorkflowMode(mode){modeCalls++;science.mode=mode;body.classList.toggle("astrolab-pro-fits",mode==="pro_fits");body.classList.toggle("astrolab-lab-only",mode==="lab");},
  AstroLabProFits:{_getState:()=>({frameIdx:science.frame,previewFrames:[1,2]}),drawFrame:i=>{assert.equal(i,science.frame);allCalls.push(["redraw-frame",i])},
    goToLinkedFrame(key){proCalls++;if(key!=="valid")return false;science.frame=27;return true}}
};
$("btnSettingsGear").addEventListener("click",window.toggleSettingsPopover);
$("btnModeProFits").addEventListener("click",()=>{modeCalls++;science.mode="pro_fits";body.classList.add("astrolab-pro-fits")});
$("btnModeLabOnly").addEventListener("click",()=>{modeCalls++;science.mode="lab";body.classList.remove("astrolab-pro-fits");body.classList.add("astrolab-lab-only")});
$("starid").value="W UMa";
$("btnConvert").disabled=true;
const context={document,window,console,MutationObserver:class{constructor(f){this.f=f;observers.push(this)}observe(){}},
  CustomEvent:class{constructor(type,opts){this.type=type;this.detail=opts.detail}},
  requestAnimationFrame:f=>{frames.push([++frameSeq,f]);return frameSeq},
  cancelAnimationFrame:n=>{frames=frames.filter(([i])=>i!==n)},queueMicrotask:f=>micros.push(f)};
vm.createContext(context);vm.runInContext(fs.readFileSync(process.argv[2],"utf8"),context);runAsync();
const api=window.AstroLabUXShell,route=()=>api.currentRoute;
assert(api);assert.equal(route(),"home");assert.equal($("uxActiveStar").textContent,"W UMa");assert($("uxHomeSessionDetails").hidden&&$("uxSessionStatus").hidden);
assert(!$("uxNav-fits").hidden);assert($("v6RadarDock").classList.contains("ux-parked"));assert.equal($("btnConvert").disabled,true);
assert(root.querySelector(".layout").parentNode===$("appShell"),"updater parent unchanged");
const originalData=JSON.stringify(science.data);
function nav(to){assert(api.navigate(to));runAsync();assert.equal(route(),to);assert.equal($("uxRoute-"+to).hidden,false)}
function checkVisible(id,expect=true){const node=$(id);assert.equal(!node.closest(".ux-parked"),expect,id)}
nav("radar");checkVisible("v6RadarDock");checkVisible("accObserverStar",false);
nav("session");checkVisible("accObserverStar");checkVisible("v6RadarDock",false);
$("uxStep-0").click();runAsync();assert($("accObserverStar").open);
$("uxStep-1").click();runAsync();assert($("accFileSelect").open);
$("uxStep-4").click();runAsync();assert($("accConvertSection").open);
assert.equal(modeCalls,0);assert.equal($("btnConvert").disabled,true);
nav("fits");assert.equal(modeCalls,1);assert(!$("uxFitsModeCard"));assert(!$("uxFitsActivate"));assert.equal(science.mode,"pro_fits");
nav("lab");checkVisible("previewCard");checkVisible("proFitsStudioPanel",false);assert.equal(science.mode,"pro_fits");
assert.equal(window.AstroLabProFits.goToLinkedFrame("bad"),false);assert.equal(route(),"lab");assert.equal(window.AstroLabProFits.goToLinkedFrame("valid"),true);runAsync();assert.equal(route(),"fits");assert.equal(science.frame,27);assert.equal(proCalls,2);
nav("observations");assert.equal($("obsTrackerModal").parentNode,$("uxObservationMount"));assert($("obsTrackerModal").classList.contains("open"));assert.equal($("obsTrackerModal").getAttribute("role"),"region");
nav("learn");assert.equal($("obsTrackerModal").parentNode,snapshot.get("obsTrackerModal").parent);assert(!$("obsTrackerModal").classList.contains("open"));
$("uxGuideStart").click();assert($("beginnerGuidePresentationModal").classList.contains("open"));assert.equal($("beginnerSlideTabsBar").querySelectorAll(".beginner-slide-tab").length,21);
$("uxGuideGraphs").click();assert(!$("beginnerGuidePresentationModal").classList.contains("open"));assert($("graphGuideModal").classList.contains("open"));assert.equal($("graphGuideTabsBar").querySelectorAll(".beginner-slide-tab").length,8);
nav("settings");assert.equal($("settingsGearWrap").parentNode,$("uxSettingsMount"));assert.equal($("uiThemeToggleBar").parentNode,$("uxSettingsMount"));assert($("settingsPopoverMenu").classList.contains("open"));
nav("radar");assert.equal($("settingsGearWrap").parentNode,$("uxSettingsMount"));assert.equal($("uiThemeToggleBar").parentNode,$("uxQuickObserverPanel"));assert($("stickyHeaderContainer").hidden);assert.equal($("stickyHeaderContainer").getAttribute("inert"),"");
$("btnV6EditLocation")?.click();runAsync();if($("btnV6EditLocation")){assert.equal(route(),"settings");assert.equal(document.activeElement,$("headerCitySelect"))}
nav("radar");$("btnAcceptUniverseLuckTarget")?.click();runAsync();assert.equal(route(),"session");
nav("home");
for(const lg of ["en","es","de","fr","zh","cs","ber","ru"]){html.lang=lg;for(const f of docListeners.change||[])f({target:{id:"langSelect"}});runAsync();assert.equal($("uxRouteTitle").textContent,api.text("home"));assert(api.text("stepQuality"));assert(api.text("guideGraphSub"));assert(api.text("safetyHint"));assert.notEqual(api.text("home"),"home")}
html.dataset.astrolabUxExpert="true";window.dispatchEvent({type:"astrolab:expertchange"});assert(!$("uxNav-fits").hidden);
html.dataset.astrolabUxExpert="false";window.dispatchEvent({type:"astrolab:expertchange"});assert(!$("uxNav-fits").hidden);
api.goBack();runAsync();assert.equal(route(),"session");
assert.equal(JSON.stringify(science.data),originalData);assert.equal($("btnConvert").disabled,true);assert.equal(science.frame,27);
assert(events.some(e=>e.type==="astrolab:routechange"&&e.detail.route==="fits"));
// Rendering on navigation cannot replace a prepared past observation with a
// live CSV-derived series, or request new AID data for another key.
$("lightCurveCanvas").style.display="block";$("dssFallbackCanvas").style.display="block";
window.AstroLabCore={getCanonicalStarKey:()=> "WUMA"};
const prepared=[{source:"LAB_IMPORT",star:"W UMa",jd:1,mag:8,merr:0.1}];
window._STATE_CURVES={currentSessionPoints:prepared,aavsoLoadedForStar:"WUMA||180",aavsoNetworkStatus:"ok"};
let previousRedraws=allCalls.filter(a=>a[0]==="render-curve"||a[0]==="render-AID").length;
nav("lab");assert.equal(allCalls.filter(a=>a[0]==="render-curve"||a[0]==="render-AID").length,previousRedraws);
assert.equal(window._STATE_CURVES.currentSessionPoints,prepared);
// Simulate trusted click dispatch: microtasks can run after capture, before
// the original target listener. A failed prepare must not navigate; a
// successful prepare that closes the original dialog must reveal Session.
function nativePrepare(success){
  const btn=new Node("button",{class:"btn-obs-prep-aavso"});
  $("obsTrackerModal").append(btn);
  const event={type:"click",target:btn,stopPropagation(){},preventDefault(){}};
  for(const f of docListeners.click||[])f(event);
  while(micros.length)for(const f of micros.splice(0))f(); // native checkpoint
  if(success)modal("obsTrackerModal",false); // original synchronous target handler
  runAsync();
}
nav("observations");nativePrepare(false);assert.equal(route(),"observations");assert($("obsTrackerModal").classList.contains("open"));
nativePrepare(true);assert.equal(route(),"session");
assert.equal($("btnConvert").disabled,true);assert.equal(window._STATE_CURVES.currentSessionPoints,prepared);

window._STATE_CURVES.currentSessionPoints=[];window._STATE_CURVES.aavsoLoadedForStar="OTHER||180";
const previousAid=allCalls.filter(a=>a[0]==="render-AID").length;
nav("session");assert.equal(allCalls.filter(a=>a[0]==="render-AID").length,previousAid);
window._STATE_CURVES.aavsoLoadedForStar=["WUMA",String($("obscode")?.value||$("headerObscodeQuick")?.value||"").trim().toUpperCase(),Number($("fpDaysBackSelect")?.value||180)].join("||");
nav("lab");assert.equal(allCalls.filter(a=>a[0]==="render-AID").length,previousAid+1);
for(const [id,before] of snapshot){assert.equal($(id),before.node,"original node lost or duplicated: "+id);assert.equal(before.node.ownText,before.text,"original text changed: "+id)}
const allIds=html.descendants().map(n=>n.id).filter(Boolean);
const duplicates=[...new Set(allIds.filter((id,i)=>allIds.indexOf(id)!==i))];assert.equal(duplicates.length,0,"duplicate IDs: "+duplicates.join(", "));
console.log("PASS: "+snapshot.size+" original ID nodes/text preserved; all 8 routes/locales; session steps; 29 guide tabs; original modal restoration, link, mode and gate contracts.");
