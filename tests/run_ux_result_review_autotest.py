#!/usr/bin/env python3
"""Actual shared UX and Experimental entry point, synthetic native results and optional
pinned public RAW FITS; never writes observations or sends data to AAVSO."""
import argparse, os, pathlib, tempfile, urllib.request, json
from playwright.sync_api import sync_playwright
from run_ux_observation_workflow_autotest import real_fits_result
ROOT=pathlib.Path(__file__).resolve().parents[1]
LANGS=("en","ru","es","de","fr","zh","cs","ber")
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--root",type=pathlib.Path,default=ROOT)
 ap.add_argument("--screenshots",type=pathlib.Path,default=None)
 ap.add_argument("--download-public-fits",action="store_true")
 args=ap.parse_args();root=args.root.resolve()
 with tempfile.TemporaryDirectory() as t, sync_playwright() as pw:
  tmp=pathlib.Path(t);public=None
  if args.download_public_fits:
   archive=tmp/"public.tar.gz"
   req=urllib.request.Request("https://github.com/astronomyk/seestar_photometry/releases/download/example-data-v1/example-data-v1.tar.gz",headers={"User-Agent":"AstroLab experimental regression"})
   with urllib.request.urlopen(req,timeout=60) as res,archive.open("wb") as file:
    total=0
    while chunk:=res.read(1<<20):
     total+=len(chunk);assert total<40*(1<<20);file.write(chunk)
   public=real_fits_result(archive,root,tmp)
  opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--mute-audio"]}
  if os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE"):opts["executable_path"]=os.environ["ASTROLAB_CHROMIUM_EXECUTABLE"]
  browser=pw.chromium.launch(**opts);ctx=browser.new_context(viewport={"width":1440,"height":920},locale="ru-RU")
  external=[]
  def abort(r):external.append((r.request.method,r.request.url));r.abort()
  ctx.route("https://**/*",abort);ctx.route("http://**/*",abort)
  p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto((root/"Source_and_Build/pwa_mobile_and_electron/index.html").as_uri()+"?lang=ru",wait_until="domcontentloaded")
  p.wait_for_function("!!window.AstroLabUXResultReview")
  def vis(id):return p.locator("#"+id).is_visible() and p.locator("#"+id).evaluate("e=>!e.closest('[inert]')&&getComputedStyle(e).visibility!=='hidden'")
  def click(id):p.locator("#"+id).click()
  def route(name):
   if p.evaluate("window.AstroLabUXShell.currentRoute")!=name:
    click("uxNav-"+name);p.wait_for_function("n=>window.AstroLabUXShell.currentRoute===n",arg=name)
  def stage(n):
   route("session")
   if p.evaluate("window.AstroLabUXSession.currentStep")!=n:click("uxStep-"+str(n))
   p.wait_for_function("n=>window.AstroLabUXSession.currentStep===n && document.querySelector('#appShell').dataset.uxswStep===String(n)",arg=n)
   primary={0:"#starid",1:"#btnProSelectFitsFolder",2:"#uxExpResearchTools"}.get(n)
   if n==0:
    accordion=p.locator("#accObserverStar")
    if accordion.get_attribute("open") is None:accordion.locator(":scope > summary").click()
   if primary:
    p.locator(primary).wait_for(state="visible")
    p.wait_for_function("s=>{const e=document.querySelector(s);return e&&!e.closest('[inert]')&&getComputedStyle(e).visibility!=='hidden'}",arg=primary)
  def disclosure(id):
   el=p.locator("#"+id)
   if el.get_attribute("open") is None:el.locator(":scope > summary").click()
   assert el.get_attribute("open") is not None
  def snap(name):
   if args.screenshots:
    args.screenshots.mkdir(parents=True,exist_ok=True)
    p.screenshot(path=str(args.screenshots/(name+".png")),animations="disabled")
  def read():
   return p.evaluate("""()=>({dataset:window.getAstroLabScientificDatasetState(),frames:JSON.stringify(window.AstroLabProFits._getState().result?.frames??[]),export:document.getElementById('btnProDirectConvertAavso').disabled,choice:document.getElementById('starid').value,roles:JSON.stringify(window.AstroLabProFits._getState().customStars)})""")
  if vis("btnCloseSplash"):click("btnCloseSplash")
  if vis("uxgTourSkip"):click("uxgTourSkip")
  experimental=p.locator("#uxExperimentalBadge").count()>0
  assert (p.locator("script[src*=astrolab_ux_experiment]").count()>0)==experimental
  assert p.locator("#uxExpResearchTools").count()<=1
  stage(0);assert vis("starid")
  p.locator("#starid").fill("W UMa");p.locator("#obscode").fill("PRIVATEOBSERVER")
  assert vis('btnModeProFits')
  click("btnModeProFits");stage(2)
  assert p.locator("#uxExpFrameReview").get_attribute("open") is None, "Frame review must start collapsed"
  disclosure("uxExpFrameReview");p.wait_for_function("document.getElementById('uxExpFrameNotice').innerText.length>0")
  assert "Нет текущих FITS" in p.locator("#uxExpFrameNotice").inner_text()
  p.wait_for_function("document.getElementById('uxExpPassportText').value.length>0")
  assert "Нет активного источника" in p.locator("#uxExpPassportText").input_value()
  assert "PRIVATEOBSERVER" not in p.locator("#uxExpPassportText").input_value()
  snap("01-empty")
  # Explicitly synthetic bridge result: two measured lab-only, two unmeasured;
  # one rejected frame with image, one without, duplicated time to disprove
  # nearest-JD navigation. Deliberate private sentinel path never displayed.
  p.evaluate(r"""()=>{
    const c=document.createElement('canvas');c.width=128;c.height=128;
    const x=c.getContext('2d');x.fillStyle='#111';x.fillRect(0,0,128,128);x.fillStyle='#fff';x.fillRect(64,64,3,3);
    const frames=Array.from({length:4},(_,i)=>({index:i,filename:'C:/SECRET_PATH/qa_'+i+'.fit',jd_mid:i===2?2461360.503:2461360.493+i*.01,mag:(i===0||i===3)?7.8+i*.1:null,merr:(i===0||i===3)?.02:null,snr:i===0?100:null,filter:'TG',preview_jpeg:i===2?null:c.toDataURL(),registration_reference:'qa_0.fit',frame_shape:[128,128],r_ap_px:4,peak_adu:i===1?65000:3000,rejected:i===1||i===2,overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]},aavso_eligible:false,reject_reasons:i===1?['SAT_TARGET']:i===2?['NO_TARGET_FLUX']:[],export_blockers:['UNVERIFIED_TARGET_IDENTITY'],export_reasons:i===1?['SAT_TARGET','UNVERIFIED_TARGET_IDENTITY']:i===2?['NO_TARGET_FLUX','UNVERIFIED_TARGET_IDENTITY']:['UNVERIFIED_TARGET_IDENTITY']}));
    const header='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
    const rows=frames.filter(f=>!f.rejected).map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag.toFixed(6),'0.02','100','100','20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid.toFixed(6),'TG','STD','NO','NO'].join(','));
    window.__expFixture={calls:0,result:{ok:true,meta:{object:'W UMa',path:'C:/SECRET_PATH/RAW'},frames_read:4,frames_processed:4,frames_measured:2,frames_accepted:2,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:1,NO_TARGET_FLUX:1,UNVERIFIED_TARGET_IDENTITY:4},frames,csv_text:header+'\n'+rows.join('\n')+'\n',bin_minutes:0}};
    window.pywebview={api:{...window.pywebview?.api,backend_choose_fits_folder:async()=>({ok:true,folder:'C:/SECRET_PATH/RAW'}),backend_analyze_fits_folder:async()=>{window.__expFixture.calls++;return structuredClone(window.__expFixture.result)},save_store_item:async()=>true}};
  }""")
  stage(1);click("btnProSelectFitsFolder");p.wait_for_function("window.__expFixture.calls===1&&window.AstroLabProFits._getState().result?.frames_read===4")
  stage(2);disclosure("uxExpFrameReview")
  p.wait_for_function("document.querySelectorAll('#uxExpFrameTable tbody tr[data-exp-frame-ordinal]').length===4")
  assert p.locator("#uxExpPassportFacts [data-review-fact=read] dd").inner_text()=="4"
  assert p.locator("#uxExpPassportFacts [data-review-fact=measured] dd").inner_text()=="2"
  assert p.locator("#uxExpPassportFacts [data-review-fact=exportable] dd").inner_text()=="0"
  assert p.locator("#uxExpPassportFacts [data-review-fact=read]").count()==1
  assert p.locator("#uxExpPassportCopy").count()==1
  assert p.locator("#uxExpFrameStats").count()==0
  assert p.locator("#uxExpResearchTools details#uxExpFrameReview").count()==1
  before=read()
  assert p.locator("#uxExpFrameTable tr[data-exp-frame-ordinal='2']").inner_text().find("пересвечена")>=0
  assert p.locator("[data-exp-frame='3']").is_disabled()
  p.locator("#uxExpFrameFilter").select_option("unmeasured")
  assert p.locator("#uxExpFrameTable tbody tr[data-exp-frame-ordinal]").count()==2
  p.locator("[data-exp-frame='2']").click()
  assert p.evaluate("window.AstroLabProFits._getState().previewFrames[window.AstroLabProFits._getState().frameIdx]===window.AstroLabProFits._getState().result.frames[1]")
  p.locator("#uxExpFrameFilter").select_option("review")
  assert p.locator("#uxExpFrameTable tbody tr[data-exp-frame-ordinal]").count()==2
  p.locator("#uxExpFrameFilter").select_option("all")
  p.locator("#uxExpFrameReview > summary").evaluate("e=>e.scrollIntoView({block:'start',behavior:'instant'})")
  snap("02a-synthetic-frame-table")
  assert p.locator("#uxExpResultPassport").count()==1
  passport=p.locator("#uxExpPassportText").input_value()
  assert "Допущено движком: 0" in passport and "Заблокировано" in passport
  expected_version=json.loads((root/"Source_and_Build/package.json").read_text(encoding="utf-8"))["version"]
  assert ("v"+expected_version) in passport and "не означает отправку" not in passport and "и обсуждения" not in passport,passport
  assert "SECRET_PATH" not in passport and "PRIVATEOBSERVER" not in passport and "SECRET_PATH" not in p.locator("#uxExpResearchTools").inner_text()
  click("uxExpPassportCopy")
  assert read()==before,"Presentation actions altered scientific dataset, selection or gate"
  snap("02-synthetic-measured-review")
  # Mismatch is a separate actual returned result/selected-target scenario.
  stage(0);p.locator("#starid").fill("MW Cam")
  stage(1);click("btnProSelectFitsFolder");p.wait_for_function("window.__expFixture.calls===2")
  stage(2);p.wait_for_function("document.getElementById('uxExpPassportFacts').innerText.includes('не совпадает')")
  assert p.locator("#btnProDirectConvertAavso").is_disabled()
  if public:
   stage(0);p.locator("#starid").fill("MW Cam")
   p.evaluate("r=>window.__expFixture.result=r",public)
   stage(1);click("btnProSelectFitsFolder")
   p.wait_for_function("window.__expFixture.calls===3&&window.AstroLabProFits._getState().result?.frames_read===5")
   stage(2);p.wait_for_function("document.querySelectorAll('#uxExpFrameTable tbody tr[data-exp-frame-ordinal]').length===5")
   assert p.locator("#btnProDirectConvertAavso").is_disabled()
   actual=read()
   p.locator("#uxExpFrameReview > summary").evaluate("e=>e.scrollIntoView({block:'start',behavior:'instant'})")
   snap("03a-public-S50-frame-table")
   p.locator("[data-exp-frame='5']").click()
   assert p.evaluate("window.AstroLabProFits._getState().previewFrames[window.AstroLabProFits._getState().frameIdx]===window.AstroLabProFits._getState().result.frames[4]")
   assert read()==actual
   snap("03-public-S50-real-five-frames")
  # All eight actual language choices and no horizontal page overflow.
  titles={"en":"Result and frame review","ru":"Результат и разбор кадров","es":"Resultado y revisión de fotogramas","de":"Ergebnis und Bildprüfung","fr":"Résultat et revue des images","zh":"结果与逐帧检查","cs":"Výsledek a kontrola snímků","ber":"Agmuḍ d usenqed n tugniwin"}
  texts=[]
  for lang in LANGS:
   route("settings")
   if not vis("langSelect"):click("uxsSettingsTab-profile")
   p.locator("#langSelect").select_option(lang)
   p.wait_for_function("l=>document.documentElement.lang===l",arg=lang)
   stage(2);p.wait_for_function("title=>document.querySelector('#uxExpFrameReview > summary').textContent===title",arg=titles[lang]);texts.append(p.locator("#uxExpFrameReview > summary").inner_text())
   assert p.locator("#uxExpResearchTools").count()==1
   assert p.locator("#uxExpPassportCopy").count()==1
   assert "uxExpSubmissionNotice" not in p.locator("#uxExpResearchTools").evaluate("e=>e.innerHTML")
   assert "secret_path" not in p.locator("#uxExpPassportText").input_value().lower()
   if experimental:assert vis("uxExperimentalBadge")
   else:assert p.locator("#uxExperimentalBadge").count()==0
   assert p.locator("#uxExpFrameReview > summary").inner_text()
  assert len(set(texts))==8
  stage(4);p.wait_for_function("document.querySelector('#uxExpFrameDetails').hidden && !document.querySelector('#uxExpResearchTools').hidden");assert p.locator("#uxExpResearchTools").count()==1 and vis("uxExpResearchTools")
  assert not vis("uxExpFrameDetails")
  # Standalone FITS navigation is deliberately hidden in Basic interface,
  # even when the scientific measurement mode is FITS. Use the actual PRO
  # interface toggle, which must not alter any scientific result.
  before_pro=read()
  if not vis("uxNav-fits"):
   assert vis('uxNav-fits')
   p.locator("#uxNav-fits").wait_for(state="visible")
  assert read()==before_pro,"PRO interface detail switch changed the scientific session"
  route("fits");p.wait_for_function("document.querySelector('#uxRoute-fits #uxExpResearchTools')!==null")
  assert vis("uxExpFrameDetails") and p.locator("#uxExpPassportCopy").count()==1
  stage(2)
  p.set_viewport_size({"width":390,"height":844})
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
  snap("04-mobile")
  p.set_viewport_size({"width":1440,"height":920})
  # Changing FITS parameters makes old data stale. Same-target frames remain
  # inspectable as previous results only; other-target frames stay hidden.
  stage(1);disclosure("uxSessionFitsParams")
  slider=p.locator("#proFitsAduCeiling")
  old=slider.input_value();options=slider.locator("option").evaluate_all("es=>es.map(e=>e.value)");slider.select_option(next(v for v in options if v!=old))
  stage(2);disclosure("uxExpFrameReview")
  if public:
   p.wait_for_function("document.querySelectorAll('#uxExpFrameTable tbody tr[data-exp-frame-ordinal]').length===5")
   assert vis("uxExpFrameTableWrap") and vis("uxExpFrameNotice")
   assert p.locator("#uxExpPassportFacts [data-review-fact=source] dd").inner_text().startswith("FITS (PRO)")
  else:
   p.wait_for_function("document.querySelectorAll('#uxExpFrameTable tbody tr[data-exp-frame-ordinal]').length===0")
   assert not vis("uxExpFrameTableWrap")
  assert not p.evaluate("window.getAstroLabScientificDatasetState().source==='fits_pro'")
  assert not errors,errors
  assert not any(m not in ("GET","HEAD","OPTIONS") and any(k in u.lower() for k in ("webobs","submit","upload")) for m,u in external)
  print("SHARED_RESULT_REVIEW_PASS",json.dumps({"synthetic":True,"public_s50":bool(public),"locales":8,"page_errors":errors,"scientific_state_preserved":True},ensure_ascii=False))
  browser.close()
if __name__=="__main__":main()
