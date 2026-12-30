#!/usr/bin/env python3
"""Shared actual location settings, manual site validation and heuristic radar auto controls.
Synthetic geocoder/IP/weather responses, zero coordinates preserved; no real user location."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

def main():
 with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000},timezone_id='Europe/Madrid');m={'ip':'ok'};ip_calls=[]
    def net(r):
        u=r.request.url;headers={'Access-Control-Allow-Origin':'*'}
        if 'ipwho.is/' in u and m['ip']=='ok':ip_calls.append(u);r.fulfill(json={'latitude':51.60,'longitude':0,'city':'QA Greenwich','country':'United Kingdom','country_code':'GB'},headers=headers)
        elif 'geocoding-api.open-meteo.com/v1/search' in u:r.fulfill(json={'results':[{'name':'QA Observatory','latitude':52.12,'longitude':0,'country':'United Kingdom','country_code':'GB','population':1200000}]},headers=headers)
        elif 'api.open-meteo.com/v1/forecast?' in u:r.fulfill(json={'current':{'cloud_cover':30,'relative_humidity_2m':45,'temperature_2m':10,'wind_speed_10m':8,'wind_gusts_10m':12}},headers=headers)
        else:r.abort()
    ctx.route('http://**/*',net);ctx.route('https://**/*',net);p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:p.locator('#uxNav-settings').click()
    else:p.locator('#btnSettingsGear').click()
    if ux:show_settings_control(p,'headerCountrySelect')
    country=p.locator('#headerCountrySelect');country.wait_for(state='visible');country.select_option('ES')
    p.wait_for_function("window._OBSERVER_GEO_STATE.countryCode==='ES'")
    city=p.locator('#headerCitySelect');opts=p.locator('#headerCitySelect option').evaluate_all("es=>es.filter(e=>e.value.endsWith(',ES')).map(e=>({label:e.textContent,value:e.value}))")
    assert opts and any('Madrid' in x['label'] for x in opts)
    selected=next((x for x in opts if 'Barcelona' in x['label']),opts[-1]);city.select_option(selected['value']);coords=selected['value'].split(',')[:2]
    p.wait_for_function('(x)=>Math.abs(window._OBSERVER_GEO_STATE.lat-Number(x[0]))<.001&&Math.abs(window._OBSERVER_GEO_STATE.lon-Number(x[1]))<.001',arg=coords)
    city.select_option('custom');p.locator('#headerCustomCityInput').fill('QA Observatory');p.locator('#btnApplyCustomCity').click()
    p.wait_for_function("window._OBSERVER_GEO_STATE.city.includes('QA Observatory') && window._OBSERVER_GEO_STATE.lat===52.12 && window._OBSERVER_GEO_STATE.lon===0")
    # 51.60 is outside the .05-degree built-in London/Greenwich matching tolerance.
    # The synthetic name must remain, while zero longitude remains exact.
    before=len(ip_calls);p.locator('#btnAutoDetectCityNow').click()
    p.wait_for_function("window._OBSERVER_GEO_STATE.city.includes('QA Greenwich') && window._OBSERVER_GEO_STATE.lat===51.60 && window._OBSERVER_GEO_STATE.lon===0 && window._OBSERVER_GEO_STATE.countryCode==='GB'")
    assert len(ip_calls)>before,'auto-location should call the isolated IP fixture'
    m['ip']='error';country.select_option('DE');p.wait_for_function("window._OBSERVER_GEO_STATE.countryCode==='DE'")
    p.locator('#btnAutoDetectCityNow').click();p.wait_for_function("window._OBSERVER_GEO_STATE.countryCode==='ES' && window._OBSERVER_GEO_STATE.city.includes('Madrid')")
    # Actual session observer quick input synchronizes to main field, not a catalog identity.
    if ux:real_route(p,'session');real_step(p,0)
    elif p.locator('#settingsPopoverMenu').is_visible():p.locator('#btnSettingsGear').click()
    if ux and not p.locator('#headerObscodeQuick').is_visible():p.locator('#uxContextSummary').click()
    p.locator('#headerObscodeQuick').fill('QATEST');p.wait_for_function("document.querySelector('#obscode').value==='QATEST'")
    # Close the real quick-context disclosure before navigating the wizard.
    # Otherwise its intentionally open popover intercepts the next step click.
    if ux and p.locator('#uxContextDetails').get_attribute('open') is not None:
        p.locator('#uxContextSummary').click()
        assert p.locator('#uxContextDetails').get_attribute('open') is None
    if ux:real_route(p,'session');real_step(p,0)
    # Manual fields never authorize export by themselves.
    if p.locator('#accObserverStar').get_attribute('open') is None:p.locator('#accObserverStar > summary').click()
    # Stable ID-based actual VSP disclosure. Do not locate a dynamic
    # not(@open) ancestor then click it after the navigation helper opens it.
    vsp=p.locator('#vspTechCollapsibleBlock')
    if vsp.get_attribute('open') is None:p.locator('#vspTechCollapsibleBlock > summary').click()
    assert vsp.get_attribute('open') is not None
    for id,val in [('starid','W UMa'),('chart','QA-CHART'),('kname','000-QAA-001'),('kmag','10.25'),('ra','145.939'),('dec','55.953')]:
        q=p.locator('#'+id)
        q.fill(val);assert q.input_value()==val
    assert p.locator('#btnConvert').is_disabled()
    if ux:real_route(p,'session');real_step(p,4)
    if p.locator('#accConvertSection').get_attribute('open') is None:p.locator('#accConvertSection > summary').click()
    p.locator('#chkCalcAirmass').check();p.locator('#btnOpenShootingSiteModal').click();p.locator('#shootingSiteModal').wait_for(state='visible')
    before=p.evaluate('window.AstroLabSiteProfiles.getActiveSite()');p.locator('#siteManualName').fill('QA manual zero');p.locator('#siteManualLat').fill('91');p.locator('#siteManualLon').fill('181');p.locator('#btnApplyShootingSite').click()
    assert p.locator('#shootingSiteModal').is_visible() and p.evaluate('window.AstroLabSiteProfiles.getActiveSite()')==before
    p.locator('#siteManualLat').fill('0');p.locator('#siteManualLon').fill('0');p.locator('#btnSaveSiteProfile').click();p.locator('#btnApplyShootingSite').click();p.locator('#shootingSiteModal').wait_for(state='hidden')
    site=p.evaluate('window.AstroLabSiteProfiles.getActiveSite()');assert site['name']=='QA manual zero' and site['lat']==site['lon']==0
    p.locator('#btnOpenShootingSiteModal').click();p.locator('#siteManualName').fill('QA not applied');p.locator('#btnCloseShootingSiteModal').click();p.locator('#shootingSiteModal').wait_for(state='hidden');assert p.evaluate('window.AstroLabSiteProfiles.getActiveSite()')==site
    # Automatic estimates are explicitly estimates, not measured sky conditions.
    if ux:p.locator('#uxNav-radar').click()
    p.locator('#v6BortleSelect').select_option('2');p.locator('#btnAutoDetectBortle').click();p.wait_for_function("!document.querySelector('#btnAutoDetectBortle').disabled && Number(document.querySelector('#v6BortleSelect').value)>2")
    assert p.evaluate("Number(document.querySelector('#v6BortleSelect').value)===window._userBortleClass")
    p.locator('#btnAutoDetectFwhm').click();assert p.evaluate("Math.abs(Number(document.querySelector('#v6FwhmSelect').value)-window._userSeeingFwhm)<.01")
    assert not errors,errors
    print('UX_SITE_LOCATION_TOOLS_PASS country/city, custom and mocked IP/zone fallback, observer sync, manual fields no export, invalid/zero manual site, save/apply/cancel, radar estimates')
    b.close()
if __name__=='__main__':main()
