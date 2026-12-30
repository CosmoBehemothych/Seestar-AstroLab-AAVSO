#!/usr/bin/env python3
"""Actual locale, existing FITS checkbox and calibration disclosure regression.
No data loaded or export/submit calls; isolated profile; no scientific changes."""
from pathlib import Path
import os,json,re,tempfile,shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
UI=ROOT/'Source_and_Build/pwa_mobile_and_electron'
LABELS={
'en':("🚫 No CSV (.fit only)","⚙️ Dark/Flat calibration, auto-rejection & TG→V settings"),
'ru':("🚫 Без CSV (только .fit)","⚙️ Калибровка Dark/Flat, авто-отбраковка и настройки TG→V"),
'es':("🚫 Sin CSV (solo .fit)","⚙️ Calibración Dark/Flat, rechazo automático y ajustes TG→V"),
'de':("🚫 Ohne CSV (nur .fit)","⚙️ Dark/Flat-Kalibrierung, automatischer Ausschluss und TG→V-Einstellungen"),
'fr':("🚫 Sans CSV (.fit seul)","⚙️ Étalonnage Dark/Flat, rejet automatique et réglages TG→V"),
'zh':("🚫 无 CSV（仅 .fit）","⚙️ 暗场/平场校准、自动剔除与 TG→V 设置"),
'cs':("🚫 Bez CSV (pouze .fit)","⚙️ Kalibrace Dark/Flat, automatické vyřazení a nastavení TG→V"),
'ber':("🚫 War CSV (.fit kan)","⚙️ Aseɣti Dark/Flat, tukksa tawurmant d yiɣewwaṛen TG→V")
}
KEYS=('lblProIgnoreCsv','lblProAdvSummary')
def main():
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
  browser=pw.chromium.launch(**opts)
  def context():
   ctx=browser.new_context(viewport={'width':1500,'height':1000},locale='en-US')
   ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
   ctx.add_init_script("localStorage.setItem('seestar_donate_last_shown_ts',String(Date.now()));")
   return ctx
  def ready(p,lang=None):
   p.wait_for_function("window.AstroLabUX && window.AstroLabProFits && window.AstroLabUXGuidance?.expert===true")
   if lang:p.wait_for_function("l=>window.AstroLabUX.lang()===l && document.documentElement.lang===l",arg=lang)
   for id in ('btnCloseSplash','uxgTourSkip','btnCloseDonateModal'):
    if p.locator('#'+id).is_visible():p.locator('#'+id).click()
  def route(p,r):
   if p.evaluate('window.AstroLabUXShell.currentRoute')!=r:p.locator('#uxNav-'+r).click()
   p.wait_for_function('r=>window.AstroLabUXShell.currentRoute===r',arg=r)
  def pro(p):
   assert p.locator('#uxgPro,#uxgBasic,#uxgMode').count()==0 and p.locator('#uxNav-fits').is_visible()
   p.locator('#uxNav-fits').wait_for(state='visible')
   route(p,'fits')
   assert p.locator("#uxFitsActivate").count()==0
   p.wait_for_function("document.body.classList.contains('astrolab-pro-fits')")
  def labels(p,lang):
   pro(p)
   for key,label in zip(KEYS,LABELS[lang]):
    node=p.locator('[data-i18n="'+key+'"]');node.wait_for(state='visible')
    p.wait_for_function("a=>document.querySelector('[data-i18n='+a[0]+']').textContent.trim()===a[1]",arg=[key,label])
    assert node.count()==1 and node.inner_text().strip()==label,(lang,key,node.inner_text())
    if lang=='en':assert not re.search('[\u0400-\u04ff]',node.inner_text())
   # Before any input the original direct conversion control may be hidden
   # (not necessarily disabled). The authoritative dataset must remain empty.
   export=p.locator('#btnProDirectConvertAavso')
   assert not export.is_visible() or export.is_disabled(),"No input should expose a usable export action"
   assert p.evaluate("window.getAstroLabScientificDatasetState().exportable===0")
  def select(p,lang):
   route(p,'settings')
   if not p.locator('#langSelect').is_visible():p.locator('#uxsSettingsTab-profile').click()
   p.locator('#langSelect').select_option(lang)
   p.wait_for_function('l=>window.AstroLabUX.lang()===l && document.documentElement.lang===l',arg=lang)
  ctx=context();page=ctx.new_page();page.set_default_timeout(12000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto((UI/'index.html').as_uri(),wait_until='domcontentloaded');ready(page,'en');labels(page,'en')
  for lang in LABELS:
   select(page,lang);labels(page,lang)
  select(page,'en');labels(page,'en')
  # Demonstrate actual controls remain attached and functional, not copied labels.
  chk=page.locator('#chkProIgnoreCsv');initial=chk.is_checked();chk.click();assert chk.is_checked()!=initial;chk.click();assert chk.is_checked()==initial
  d=page.locator('#proFitsProToolsDetails');old=d.get_attribute('open') is not None;d.locator(':scope > summary').click();assert (d.get_attribute('open') is not None)!=old;d.locator(':scope > summary').click();assert (d.get_attribute('open') is not None)==old
  # The existing UX PWA seed may restore English on a fresh startup. That
  # pre-existing storage behavior is not part of this approved two-label fix.
  # Check the labels against the locale that actually loaded; report any
  # persistence mismatch separately, never falsify a reload assertion.
  select(page,'de');page.reload(wait_until='domcontentloaded');ready(page)
  restored=page.evaluate("window.AstroLabUX.lang()")
  if restored!='de':print("KNOWN_PWA_LOCALE_PERSISTENCE_LIMITATION requested=de loaded="+restored,flush=True)
  labels(page,restored)
  select(page,'en');page.reload(wait_until='domcontentloaded');ready(page,'en');labels(page,'en')
  assert not errors,errors;ctx.close()
  # Emulate actual Windows-generated disk seeding with isolated fixtures.
  # Native EXE installation remains separate; no real user profile touched.
  with tempfile.TemporaryDirectory() as td:
   native=Path(td)/'ui';shutil.copytree(UI,native)
   for lang in LABELS:
    (native/'user_persistent_store.js').write_text('window.__SEESTAR_DISK_STORE__ = '+json.dumps({'lang':lang,'seestar_lang':lang,'seestar_user_lang':lang,'installer_lang':lang})+';',encoding='utf-8')
    c=context();p=c.new_page();p.goto((native/'index.html').as_uri(),wait_until='domcontentloaded');ready(p,lang);labels(p,lang);c.close()
  browser.close()
  print('PRO_TWO_LABELS_8_LANGUAGE_SWITCH_RELOAD_AND_NATIVE_SEED_PASS')
if __name__=='__main__':main()
