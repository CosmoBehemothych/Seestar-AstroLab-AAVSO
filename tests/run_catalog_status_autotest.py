#!/usr/bin/env python3
"""Real browser entry-point clicks with synthetic native AAVSO responses; never sends observations."""
from pathlib import Path
import sys,os,json
from playwright.sync_api import sync_playwright
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
INDEX=ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html'
MOCK=r'''
window.__catalogCalls=[]; window.__catalogMode='live';
const stars={'SZ Lyn':{ra:122.39895833,dec:44.47155556,auid:'000-BBP-158',hms:'08:09:35.75',dms:'44:28:17.6'},'W UMa':{ra:145.93945833,dec:55.95252778,auid:'000-BBQ-676',hms:'09:43:45.47',dms:'55:57:09.10'}};
window.pywebview={api:{backend_query_aavso_star:async p=>{window.__catalogCalls.push(p.star);let s=stars[p.star],mode=window.__catalogMode;if(!s||['down','local_only','direct_chart_only','direct_verified'].includes(mode))return {ok:false};let base={ok:true,star:p.star,main_id:p.star,ra:s.ra,dec:s.dec,auid:s.auid,source:'AAVSO VSX Direct',identity_retrieved_at:Date.now()/1000};if(mode==='vsp_error')return base;let d=mode==='wrong'?stars['W UMa']:s;return {...base,vsp_chart:{chartid:'MOCKCHART123',star:mode==='wrong'?'W UMa':p.star,auid:d.auid,ra:d.hms,dec:d.dms,photometry:[{auid:'000-BJR-416',bands:[{band:'V',mag:11.456,error:.02}]}]},vsp_requested_fov_arcmin:88,vsp_requested_mag_limit:14.5,vsp_retrieved_at:Date.now()/1000-(mode==='stale'?7200:0),vsp_source:'AAVSO VSP HTTPS'};},backend_fetch_aavso_light_curve:async p=>({otherObserversPoints:[{jd:2461350,mag:9.4,merr:.02,band:'V',mtype:'STD',time_scale:'JD_UTC'}],userAavsoPoints:[],otherObserversUpperLimits:[],userAavsoUpperLimits:[],networkStatus:'ok',sourceUsed:'AAVSO AID public'}),get_all_store:async()=>({}),save_store_item:async()=>true}};
'''
with sync_playwright() as pw:
 opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
 if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 b=pw.chromium.launch(**opts)
 for mode in ('live','vsp_error','wrong','stale','down','local_only','direct_chart_only','direct_verified'):
  c=b.new_context(viewport={'width':1500,'height':1000});c.route('https://**/*',lambda r:r.abort());c.route('http://**/*',lambda r:r.abort());c.add_init_script(MOCK)
  if mode in ('direct_chart_only','direct_verified'):
   chart={'chartid':'DIRECTMOCK123','star':'QA TEST VSP STAR','auid':'000-QA-001','photometry':[{'auid':'000-BJR-416','bands':[{'band':'V','mag':11.456,'error':0.02}]}]}
   if mode=='direct_verified':chart.update(ra='08:09:35.75',dec='44:28:17.6')
   c.route('https://apps.aavso.org/vsp/api/chart/**',lambda r:r.fulfill(status=200,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps(chart)))
  p=c.new_page();errors=[];p.on('pageerror',lambda e: errors.append(str(e)));p.goto(INDEX.as_uri(),wait_until='domcontentloaded')
  if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click(timeout=10000)
  if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click(timeout=10000)
  ux=p.evaluate('!!window.AstroLabUXShell')
  def expose(id):
   el=p.locator('#'+id)
   for d in el.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
    summary=d.locator(':scope > summary')
    if summary.is_visible():summary.click()
   el.wait_for(state='visible',timeout=12000);return el
  p.evaluate('(m)=>{window.__catalogMode=m}',mode)
  # Existing user path: open first accordion if needed, select telescope, enter name, click SIMBAD + VSP.
  if ux:
   p.locator('#uxNav-settings').click(timeout=10000)
   p.wait_for_function("window.AstroLabUXShell.currentRoute==='settings'")
   profile=p.locator('#uxsSettingsTab-profile')
   if profile.get_attribute('aria-selected')!='true':profile.click(timeout=10000)
   assert p.locator('#uxsSettingsPanel-profile').is_visible()
  expose('headerScopeSelect').select_option('S50')
  p.wait_for_function("window._currentScopeModel==='S50'")
  if ux:
   p.locator('#uxNav-session').click(timeout=10000)
   p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
   if p.evaluate('window.AstroLabUXSession.currentStep')!=0:p.locator('#uxStep-0').click(timeout=10000)
   p.wait_for_function("window.AstroLabUXSession.currentStep===0")
  target='NOT-A-REAL-STAR-123' if mode=='down' else 'QA TEST VSP STAR' if mode in ('direct_chart_only','direct_verified') else 'SZ Lyn'
  expose('starid').fill(target,timeout=10000)
  tech=p.locator('#vspTechCollapsibleBlock');assert tech.get_attribute('open') is None,'technical details must remain collapsed'
  expose('btnFetchAll').click(timeout=10000)
  p.wait_for_function("window.AstroLabCatalogStatus&& !['loading','none'].includes(window.AstroLabCatalogStatus.snapshot().vsp.state)",timeout=30000)
  s=p.evaluate('window.AstroLabCatalogStatus.snapshot()');print(mode,json.dumps(s,ensure_ascii=False))
  banner=p.locator('#serverErrorBanner');assert banner.is_visible(),(mode,'results must be visible while VSP details remain collapsed')
  assert tech.get_attribute('open') is None and not banner.evaluate("el=>Boolean(el.closest('#vspTechCollapsibleBlock'))")
  assert banner.locator('.catalogue-status-item').count()==3
  assert banner.evaluate("el=>{const b=document.getElementById('btnFetchAll');return Boolean(b&&el.parentElement===b.parentElement&&b.compareDocumentPosition(el)&Node.DOCUMENT_POSITION_FOLLOWING)}")
  if mode=='vsp_error' and os.environ.get('ASTROLAB_CATALOG_SCREENSHOT'):p.screenshot(path=os.environ['ASTROLAB_CATALOG_SCREENSHOT'],full_page=True)
  if mode=='live':
   assert s['identity']['state']=='live' and s['vsp']['state']=='live',s
   assert p.locator('#chart').input_value()=='MOCKCHART123' and p.locator('#kname').input_value()=='000-BJR-416'
   assert len(p.evaluate('window.__catalogCalls'))==1
   # re-click within TTL; exact native retrieval date remains unchanged and both labels are cached.
   t=s['vsp']['retrievedAt'];expose('btnFetchAll').click(timeout=10000);p.wait_for_function("window.AstroLabCatalogStatus.snapshot().vsp.state==='cached'",timeout=10000);s2=p.evaluate('window.AstroLabCatalogStatus.snapshot()');assert s2['identity']['state']=='cached' and s2['vsp']['retrievedAt']==t
  elif mode=='down':assert s['identity']['state']=='error' and s['vsp']['state']=='error' and p.locator('#chart').input_value()==''
  elif mode=='local_only':
   assert s['identity']['state']=='local' and s['vsp']['state']=='local',s
   assert p.locator('#chart').input_value()=='' and p.locator('#kname').input_value()=='' and p.locator('#kmag').input_value()==''
  elif mode=='direct_chart_only':
   assert s['identity']['state']=='error' and s['vsp']['state']=='live',s
   assert not p.evaluate('window.STATE.simbadCatalogLoaded')
  elif mode=='direct_verified':
   assert s['identity']['state']=='live' and s['identity']['source']=='AAVSO VSP HTTPS' and s['vsp']['state']=='live',s
   assert p.evaluate('window.STATE.simbadCatalogLoaded') and p.locator('#chart').input_value()=='DIRECTMOCK123'
  else:
   assert s['identity']['state']=='live' and s['vsp']['state']=='local',s
   assert p.locator('#chart').input_value()=='' and p.locator('#kname').input_value()=='' and p.locator('#kmag').input_value()==''
   assert p.locator('#serverErrorBanner').get_attribute('data-identity')=='live'
  assert p.locator('#btnConvert').is_disabled(),(mode,"without scientific source data export must stay unavailable")
  assert not errors,errors
  c.close()
 b.close()
print('CATALOG_STATUS_REAL_BUTTON_PASS')
