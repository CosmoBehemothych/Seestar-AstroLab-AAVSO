#!/usr/bin/env python3
"""Visual geometry regression of actual entrypoint: author avatar and inline pages.
Uses synthetic local records, no outbound requests. Optional QA_SCREENSHOTS directory.
"""
import os, hashlib, base64, datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
EXPECTED='8d0ec37f998cd5a0cf50fc5a16aa0def30a8dbf54d6d06ef4554e4c8fa0d728c'

def main():
  with sync_playwright() as pw:
    opts=dict(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    with pw.chromium.launch(**opts) as b:
      c=b.new_context(viewport={'width':1920,'height':1080},reduced_motion='reduce')
      c.route('https://**/*',lambda r:r.abort());c.route('http://**/*',lambda r:r.abort())
      p=c.new_page(); p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
      # Non-winter calendar fixture for original-photo baseline, not a bypass of the automatic seasonal policy.
      p.clock.set_fixed_time(datetime.datetime(2026,11,30,12,tzinfo=datetime.timezone.utc))
      p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell')
      if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
      if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
      p.wait_for_timeout(300)
      logo=p.locator('#uxBrand .ux-logo');blob=logo.evaluate('el=>getComputedStyle(el).backgroundImage.match(/data:image\\/png;base64,([^"\\)]+)/)[1]')
      assert hashlib.sha256(base64.b64decode(blob)).hexdigest()==EXPECTED,'Logo raster changed'
      dims=logo.evaluate('''async el=>{const img=new Image();img.src=getComputedStyle(el).backgroundImage.slice(5,-2);await img.decode();return [img.naturalWidth,img.naturalHeight,el.clientWidth,el.clientHeight]}''')
      assert dims[:2]==[256,256] and min(dims[2:])>=32,dims
      assert p.locator('#uxSeasonalPromo').count()==0
      hero=p.locator('#uxCurrentSession').evaluate("el=>getComputedStyle(el,'::before').backgroundImage")
      import re
      raw=re.search(r'data:image/jpeg;base64,([A-Za-z0-9+/=]+)',hero)
      assert raw and hashlib.sha256(base64.b64decode(raw.group(1))).hexdigest()=='081c7354589d5f11255538be8e5c3be19609d7e9b0a28294a9ff00b96a7c6189','Exact original prototype hero photograph missing'
      def route(r):
        p.locator('#uxNav-'+r).click();p.wait_for_function('(x)=>window.AstroLabUXShell.currentRoute===x',arg=r)
      p.evaluate("""()=>{window.addObsTrackerRecord('W UMa','2026-11-16',30,30,'S50');const r=window.addObsTrackerRecord('SZ Lyn','2026-11-24',60,40,'S30');Object.assign(r,{status:'lab_unsubmitted',aavsoEligible:true,aavsoPoints:[[2461370.1,10.2,.03]]})}""")
      def bounds(id,limit):
        el=p.locator('#'+id);el.wait_for(state='visible');box=el.bounding_box();assert box and box['x']>=-2 and box['x']+box['width']<=limit+2,(id,limit,box)
      def check(modal,close,width):
        bounds(modal,width);bounds(close,width)
        panel=p.locator('#'+modal+' > .ios-modal-dialog');box=panel.bounding_box();assert box and box['x']>=-2 and box['x']+box['width']<=width+2,(modal,width,box)
        assert panel.evaluate('el=>getComputedStyle(el).position')=='relative',modal
        if width>1000:assert box['x']>150,(modal,width,box)
        dims=p.evaluate('()=>({page:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth})');assert dims['page']<=dims['viewport']+4,(modal,width,dims)
        if os.getenv('QA_SCREENSHOTS'):
          out=Path(os.environ['QA_SCREENSHOTS']);out.mkdir(parents=True,exist_ok=True);p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(out/f'{modal}-{width}.png'))
      for width,height in [(1920,1080),(1366,768),(390,844)]:
        p.set_viewport_size(dict(width=width,height=height));route('observations');p.locator('#btnObsTabByStar').click();check('obsTrackerModal','btnCloseObsTracker',width);bounds('obsSummaryStatsText',width)
        p.locator('#btnObsTabSessions').click()
        # The seventh Action cell must be usable, not just present or visible in DOM.
        action=p.locator('.btn-obs-prep-aavso');action.click(trial=True)
        if width==1366:
          action.click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
          assert p.locator('#starid').input_value()=='SZ Lyn' and p.locator('#btnConvert').is_disabled()
        route('learn')
        for trigger,modal,close in [('uxGuideStart','beginnerGuidePresentationModal','btnCloseBeginnerGuideModal'),('uxGuideGraphs','graphGuideModal','btnCloseGraphGuide')]:
          p.locator('#'+trigger).click();check(modal,close,width);p.locator('#'+close).click();assert not p.locator('#'+modal).is_visible()
      assert not errors,errors
      print('UX_INLINE_VISUAL_PASS exact owner-selected prototype logo, observations and two guides contained at 1920/1366/390, close controls reachable, Prepare action real hit-test at every width, real route and export gate at 1366')
if __name__=='__main__':main()
