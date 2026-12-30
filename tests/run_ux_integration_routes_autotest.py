#!/usr/bin/env python3
"""Actual production index, real clicks, isolated test doubles. CI requires Chromium.
No external requests, no real credentials; no upload. Pending run until browser available.
"""
import os, json, pathlib
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
root=pathlib.Path(os.environ.get('ASTROLAB_CHECKOUT',str(pathlib.Path(__file__).resolve().parents[1])))
index=root/'Source_and_Build/pwa_mobile_and_electron/index.html'
CHART={'chartid':'SYNTHETIC-CHART','auid':'000-AAA-001','star':'W UMa','ra':'09:43:45.47','dec':'55:57:09.10','photometry':[{'auid':'000-AAA-002','ra':'09:45:00.00','dec':'55:55:00.00','label':'109','bands':[{'band':'V','mag':10.9,'error':0.02},{'band':'B','mag':11.4,'error':0.03}]}]}
INIT='''window.__integrationCalls=[];window.__aidState='ok';window.__radarState='ok';window.pywebview={api:{
backend_get_credential_status:async()=>({ok:true,target_tool:true,aid:false,persistentAvailable:true,states:{target_tool:'saved',aid:'missing'}}),
backend_query_aavso_star:async p=>{window.__integrationCalls.push(['catalog',p.star]);return {ok:true,star:'W UMa',main_id:'W UMa',auid:'000-AAA-001',ra:145.93945833,dec:55.95252778,otype_txt:'EW',magRange:'7.75 - 8.48',source:'AAVSO VSX MOCK'}},
backend_get_converted_history:async()=>({ok:true,hasData:false,points:[],sessions:[]}),
backend_fetch_aavso_light_curve:async p=>{window.__integrationCalls.push(['aid',p.star,p.daysBack]);return window.__aidState==='ok'?{ok:true,hasAavsoData:true,networkStatus:'ok',sourceUsed:'AID MOCK',otherObserversPoints:[{jd:2461400.2,mag:8.1,merr:0.03,band:'TG',source:'AAVSO_DELIM',mtype:'STD',time_scale:'JD_UTC'}],userAavsoPoints:[]}:{ok:false,networkStatus:'error',otherObserversPoints:[],userAavsoPoints:[]}},
backend_fetch_live_aavso_campaign_targets:async()=>({ok:true,targets:[]}),
backend_fetch_aavso_target_tool_targets:async p=>{window.__integrationCalls.push(['radar',p.apiKey||'']);return window.__radarState==='ok'?{ok:true,count:1,targets:[{star:'QA TEST Cyg',ra:300,dec:30,con:'Cyg',type:'EA',varType:'EA',priority:true,magRange:'9-10',source:'AAVSO_TARGET_TOOL'}]}:{ok:false,errorCode:'rate_limited',error:'HTTP 429',targets:[]}},
backend_check_github_latest_release:async()=>({ok:true,latestVersion:'1.0.0',releaseUrl:'https://example.invalid/never-open'}),
get_all_store:async()=>({}),save_store_item:async()=>true,delete_store_item:async()=>true
}};'''

def main():
 results=[];requests=[];state={'weather':'ok','geocode':'ok'}
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
  if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
  b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1440,'height':1000});ctx.add_init_script(INIT)
  def route(rt):
   url=rt.request.url;requests.append(url)
   def respond(obj,status=200):rt.fulfill(status=status,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps(obj))
   if 'api.open-meteo.com/v1/forecast?' in url and 'current=' in url:
    if state['weather']=='ok':return respond({'current':{'cloud_cover':30,'cloud_cover_low':10,'relative_humidity_2m':45,'temperature_2m':12}})
    if state['weather']=='missing':return respond({'current':{'cloud_cover':None}})
    return respond({'error':True},503)
   if 'geocoding-api.open-meteo.com/v1/search' in url:return respond({'results':[{'name':'QA Observatory','latitude':51.48,'longitude':0,'country':'Testland','admin1':'Test District'}]} if state['geocode']=='ok' else {})
   if 'aa.usno.navy.mil/api/rstt/oneday' in url:return respond({'properties':{'data':{'fracillum':'74%'}}})
   if 'vsp/api/chart/' in url:return respond(CHART)
   if 'sim-tap/sync' in url:return respond({'metadata':[{'name':'main_id'},{'name':'ra'},{'name':'dec'},{'name':'otype_txt'},{'name':'sp_type'}],'data':[['W UMa',145.93945833,55.95252778,'EW','F8']]})
   rt.abort()
  ctx.route('https://**/*',route);ctx.route('http://**/*',route)
  p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)));p.goto(index.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell')
  if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
  if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
  def go(route):p.locator('#uxNav-'+route).click();p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=route)
  def chk(name,fn):
   try:fn();results.append(dict(test=name,status='PASS'))
   except Exception as e:results.append(dict(test=name,status='FAIL',error=str(e)[:800]));p.screenshot(path=str(pathlib.Path(__file__).parent/(name.replace(' ','_')+'.png')),full_page=True)
  def weather():
   go('home');p.wait_for_function('window._OBSERVER_GEO_STATE?.weatherStatus===\'fresh\'');assert p.evaluate('window._OBSERVER_GEO_STATE.skyClarityPct')==70
   assert p.evaluate('window._OBSERVER_GEO_STATE.humidity')==45
   # Refresh from actual original context control, which the shell may mount under Settings.
   if not p.locator('#btnHeaderSkyClarity').is_visible():
    if p.locator('#uxContextDetails').count():p.locator('#uxContextDetails').evaluate('(e)=>e.open=true')
    else:go('settings')
   assert p.locator('#btnHeaderSkyClarity').is_visible(),'Original weather refresh inaccessible'
   state['weather']='missing';p.locator('#btnHeaderSkyClarity').click();p.wait_for_function('window._OBSERVER_GEO_STATE.weatherStatus===\'cached\'');assert p.evaluate('window._OBSERVER_GEO_STATE.skyClarityPct')==70
   state['weather']='ok';p.locator('#btnHeaderSkyClarity').click();p.wait_for_function('window._OBSERVER_GEO_STATE.weatherStatus===\'fresh\'')
  chk('weather header real click cache',weather)
  def site():
   go('settings');p.locator('#btnOpenSiteProfilesFromSettings').click();p.wait_for_selector('#shootingSiteModal.open');p.locator('#siteCitySearchInput').fill('QA Observatory');p.locator('#btnSiteCitySearch').click();p.locator('[data-city-hit="0"]').click()
   assert float(p.input_value('#siteManualLat'))==51.48 and float(p.input_value('#siteManualLon'))==0
   p.locator('#siteManualName').fill('QA Greenwich');p.locator('#btnSaveSiteProfile').click();p.locator('[data-pick-site-idx="0"]').click()
   s=p.evaluate('window.AstroLabSiteProfiles.getActiveSite()');assert s['name']=='QA Greenwich' and s['lat']==51.48 and s['lon']==0
   go('session');assert p.locator('#chkCalcAirmass').is_checked()
  chk('site geocoding profile native zero',site)
  def catalog():
   go('session');p.locator('#starid').fill('W UMa');p.locator('#btnFetchAll').click();p.wait_for_function("document.getElementById('chart').value==='SYNTHETIC-CHART'",timeout=30000)
   assert p.input_value('#starid')=='W UMa';assert abs(float(p.input_value('#ra'))-145.93946)<.0001;assert abs(float(p.input_value('#dec'))-55.95253)<.0001
   assert p.input_value('#kname')=='000-AAA-002';assert abs(float(p.input_value('#kmag'))-10.9)<.001;assert p.evaluate("window.__integrationCalls.some(x=>x[0]==='catalog')")
  chk('catalog VSP real fetch click',catalog)
  def aid():
   go('lab');assert p.locator('#btnReloadAavsoCurve').is_visible();p.locator('#btnReloadAavsoCurve').click();p.wait_for_function("window.__integrationCalls.some(x=>x[0]==='aid')");state_before=p.evaluate('window.__integrationCalls.filter(x=>x[0]==="aid").length');p.evaluate('window.__aidState="error"');p.locator('#btnReloadAavsoCurve').click();p.wait_for_function('(n)=>window.__integrationCalls.filter(x=>x[0]==="aid").length>n',arg=state_before)
  chk('aid curve reload success and outage',aid)
  def radar():
   go('radar');p.locator('#btnRadarFetchTargetToolApi').click();p.wait_for_function("window.__integrationCalls.some(x=>x[0]==='radar')");assert p.evaluate("window.__integrationCalls.filter(x=>x[0]==='radar').every(x=>x[1]==='')")
  chk('radar credential-free request',radar)
  results.append(dict(test='uncaught script error',status='PASS' if not errors else 'FAIL',errors=errors));ctx.close();b.close()
 print(json.dumps(results,ensure_ascii=False,indent=2)); assert all(r['status']=='PASS' for r in results),results
if __name__=='__main__':main()
