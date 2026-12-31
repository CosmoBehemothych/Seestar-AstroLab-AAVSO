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
    const qa=window.qaProgress={identity:wait(),chart:wait(),fits:wait(),calls:0,requestId:null,telemetry:null,folder:'synthetic-qa',picker:null,pickerCalls:0,csvPicker:null,csvCalls:0};
    const name="W UMa",ra=145.939,dec=55.953,auid='000-AAA-001';
    let chart={chartid:'QA-CHART',star:name,auid,ra,dec,photometry:[{auid:'000-BJR-416',bands:[{band:'V',mag:11.456,error:.02}]}]};
    const orig=window.fetch;
    window.fetch=(url,opts)=>{
      if(String(url).includes('/vsp/api/chart/')){
        return Promise.race([qa.chart.promise,new Promise((_,reject)=>opts?.signal?.addEventListener('abort',()=>reject(new Error('aborted')),{once:true}))]).then(ok=>new Response(JSON.stringify(ok?chart:{}),{status:ok?200:503}));
      }
      return orig(url,opts);
    };
    qa.reset=kind=>{qa[kind]=wait();if(kind==='fits'){qa.telemetry=null;qa.requestId=null;}};
    const c=document.createElement('canvas');c.width=128;c.height=128;
    const x=c.getContext('2d');x.fillStyle='#111';x.fillRect(0,0,128,128);x.fillStyle='#fff';x.fillRect(64,64,3,3);
    const frames=Array.from({length:3},(_,i)=>({index:i,filename:'qa_'+i+'.fit',jd_mid:2461360.493+i*.01,mag:null,merr:null,filter:'TG',preview_jpeg:c.toDataURL(),registration_reference:'qa_0.fit',frame_shape:[128,128],r_ap_px:4,peak_adu:3000,rejected:true,overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}}));
    window.pywebview={api:{...window.pywebview?.api,
      backend_query_aavso_star:async p=>{const permit=await qa.identity.promise;const chosen=p.star==="SZ Lyn"?{name:"SZ Lyn",ra:122.39896,dec:44.47156}:p.star===name?{name,ra,dec}:null;if(!permit||!chosen)return {ok:false};chart={...chart,star:chosen.name,ra:chosen.ra,dec:chosen.dec};return {ok:true,star:chosen.name,main_id:chosen.name,ra:chosen.ra,dec:chosen.dec,auid,source:'AAVSO VSX api.object',identity_retrieved_at:Date.now()/1000,identity_provenance:'official_catalog_v1',requested_identifier:p.star};},
      backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[],networkStatus:'no_data'}),
      backend_choose_fits_folder:async()=>{qa.pickerCalls++;return qa.picker?await qa.picker.promise:{ok:true,folder:qa.folder}},
      backend_choose_csv_folder:async()=>{qa.csvCalls++;return qa.csvPicker?await qa.csvPicker.promise:{cancelled:true}},
      backend_fits_progress_status:async id=>({active:qa.requestId===id&&!!qa.telemetry,...(qa.requestId===id&&qa.telemetry?qa.telemetry:{})}),
      backend_analyze_fits_folder:async p=>{qa.calls++;qa.requestId=p.progressRequestId;const ok=await qa.fits.promise;return ok?{ok:true,meta:{object:name},frames_read:3,frames_processed:3,frames_measured:0,frames_accepted:0,exportable_count:0,aavso_eligible:false,rejection_summary:{NO_TARGET_FLUX:3},frames,csv_text:'',bin_minutes:0}:{ok:false,error:'Synthetic failure'};},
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
  click("btnModeProFits");stage(1)
  # A genuinely pending native dialog is not a FITS analysis. Make its long-wait
  # hint observable quickly without changing production timeout or native mock.
  # Park only the 20-second hint callback until the initial picker state has
  # actually been observed. A fixed 350 ms shortcut races on loaded CI workers.
  page.evaluate("""()=>{qaProgress.reset('picker');const real=setTimeout;let scheduled=null;
    window.setTimeout=(fn,ms,...a)=>{if(ms!==20000||scheduled)return real(fn,ms,...a);
      const handle=real(()=>{},60000);scheduled={fn,a,handle};return handle};
    qaProgress.firePickerWait=()=>{if(!scheduled)throw Error('hint not scheduled');
      clearTimeout(scheduled.handle);window.setTimeout=real;scheduled.fn(...scheduled.a);};
  }""")
  click("btnProSelectFitsFolder");state("folder","picker")
  assert page.locator("#btnProSelectFitsFolder").is_disabled() and page.locator("#btnSelectPerFrameFolder").is_disabled()
  assert not row("fits").count() and page.evaluate("qaProgress.pickerCalls")==1
  # Disabled controls cannot open another modal, including a dispatched event.
  page.evaluate("document.getElementById('btnProSelectFitsFolder').dispatchEvent(new MouseEvent('click'))")
  assert page.evaluate("qaProgress.pickerCalls")==1
  page.evaluate("qaProgress.firePickerWait()")
  state("folder","picker_wait")
  assert "Cancel or Esc" in row("folder").inner_text()
  assert page.locator("#btnProSelectFitsFolder").is_disabled()
  for w,h in ((1024,768),(1366,768),(1920,1080),(1500,1000)):
   page.set_viewport_size({"width":w,"height":h})
   page.wait_for_function("w=>innerWidth===w",arg=w)
   assert row("folder").locator(".ux-operation-copy").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
  # Localised pending hints persist through navigation and language changes.
  words=[]
  for lang in LANGS:
   route("settings")
   if not vis("langSelect"):click("uxsSettingsTab-profile")
   page.locator("#langSelect").select_option(lang)
   page.wait_for_function("l=>document.documentElement.lang===l",arg=lang)
   words.append(row("folder").inner_text())
  assert len(set(words))==8
  page.locator("#langSelect").select_option("en")
  # Cancelling releases guard without analyzing a source.
  page.evaluate("qaProgress.picker.resolve({cancelled:true});qaProgress.picker=null")
  page.wait_for_function("!window.AstroLabFolderActivity.active()")
  assert not row("folder").count() and not row("fits").count() and page.evaluate("qaProgress.calls")==0
  stage(0)
  if not page.locator("#accObserverStar").evaluate("e=>e.open"):page.locator("#accObserverStar > summary").click()
  stage(1);assert page.locator("#btnProSelectFitsFolder").is_enabled()
  # A stale picker return after target change never launches photometry.
  page.evaluate("qaProgress.reset('picker')");click("btnProSelectFitsFolder")
  state("folder","picker")
  # Freeze only the existing 460ms legacy automatic accordion-close callback.
  # Actual user navigation to Target must cancel that parked-stage close.
  page.evaluate("""()=>{const prevSet=window.setTimeout,prevClear=window.clearTimeout;
    qaProgress.legacyClose=null;qaProgress.restoreClose=()=>{window.setTimeout=prevSet;window.clearTimeout=prevClear};
    window.setTimeout=(fn,ms,...args)=>{
      if(ms!==460)return prevSet(fn,ms,...args);
      const handle=prevSet(()=>{},60000);
      qaProgress.legacyClose={handle,fn,args,cancelled:false};
      return handle;
    };
    window.clearTimeout=id=>{if(qaProgress.legacyClose?.handle===id)qaProgress.legacyClose.cancelled=true;return prevClear(id)};
    window.smoothToggleAccordion(document.getElementById('accObserverStar'),false);
  }""")
  assert page.locator("#accObserverStar").evaluate("e=>e.classList.contains('accordion-collapsing')")
  stage(0)
  page.evaluate("""()=>{const p=qaProgress.legacyClose;p.cancelledByRoute=p.cancelled;if(!p.cancelled)p.fn(...p.args);window.clearTimeout(p.handle);qaProgress.restoreClose()}""")
  assert page.evaluate("qaProgress.legacyClose.cancelledByRoute") and page.locator("#accObserverStar").evaluate("e=>e.open")
  assert page.locator("#starid").is_visible()
  # A real explicit disclosure click is still respected on the active stage.
  page.locator("#accObserverStar > summary").click()
  assert not page.locator("#accObserverStar").evaluate("e=>e.open")
  page.locator("#accObserverStar > summary").click()
  assert page.locator("#accObserverStar").evaluate("e=>e.open")
  page.locator("#starid").fill("SZ Lyn")
  page.evaluate("qaProgress.picker.resolve({ok:true,folder:'stale-fixture'});qaProgress.picker=null")
  page.wait_for_function("!window.AstroLabFolderActivity.active()")
  assert page.evaluate("qaProgress.calls")==0
  page.locator("#starid").fill("W UMa");stage(1)
  # A subsequent fresh selection again uses the normal path.
  click("btnProSelectFitsFolder")
  state("fits","processing");assert "Waiting for progress data" in row("fits").inner_text();shot("fits-processing.png")
  assert row("fits").locator("progress").get_attribute("value") is None
  assert page.evaluate("qaProgress.requestId.startsWith('fits-')")
  page.evaluate("qaProgress.telemetry={stage:'measure',attempts:1,total:3}")
  state("fits","measure");assert "Frames checked: 1 / 3" in row("fits").inner_text()
  assert "33%" in row("fits").inner_text() and row("fits").locator("progress").evaluate("e=>e.value") == 1/3
  stage(2);state("fits","measure");route("lab");state("fits","measure")
  click("uxLabExpand");page.wait_for_function("document.getElementById('uxOperationProgress').parentElement.id==='fullPageLightCurveModal'");state("fits","measure");shot("fits-progress-fullscreen.png")
  click("btnCloseFullPageLc");page.wait_for_function("document.getElementById('uxOperationProgress').parentElement.id==='appShell'");state("fits","measure")
  page.evaluate("qaProgress.telemetry={stage:'finalize',attempts:3,total:3}")
  state("fits","finalize");assert "100%" not in row("fits").inner_text()
  assert row("fits").locator("progress").get_attribute("value") is None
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
  # Ordinary picker returning an UNC token still gets a fresh scoped ID.
  first_id=page.evaluate("qaProgress.requestId")
  page.evaluate("qaProgress.reset('fits');qaProgress.folder='seestar-smb:qa-token'");stage(1);click("btnProSelectFitsFolder");state("fits","processing")
  assert page.evaluate("qaProgress.requestId")!=first_id
  page.evaluate("qaProgress.telemetry={stage:'scan'}");state("fits","scan")
  page.evaluate("qaProgress.telemetry={stage:'copy',bytesCopied:512,bytesTotal:1024,filesCopied:0,filesTotal:1}")
  state("fits","copy");assert "50%" in row("fits").inner_text()
  page.evaluate("qaProgress.fits.resolve(true)");state("fits","complete",False)
  # Reanalysis of the same selected source obtains a distinct request ID.
  first_id=page.evaluate("qaProgress.requestId")
  page.evaluate("qaProgress.reset('fits')");stage(1)
  if not vis("btnProReanalyzeFits"):stage(2)
  click("btnProReanalyzeFits");state("fits","processing")
  calls=page.evaluate("qaProgress.calls")
  page.evaluate("document.getElementById('btnProReanalyzeFits').dispatchEvent(new MouseEvent('click'))")
  assert page.evaluate("qaProgress.calls")==calls
  assert page.evaluate("qaProgress.requestId")!=first_id
  page.evaluate("qaProgress.telemetry={stage:'measure',attempts:2,total:3}");state("fits","measure")
  assert "66%" in row("fits").inner_text()
  # Real failed native return plus dismissal.
  page.evaluate("window.qaProgress.fits.resolve(false)");state("fits","error",False)
  row("fits").locator("button").click();assert not row("fits").count()
  # Target changes clear stale progress; a late completion cannot resurrect it.
  page.evaluate("window.qaProgress.reset('fits')");click("btnProSelectFitsFolder");state("fits","processing")
  stage(0);page.locator("#starid").fill("SZ Lyn");assert not row("fits").count()
  page.evaluate("window.qaProgress.fits.resolve(true)");page.wait_for_timeout(200)
  assert not row("fits").count()
  stage(0);click("btnModeExportAavso");stage(1)
  page.evaluate("qaProgress.reset('csvPicker')")
  click("btnSelectPerFrameFolder");state("folder","csvsource")
  assert page.locator("#btnProSelectFitsFolder").is_disabled() and page.locator("#btnSelectPerFrameFolder").is_disabled()
  assert page.evaluate("qaProgress.csvCalls")==1
  page.evaluate("qaProgress.csvPicker.resolve({cancelled:true});qaProgress.csvPicker=null")
  page.wait_for_function("!window.AstroLabFolderActivity.active()")
  assert page.locator("#btnSelectPerFrameFolder").is_enabled() and not row("folder").count()
  assert not errors,errors
  ctx.close();browser.close();print("PASS: delayed real catalogue/FITS actions, source/quality/navigation, exact final counts, failure, stale completion, reduced motion")
if __name__=="__main__":main()
