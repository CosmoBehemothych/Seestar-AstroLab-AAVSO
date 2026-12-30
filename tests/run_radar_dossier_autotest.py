#!/usr/bin/env python3
"""Actual Radar card native dossier: separate source states, cache, locale, stale reply."""
import os,pathlib,json,tempfile
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,route
ROOT=pathlib.Path(__file__).resolve().parents[1]
INDEX=ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html'
LOCALES=['ru','en','es','de','fr','zh','cs','ber']
MOCK=r'''(()=>{
 window.dossierQA={calls:[],mode:'both',delay:0};const qa=window.dossierQA;
 window.pywebview={api:{save_store_item:async()=>true,get_all_store:async()=>({}),backend_fetch_live_star_dossier:async({star})=>{
    const mode=qa.mode,delay=qa.delay;qa.calls.push(star);
    if(delay)await new Promise(r=>setTimeout(r,delay));
    const v=mode==='offline'||mode==='simbad'?'timeout':'ok',s=mode==='offline'||mode==='vsx'?'http':'ok';
    const vsx={service:'vsx',state:v,provider:'AAVSO VSX',retrievedAt:Date.UTC(2026,11,30)};
    const simbad={service:'simbad',state:s,provider:'CDS SIMBAD · IDIA',retrievedAt:Date.UTC(2026,11,30),http:404};
    return {requested:mode==='wrong'?'WRONG':star,star,sourceStatus:{vsx,simbad},gotAnyOnline:v==='ok'||s==='ok',aliases:v==='ok'||s==='ok'?[star,'QA <identifier>']:[],constellation:v==='ok'?'Lyn':'',periodStr:v==='ok'?'0.1205 d':'',epochStr:v==='ok'?'HJD 2460000':'',spectralType:v==='ok'||s==='ok'?'QA-Type':'',pmStr:s==='ok'?'μRA=1 mas/yr, μDec=2 mas/yr':''};
 }}};})()'''
opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
report=pathlib.Path(os.environ.get('ASTROLAB_DOSSIER_REPORT',tempfile.mkdtemp(prefix='dossier-qa-')));report.mkdir(parents=True,exist_ok=True)
def ready(p,lang):
 p.goto(INDEX.as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(p,True,lang);route(p,'radar')
 for id in ('v6ChkVisCity','v6ChkVisNow'):
  p.locator('#'+id).uncheck()
def card(p,star):
 p.locator('#v6RadarSearch').fill(star);c=p.locator('#v6RadarListContainer .v6-target-card').filter(has_text=star).first;c.wait_for(state='visible');return c
def open_card(p,star):
 card(p,star).locator('.v6-target-pick-btn').click();p.locator('#starFullDossierModal').wait_for(state='visible')
 assert star.lower() in p.locator('#starDossierModalTitle').inner_text().lower()
def close(p):
 p.locator('#btnStarDossierCancel').click();p.locator('#starFullDossierModal').wait_for(state='hidden')
def state(p,expected,v,s):
 p.wait_for_function("(x)=>document.querySelector('#starDossierLiveBadge')?.dataset.state===x",arg=expected)
 assert p.locator('[data-service=vsx].star-dossier-network-source').get_attribute('data-state')==v
 assert p.locator('[data-service=simbad].star-dossier-network-source').get_attribute('data-state')==s
 assert p.locator('#starDossierLiveContent').locator('identifier').count()==0
with sync_playwright() as pw:
 b=pw.chromium.launch(**opts)
 for lang in LOCALES:
  c=b.new_context(viewport={'width':1366,'height':768},locale=lang,reduced_motion='reduce',service_workers='block')
  requests=[];errors=[]
  def intercept(r):requests.append(r.request.url);r.abort()
  c.route('https://**/*',intercept);c.route('http://**/*',intercept);c.add_init_script(MOCK)
  p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));ready(p,lang)
  original=p.locator('#starid').input_value();before=len(requests)
  open_card(p,'SZ Lyn');state(p,'ok','ok','ok')
  assert '0.1205 d' in p.locator('#starDossierLiveContent').inner_text()
  assert 'QA <identifier>' in p.locator('#starDossierLiveContent').inner_text()
  assert p.evaluate('dossierQA.calls.length')==1
  if lang=='ru':p.screenshot(path=str(report/'dossier-ru-live.png'),animations='disabled')
  close(p);open_card(p,'SZ Lyn');state(p,'cached','cached','cached');assert p.evaluate('dossierQA.calls.length')==1;close(p)
  for mode,expected,v,s in [('vsx','partial','ok','http'),('simbad','partial','timeout','ok'),('offline','unavailable','timeout','http')]:
   p.evaluate('(x)=>dossierQA.mode=x',mode);open_card(p,'W UMa');state(p,expected,v,s)
   if mode=='vsx':assert 'HTTP 404' in p.locator('#starDossierLiveContent').inner_text()
   if mode=='offline':assert 'QA <identifier>' not in p.locator('#starDossierLiveContent').inner_text()
   close(p)
  p.evaluate("dossierQA.mode='wrong'");open_card(p,'W UMa');state(p,'unavailable','unexpected','unexpected');close(p)
  assert p.locator('#starid').input_value()==original
  assert p.locator('#btnConvert').is_disabled()
  assert not any('fetch_live_star_dossier' in u or 'view=api.object' in u or 'nph-sesame' in u or 'sim-tap/sync' in u for u in requests[before:])
  assert not errors,errors
  # The old response must not overwrite the next target, or reappear after close.
  p.evaluate("dossierQA.mode='vsx';dossierQA.delay=600");open_card(p,'W UMa');close(p)
  p.evaluate("dossierQA.delay=0;dossierQA.mode='both'");open_card(p,'SZ Lyn');state(p,'cached','cached','cached');p.wait_for_timeout(750)
  assert 'SZ Lyn' in p.locator('#starDossierLiveContent').inner_text()
  assert p.locator('#starDossierLiveBadge').get_attribute('data-state')=='cached'
  close(p);c.close();print('RADAR_DOSSIER_NATIVE_PASS',lang,flush=True)
 # Browser path: only actual direct public endpoints, deterministic mock CORS responses.
 c=b.new_context(viewport={'width':1366,'height':768},locale='en',service_workers='block')
 calls=[];errors=[]
 def browser_fixture(r):
  u=r.request.url
  if 'view=api.object' in u and 'ident=SZ+Lyn' in u:
   calls.append('vsx');r.fulfill(json={'VSXObject':{'Name':'SZ Lyn','AUID':'000-BBP-158','Period':'0.1205'}},headers={'Access-Control-Allow-Origin':'*'})
  elif 'simbad.idia.ac.za' in u and 'SELECT+TOP+2' in u:
   calls.append('simbad');r.fulfill(json={'metadata':[{'name':x} for x in ['main_id','sp_type','pmra','pmdec','ids','query_id']],'data':[['SZ Lyn','QA',1,2,'SZ Lyn|QA ALIAS','V* SZ Lyn']]},headers={'Access-Control-Allow-Origin':'*'})
  else:r.abort()
 c.route('https://**/*',browser_fixture);c.route('http://**/*',browser_fixture)
 p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));ready(p,'en')
 open_card(p,'SZ Lyn');state(p,'ok','ok','ok');assert sorted(calls)==['simbad','vsx'];assert not errors,errors
 close(p);c.close();b.close()
 print('RADAR_DOSSIER_BROWSER_PASS')
