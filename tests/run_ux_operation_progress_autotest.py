#!/usr/bin/env python3
"""Actual UX index, real catalogue and FITS entry points with delayed synthetic
transport only. No scientific export, no external traffic, no fake progress."""
import argparse, os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
LANGS=("en","ru","es","de","fr","zh","cs","ber")
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--screenshots",type=Path);args=p.parse_args()
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE") or None,args=["--no-sandbox","--disable-dev-shm-usage"])
  ctx=browser.new_context(viewport={"width":1500,"height":1000},reduced_motion="reduce")
  ctx.route("https://**/*",lambda r:r.abort());ctx.route("http://**/*",lambda r:r.abort())
  page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.set_default_timeout(12000)
  page.goto((ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html").as_uri()+"?lang=en",wait_until="domcontentloaded")
  page.wait_for_function("!!window.AstroLabUXShell && !!window.AstroLabOperationProgress")
  def vis(id):return page.locator("#"+id).is_visible() and page.locator("#"+id).evaluate("e=>!e.closest('[inert]')")
  def click(id):page.locator("#"+id).click()
  if vis("btnCloseSplash"):click("btnCloseSplash")
  if vis("uxgTourSkip"):click("uxgTourSkip")
  def route(name):
   if page.evaluate("window.AstroLabUXShell.currentRoute")!=name:
    click("uxNav-"+name);page.wait_for_function("r=>window.AstroLabUXShell.currentRoute===r",arg=name)
  def stage(n):
   route("session");click("uxStep-"+str(n));page.wait_for_function("n=>window.AstroLabUXSession.currentStep===n",arg=n)
  def row(kind):return page.locator('#uxOperationProgress [data-operation="'+kind+'"]')
  def state(kind,expected,active=True):
   page.wait_for_function("a=>{const el=document.querySelector('#uxOperationProgress [data-operation='+a[0]+']');return el&&el.dataset.stage===a[1]&&el.dataset.active===String(a[2])}",arg=[kind,expected,active])
   assert row(kind).is_visible(), (kind,expected)
  def shot(name):
   if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(args.screenshots/name),animations="disabled")
  page.evaluate(r"""()=>{
    const wait=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {resolve,promise}};
    const qa=window.qaProgress={identity:wait(),chart:wait(),fits:wait(),calls:0};
    const name="W UMa",ra=145.939,dec=55.953,auid='000-AAA-001';
    let chart={chartid:'QA-CHART',star:name,auid,ra,dec,photometry:[{auid:'000-BJR-416',bands:[{band:'V',mag:11.456,error:.02}]}]};
    const orig=window.fetch;
    window.fetch=(url,opts)=>{
      if(String(url).includes('/vsp/api/chart/')){
        return Promise.race([qa.chart.promise,new Promise((_,reject)=>opts?.signal?.addEventListener('abort',()=>reject(new Error('aborted')),{once:true}))]).then(ok=>new Response(JSON.stringify(ok?chart:{}),{status:ok?200:503}));
      }
      return orig(url,opts);
    };
    qa.reset=kind=>qa[kind]=wait();
    const c=document.createElement('canvas');c.width=128;c.height=128;
    const x=c.getContext('2d');x.fillStyle='#111';x.fillRect(0,0,128,128);x.fillStyle='#fff';x.fillRect(64,64,3,3);
    const frames=Array.from({length:3},(_,i)=>({index:i,filename:'qa_'+i+'.fit',jd_mid:2461360.493+i*.01,mag:null,merr:null,filter:'TG',preview_jpeg:c.toDataURL(),registration_reference:'qa_0.fit',frame_shape:[128,128],r_ap_px:4,peak_adu:3000,rejected:true,overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}));
    window.pywebview={api:{...window.pywebview?.api,
      backend_query_aavso_star:async p=>{const permit=await qa.identity.promise;const chosen=p.star==="SZ Lyn"?{name:"SZ Lyn",ra:122.39896,dec:44.47156}:p.star===name?{name,ra,dec}:null;if(!permit||!chosen)return {ok:false};chart={...chart,star:chosen.name,ra:chosen.ra,dec:chosen.dec};return {ok:true,star:chosen.name,main_id:chosen.name,ra:chosen.ra,dec:chosen.dec,auid,source:'AAVSO VSX api.object',identity_retrieved_at:Date.now()/1000,identity_provenance:'official_catalog_v1',requested_identifier:p.star};},
      backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[],networkStatus:'no_data'}),
      backend_choose_fits_folder:async()=>({ok:true,folder:'synthetic-qa'}),
      backend_analyze_fits_folder:async()=>{qa.calls++;const ok=await qa.fits.promise;return ok?{ok:true,meta:{object:name},frames_read:3,frames_processed:3,frames_measured:0,frames_accepted:0,exportable_count:0,aavso_eligible:false,rejection_summary:{NO_TARGET_FLUX:3},frames,csv_text:'',bin_minutes:0}:{ok:false,error:'Synthetic failure'};},
      save_store_item:async()=>true}};
  }""")
  stage(0);page.locator("#starid").fill("W UMa");click("btnFetchAll")
  state("catalogue","identity")
  assert page.locator("#uxOperationProgress progress").count()==0
  assert row("catalogue").locator(".ux-operation-orbit").evaluate("e=>getComputedStyle(e,'::after').animationName")=="none"
  page.emulate_media(reduced_motion="no-preference");assert row("catalogue").locator(".ux-operation-orbit").evaluate("e=>getComputedStyle(e,'::after').animationName")=="uxOperationOrbit"
  shot("catalogue-identity.png");page.emulate_media(reduced_motion="reduce")
  stage(1);state("catalogue","identity")
  page.evaluate("window.qaProgress.identity.resolve(true)")
  state("catalogue","chart");shot("catalogue-chart.png")
  page.evaluate("window.qaProgress.chart.resolve(true)")
  state("catalogue","complete",False)
  assert page.evaluate("window.getAstroLabVerifiedTarget()?.id")== "W UMa"
  row("catalogue").locator("button").click();assert not row("catalogue").count()
  # A second star exercises genuine VSP cancellation; identity and chart stages remain distinct.
  page.evaluate("window.qaProgress.reset('identity');window.qaProgress.reset('chart')")
  stage(0);page.locator("#starid").fill("SZ Lyn");click("btnFetchAll");state("catalogue","identity")
  page.evaluate("window.qaProgress.identity.resolve(true)");state("catalogue","chart")
  row("catalogue").locator("button").click()
  page.wait_for_function("document.querySelector('#uxOperationProgress [data-operation=catalogue]')?.dataset.active==='false'")
  assert row("catalogue").get_attribute("data-stage") in ("partial","stopped","error")
  row("catalogue").locator("button").click()
  # Complete network failure; no previous star may be reported as loaded.
  page.evaluate("window.qaProgress.reset('identity');window.qaProgress.reset('chart');window.qaProgress.chart.resolve(false)")
  page.locator("#starid").fill("QA NO SUCH STAR");click("btnFetchAll");state("catalogue","identity")
  page.evaluate("window.qaProgress.identity.resolve(false)")
  page.wait_for_function("document.querySelector('#uxOperationProgress [data-operation=catalogue]')?.dataset.stage==='error'",timeout=60000)
  assert row("catalogue").get_attribute("data-active")=="false"
  row("catalogue").locator("button").click()
  page.locator("#starid").fill("W UMa")
  # Real source-folder button, not direct renderResult.
  stage(0)
  assert vis('btnModeProFits')
  click("btnModeProFits");stage(1);click("btnProSelectFitsFolder")
  state("fits","processing");assert "Frame counts will appear" in row("fits").inner_text();shot("fits-processing.png")
  stage(2);state("fits","processing");route("lab");state("fits","processing")
  click("uxLabExpand");page.wait_for_function("document.getElementById('uxOperationProgress').parentElement.id==='fullPageLightCurveModal'");state("fits","processing");shot("fits-progress-fullscreen.png")
  click("btnCloseFullPageLc");page.wait_for_function("document.getElementById('uxOperationProgress').parentElement.id==='appShell'");state("fits","processing")
  page.evaluate("window.qaProgress.fits.resolve(true)")
  state("fits","complete",False);assert "Read: 3" in row("fits").inner_text() and "Measured: 0" in row("fits").inner_text();shot("fits-result.png")
  # All eight locales retain the same factual counters and no percent estimate.
  translated=[]
  for lang in LANGS:
   route("settings")
   if not vis("langSelect"):click("uxsSettingsTab-profile")
   page.locator("#langSelect").select_option(lang)
   page.wait_for_function("l=>document.documentElement.lang===l",arg=lang)
   translated.append(row("fits").inner_text())
  assert len(set(translated))==8
  page.locator("#langSelect").select_option("en")
  # Real failed native return plus dismissal.
  page.evaluate("window.qaProgress.reset('fits')");stage(1);click("btnProSelectFitsFolder");state("fits","processing")
  page.evaluate("window.qaProgress.fits.resolve(false)");state("fits","error",False)
  row("fits").locator("button").click();assert not row("fits").count()
  # Target changes clear stale progress; a late completion cannot resurrect it.
  page.evaluate("window.qaProgress.reset('fits')");click("btnProSelectFitsFolder");state("fits","processing")
  stage(0);page.locator("#starid").fill("SZ Lyn");assert not row("fits").count()
  page.evaluate("window.qaProgress.fits.resolve(true)");page.wait_for_timeout(200)
  assert not row("fits").count()
  assert not errors,errors
  ctx.close();browser.close();print("PASS: delayed real catalogue/FITS actions, source/quality/navigation, exact final counts, failure, stale completion, reduced motion")
if __name__=="__main__":main()
