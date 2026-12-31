#!/usr/bin/env python3
"""Actual mode labels/order; unchanged routing and fail-closed export in eight locales."""
from pathlib import Path
import os,json
from playwright.sync_api import sync_playwright,expect
from capture_a9_guide_screens import startup,route,stage
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
LABELS={'en':'CSV photometry','ru':'CSV-фотометрия','es':'Fotometría CSV','de':'CSV-Photometrie','fr':'Photométrie CSV','zh':'CSV 测光','cs':'CSV fotometrie','ber':'Tafutumiṭrit CSV'}
with sync_playwright() as pw:
 opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
 if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
 b=pw.chromium.launch(**opts)
 ctx=b.new_context(viewport={'width':1366,'height':900})
 ctx.route('https://**/*',lambda r:r.abort());ctx.route('http://**/*',lambda r:r.abort())
 p=ctx.new_page();p.set_default_timeout(12000)
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(INDEX.as_uri(),wait_until='domcontentloaded');startup(p,True,'en')
 route(p,'session');stage(p,0)
 csv=p.locator('#btnModeExportAavso');fits=p.locator('#btnModeProFits')
 assert csv.get_attribute('aria-selected')=='true', 'Default mode must not change'
 for lang,label in LABELS.items():
  route(p,'settings');p.locator('#uxsSettingsTab-profile').click();p.locator('#langSelect').select_option(lang)
  route(p,'session');stage(p,0)
  # Locale switches rerender asynchronously; assert the precise visible text, not an intermediate DOM frame.
  p.wait_for_function("lang=>document.documentElement.lang===lang",arg=lang)
  expect(csv).to_have_text("📤 "+label,use_inner_text=True,timeout=12000)
  for w,h in [(1366,900),(900,600)]:
   p.set_viewport_size({'width':w,'height':h})
   assert fits.is_visible() and csv.is_visible()
   assert p.locator('#astrolabModeSwitch [role=tab]').evaluate_all('els=>els.map(e=>e.id)')==['btnModeProFits','btnModeExportAavso','btnModeLabOnly']
   a,bx=fits.bounding_box(),csv.bounding_box()
   assert a['x']<bx['x'] or a['y']<bx['y'],(lang,w,a,bx)
   csv.focus(); csv.press('ArrowLeft')
   assert fits.get_attribute('aria-selected')=='true', (lang,'keyboard did not select left FITS tab')
   assert p.evaluate("document.activeElement?.id")== 'btnModeProFits'
   fits.press('ArrowRight')
   assert csv.get_attribute('aria-selected')=='true', (lang,'keyboard did not select right CSV tab')
   assert p.evaluate("document.activeElement?.id")== 'btnModeExportAavso'
   fits.click()
   assert fits.get_attribute('aria-selected')=='true'
   assert p.evaluate("document.body.classList.contains('astrolab-pro-fits')")
   csv.click()
   assert csv.get_attribute('aria-selected')=='true'
   assert not p.evaluate("document.body.classList.contains('astrolab-pro-fits')")
   assert p.locator('#btnConvert').is_disabled()
   assert not p.evaluate("window.getAstroLabScientificDatasetState().exportable")
  print('PASS',lang,label,flush=True)
 assert not errors,errors
 ctx.close();b.close()
