/* Dependency-free execution of the actual radar cache controller + original catalog merge. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const defaultEngine=path.join(__dirname,'..','Source_and_Build','pwa_mobile_and_electron','astrolab_engine_bridge.js');
const engine=process.argv[2]||defaultEngine,src=fs.readFileSync(engine,'utf8');
const chunk=(a,b)=>{const i=src.indexOf(a),j=src.indexOf(b,i);assert(i>=0&&j>i);return src.slice(i,j);};
const CK='seestar_radar_campaign_cache_v1',TK='seestar_radar_target_tool_cache_v1',TTL=30*24*3600000;
let now=Date.parse('2026-12-01T10:00:00Z');class FakeDate extends Date{constructor(...a){super(...(a.length?a:[now]));}static now(){return now;}}
const target=(star,extra={})=>({star,ra:123,dec:45,type:'VAR',brightMag:8,faintMag:10,magRange:'8–10 mag',...extra});
function start(store=new Map(),apiKey='test-only-secret'){
  const cat=[target('BASE',{ra:1,dec:2,magRange:'7–9 mag'}),target('LOCAL')];let key=apiKey,lang='en',responses={},links=[];
  const window={safeGetStorage:(k,f)=>store.get(k)??f,safeSetStorage:(k,v)=>store.set(k,v),safeRemoveStorage:k=>store.delete(k),AstroLabUX:{lang:()=>lang},AstroLabDesktopUX:{targetToolError:k=>k},AstroLabCore:{getCanonicalStarKey:n=>String(n).trim().toUpperCase()},addEventListener(){}};
  const ctx=vm.createContext({window,AstroLabCore:{parseTargetMagnitudeRange:()=>({kind:'unknown'})},AAVSO_URGENT_CATALOGUE:cat,_BASELINE_CATALOGUE_SNAPSHOT:cat.map(x=>({...x})),_targetToolStatusPromise:null,_getStoredAavsoApiKey:()=>key,_updateApiKeySettingsUi:()=>{},_callBackendLiveAction:async(method,action,payload)=>{const response=responses[action];return typeof response==='function'?response(payload):response;},document:{getElementById:()=>null},setTimeout:()=>0,clearTimeout:()=>{},Date:FakeDate,console,Math,Number,String,Object,Array,Set,Map,JSON,Promise});
  vm.runInContext(chunk('  window.mergeLiveAavsoTargetsIntoCatalog =','  function _updateApiKeySettingsUi(')+chunk('  window._syncLiveAavsoOnlineTargets =','  window.openAavsoApiKeyGuideModal'),ctx);
  return {window,cat,store,responses,cache:window.AstroLabRadarCache,setKey:k=>key=k,setLang:l=>lang=l};
}
const campAction='fetch_live_aavso_campaign_targets',toolAction='fetch_aavso_target_tool_targets';
const fresh=(targets)=>({ok:true,networkStatus:'ok',targets,notices:[]});const fail={ok:false,networkStatus:'error',targets:[]};
(async()=>{
  const t=start();t.store.set('unrelated-user-setting','keep');t.cache.restore();assert.equal(t.cache.status().campaign.phase,'not_checked');assert.equal(t.cat.length,2);
  // Working Target Tool response is applied before slow campaign request returns.
  let releaseCampaign,campaignCalls=0;t.responses[campAction]=()=>{campaignCalls++;return new Promise(r=>releaseCampaign=r);};t.responses[toolAction]=fresh([target('TT'),target('BASE',{isLiveTargetTool:true}),target('tt')]);
  const run=t.window._syncLiveAavsoOnlineTargets(),sameRun=t.window._syncLiveAavsoOnlineTargets();for(let i=0;i<8;i++)await Promise.resolve();assert.equal(campaignCalls,1);assert.equal(t.cache.status().target_tool.phase,'fresh');assert(t.cat.some(x=>x.star==='TT'));assert.equal(t.cache.status().campaign.phase,'loading');
  releaseCampaign(fresh([target('CAMP',{campaignUrl:'https://apps.aavso.org/v2/campaigns/12',requestedPhotometryFilters:['V'],campaignEnd:null}),target('BASE',{isLiveCampaign:true}),target('camp')]));await Promise.all([run,sameRun]);
  assert.equal(t.cat.length,4);assert.equal(t.cat.filter(x=>x.star==='BASE').length,1);assert.equal(t.cache.status().campaign.phase,'fresh');assert(t.cache.summary().includes('2026-12-01 10:00 UTC'));
  assert.equal(t.cat.find(x=>x.star==='CAMP').pubDate,'');assert.equal(t.cat.find(x=>x.star==='CAMP').requestedPhotometryFilters[0],'V');assert.equal(t.cat.find(x=>x.star==='CAMP').campaignEnd,null);
  assert(!t.store.get(CK).includes('test-only-secret'));assert(!t.store.get(TK).includes('test-only-secret'));
  t.cat.push(target('IMPORTED AFTER START'));t.responses[campAction]=fail;t.responses[toolAction]=()=>Promise.reject(new Error('timeout'));await t.window._syncLiveAavsoOnlineTargets();assert.equal(t.cache.status().campaign.phase,'cached');assert.equal(t.cache.status().target_tool.phase,'cached');assert(t.cat.some(x=>x.star==='CAMP'));assert.notEqual(t.cache.badge(t.cat.find(x=>x.star==='CAMP')),'LIVE');
  const texts=new Set();for(const lang of ['en','ru','es','de','fr','cs','zh','ber']){t.setLang(lang);texts.add(t.cache.summary());assert(t.cache.summary().includes('2026-12-01 10:00 UTC'));}assert.equal(texts.size,8);t.setLang('en');
  // Partial response merges with last complete snapshot without replacing its age.
  t.responses[campAction]={ok:true,networkStatus:'partial',targets:[target('NEW')],notices:[]};await t.window._syncLiveAavsoOnlineTargets();assert.equal(t.cache.status().campaign.phase,'partial');assert(t.cat.some(x=>x.star==='NEW'));assert(t.cat.some(x=>x.star==='CAMP'));assert(!t.store.get(CK).includes('NEW'));
  // Reopen from persistent complete data; never label restart data fresh.
  const r=start(t.store);r.cache.restore();assert.equal(r.cache.status().campaign.phase,'partial_cached');assert.equal(r.cache.status().target_tool.phase,'saved_pending');assert(r.cat.some(x=>x.star==='CAMP'));assert(r.cat.some(x=>x.star==='NEW'));
  // A verified empty result replaces the old cache; independently retain Target Tool.
  r.responses[campAction]=fresh([]);r.responses[toolAction]=fail;await r.window._syncLiveAavsoOnlineTargets();assert.equal(r.cache.status().campaign.phase,'fresh');assert.equal(r.cache.status().campaign.targets.length,0);assert(!r.cat.some(x=>x.star==='CAMP'));assert(r.cat.some(x=>x.star==='TT'));assert(r.cache.summary().includes('no active targets'));
  // Exactly 30 days is retained, one millisecond beyond is expired, not the static/local catalogue.
  now+=TTL;r.cache.restore();assert(r.cat.some(x=>x.star==='TT'));now++;r.cache.restore();assert.equal(r.cache.status().campaign.phase,'expired');assert.equal(r.cache.status().target_tool.phase,'expired');assert.equal(r.cat.length,2);assert.equal(r.cat.find(x=>x.star==='BASE').ra,1);assert.equal(r.store.has(CK),false);assert.equal(r.store.has(TK),false);assert.equal(r.store.get('unrelated-user-setting'),'keep');
  // Explicit credential clear only deletes authenticated cache, and no-cache outage preserves baseline.
  t.responses[campAction]=fresh([target('CAMP')]);t.responses[toolAction]=fresh([target('TT')]);await t.window._syncLiveAavsoOnlineTargets();t.setKey('');t.cache.clearTargetTool();assert(t.cat.some(x=>x.star==='CAMP'));assert(t.cat.some(x=>x.star==='IMPORTED AFTER START'));assert(!t.cat.some(x=>x.star==='TT'));assert(!t.store.has(TK));assert(t.store.has(CK));
  const n=start(new Map(),'');n.responses[campAction]=fail;await n.window._syncLiveAavsoOnlineTargets();assert.equal(n.cat.length,2);assert.equal(n.cache.status().campaign.phase,'error');assert.equal(n.cache.status().target_tool.phase,'disabled');
  // Partial per-object age: older partial target expires despite a later partial response.
  const pa=start(new Map(),'');pa.responses[campAction]={ok:true,networkStatus:'partial',targets:[target('OLD PARTIAL')]};await pa.window._syncLiveAavsoOnlineTargets();const oldDate=pa.cat.find(x=>x.star==='OLD PARTIAL').radarCampaignStatusAt;now+=TTL-1000;pa.responses[campAction]={ok:true,networkStatus:'partial',targets:[target('NEW PARTIAL')]};await pa.window._syncLiveAavsoOnlineTargets();assert.equal(pa.cat.find(x=>x.star==='OLD PARTIAL').radarCampaignStatusAt,oldDate);assert.equal(pa.cat.find(x=>x.star==='NEW PARTIAL').radarCampaignStatusAt,now);now+=1001;pa.cache.restore();assert(!pa.cat.some(x=>x.star==='OLD PARTIAL'));assert(pa.cat.some(x=>x.star==='NEW PARTIAL'));
  // The backend's process cooldown repeats identical timestamps; repeated partials must not renew TTL.
  const cooldown=start(new Map(),'');const originalAt=now,originalIso=new Date(originalAt).toISOString();
  cooldown.responses[campAction]={ok:true,networkStatus:'partial',fetchedAt:originalIso,cachedWithinProcess:false,targets:[target('COOLDOWN PARTIAL')]};await cooldown.window._syncLiveAavsoOnlineTargets();
  const storedPartial=cooldown.store.get('seestar_radar_campaign_partial_cache_v1');now+=120000;
  cooldown.responses[campAction]={...cooldown.responses[campAction],cachedWithinProcess:true,cooldownSecondsRemaining:20};await cooldown.window._syncLiveAavsoOnlineTargets();
  assert.equal(cooldown.cache.status().campaign.phase,'partial_process_cached');assert.equal(cooldown.cache.status().campaign.partialAt,originalAt);assert.equal(cooldown.cat.find(x=>x.star==='COOLDOWN PARTIAL').radarCampaignStatusAt,originalAt);assert.equal(cooldown.store.get('seestar_radar_campaign_partial_cache_v1'),storedPartial);assert(cooldown.cache.summary().includes('no new network request'));
  now=originalAt+TTL;cooldown.cache.restore();assert(cooldown.cat.some(x=>x.star==='COOLDOWN PARTIAL'));now++;await cooldown.window._syncLiveAavsoOnlineTargets();assert(!cooldown.cat.some(x=>x.star==='COOLDOWN PARTIAL'));assert(!cooldown.store.has('seestar_radar_campaign_partial_cache_v1'));assert.equal(cooldown.cache.status().campaign.phase,'expired');
  // Reused complete success (including legitimate zero) is valid but must never pretend to be newly downloaded.
  const fullAt=now,fullIso=new Date(fullAt).toISOString();cooldown.responses[campAction]={ok:true,networkStatus:'ok',fetchedAt:fullIso,cachedWithinProcess:false,targets:[]};await cooldown.window._syncLiveAavsoOnlineTargets();assert.equal(cooldown.cache.status().campaign.phase,'fresh');
  const storedFull=cooldown.store.get(CK);now+=120000;cooldown.responses[campAction]={...cooldown.responses[campAction],cachedWithinProcess:true};await cooldown.window._syncLiveAavsoOnlineTargets();assert.equal(cooldown.cache.status().campaign.phase,'process_cached');assert.equal(cooldown.cache.status().campaign.fetchedAt,fullAt);assert.equal(cooldown.store.get(CK),storedFull);assert(!cooldown.cache.isFresh());
  // A replay without its original valid timestamp cannot bypass expiry or replace a legitimate previous result.
  cooldown.responses[campAction]={ok:true,networkStatus:'ok',cachedWithinProcess:true,targets:[target('INVALID REPLAY')]};await cooldown.window._syncLiveAavsoOnlineTargets();assert(!cooldown.cat.some(x=>x.star==='INVALID REPLAY'));assert.equal(cooldown.store.get(CK),storedFull);
  console.log('RADAR_NETWORK_CACHE_NODE_PASS (parallel sources, dedup, timestamp, 8 locales, partial, verified empty, restart, exact 30-day expiry, local data and credential isolation)');
})().catch(err=>{console.error(err);process.exit(1);});
