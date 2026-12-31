#!/usr/bin/env node
// Deterministic local module-state harness; not a browser/layout or real SMB test.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const source=process.argv[2]||path.join(__dirname,"../Source_and_Build/pwa_mobile_and_electron/astrolab_seestar_wifi.js");
const ids=new Map(),events=new Map(),timers=new Map();let seq=0,request=0;
class E{
 constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.parentElement=null;this.dataset={};this.hidden=false;this.disabled=false;this.textContent="";this.value="";this.attrs={};this.handlers={};this.className="";this.classList={toggle:(c,on)=>{let a=this.className.split(" ").filter(Boolean).filter(x=>x!==c);if(on)a.push(c);this.className=a.join(" ");}}}
 set id(v){this._id=v;if(v)ids.set(v,this)}get id(){return this._id||""}
 get isConnected(){return !!this.parentElement||this.tagName==="BODY"}
 append(...nodes){for(const n of nodes){if(n.parentElement)n.parentElement.children=n.parentElement.children.filter(x=>x!==n);n.parentElement=this;this.children.push(n)}}
 before(n){const p=this.parentElement;assert(p);n.parentElement=p;p.children.splice(p.children.indexOf(this),0,n)}
 addEventListener(k,f){(this.handlers[k]??=[]).push(f)}
 dispatchEvent(e){for(const f of this.handlers[e.type]||[])f(e);return true}
 click(){if(!this.disabled)this.dispatchEvent({type:"click",preventDefault(){}})}
 setAttribute(k,v){this.attrs[k]=String(v)}removeAttribute(k){delete this.attrs[k]}
 querySelectorAll(sel){const out=[];const visit=n=>{for(const child of n.children){if(sel==="[data-seestar-word]"&&child.dataset.seestarWord!==undefined)out.push(child);visit(child)}};visit(this);return out}
}
const body=new E("body"),html=new E("html");html.lang="en";
const doc={body,documentElement:html,hidden:false,createElement:t=>new E(t),getElementById:id=>ids.get(id)||null,addEventListener:(k,f)=>events.set(k,f)};
const make=(id,parent=body)=>{const e=new E("div");e.id=id;parent.append(e);return e};
const app=make("appShell");app.dataset.uxswStep="0";
const csvRow=make("csvRow",app),fitsRow=make("fitsRow",app);
const csv=make("btnSelectPerFrameFolder",csvRow),fits=make("btnProSelectFitsFolder",fitsRow),profile=make("uxsSettingsPanel-profile",app);
let saved="",saveCalls=[],probeCalls=0,probePending=null,activeRequest=null,telemetry={stage:"scan"},copyRequest=null,cancelCalls=[],pickerCalls=[];
const api={
 backend_get_seestar_ip:async()=>({ok:true,ip:saved,configured:!!saved}),
 backend_save_seestar_ip:async v=>{saveCalls.push(v);saved=v;return {ok:true,configured:!!v}},
 backend_check_seestar_availability:()=>{probeCalls++;return new Promise(r=>probePending=r)},
 backend_choose_csv_folder:async()=>({}),backend_choose_fits_folder:async()=>({}),
 backend_seestar_transfer_status:async id=>({active:id===activeRequest,...(id===activeRequest?telemetry:{})}),
 backend_cancel_seestar_transfer:async id=>{cancelCalls.push(id);if(id!==activeRequest)return {ok:false};activeRequest=null;copyRequest.status("SEESTAR_CANCELLED");return {ok:true}}
};
for(const [kind,target] of [["csv",csv],["fits",fits]])target.addEventListener("astrolab:seestar-pick",e=>{copyRequest=e.detail;pickerCalls.push([kind,e.detail.checkToken,e.detail.requestId]);});
const win={pywebview:{api},AstroLabUXShell:{currentRoute:"home"},addEventListener:(k,f)=>events.set("window:"+k,f)};
const schedule=(fn,ms,repeat=false)=>{const id=++seq;timers.set(id,{fn,ms,repeat});return id};
const ctx={window:win,document:doc,MutationObserver:class{observe(){}},CustomEvent:class{constructor(type,options){this.type=type;this.detail=options.detail}},setTimeout:(fn,ms)=>schedule(fn,ms),clearTimeout:id=>timers.delete(id),setInterval:(fn,ms)=>schedule(fn,ms,true),clearInterval:id=>timers.delete(id),queueMicrotask,Date,crypto:{randomUUID:()=>String(++request)}};
vm.runInNewContext(fs.readFileSync(source,"utf8"),ctx);
const flush=async()=>{for(let i=0;i<8;i++)await Promise.resolve()};
const get=id=>ids.get(id);const route=async(name,n)=>{win.AstroLabUXShell.currentRoute=name;app.dataset.uxswStep=String(n);win.AstroLabSeestarWifi.visibility();await flush()};
const runTimer=async(ms)=>{const entry=[...timers].find(([_,x])=>x.ms===ms);assert(entry,"timer "+ms);const [id,o]=entry;if(!o.repeat)timers.delete(id);o.fn();await flush()};
const watchdog=setTimeout(()=>{console.error("FAIL: unfinished module test");process.exit(1)},10000);
(async()=>{
 const b=get("uxSeestarWifiCsv"), f=get("uxSeestarWifiFits");
 assert.equal(b.hidden,true);assert.equal(b.disabled,true);
 assert.equal(get("uxSeestarCsvPair").children[0],csv);assert.equal(get("uxSeestarCsvPair").children[1],b);
 await route("session",1);assert.equal(b.hidden,false);assert.equal(b.disabled,true);assert.equal(probeCalls,0);
 await route("settings",0);win.AstroLabSeestarWifi.mountSettings(profile);await flush();
 let field=get("uxSeestarWifiIp"),save=get("uxSeestarWifiSave");assert.equal(field.value,"");
 field.value="192.168.1.50";field.dispatchEvent({type:"input"});await flush();assert.equal(saveCalls.length,0);
 await route("session",1);assert.equal(b.disabled,true);assert.equal(probeCalls,0);
 await route("settings",0);save.click();await flush();assert.deepEqual(saveCalls,["192.168.1.50"]);
 assert.equal(get("uxSeestarWifiSaveStatus").textContent.includes("Address saved"),true);
 await route("session",1);assert.equal(probeCalls,1);assert.equal(b.disabled,true);assert.equal(b.dataset.state,"checking");
 probePending({ok:false,available:false,errorCode:"SEESTAR_UNAVAILABLE"});await flush();assert.equal(b.disabled,true);assert.equal(b.dataset.state,"unavailable");
 // Stale or incomplete probe never enables the shortcut.
 await runTimer(20000);assert.equal(probeCalls,2);
 probePending({ok:true,available:true});await flush();assert.equal(b.disabled,true);
 await runTimer(20000);assert.equal(probeCalls,3);
 await route("settings",0);field.value="192.168.1.51";field.dispatchEvent({type:"input"});save.click();await flush();
 await route("session",1);probePending({ok:true,available:true,token:"stale-token"});await flush();
 assert.equal(b.disabled,true);await runTimer(500);assert.equal(probeCalls,4);
 probePending({ok:true,available:true,token:"verified-check"});await flush();
 assert.equal(b.disabled,false);assert.equal(b.dataset.state,"available");assert.equal(b.title.includes("\\\\192.168.1.51\\EMMC Images\\MyWorks"),true);
 assert.equal(f.disabled,false);
 b.click();await flush();assert.equal(pickerCalls[0][0],"csv");assert.equal(pickerCalls[0][1],"verified-check");assert.equal(b.disabled,true);
 activeRequest="unrelated";await runTimer(300);assert.equal(b.disabled,true);
 activeRequest=copyRequest.requestId;await runTimer(300);assert.equal(b.dataset.state,"cancel");assert.equal(b.disabled,false);
 assert.equal(b.children[1].children[1].textContent,"Scanning files");
 telemetry={stage:"copy",bytesCopied:512,bytesTotal:1024,filesCopied:0,filesTotal:1};
 await runTimer(300);assert.match(b.children[1].children[1].textContent,/50%/);assert.equal(b.children[1].children[2].value,.5);
 telemetry={stage:"verify",bytesCopied:1024,bytesTotal:1024,filesCopied:1,filesTotal:1};
 await runTimer(300);assert.match(b.children[1].children[1].textContent,/Verifying local copy/);assert.doesNotMatch(b.children[1].children[1].textContent,/100%/);
 b.click();await flush();assert.deepEqual(cancelCalls,[pickerCalls[0][2]]);assert.equal(b.disabled,true);assert.equal(b.dataset.state,"error");
 await runTimer(2500);probePending({ok:true,available:true,token:"verified-check-2"});await flush();assert.equal(b.disabled,false);
 // Different source mode uses the corresponding real native handler token.
 f.click();await flush();assert.equal(pickerCalls[1][0],"fits");assert.equal(pickerCalls[1][1],"verified-check-2");
 copyRequest.status("SEESTAR_SELECTED");
 html.lang="ru";activeRequest=copyRequest.requestId;telemetry={stage:"scan"};await runTimer(300);
 assert.equal(f.children[1].children[1].textContent,"Поиск файлов");
 telemetry={stage:"copy",bytesCopied:1048576,bytesTotal:4194304,filesCopied:1,filesTotal:4};
 await runTimer(300);assert.match(f.children[1].children[1].textContent,/Файлов скопировано: 1 \/ 4.*25%/);
 telemetry={stage:"verify",bytesCopied:4194304,bytesTotal:4194304,filesCopied:4,filesTotal:4};
 await runTimer(300);assert.match(f.children[1].children[1].textContent,/Проверка локальной копии/);
 assert.doesNotMatch(f.children[1].children[1].textContent,/100%/);
 const progressLabels=[];
 for(const lang of ["en","ru","es","de","fr","zh","cs","ber"]){html.lang=lang;progressLabels.push(win.AstroLabSeestarWifi.progressInfo({stage:"measure",attempts:1,total:4}).heading)}
 assert.equal(new Set(progressLabels).size,8);
 html.lang="en";activeRequest=null;await runTimer(300);assert.equal(f.dataset.state,"processing");
 copyRequest.status("SEESTAR_READ_COMPLETE");await flush();
 assert.equal(f.disabled,true);
 await route("lab",0);assert.equal(f.hidden,true);assert.equal(b.hidden,true);assert.equal([...timers.values()].some(t=>t.ms===20000),false);
 const labels=[];for(const lang of ["en","ru","es","de","fr","zh","cs","ber"]){html.lang=lang;win.AstroLabSeestarWifi.refresh();labels.push(b.children[1].children[0].textContent)}
 assert.equal(new Set(labels).size,8);
 clearTimeout(watchdog);
 console.log("PASS: explicit save, disabled-until-reachable, stale check, scoped cancel, both source selectors, visible-only check, eight locale labels (mock DOM)");
})().catch(e=>{console.error(e);process.exit(1)});
