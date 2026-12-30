#!/usr/bin/env python3
"""Actual installed index, Classic/UX, synthetic native FITS return only.
No catalogue requests; no observations are real or uploaded. Tests original
comparison prompt in truly empty, read-but-zero, and measured lab states.
"""
import argparse, os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
LANGS=("en","ru","es","de","fr","zh","cs","ber")
ZERO_TITLES={
 "en":"Frames read: 3. No reliable measurements.",
 "ru":"Кадров прочитано: 3. Надёжных измерений нет.",
 "es":"Fotogramas leídos: 3. No hay mediciones fiables.",
 "de":"Gelesene Aufnahmen: 3. Keine zuverlässigen Messungen.",
 "fr":"Images lues : 3. Aucune mesure fiable.",
 "zh":"已读取 3 帧。没有可靠测量。",
 "cs":"Načteno snímků: 3. Žádná spolehlivá měření.",
 "ber":"Tiwlafin yettwaɣran: 3. Ulac isektanen yettwattaklen."
}
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--root",type=Path,default=ROOT)
 p.add_argument("--screenshots",type=Path,default=None)
 args=p.parse_args()
 index=args.root.resolve()/"Source_and_Build/pwa_mobile_and_electron/index.html"
 with sync_playwright() as pw:
  opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--mute-audio"]}
  if os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
  browser=pw.chromium.launch(**opts)
  ctx=browser.new_context(viewport={"width":1500,"height":1000})
  ctx.route("https://**/*",lambda r:r.abort());ctx.route("http://**/*",lambda r:r.abort())
  page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.set_default_timeout(12000);page.goto(index.as_uri()+"?lang=en",wait_until="domcontentloaded")
  page.wait_for_function("!!window.AstroLabProFits")
  def vis(id):return page.locator("#"+id).is_visible() and page.locator("#"+id).evaluate("e=>!e.closest('[inert]')&&getComputedStyle(e).visibility!=='hidden'")
  def click(id):page.locator("#"+id).click()
  def snap(id):
   if args.screenshots:
    args.screenshots.mkdir(parents=True,exist_ok=True)
    page.screenshot(path=str(args.screenshots/id),animations="disabled")
  if vis("btnCloseSplash"):click("btnCloseSplash")
  if vis("uxgTourSkip"):click("uxgTourSkip")
  ux=page.evaluate("!!window.AstroLabUXShell")
  def real_route(name):
   if page.evaluate("window.AstroLabUXShell.currentRoute")!=name:
    click("uxNav-"+name);page.wait_for_function("r=>window.AstroLabUXShell.currentRoute===r",arg=name)
  def stage(n):
   if ux:
    real_route("session");click("uxStep-"+str(n))
    page.wait_for_function("n=>window.AstroLabUXSession.currentStep===n",arg=n)
  def expose(id):
   node=page.locator("#"+id)
   for d in node.locator("xpath=ancestor::details").all()[::-1]:
    if not d.evaluate("e=>e.open") and d.locator(":scope > summary").is_visible():d.locator(":scope > summary").click()
   return node
  if ux:stage(0)
  expose("starid").fill("W UMa")
  if ux:assert page.locator("#uxgPro").count()==0 and vis("btnModeProFits")
  click("btnModeProFits")
  page.wait_for_function("document.body.classList.contains('astrolab-pro-fits')")
  stage(2);assert vis("previewEmptyTitle") and vis("btnEmptyStateSelectCsv")
  empty_title=page.locator("#previewEmptyTitle").inner_text()
  assert empty_title and not page.locator("#previewEmptyState").get_attribute("data-fits-no-measurements-count")
  assert empty_title!=ZERO_TITLES["en"]
  snap("01-empty.png")
  # Test the actual folder button against isolated deterministic native return.
  page.evaluate(r"""()=>{
    const c=document.createElement('canvas');c.width=128;c.height=128;
    const x=c.getContext('2d');x.fillStyle='#111';x.fillRect(0,0,128,128);x.fillStyle='#fff';x.fillRect(64,64,3,3);
    const mk=measured=>{
      const frames=Array.from({length:3},(_,i)=>({index:i,filename:'qa_'+i+'.fit',jd_mid:2461360.493+i*.01,mag:measured?7.8+i*.1:null,merr:measured?.02:null,filter:'TG',preview_jpeg:c.toDataURL(),registration_reference:'qa_0.fit',frame_shape:[128,128],r_ap_px:4,peak_adu:3000,rejected:!measured,overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}));
      const header='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
      const rows=frames.map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',Number(f.mag).toFixed(6),'0.02','100','100','20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid.toFixed(6),'TG','STD','NO','NO'].join(','));
      return {ok:true,meta:{object:'W UMa'},frames_read:3,frames_processed:3,frames_measured:measured?3:0,frames_accepted:measured?3:0,exportable_count:0,aavso_eligible:false,rejection_summary:measured?{}:{NO_TARGET_FLUX:3},frames,csv_text:measured?header+'\n'+rows.join('\n')+'\n':'',bin_minutes:0};
    };
    window.__qaFitsEmpty={mode:false,calls:0};
    window.pywebview={api:{...window.pywebview?.api,backend_choose_fits_folder:async()=>({ok:true,folder:'synthetic-qa'}),backend_analyze_fits_folder:async()=>{window.__qaFitsEmpty.calls++;return mk(window.__qaFitsEmpty.mode)},save_store_item:async()=>true}};
  }""")
  stage(1);click("btnProSelectFitsFolder")
  page.wait_for_function("window.__qaFitsEmpty.calls===1 && window.AstroLabProFits._getState().result?.frames_measured===0")
  stage(2)
  page.wait_for_function("document.getElementById('previewEmptyState').dataset.fitsNoMeasurementsCount==='3'")
  assert vis("previewEmptyTitle") and vis("previewEmptyDesc") and vis("btnEmptyStateSelectCsv")
  assert page.locator("#previewEmptyTitle").inner_text()==ZERO_TITLES["en"]
  assert page.locator("#btnProDirectConvertAavso").is_disabled()
  snap("02-processed-zero.png")
  descriptions=[]
  for lang in LANGS:
   if ux:
    real_route("settings")
    if not vis("langSelect"):click("uxsSettingsTab-profile")
   elif not vis("langSelect"):click("btnSettingsGear")
   page.locator("#langSelect").select_option(lang)
   page.wait_for_function("l=>document.documentElement.lang===l",arg=lang)
   if ux:stage(2)
   elif vis("settingsPopoverMenu"):click("btnSettingsGear")
   assert page.locator("#previewEmptyTitle").inner_text()==ZERO_TITLES[lang],lang
   assert vis("previewEmptyDesc") and vis("btnEmptyStateSelectCsv")
   descriptions.append(page.locator("#previewEmptyDesc").inner_text())
  assert len(set(descriptions))==8
  if ux:
   real_route("settings")
   if not vis("langSelect"):click("uxsSettingsTab-profile")
  elif not vis("langSelect"):click("btnSettingsGear")
  page.locator("#langSelect").select_option("en")
  if not ux and vis("settingsPopoverMenu"):click("btnSettingsGear")
  page.evaluate("window.__qaFitsEmpty.mode=true")
  stage(1);click("btnProSelectFitsFolder")
  page.wait_for_function("window.__qaFitsEmpty.calls===2 && window.AstroLabProFits._getState().result?.frames_measured===3")
  stage(2);page.wait_for_function("!document.getElementById('previewEmptyState').dataset.fitsNoMeasurementsCount")
  assert vis("previewTable") and not vis("previewEmptyTitle")
  assert page.locator("#previewTable tbody tr").count()>0
  assert page.locator("#btnProDirectConvertAavso").is_disabled()
  snap("03-measured-lab.png")
  assert not errors,errors
  print("FITS_EMPTY_PREVIEW_PASS", "UX" if ux else "Classic", "initial chooser; 3 processed, zero measured, exact 8 locales; 3 synthetic lab measurements, comparison restored; export locked")
  browser.close()
if __name__=="__main__":main()
