#!/usr/bin/env python3
"""Actual home entrypoint visual validation. Browser uses ephemeral profile; all external network blocked, one simulated update API response. Never exports scientific data."""
from pathlib import Path
import argparse, base64, datetime, hashlib, json, os, re
from playwright.sync_api import sync_playwright
LOGO='8d0ec37f998cd5a0cf50fc5a16aa0def30a8dbf54d6d06ef4554e4c8fa0d728c'
HERO='081c7354589d5f11255538be8e5c3be19609d7e9b0a28294a9ff00b96a7c6189'
# Independent fixed owner-approved media digests, not values borrowed from the
# generated source manifest: a new manifest alone cannot approve altered art.
R8_SHA256={
 'seasonal_scene_autumn_r8.mp4':'81476470cba4822a7c0b7e7dee174fe9fa8e7425d571bd14269b3f2049f4a2a9',
 'seasonal_scene_autumn_r8.webm':'81801f3a3438fab2c397c8b62c97370c6c0c50cee78739ee3d7e630adc0ce739',
 'seasonal_scene_autumn_r8.webp':'e08ca1475a70442a92f54dfbb2a37fa1b39774f732f7b9529a8ff701160aa3bb',
 'seasonal_scene_spring_r8.mp4':'b2b5ba863f7199a05abf4081726499a8f6ec4fe962fd21937e8da6402d609e2d',
 'seasonal_scene_spring_r8.webm':'c7f5b5abb2f1b3b296e4b8ec9d47ae8b5fcd8660b48603e576ab475305164d28',
 'seasonal_scene_spring_r8.webp':'70adfb9b75087f3319c82cee20cf1aadd22bec52819bd28726d311a6691312c3',
 'seasonal_scene_summer_r8.mp4':'cad15c1448935d7a815ded5d4ca6124d22ac486b4b1dff735669e8d83c8a4fdb',
 'seasonal_scene_summer_r8.webm':'8f3e092699b3c1e2b6e36e9c1dc6727f121febae80a00106a0d21a89c64f0c54',
 'seasonal_scene_summer_r8.webp':'3a5b7c1ec290e20156bd1992fc369bf2d258f64e98fedc7c21fa1bb6700bdacc',
 'seasonal_scene_winter_r8.mp4':'a05e0b04b10900a26b912836dc4533765c9366a93f0bcaf51e2bc03ebc541cac',
 'seasonal_scene_winter_r8.webm':'a0ded0f3f09b85eb972e13621f6f13c8602c11028c16fd3e71c7406dadc606ef',
 'seasonal_scene_winter_r8.webp':'048869ade6240b519110ea558dde6b3141897ca94b115ea066471e5505b1765f',
}
PRESERVED_SHA256={
 'seasonal_cozy_s30pro.webp':'c04b982472ad122a1ce947ae7ec80db909438c23ffa6c6f06c0b0b9fb6feb75a',
 'seasonal_midnight_s30pro.webp':'3d9562208da6f36db70efbfefaaa3e0bdfe3894385723b526185d7e5d5c081fb',
}
def verify_reviewed_asset_files(site):
 for name,digest in {**R8_SHA256,**PRESERVED_SHA256}.items():
  path=site/'assets'/name
  assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest,(name,digest)

def verify_original_brand_and_photo(p):
 # The unchanged original photo remains in the computed CSS custom property.
 # The four-season hero intentionally overrides ::before throughout the year.
 for value,kind,expected in [
   (p.locator('#uxBrand .ux-logo').evaluate('el=>getComputedStyle(el).backgroundImage'),'png',LOGO),
   (p.locator('#uxCurrentSession').evaluate("el=>getComputedStyle(el).getPropertyValue('--ux-hero-photo')"),'jpeg',HERO)]:
  m=re.search(r'data:image/'+kind+r';base64,([A-Za-z0-9+/=]+)',value)
  assert m and hashlib.sha256(base64.b64decode(m.group(1))).hexdigest()==expected,(kind,expected)
  dims=p.evaluate("""async ref=>{const img=new Image();img.src=ref;await img.decode();return [img.naturalWidth,img.naturalHeight]}""",f'data:image/{kind};base64,{m.group(1)}')
  assert min(dims)>0,(kind,dims)

def assert_r8_poster(p,season):
 # Actual rendered poster must be the reviewed asset, not just an existing file.
 # Call in a motion-reduced Home context; no video should be loaded on initial entry.
 hero=p.locator('#uxCurrentSession');promo=p.locator('#uxSeasonalPromo')
 scene=hero.locator(':scope > .ux-seasonal-scene');poster=scene.locator('img');video=scene.locator('video')
 assert hero.get_attribute('data-season')==season and hero.is_visible() and promo.is_visible()
 assert scene.count()==1 and scene.get_attribute('aria-hidden')=='true' and scene.get_attribute('inert')==''
 poster.wait_for(state='visible')
 p.wait_for_function("document.querySelector('#uxCurrentSession > .ux-seasonal-scene img')?.naturalWidth===1040&&document.querySelector('#uxCurrentSession > .ux-seasonal-scene img')?.naturalHeight===370")
 stem='assets/seasonal_scene_'+season+'_r8'
 expected_url=p.evaluate("r=>new URL(r,document.baseURI).href",stem+'.webp')
 assert poster.evaluate('img=>img.currentSrc')==expected_url
 assert poster.evaluate('img=>{const cs=getComputedStyle(img);return cs.visibility==="visible"&&Number(cs.opacity)>0&&cs.objectFit==="cover"}')
 assert video.get_attribute('data-local-source') in (stem+'.webm',stem+'.mp4')
 assert video.evaluate('v=>v.paused&&v.muted&&v.loop&&v.playsInline')
 assert scene.get_attribute('data-running')=='false' and scene.get_attribute('data-playing')=='false'
 assert video.get_attribute('src') is None
 assert p.evaluate("()=>{const h=document.querySelector('#uxCurrentSession');const a=h.querySelector(':scope > .ux-seasonal-scene');const b=h.getBoundingClientRect(),r=a.getBoundingClientRect();return a.parentElement===h&&getComputedStyle(a).pointerEvents==='none'&&r.width>0&&r.height>0&&r.x>=b.x-1&&r.y>=b.y-1&&r.right<=b.right+1&&r.bottom<=b.bottom+1}")

def assert_season_off_home(p):
 # The single Home subtree can remain mounted for rapid return; no seasonal
 # banner/art may be visible on a non-Home route, and playback must be paused.
 assert p.locator('#uxSeasonalPromo').is_hidden()
 assert p.locator('#uxRoute-home .ux-seasonal-scene').is_hidden()
 assert p.locator('.ux-seasonal-scene').count()==1
 assert p.locator('#uxRoute-home .ux-seasonal-scene').get_attribute('data-running')=='false'
 assert p.locator('#uxRoute-home .ux-seasonal-scene video').evaluate('v=>v.paused')
 assert p.locator('#uxSessionSteps').get_attribute('data-seasonal') is None
 assert p.locator('#uxSessionSteps').get_attribute('data-season') is None
 assert p.locator('#uxSeasonalStepArt,.ux-seasonal-step-art,.ux-seasonal-step-petals,.ux-seasonal-step-ground,.ux-spring-edge').count()==0

HEADER='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR'
ROW='Synthetic,Non-reference star,145.939,55.953,1,/,5.5,0.40,100,100,10s,2026.11.01 00:00:00,2461300.1,,2026.11.01 00:00:10,2461300.100115741,,true,20'

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',required=True,type=Path);ap.add_argument('--output',required=True,type=Path);args=ap.parse_args();idx=(args.source/'Source_and_Build/pwa_mobile_and_electron/index.html').resolve();out=args.output;out.mkdir(parents=True,exist_ok=True)
 verify_reviewed_asset_files(idx.parent)
 manifest={'entrypoint':str(idx),'fixture':'Fresh isolated profile; only synthetic local history/target and real guard evaluated from synthetic CSV. Update #99.99.99 is an intercepted mock API response; no real release or upload.','screens':[],'reviewed_seasonal_asset_sha256':R8_SHA256}
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
  b=pw.chromium.launch(**opts)
  for w,h in [(1920,1080),(1366,768)]:
   ctx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,locale='ru-RU',timezone_id='UTC',reduced_motion='reduce')
   release={'active':False}
   def intercept(route):
    if release['active'] and '/repos/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest' in route.request.url:
     route.fulfill(json={'tag_name':'v99.99.99','html_url':'https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v99.99.99'})
    else:route.abort()
   ctx.route('http://**/*',intercept);ctx.route('https://**/*',intercept)
   p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
   # Fixed late-autumn fixture: seasonal welcome is now active all year.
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
    if name!='home':assert_season_off_home(p)
    else:assert_r8_poster(p,'autumn')
   def shot(label):
    # Capture the settled workspace after actual transient toasts expire.
    wait_settled_toasts()
    p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(200);assert_r8_poster(p,'autumn')
    f=out/f'{w}x{h}-{label}.png';p.screenshot(path=str(f),animations='disabled');manifest['screens'].append({'file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
   def view_bounds(id):
    r=p.locator('#'+id).bounding_box();assert r and r['x']>=-2 and r['x']+r['width']<=w+2,(id,w,r)
   # D18's original photo/logo remain exact and decodable; R8 replaces the
   # visible hero backdrop with a reviewed local seasonal asset.
   verify_original_brand_and_photo(p);assert_r8_poster(p,'autumn')
   assert p.locator('#stickyHeaderContainer').is_hidden();assert p.locator('#uxStatSessions').inner_text()=='0';assert p.locator('#uxStatStars').inner_text()=='0'
   p.wait_for_function("Array.isArray(window.AAVSO_URGENT_CATALOGUE) && window.AAVSO_URGENT_CATALOGUE.length>0 && Number(document.querySelector('#uxStatRadar').textContent)===window.AAVSO_URGENT_CATALOGUE.length")
   assert p.locator('#btnConvert').is_disabled()
   assert p.locator('#uxCurrentSession').get_attribute('data-session-active')=='false' and p.locator('#uxHomeSessionDetails').is_hidden() and p.locator('#uxSessionStatus').is_hidden(), 'Seasonal welcome must not suggest a started observation'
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
   assert p.locator('#uxActiveStar').inner_text()=='W UMa';assert p.locator('#uxCurrentSession').get_attribute('data-session-active')=='false' and p.locator('#uxHomeSessionDetails').is_hidden() and p.locator('#uxSessionStatus').is_hidden(), 'Target and past history alone do not start a local-file session';assert p.locator('#uxRouteTitle').evaluate('el=>getComputedStyle(el).outlineStyle')=='none'
   shot('dark-selected-session');p.locator('#uxThemeToggle').click();shot('light-selected-session');p.locator('#uxThemeToggle').click()
   route('session');p.locator('#csvFile').set_input_files({'name':'QA fixture.csv','mimeType':'text/csv','buffer':(HEADER+'\n'+ROW+'\n').encode()});p.wait_for_function("['summary','seestar_per_frame'].includes(window.getAstroLabScientificDatasetState().source)");p.evaluate('s=>window.AstroLabCalibrationGuard.evaluateFromCsvText(s,"QA fixture.csv")',HEADER+'\n'+ROW+'\n');p.locator('#calibrationGuardModal').wait_for(state='visible');p.locator('#btnCloseCalibGuardModal').click();assert p.evaluate('window.AstroLabCalibrationGuard.isLocked()');route('home')
   p.locator('#uxCurrentSession').wait_for(state='visible');assert p.locator('#uxCurrentSession').get_attribute('data-session-active')=='true';assert p.locator('#uxHomeSessionDetails').is_visible() and p.locator('#uxSessionStatus').is_visible();view_bounds('uxCurrentSession')
   assert p.locator('#uxExportState').inner_text();assert p.locator('#uxQualityText').is_visible();assert p.locator('#btnConvert').is_disabled()
   issue_text=p.locator('#uxQualityText').inner_text();actual_reason=p.evaluate("window.AstroLabUX.text(window.getAstroLabScientificDatasetState().blockReason)")
   assert actual_reason in issue_text and issue_text.count(actual_reason)==1 and '\n' in issue_text,(actual_reason,issue_text)
   shot('dark-guard-error');p.locator('#uxThemeToggle').click();shot('light-guard-error');p.locator('#uxThemeToggle').click()
   release['active']=True;p.locator('#uxgCheckUpdate').click();p.wait_for_function("window.AstroLabUpdateStatus.phase==='available'");p.locator('#githubUpdateBanner').wait_for(state='visible');shot('dark-update-fixture');p.locator('#uxThemeToggle').click();shot('light-update-fixture')
   assert not errors,errors;ctx.close()
  b.close()
 (out/'home_capture_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print('HOME_VISUAL_PASS',len(manifest['screens']))
if __name__=='__main__':main()
