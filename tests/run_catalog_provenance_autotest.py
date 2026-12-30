#!/usr/bin/env python3
"""Offline native/JS catalogue provenance, freshness, target binding and independent service states."""
from pathlib import Path
import sys,subprocess,json,io,time
from unittest.mock import patch
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Source_and_Build/backend'))
import astrolab_backend_core as c
JS=ROOT/'Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js';S=c.AavsoNativeAndStorageService
obj='<VSXObject><Name>SZ Lyn</Name><AUID>000-BBP-158</AUID><RA2000>122.39896</RA2000><Declination2000>44.47156</Declination2000><VariabilityType>HADS</VariabilityType><Period>0.12053525</Period></VSXObject>'
chart={'chartid':'MOCK123','star':'SZ Lyn','auid':'000-BBP-158','ra':'08:09:35.75','dec':'44:28:17.6','photometry':[{'auid':'000-BJR-416','bands':[{'band':'V','mag':11.456,'error':0.02}]}]}
for mode in ('valid','wrong_name','wrong_auid','wrong_coordinates','no_chart','empty'):
 seen=[]
 def fetch(req,*a,**kw):
  url=req.full_url;seen.append(url)
  assert not req.has_header('Authorization')
  if 'query.votable' in url:raise TimeoutError('synthetic unavailable')
  if 'api.object' in url:return io.BytesIO(obj.encode())
  if '/vsp/api/chart/' in url:
   if mode=='no_chart':raise TimeoutError('synthetic')
   d=dict(chart)
   if mode=='wrong_name':d.update(star='W UMa',auid='000-OTHER')
   if mode=='wrong_auid':d['auid']='000-OTHER'
   if mode=='wrong_coordinates':d['ra']='09:43:45.47'
   if mode=='empty':d['photometry']=[]
   return io.BytesIO(json.dumps(d).encode())
  raise AssertionError(url)
 with patch.object(S,'_urlopen_with_ssl_fallback',side_effect=fetch):r=S.query_aavso_star('SZ Lyn',scope_model='S50')
 assert r['ok'] and r['source']=='AAVSO VSX api.object' and r['main_id']=='SZ Lyn',r
 if mode in ('valid','empty'):assert r['vsp_chart']['chartid']=='MOCK123' and r['vsp_source']=='AAVSO VSP HTTPS' and abs(r['vsp_retrieved_at']-time.time())<10
 else:assert not r.get('vsp_chart') and not r['chartid'],(mode,r)
print('NATIVE_VSX_PUBLIC_FALLBACK_VSP_TARGET_BINDING_PASS 6')
node=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');const code=fs.readFileSync(process.argv[1],'utf8');const elems={},element=id=>elems[id]||(elems[id]={value:'',textContent:'',style:{},dataset:{},children:[],replaceChildren(){this.children=[]},append(e){this.children.push(e)},setAttribute(){},addEventListener(){}});
// The isolated catalogue unit does not load the later settings UI. Assert its
// telemetry notification, while the actual settings rendering is exercised by
// run_network_diagnostics_autotest.py with the complete app.
let telemetryCalls=0;
const ctx={window:{},document:{getElementById:element,createElement:()=>({textContent:''})},CACHE_TTL:3600000,console,updateCatalogStatusCardTelemetry(){telemetryCalls++}};
let language='en';ctx.window.AstroLabUX={lang:()=>language};ctx.AstroLabCore={areSameStar:(a,b)=>a===b};
ctx.window.parseRaAnyToDeg=s=>{let v=String(s).split(':').map(Number);return v.length===3?15*(v[0]+v[1]/60+v[2]/3600):Number(s)};ctx.window.parseDecAnyToDeg=s=>{let v=String(s).split(':').map(Number);return v.length===3?v[0]+v[1]/60+v[2]/3600:Number(s)};
const a=code.indexOf('const CATALOG_STATUS_TEXT = '),b=code.indexOf('async function querySimbad',a);assert(a>0&&b>a);vm.runInNewContext(code.slice(a,b)+'\nwindow.trustedVspChart=trustedVspChart;window.nativeVspResult=nativeVspResult;window.identityMatches=identityMatches;',ctx);
const I={ra:122.39896,dec:44.47156,auid:'000-BBP-158',main_id:'SZ Lyn'},chart={chartid:'MOCK123',star:'SZ Lyn',auid:I.auid,ra:'08:09:35.75',dec:'44:28:17.6',photometry:[]},p={id:'S50',vspFovArcmin:88,vspFallbackFovArcmin:60,magLimit:14.5};
const native={_scope:'S50',vsp_chart:chart,vsp_source:'AAVSO VSP HTTPS',vsp_requested_fov_arcmin:88,vsp_requested_mag_limit:14.5,vsp_retrieved_at:Date.now()/1000};
assert(ctx.window.identityMatches(I,'SZ Lyn'));assert(!ctx.window.identityMatches({...I,main_id:'W UMa'},'SZ Lyn'));
assert(ctx.window.nativeVspResult(native,'SZ Lyn',I,p));
for(const bad of [{_scope:'S30'},{vsp_retrieved_at:Date.now()/1000-7200},{vsp_source:'Proxy'},{vsp_chart:{...chart,star:'W UMa',auid:'WRONG'}},{vsp_chart:{...chart,ra:'09:43:45.47'}},{vsp_requested_fov_arcmin:12},{vsp_requested_mag_limit:15}])assert(!ctx.window.nativeVspResult({...native,...bad},'SZ Lyn',I,p),JSON.stringify(bad));
assert(ctx.window.trustedVspChart(chart,'SZ Lyn',I));assert(!ctx.window.trustedVspChart({...chart,auid:'wrong'},'SZ Lyn',I));
const status=ctx.window.AstroLabCatalogStatus,bar=element('serverErrorBanner');element('starid').value='SZ Lyn';status.begin('SZ Lyn');assert.equal(bar.dataset.identity,'loading');assert.equal(telemetryCalls,1);
status.update('identity',{state:'live',source:'AAVSO VSX',retrievedAt:Date.now()});status.update('vsp',{state:'error'});ctx.window._STATE_CURVES={star:'SZ Lyn',aavsoNetworkStatus:'ok',aavsoSourceUsed:'AAVSO AID public',aavsoRetrievedAt:Date.now()};status.render();assert.equal(bar.dataset.identity,'live');assert.equal(bar.dataset.vsp,'error');assert.equal(bar.dataset.aid,'live');assert.equal(bar.style.borderColor,'#d97706');
status.update('vsp',{state:'cached',source:'AAVSO VSP HTTPS',retrievedAt:Date.now()-40000});assert.equal(bar.dataset.vsp,'cached');ctx.window._STATE_CURVES.aavsoNetworkStatus='cached_error';status.render();assert.equal(bar.dataset.aid,'cached_error');
const labels=['en','ru','es','de','fr','zh','cs','ber'].map(l=>{language=l;status.render();return bar.children.map(x=>x.textContent).join('|')});assert.equal(new Set(labels).size,8);

const localizedSources={"ru":["Встроенный каталог","Радар","прямой запрос","каталог","публичный доступ","измерений","верхних пределов","страниц"],"en":["Built-in catalogue","Radar","Direct","Catalog","public","measured","limits","pages"],"es":["Catálogo integrado","Radar","consulta directa","catálogo","acceso público","mediciones","límites superiores","páginas"],"de":["Integrierter Katalog","Radar","Direktabfrage","Katalog","öffentlich","Messungen","Obergrenzen","Seiten"],"fr":["Catalogue intégré","Radar","requête directe","catalogue","accès public","mesures","limites supérieures","pages"],"zh":["内置星表","目标雷达","直接查询","星表","公开访问","测量值","上限","页"],"cs":["Vestavěný katalog","Radar","přímý dotaz","katalog","veřejný přístup","měření","horních mezí","stránek"],"ber":["Akaram usliɣ","Radar","asuter usrid","akaram","anekcum azayez","tisekkinin","tilisa n ufella","isebtar"]};
for(const [locale,expected] of Object.entries(localizedSources)){
  language=locale;
  const source="Built-in catalogue";
  status.update('identity',{state:'local',source});
  status.update('vsp',{state:'local',source:'Radar'});
  ctx.window._STATE_CURVES.aavsoSourceUsed="AAVSO AID (api.delim, 3000/6571 measured, 0/0 limits)";
  status.render();
  assert(bar.children[1].textContent.endsWith(" — "+expected[0]),bar.children[1].textContent);
  assert(bar.children[2].textContent.endsWith(" — "+expected[1]),bar.children[2].textContent);
  assert(bar.children[3].textContent.includes("AAVSO AID (api.delim, 3000/6571 "+expected[5]+", 0/0 "+expected[6]+")"),bar.children[3].textContent);
  assert.equal(status.snapshot().identity.source,source);
  assert.equal(status.snapshot().vsp.source,"Radar");
  assert.equal(status.snapshot().aid.source,"AAVSO AID (api.delim, 3000/6571 measured, 0/0 limits)");
  status.update('identity',{state:'live',source:'AAVSO VSX Direct'});
  assert(bar.children[1].textContent.endsWith(" — AAVSO VSX — "+expected[2]));
  status.update('identity',{state:'live',source:'AAVSO VSX Catalog'});
  assert(bar.children[1].textContent.endsWith(" — AAVSO VSX — "+expected[3]));
  status.update('vsp',{state:'live',source:'AAVSO VSP HTTPS'});
  assert(bar.children[2].textContent.endsWith(" — AAVSO VSP HTTPS"));
  ctx.window._STATE_CURVES.aavsoSourceUsed="AAVSO API v2 (3 measured, 4 limits, 5 pages) + AAVSO AID (api.delim)";
  status.render();
  assert(bar.children[3].textContent.includes("AAVSO API v2 (3 "+expected[5]+", 4 "+expected[6]+", 5 "+expected[7]+") + AAVSO AID (api.delim)"));
  ctx.window._STATE_CURVES.aavsoSourceUsed="AAVSO AID public";
  status.render();assert(bar.children[3].textContent.includes("AAVSO AID — "+expected[4]));
  status.update('identity',{state:'live',source:'CDS SIMBAD (CfA Harvard)'});
  assert(bar.children[1].textContent.endsWith(" — CDS SIMBAD (CfA Harvard)"));
}
console.log('CATALOG_SOURCE_DISPLAY_LOCALIZED_8LANG_RAW_PROVENANCE_UNCHANGED_PASS');
element('starid').value='W UMa';status.render();assert.equal(bar.style.display,'none');status.reset();assert.equal(status.snapshot().target,'');assert(telemetryCalls>20,'catalogue changes must notify settings telemetry');
console.log('JS_PROVENANCE_SCOPE_STALE_MISMATCH_PARTIAL_AID_8LANG_PASS');
'''
r=subprocess.run(['node','-e',node,str(JS)],capture_output=True,text=True);print(r.stdout,end='');assert r.returncode==0,r.stderr
