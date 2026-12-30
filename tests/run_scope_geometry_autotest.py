#!/usr/bin/env python3
"""Independent geometry / VSP fallback regression. Offline; optional real FITS folder via CLI.
Uses actual JS profile, VSP function and SVG update; backend actual native method, no network.
"""
from pathlib import Path
import sys,math,json,io,os,tempfile,subprocess,re
from unittest.mock import patch
from urllib.parse import urlparse,parse_qs
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
BACKEND=ROOT/'Source_and_Build/backend'; sys.path.insert(0,str(BACKEND)); sys.path.insert(0,str(ROOT/'Source_and_Build'))
import astrolab_backend_core as c
JS=ROOT/'Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js'; TPL=JS.with_name('astrolab_view_template.js')
SPEC={'S30':(150,1920,1080,147,65),'S30PLUS':(160,2560,1440,180,110),'S30PRO':(160,3840,2160,180,100),'S50':(250,1080,1920,88,60),'S50PRO':(260,3840,2160,169,65)}
node=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync(process.argv[1],'utf8');const a=src.indexOf('const TELESCOPE_MODELS = Object.freeze({'),b=src.indexOf('window.AstroLabCore = AstroLabCore;');
const els={};const document={getElementById:id=>els[id]||(els[id]={attrs:{},setAttribute(k,v){this.attrs[k]=v}})};
const ctx={window:{},currentLang:'en',document,t:k=>k,URLSearchParams,Set,console};
vm.runInNewContext(src.slice(a,b)+'\nwindow.AstroLabCore=AstroLabCore;',ctx);
ctx.AstroLabCore=ctx.window.AstroLabCore;
const qstart=src.indexOf('const SCOPE_GEOMETRY_TEXT = '),qend=src.indexOf('/**',src.indexOf('async function queryVsp(',qstart));
assert(qstart>=0&&qend>qstart);
const cache=new Map(),seen=[];let failure=false,empty=false;
Object.assign(ctx,{CACHE_TTL:3600000,nativeVspResult:()=>null,trustedVspChart:(d,target)=>Boolean(d&&d.chartid&&d.star===target&&Array.isArray(d.photometry)),CACHE:{vsp:cache},normalizeStarForVsp:s=>s,getCached:(c,k)=>c.get(k),setCached:(c,k,v)=>c.set(k,v),checkStop:()=>{},fetchVspUrlViaProxies:async url=>{let params=new URL(url).searchParams,f=Number(params.get('fov'));seen.push(f);if(failure&&f===180)throw Error('offline');return {data:{chartid:'MOCK',star:params.get('star')||'W UMa',photometry:empty&&f===180?[]:[{}]},source:'AAVSO VSP HTTPS',retrievedAt:Date.now()};}});
vm.runInNewContext(src.slice(qstart,qend)+'\nwindow.queryVsp=queryVsp;window.scopeVspNotice=scopeVspNotice;',ctx);
const start=src.indexOf('window.updateDssFovSvgOverlay = function'),end=src.indexOf('window.recalcSettingsPopoverMaxHeight',start);vm.runInNewContext(src.slice(start,end),ctx);
(async()=>{
const profiles={};for(const model of ['S30','S30PLUS','S30PRO','S50','S50PRO']){ctx.window._currentScopeModel=model;profiles[model]=ctx.AstroLabCore.getScopeProfile(model);ctx.window.updateDssFovSvgOverlay(model);let d=els.dssFovRect.attrs;assert.equal(d.width,profiles[model].frameRect.w);assert.equal(d.height,profiles[model].frameRect.h);assert.equal(String(d.width>340||d.height>340),els.dssFovLabelText.attrs['data-field-clipped']);}
const langs=['en','ru','es','de','fr','zh','cs','ber'];let notice=langs.map(l=>{ctx.currentLang=l;return ctx.window.scopeVspNotice(180,14.2,true)});assert.equal(new Set(notice).size,8);assert(notice.every(x=>x.includes('180')&&x.includes('14.2')));
ctx.window._currentScopeModel='S30PRO';failure=true;let one=await ctx.window.queryVsp('W UMa',()=>{},{ra:1,dec:2,_native:{_scope:ctx.window._currentScopeModel}});assert.equal(one.requestedFovArcmin,100);assert(one.centralOnly);assert.deepEqual(seen,[180,180,100]);seen.length=0;let cached=await ctx.window.queryVsp('W UMa',()=>{},{ra:1,dec:2,_native:{_scope:ctx.window._currentScopeModel}});assert.equal(cached.requestedFovArcmin,100);assert.equal(seen.length,0);
ctx.window._currentScopeModel='S50';failure=false;let two=await ctx.window.queryVsp('W UMa',()=>{},{ra:1,dec:2,_native:{_scope:ctx.window._currentScopeModel}});assert.equal(two.requestedFovArcmin,88);assert(!two.centralOnly);assert.deepEqual(seen,[88]);seen.length=0;
ctx.window._currentScopeModel='S30PRO';empty=true;let three=await ctx.window.queryVsp('OTHER',()=>{},{ra:1,dec:2,_native:{_scope:ctx.window._currentScopeModel}});assert.equal(three.requestedFovArcmin,100);assert(three.centralOnly);assert.deepEqual(seen,[180,180,100]);
console.log(JSON.stringify(profiles));})().catch(err=>{console.error(err);process.exit(1)});
'''
res=subprocess.run(['node','-e',node,str(JS)],capture_output=True,text=True);assert res.returncode==0,res.stderr;profiles=json.loads(res.stdout)
for model,(focal,w,h,chart,fb) in SPEC.items():
 p=c.PhotometryBackendEngine.get_scope_profile(model);j=profiles[model]
 for k in ['focalMm','pixelScale','fovDegW','fovDegH','fovStr','resPx','vspFovArcmin','vspFallbackFovArcmin','vspCentralOnly','skySurveyFovDeg','frameRect','sensor']:
  assert p[k]==j[k],(model,k,p[k],j[k])
 px=206.264806*2.9/focal;fov=lambda n:math.degrees(2*math.atan(n*2.9/2000/focal))
 assert abs(p['pixelScale']-px)<.0006
 assert abs(p['fovDegW']-fov(w))<.0006 and abs(p['fovDegH']-fov(h))<.0006
 assert p['vspFovArcmin']==chart and p['vspFallbackFovArcmin']==fb and chart<=180
 assert p['vspCentralOnly']==(fov(math.hypot(w,h))*60>180)
 assert j['provisionalCcdProModel']==model.endswith('PRO')
 assert p['frameExtendsBeyondSurvey']==(max(p['frameRect']['w'],p['frameRect']['h'])>340)
 assert p['fovStr'] in TPL.read_text(),(model,p['fovStr'])
assert profiles['S50PRO']['sensor']=='OmniVision OS08B10 (4K)'
print('SCOPE_GEOMETRY_JS_PY_FORMULA_AND_DSS_5_MODELS_PASS; VSP scope cache/fallback/8 languages PASS')
# Actual native catalogue endpoint parsing with mocked reads. REST proper exact catalogue star.
S=c.AavsoNativeAndStorageService
star={'auid':'000-BBQ-676','name':'W UMa','ra':145.93945833,'dec':55.95252778,'magmin':8.48,'magmax':7.75,'vartype':'EW/KW'}
chart={'chartid':'SYNTHETIC','auid':star['auid'],'star':star['name'],'photometry':[{'auid':'000-AAA-002','ra':'09:45:00.00','dec':'55:55:00.00','label':'109','bands':[{'band':'V','mag':10.9,'error':0.02}]}]}
for model,(_,_,_,width,fb) in SPEC.items():
 for mode in ('success','failure','empty'):
  seen=[]
  def urlopen(req,*a,**kw):
   url=req.full_url
   if 'stars/search' in url:return io.BytesIO(json.dumps(star).encode())
   if '/vsp/api/chart/' in url:
    q=parse_qs(urlparse(url).query);v=int(q['fov'][0]); seen.append(v);assert v<=180
    if v==width and mode=='failure':raise TimeoutError('synthetic')
    body=dict(chart,photometry=[]) if v==width and mode=='empty' else chart
    return io.BytesIO(json.dumps(body).encode())
   raise AssertionError('unexpected network URL '+url)
  with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}),patch.object(S,'_urlopen_with_ssl_fallback',side_effect=urlopen):r=S.query_aavso_star('W UMa',scope_model=model,api_token='SYNTHETIC')
  expected=width if mode=='success' else fb
  assert r['ok'] and r['vsp_requested_fov_arcmin']==expected,(model,mode,r,seen)
  assert seen==([width] if mode=='success' else [width,width,fb]),(model,mode,seen)
  assert r['vsp_central_only']==(profiles[model]['vspCentralOnly'] or mode!='success')
print('SCOPE_NATIVE_VSP_PRIMARY_AND_SMALL_FALLBACK_15_PASS')
# Optional original user FITS supplied only in private QA environment, not part of test fixture.
if len(sys.argv)>2:
 from fits_photometry_engine import read_seestar_fits
 folder=Path(sys.argv[2]);files=sorted(folder.glob('*.fit*'))
 assert files
 for path in files[:3]:
  f=read_seestar_fits(path);assert abs(f['g_scale_arcsec']/2-profiles['S30PRO']['pixelScale'])<.002
 print('SCOPE_REAL_S30PRO_HEADER_SAMPLE_PASS',min(3,len(files)))
