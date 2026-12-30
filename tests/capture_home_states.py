#!/usr/bin/env python3
"""Actual home entrypoint visual validation. Browser uses ephemeral profile; all external network blocked, one simulated update API response. Never exports scientific data."""
from pathlib import Path
import argparse, base64, datetime, hashlib, json, os, re
from playwright.sync_api import sync_playwright
LOGO='8d0ec37f998cd5a0cf50fc5a16aa0def30a8dbf54d6d06ef4554e4c8fa0d728c'
HERO='081c7354589d5f11255538be8e5c3be19609d7e9b0a28294a9ff00b96a7c6189'
HEADER='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR'
ROW='Synthetic,Non-reference star,145.939,55.953,1,/,5.5,0.40,100,100,10s,2026.11.01 00:00:00,2461300.1,,2026.11.01 00:00:10,2461300.100115741,,true,20'

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',required=True,type=Path);ap.add_argument('--output',required=True,type=Path);args=ap.parse_args();idx=(args.source/'Source_and_Build/pwa_mobile_and_electron/index.html').resolve();out=args.output;out.mkdir(parents=True,exist_ok=True)
 manifest={'entrypoint':str(idx),'fixture':'Fresh isolated profile; only synthetic local history/target and real guard evaluated from synthetic CSV. Update #99.99.99 is an intercepted mock API response; no real release or upload.','screens':[]}
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
  b=pw.chromium.launch(**opts)
  for w,h in [(1920,1080),(1366,768)]:
   ctx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,locale='ru-RU',reduced_motion='reduce')
   release={'active':False}
   def intercept(route):
    if release['active'] and '/repos/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest' in route.request.url:
     route.fulfill(json={'tag_name':'v99.99.99','html_url':'https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v99.99.99'})
    else:route.abort()
   ctx.route('http://**/*',intercept);ctx.route('https://**/*',intercept)
   p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
   # Original-photo baseline uses a non-winter calendar date; auto-season has its own tests.
   p.clock.set_fixed_time(datetime.datetime(2026,11,30,12,tzinfo=datetime.timezone.utc))
   p.goto(idx.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell && !!window.AstroLabUXGuidance')
   if p.locator('#splashLangSelect').is_visible():p.locator('#splashLangSelect').select_option('ru')
   if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
   if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
   def wait_settled_toasts():
    # Wait for the application's own dismissal timers to finish; never remove
    # the notices, click a disappearing element, or hide scientific warnings.
    p.wait_for_function("!Array.from(document.querySelectorAll('#toastContainer .ios-toast')).some(e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden')",timeout=18000)
   wait_settled_toasts()
   p.wait_for_timeout(300)
   def route(name):
    p.locator('#uxNav-'+name).click();p.wait_for_function('(x)=>window.AstroLabUXShell.currentRoute===x',arg=name)
   def shot(label):
    # Capture the settled workspace after actual transient toasts expire.
    wait_settled_toasts()
    p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(200)
    f=out/f'{w}x{h}-{label}.png';p.screenshot(path=str(f),animations='disabled');manifest['screens'].append({'file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
   def view_bounds(id):
    r=p.locator('#'+id).bounding_box();assert r and r['x']>=-2 and r['x']+r['width']<=w+2,(id,w,r)
   # Exact original assets are actually decoded from rendered CSS, not just present on disk.
   logo=p.locator('#uxBrand .ux-logo').evaluate('el=>getComputedStyle(el).backgroundImage');photo=p.locator('#uxCurrentSession').evaluate("el=>getComputedStyle(el,'::before').backgroundImage")
   for v,kind,expected in [(logo,'png',LOGO),(photo,'jpeg',HERO)]:
    m=re.search(r'data:image/'+kind+r';base64,([A-Za-z0-9+/=]+)',v);assert m and hashlib.sha256(base64.b64decode(m.group(1))).hexdigest()==expected,(kind,expected)
   assert p.locator('#stickyHeaderContainer').is_hidden();assert p.locator('#uxStatSessions').inner_text()=='0';assert p.locator('#uxStatStars').inner_text()=='0'
   p.wait_for_function("Array.isArray(window.AAVSO_URGENT_CATALOGUE) && window.AAVSO_URGENT_CATALOGUE.length>0 && Number(document.querySelector('#uxStatRadar').textContent)===window.AAVSO_URGENT_CATALOGUE.length")
   assert p.locator('#btnConvert').is_disabled()
   assert p.locator('#uxCurrentSession').is_hidden() and p.locator('#uxHomeSessionDetails').is_hidden() and p.locator('#uxSessionStatus').is_hidden(), 'Empty home must not suggest a started observation'
   assert p.locator('#uxHome-pro').count()==0, 'Removed hero PRO route must not be recreated'
   reason=p.evaluate("window.AstroLabUX.text('NO_VERIFIED_SOURCE')")
   for id in ['uxHomeStats','uxHomeHeaderActions','uxHomeTasks','uxTopbar','uxWeatherCard']:view_bounds(id)
   assert p.locator('#uxWeatherSkyValue').is_visible() and p.locator('#uxWeatherMoonValue').is_visible()
   shot('dark-empty');p.locator('#uxThemeToggle').click();shot('light-empty');p.locator('#uxThemeToggle').click()
   p.locator('#uxContextSummary').click();p.locator('#headerScopeSelect').wait_for(state='visible');assert p.locator('#stickyHeaderContainer').is_hidden()
   assert p.locator('#uxQuickObserverPanel #btnOpenUrgentModal').count()==0 and p.locator('#uxQuickObserverPanel #btnOpenDonateModal').count()==0
   view_bounds('uxQuickObserverPanel');shot('context');p.locator('#uxContextSummary').click()
   p.evaluate("()=>{window.addObsTrackerRecord('W UMa','2026-11-16',30,30,'S50');window.addObsTrackerRecord('W Ursae Majoris','2026-11-17',40,50,'S50');window.renderObsTrackerModal()}")
   route('session');field=p.locator('#starid');field.wait_for(state='visible');field.fill('W UMa');field.press('Tab');route('home')
   p.wait_for_function("document.querySelector('#uxStatSessions').textContent==='2' && document.querySelector('#uxStatStars').textContent==='1'")
   assert p.locator('#uxActiveStar').inner_text()=='W UMa';assert p.locator('#uxCurrentSession').is_hidden(), 'Target and past history alone do not start a local-file session';assert p.locator('#uxRouteTitle').evaluate('el=>getComputedStyle(el).outlineStyle')=='none'
   shot('dark-selected-session');p.locator('#uxThemeToggle').click();shot('light-selected-session');p.locator('#uxThemeToggle').click()
   route('session');p.locator('#csvFile').set_input_files({'name':'QA fixture.csv','mimeType':'text/csv','buffer':(HEADER+'\n'+ROW+'\n').encode()});p.wait_for_function("['summary','seestar_per_frame'].includes(window.getAstroLabScientificDatasetState().source)");p.evaluate('s=>window.AstroLabCalibrationGuard.evaluateFromCsvText(s,"QA fixture.csv")',HEADER+'\n'+ROW+'\n');p.locator('#calibrationGuardModal').wait_for(state='visible');p.locator('#btnCloseCalibGuardModal').click();assert p.evaluate('window.AstroLabCalibrationGuard.isLocked()');route('home')
   p.locator('#uxCurrentSession').wait_for(state='visible');assert p.locator('#uxHomeSessionDetails').is_visible() and p.locator('#uxSessionStatus').is_visible();view_bounds('uxCurrentSession')
   assert p.locator('#uxExportState').inner_text();assert p.locator('#uxQualityText').is_visible();assert p.locator('#btnConvert').is_disabled()
   issue_text=p.locator('#uxQualityText').inner_text();actual_reason=p.evaluate("window.AstroLabUX.text(window.getAstroLabScientificDatasetState().blockReason)")
   assert actual_reason in issue_text and issue_text.count(actual_reason)==1 and '\n' in issue_text,(actual_reason,issue_text)
   shot('dark-guard-error');p.locator('#uxThemeToggle').click();shot('light-guard-error');p.locator('#uxThemeToggle').click()
   release['active']=True;p.locator('#uxgCheckUpdate').click();p.wait_for_function("window.AstroLabUpdateStatus.phase==='available'");p.locator('#githubUpdateBanner').wait_for(state='visible');shot('dark-update-fixture');p.locator('#uxThemeToggle').click();shot('light-update-fixture')
   assert not errors,errors;ctx.close()
  b.close()
 (out/'home_capture_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print('HOME_VISUAL_PASS',len(manifest['screens']))
if __name__=='__main__':main()
