#!/usr/bin/env python3
"""Home weather panel: actual browser + existing structured engine; no live requests."""
from pathlib import Path
import json,os
from playwright.sync_api import sync_playwright
from capture_a9_guide_screens import startup,route
root=Path(__file__).resolve().parents[1]
src=root/'Source_and_Build/pwa_mobile_and_electron/index.html'
out=Path(os.environ['QA_SCREENSHOTS']) if os.getenv('QA_SCREENSHOTS') else None
if out:out.mkdir(parents=True,exist_ok=True)
errs=[]; report=[]
with sync_playwright() as pw:
 opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 b=pw.chromium.launch(**opts)
 for lang in ['ru','en','es','de','fr','zh','cs','ber']:
  c=b.new_context(viewport={'width':1366,'height':900},locale=lang,reduced_motion='reduce',service_workers='block')
  state={'weather':True}
  def network(r):
   if 'api.open-meteo.com/v1/forecast?' in r.request.url and 'current=' in r.request.url and state['weather']:
    r.fulfill(json={'current':{'cloud_cover':97,'cloud_cover_low':85,'cloud_cover_mid':87,'cloud_cover_high':53,'relative_humidity_2m':83,'temperature_2m':-5.7}})
   elif 'aa.usno.navy.mil/api/rstt/oneday?' in r.request.url and state['weather']:r.fulfill(json={'properties':{'data':{'fracillum':'53%'}}})
   else:r.abort()
  c.route('https://**/*',network)
  p=c.new_page();p.on('pageerror',lambda e:errs.append([lang,str(e)]));p.goto(src.as_uri()+'?lang='+lang,wait_until='domcontentloaded');startup(p,True,lang);route(p,'home')
  p.evaluate('''async()=>{Object.assign(window._OBSERVER_GEO_STATE,{city:"Чебоксары",lat:56.13,lon:47.25});await window.fetchCitySkyClarityAndMoonNow(false)}''')
  p.wait_for_function('document.querySelector("#uxWeatherCard").dataset.weatherState==="fresh"')
  assert p.locator('#uxWeatherSkyValue').inner_text()=='3%'
  assert '97%' in p.locator('#uxWeatherSkyDetail').inner_text()
  assert '83%' in p.locator('#uxWeatherSkyNote').inner_text()
  assert 'USNO 53%' in p.locator('#uxWeatherMoonNote').inner_text()
  assert p.locator('#uxWeatherMoonValue').inner_text()=='53%'
  assert p.locator('#uxWeatherMoonBar').evaluate('(e)=>e.style.width')=='53%'
  assert 'UTC' in p.locator('#uxWeatherTime').inner_text()
  assert p.evaluate('''()=>{let x=document.getElementById("uxWeatherCard");return x.previousElementSibling.id==="uxCurrentSession"&&x.nextElementSibling.id==="uxHomeStats"}''')
  assert p.locator('#uxWeatherSummary').count()==0
  for width in ([1920,1366,390] if lang=='ru' else [1366,390]):
   p.set_viewport_size({'width':width,'height':1080 if width==1920 else 900})
   p.locator('#uxWeatherCard').scroll_into_view_if_needed()
   assert p.locator('#uxWeatherCard').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),(lang,width)
   if out and lang=='ru':p.screenshot(path=str(out/f'ru-{width}.png'),animations='disabled')
  state['weather']=False
  p.evaluate('window.fetchCitySkyClarityAndMoonNow(false)')
  p.wait_for_function('document.querySelector("#uxWeatherCard").dataset.weatherState==="cached"')
  assert p.locator('#uxWeatherSkyValue').inner_text()=='3%'
  p.evaluate('''async()=>{Object.assign(window._OBSERVER_GEO_STATE,{city:"Paris",lat:48.86,lon:2.35});await window.fetchCitySkyClarityAndMoonNow(false)}''')
  p.wait_for_function('document.querySelector("#uxWeatherCard").dataset.weatherState==="unavailable"')
  assert p.locator('#uxWeatherSkyValue').inner_text()=='—'
  assert p.locator('#uxWeatherTime').inner_text()==''
  assert p.locator('#uxWeatherLocation').inner_text().find('Paris')>=0
  assert p.locator('#uxWeatherMoonValue').inner_text()!='—'
  assert 'USNO' not in p.locator('#uxWeatherMoonNote').inner_text()
  assert p.locator('#uxWeatherMoonValue').inner_text()==str(p.evaluate('window.computeRegionalLunarEphemeris(48.86,2.35,new Date()).illumPct'))+'%'
  route(p,'settings');assert not p.locator('#uxWeatherCard').is_visible();assert p.locator('#headerSkyClarityText').count()==1
  report.append({'lang':lang,'fresh':True,'cached':True,'changedSiteUnavailable':True,'moonIndependent':True,'settingsOriginal':True});print('PASS',lang,flush=True)
  c.close()
 b.close()
assert not errs,errs
if out:(out/'home-weather-qa.json').write_text(json.dumps(report,indent=2))
print('ALL 8 PASS')
