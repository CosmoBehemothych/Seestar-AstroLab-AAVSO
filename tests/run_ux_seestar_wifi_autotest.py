#!/usr/bin/env python3
"""Actual AstroLab UX approved inline Wi-Fi source with mock native transports.
Requires a real Playwright Chromium; no SMB, credentials or AAVSO submission.
"""
import argparse, os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
LANGS=("en","ru","es","de","fr","zh","cs","ber")
def one_row(x,y,viewport_width):
 # Local and Wi-Fi controls may have different natural heights. A single
 # grid row permits the shorter box to sit anywhere inside the taller one.
 if not x or not y or min(x["width"],y["width"],x["height"],y["height"])<=0:return False
 top=max(x["y"],y["y"]);bottom=min(x["y"]+x["height"],y["y"]+y["height"])
 gap=y["x"]-x["x"]-x["width"]
 return (bottom-top>=min(x["height"],y["height"])-2
         and x["width"]>y["width"] and abs(gap-8)<=2
         and x["x"]>=-1 and y["x"]+y["width"]<=viewport_width+1)
def check_geometry_predicate():
 x={"x":303.3125,"y":432,"width":674.28125,"height":50}
 y={"x":985.59375,"y":440,"width":321.078125,"height":42}
 assert one_row(x,y,1366) # Actual Windows failure: same grid row, different heights.
 assert one_row(x,{**y,"y":432},1366) # Top aligned.
 assert one_row(x,{**y,"y":436},1366) # Centre aligned.
 assert not one_row(x,{**y,"y":492},1366) # Stacked.
 assert not one_row(x,{**y,"x":950},1366) # Horizontal overlap.
 assert not one_row(x,{**y,"width":700},2000) # Primary must remain wider.
 assert not one_row(x,{**y,"y":449},1366) # Trailing vertical misalignment.
 assert not one_row(x,{**y,"x":1200},1366) # Viewport overflow.
 # Actual 30 Dec Windows trace: primary measured at the preceding 1024px
 # viewport, Wi-Fi measured at 1366px. Never accept this mixed snapshot.
 assert not one_row({"x":303.3125,"y":455.390625,"width":442.59375,"height":50},
                    {"x":985.59375,"y":441,"width":321.078125,"height":42},1366)
def main():
 check_geometry_predicate()
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--screenshots",type=Path);p.add_argument("--ui-root",type=Path,default=ROOT/"Source_and_Build/pwa_mobile_and_electron");p.add_argument("--cpu-throttle",type=float,default=1);p.add_argument("--device-scale-factor",type=float,default=1);args=p.parse_args()
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE") or None,args=["--no-sandbox","--disable-dev-shm-usage"])
  ctx=browser.new_context(viewport={"width":1366,"height":768},reduced_motion="reduce",offline=True,service_workers="block",device_scale_factor=args.device_scale_factor)
  ctx.add_init_script(r"""(()=>{
    const qa=window.qaWifi={saved:'',saves:[],checks:[],calls:[],active:false,telemetry:{stage:'scan'},requestId:null,resolve:null,fitResolve:null,probe:null,mode:'wait'};
    const wait=()=>new Promise(r=>qa.resolve=r);
    window.pywebview={api:{
      save_store_item:async()=>true,
      backend_get_seestar_ip:async()=>({ok:true,ip:qa.saved,configured:!!qa.saved}),
      backend_save_seestar_ip:async ip=>{qa.saves.push(ip);qa.saved=ip;return {ok:true,configured:!!ip}},
      backend_check_seestar_availability:()=>{qa.checks.push(qa.saved);return new Promise(r=>qa.probe=x=>{qa.probe=null;r(x)})},
      backend_choose_csv_folder:async(...a)=>{qa.calls.push(['csv',...a]);if(!a.length)return {ok:false,cancelled:true};qa.requestId=a[1];if(qa.mode==='summary')return {ok:true,networkSource:true,files:[{name:'bad-summary.csv',text:'a,b\n1,2'}],ignoredNonCsvCount:2};return wait();},
      backend_choose_fits_folder:async(...a)=>{qa.calls.push(['fits-pick',...a]);return {ok:true,folder:'seestar-smb:qa-token',networkSource:true}},
      backend_analyze_fits_folder:async p=>{qa.calls.push(['fits-analyze',p]);qa.requestId=p.seestarRequestId;qa.active=true;return new Promise(r=>qa.fitResolve=r)},
      backend_seestar_transfer_status:async id=>({active:qa.active&&id===qa.requestId,...(qa.active&&id===qa.requestId?qa.telemetry:{})}),
      backend_fits_progress_status:async id=>({active:qa.active&&id===qa.requestId,...(qa.active&&id===qa.requestId?qa.telemetry:{})}),
      backend_cancel_seestar_transfer:async id=>{if(id!==qa.requestId)return {ok:false};qa.calls.push(['cancel',id]);qa.active=false;const result={ok:false,cancelled:true,errorCode:'SEESTAR_CANCELLED',error:'SEESTAR_CANCELLED'};(qa.fitResolve||qa.resolve)?.(result);qa.fitResolve=null;qa.resolve=null;return {ok:true}},
      backend_release_seestar_source:async token=>{qa.calls.push(['release',token]);return {ok:true}}
    }};
  })()""")
  page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  if args.cpu_throttle>1:
   ctx.new_cdp_session(page).send("Emulation.setCPUThrottlingRate",{"rate":args.cpu_throttle})
  page.set_default_timeout(12000);page.goto((args.ui_root.resolve()/"index.html").as_uri()+"?lang=en",wait_until="domcontentloaded",timeout=60000)
  page.wait_for_function("!!window.AstroLabUXShell && !!window.AstroLabUXSession && !!window.AstroLabSeestarWifi")
  def vis(id):return page.locator("#"+id).is_visible() and page.locator("#"+id).evaluate("e=>!e.closest('[inert]')")
  def click(id):page.locator("#"+id).click()
  if vis("btnCloseSplash"):click("btnCloseSplash")
  if vis("uxgTourSkip"):click("uxgTourSkip")
  def route(name):
   if page.evaluate("window.AstroLabUXShell.currentRoute")!=name:
    click("uxNav-"+name);page.wait_for_function("r=>window.AstroLabUXShell.currentRoute===r",arg=name)
  def step(n):
   route("session");click("uxStep-"+str(n));page.wait_for_function("n=>window.AstroLabUXSession.currentStep===n",arg=n)
  def settings():
   route("settings")
   if not vis("uxSeestarWifiIp"):click("uxsSettingsTab-profile")
   page.locator("#uxSeestarWifiIp").wait_for()
  def state(kind,value):
   id="uxSeestarWifi"+("Fits" if kind=="fits" else "Csv")
   page.wait_for_function("a=>document.getElementById(a[0])?.dataset.state===a[1]",arg=[id,value])
   return page.locator("#"+id)
  def check_count(n):page.wait_for_function("n=>qaWifi.checks.length>=n",arg=n)
  def available(token):
   page.evaluate("t=>qaWifi.probe({ok:true,available:true,configured:true,token:t})",token)
  def shot(name):
   if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(args.screenshots/name),animations="disabled")
  def same_row(a,b):
   # set_viewport_size can return before the browser has finished resizing.
   # Two separate bounding_box() calls can observe different viewport sizes.
   # Keep the geometry assertion strict, but use one synchronous DOM layout
   # snapshot after the requested resize has been painted.
   w,h=page.viewport_size["width"],page.viewport_size["height"]
   page.wait_for_function("v=>innerWidth===v[0]&&innerHeight===v[1]",arg=[w,h])
   geometry=page.evaluate("""async ids=>{
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    const a=document.getElementById(ids[0]),b=document.getElementById(ids[1]);
    const box=e=>{if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}};
    return {viewport:[innerWidth,innerHeight],sameGrid:!!a&&!!b&&a.parentElement===b.parentElement&&getComputedStyle(a.parentElement).display==='grid',left:box(a),right:box(b)};
   }""", [a,b])
   assert geometry["viewport"]==[w,h] and geometry["sameGrid"],geometry
   assert one_row(geometry["left"],geometry["right"],w),geometry
   print("WIFI_ROW_PASS",a,b,w,h,geometry,flush=True)
  # The local path remains primary; no probe until explicit save.
  step(1);wifi=state("csv","unset");assert wifi.is_disabled() and vis("btnSelectPerFrameFolder")
  same_row("btnSelectPerFrameFolder","uxSeestarWifiCsv")
  assert page.evaluate("qaWifi.checks.length")==0
  click("btnSelectPerFrameFolder");page.wait_for_function("qaWifi.calls.some(a=>a.length===1&&a[0]==='csv')")
  settings();page.locator("#uxSeestarWifiIp").fill("192.168.1.50")
  step(1);assert state("csv","unset").is_disabled();assert page.evaluate("qaWifi.saves.length===0&&qaWifi.checks.length===0")
  settings();assert page.locator("#uxSeestarWifiIp").input_value()==""
  page.locator("#uxSeestarWifiIp").fill("192.168.1.50");click("uxSeestarWifiSave")
  page.wait_for_function("qaWifi.saves.length===1");shot("wifi-settings-en.png")
  step(1);check_count(1);assert state("csv","checking").is_disabled()
  page.evaluate("qaWifi.probe({ok:false,configured:true,available:false,errorCode:'SEESTAR_UNAVAILABLE'})")
  assert state("csv","unavailable").is_disabled()
  step(0);step(1);check_count(2);assert state("csv","checking").is_disabled()
  available("verified-check");assert state("csv","available").is_enabled()
  assert page.locator("#uxSeestarWifiCsv").get_attribute("title").endswith("Finish recording before importing.")
  assert r"\\192.168.1.50\EMMC Images\MyWorks" in page.locator("#uxSeestarWifiCsv").get_attribute("title")
  assert page.locator("#uxSeestarWifiDialog").count()==0
  for i,(w,h) in enumerate(((1024,768),(1366,768),(1920,1080),(1024,768),(1920,1080),(1366,768))):
   page.set_viewport_size({"width":w,"height":h});same_row("btnSelectPerFrameFolder","uxSeestarWifiCsv");shot(f"wifi-active-en-{w}.png" if i<3 else f"wifi-resize-repeat-{i}-{w}.png")
  # Actual source action calls native directly with fresh availability token, not raw IP.
  click("uxSeestarWifiCsv");page.wait_for_function("qaWifi.calls.some(a=>a[0]==='csv'&&a[1]==='verified-check')")
  assert state("csv","picker").is_disabled()
  page.evaluate("qaWifi.previousRequest=qaWifi.requestId;qaWifi.requestId='unrelated';qaWifi.active=true")
  page.wait_for_timeout(450);assert page.locator("#uxSeestarWifiCsv").is_disabled()
  page.evaluate("qaWifi.requestId=qaWifi.previousRequest");assert state("csv","cancel").is_enabled()
  assert "Scanning files" in page.locator("#uxSeestarWifiCsv").inner_text()
  page.evaluate("qaWifi.telemetry={stage:'copy',bytesCopied:1024,bytesTotal:4096,filesCopied:1,filesTotal:4}")
  page.wait_for_function("document.getElementById('uxSeestarWifiCsv').innerText.includes('25%')")
  assert page.locator("#uxSeestarWifiCsv progress").evaluate("e=>e.value") == .25
  click("uxSeestarWifiCsv");assert state("csv","error").is_disabled()
  assert page.evaluate("qaWifi.calls.some(a=>a[0]==='cancel'&&a[1]===qaWifi.requestId)")
  # Recheck then native read of invalid summary still hits existing scientific block.
  step(0);step(1);check_count(3);available("verified-check-2");state("csv","available")
  page.evaluate("qaWifi.mode='summary'");click("uxSeestarWifiCsv")
  page.wait_for_function("qaWifi.calls.some(a=>a[0]==='csv'&&a[1]==='verified-check-2')")
  assert page.locator("#btnConvert").is_disabled()
  # Settings remain translated and persistent; no connection claim before a check.
  labels=[]
  settings()
  page.evaluate("qaWifi.probe?.({ok:false,available:false,errorCode:'SEESTAR_STALE'})")
  page.wait_for_timeout(100)
  for lang in LANGS:
   if not vis("langSelect"):click("uxsSettingsTab-profile")
   page.locator("#langSelect").select_option(lang);page.wait_for_function("l=>document.documentElement.lang===l",arg=lang)
   labels.append(page.locator("#uxSeestarWifiSave").inner_text())
  assert len(set(labels))==8
  page.locator("#langSelect").select_option("ru");shot("wifi-settings-ru.png")
  page.locator("#langSelect").select_option("en")
  step(0)
  # Re-entering Session from Settings can briefly restore its previous step 2
  # before the explicit step-1 click. Native probes always return (bounded),
  # but our controlled mock waits for a response. Complete any now-stale
  # probe before opening the FITS path; its success must not activate Wi-Fi.
  page.evaluate("qaWifi.probe?.({ok:true,available:true,configured:true,token:'stale-route-probe'})")
  page.wait_for_function("qaWifi.probe===null")
  assert not vis("uxSeestarWifiCsv") and page.locator("#uxSeestarWifiCsv").is_disabled()
  before=page.evaluate("qaWifi.checks.length")
  assert vis("btnModeProFits") and page.locator("#uxgPro,#uxgBasic,#uxgMode").count()==0
  click("btnModeProFits");step(1);check_count(before+1)
  page.wait_for_function("typeof qaWifi.probe==='function' && qaWifi.checks.at(-1)==='192.168.1.50'")
  assert state("fits","checking").is_disabled()
  available("verified-check-fits")
  assert state("fits","available").is_enabled() and not vis("uxSeestarWifiCsv")
  for w,h in ((1024,768),(1366,768),(1920,1080),(1366,768)):
   page.set_viewport_size({"width":w,"height":h});same_row("btnProSelectFitsFolder","uxSeestarWifiFits")
  click("uxSeestarWifiFits");page.wait_for_function("qaWifi.calls.some(a=>a[0]==='fits-analyze')")
  assert page.evaluate("qaWifi.calls.find(a=>a[0]==='fits-pick')[1]")=="verified-check-fits"
  assert page.evaluate("qaWifi.calls.find(a=>a[0]==='fits-analyze')[1].folder")=="seestar-smb:qa-token"
  assert page.evaluate("qaWifi.calls.find(a=>a[0]==='fits-analyze')[1].seestarRequestId.startsWith('wifi-')")
  assert page.evaluate("qaWifi.calls.find(a=>a[0]==='fits-analyze')[1].progressRequestId===qaWifi.requestId")
  page.evaluate("qaWifi.telemetry={stage:'copy',bytesCopied:1048576,bytesTotal:4194304,filesCopied:1,filesTotal:4}")
  assert state("fits","cancel").is_enabled()
  page.wait_for_function("document.getElementById('uxSeestarWifiFits').innerText.includes('25%')")
  page.wait_for_function("document.querySelector('#uxOperationProgress [data-operation=fits]')?.innerText.includes('25%')")
  assert page.locator("#uxSeestarWifiFits progress").evaluate("e=>e.value") == .25
  shot("fits-transfer-25.png")
  page.evaluate("qaWifi.telemetry={stage:'verify',bytesCopied:4194304,bytesTotal:4194304,filesCopied:4,filesTotal:4}")
  page.wait_for_function("document.getElementById('uxSeestarWifiFits').innerText.includes('Verifying local copy')")
  assert "100%" not in page.locator("#uxSeestarWifiFits").inner_text()
  assert page.locator("#uxSeestarWifiFits progress").get_attribute("value") is None
  page.evaluate("""()=>{qaWifi.active=false;const canvas=document.createElement('canvas');canvas.width=128;canvas.height=128;
    const frame={index:0,filename:'qa.fit',jd_mid:2461360.493,mag:null,merr:null,filter:'TG',preview_jpeg:canvas.toDataURL(),registration_reference:'qa.fit',frame_shape:[128,128],r_ap_px:4,peak_adu:3000,rejected:true,overlay_stars:[],detected_stars:[],registration:{matrix:[1,0,0,1,0,0]}};
    qaWifi.fitResolve({ok:true,meta:{object:'QA UMi'},frames_read:1,frames_processed:1,frames_measured:0,frames_accepted:0,exportable_count:0,aavso_eligible:false,rejection_summary:{NO_TARGET_FLUX:1},frames:[frame],csv_text:'',bin_minutes:0});qaWifi.fitResolve=null;}""")
  page.wait_for_function("qaWifi.fitResolve===null && document.getElementById('uxSeestarWifiFits')?.dataset.state!=='copy'")
  assert page.locator("#btnProDirectConvertAavso").is_disabled()
  step(2);assert not vis("uxSeestarWifiFits")
  assert not errors,errors
  ctx.close();browser.close()
  print("PASS: actual inline A, saved IP, disabled until native check, atomic single-row repeated 3 widths CSV and FITS, 8 locales, scoped cancel, CSV/FITS and export guard")
if __name__=="__main__":main()
