#!/usr/bin/env python3
"""Actual compact/full charts with mixed magnitude provenance; never submits data."""
import argparse, os
from pathlib import Path
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route
from ux_secondary_navigation import show_settings_control
install_navigation()
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--screenshots",type=Path);args=p.parse_args()
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.getenv("ASTROLAB_CHROMIUM_EXECUTABLE") or None,args=["--no-sandbox","--disable-dev-shm-usage"])
  ctx=b.new_context(viewport={"width":1600,"height":1000},reduced_motion="reduce")
  ctx.route("https://**/*",lambda r:r.abort());ctx.route("http://**/*",lambda r:r.abort())
  page=ctx.new_page();errs=[];page.on("pageerror",lambda e:errs.append(str(e)));page.set_default_timeout(12000)
  page.goto((ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html").as_uri()+"?lang=en",wait_until="domcontentloaded")
  page.wait_for_function("!!window.AstroLabMagnitudeScale && !!window.AstroLabUXShell")
  def click(id):page.locator("#"+id).click()
  if page.locator("#btnCloseSplash").is_visible():click("btnCloseSplash")
  if page.locator("#uxgTourSkip").is_visible():click("uxgTourSkip")
  assert page.locator("#uxNav-fits").is_visible()
  click("uxNav-fits")
  assert page.locator("#uxFitsActivate").count()==0
  page.evaluate(r"""()=>{
    const $=id=>document.getElementById(id);
    const c=document.createElement('canvas');c.width=128;c.height=128;
    const frames=Array.from({length:8},(_,i)=>({filename:'q'+i+'.fit',jd_mid:2461359.1+i*.012,mag:-.925+.08*Math.sin(i),merr:.02,filter:'TG',rejected:false,preview_jpeg:c.toDataURL(),frame_shape:[128,128]}));
    const header='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
    const rows=frames.map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag,.02,100,100,'20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid,'TG','DIF','NO','NO'].join(','));
    const pt=(jd,mag,band,mtype,star='W UMa')=>({star,jd,mag,band,mtype,merr:.03,time_scale:'JD_UTC',source:'fixture',obscode:'TEST'});
    const archive=[pt(2461358.1,7.8,'TG','STD'),pt(2461358.2,7.9,'TG','STD'),pt(2461358.3,8.1,'B','STD'),pt(2461358.4,-.8,'TG','DIF'),pt(2461358.5,-.9,'TG','DIF'),pt(2461358.6,4.2,'TG','UNKNOWN'),pt(2461358.7,99,'TG','STD','SZ Lyn')];
    const other=[pt(2461357.1,7.9,'TG','STD'),pt(2461357.2,8.1,'TG','STD'),pt(2461357.3,8.0,'TG','STD'),pt(2461357.4,8.3,'B','STD'),pt(2461357.5,-.7,'TG','DIF'),pt(2461357.6,5.2,'TG','UNKNOWN')].map(p=>({...p,source:'AAVSO_AID_DELIM',obscode:'OTHER'}));
    const limit={...pt(2461357.7,12.4,'TG','STD'),source:'AAVSO_AID_DELIM',obscode:'OTHER',merr:null,upper_limit:true,fainterThan:true};
    window.qaScale={archive,other,limit};
    window.pywebview={api:{...window.pywebview?.api,backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:true,otherObserversPoints:other,userAavsoPoints:[],otherObserversUpperLimits:[limit],userAavsoUpperLimits:[],networkStatus:'ok'}),save_store_item:async()=>true}};
    $('starid').value='W UMa';$('obscode').value='TEST';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true});
    const result={ok:true,meta:{object:'W UMa'},frames_read:8,frames_measured:8,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:header+'\n'+rows.join('\n')+'\n',bin_minutes:0,uncalibrated_differential:true};
    window.AstroLabProFits.renderResult(result);window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:archive});window._STATE_CURVES.aavsoLoadedForStar='';
    window.renderUserOnlyLightCurveCard();window.renderAavsoAndContributionWidget('W UMa',true);
  }""")
  # Actual chart source, provenance intact. No foreign-star archive record is visible.
  page.wait_for_function("window._lastAavsoWidgetScreenPts?.length===8 && window._lastLightCurveScreenPts?.length===10")
  def points(kind,scope,n,limits=0):
   key={"own":"_lastLightCurveScreenPts","combined":"_lastAavsoWidgetScreenPts","full":"_lastFullPageScreenPts"}[scope]
   page.wait_for_function("a=>{const p=window[a[0]]||[];return p.filter(x=>!x.upper_limit).length===a[2]&&p.filter(x=>x.upper_limit).length===a[3]&&p.filter(x=>!x.upper_limit).every(x=>x.seriesKey?.split('|')[1]===a[1])}",arg=[key,kind,n,limits])
   return page.evaluate("k=>window[k].map(p=>({mag:p.mag,jd:p.jd,band:p.band,series:p.seriesKey,limit:p.upper_limit||false}))",key)
  def shot(name):
   if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(args.screenshots/name),animations="disabled")
  def choose(id,kind):page.locator("#"+id).select_option(kind)
  # Synthetic relative FITS quality triggers the real calibration/altitude
  # notice. Acknowledge it using its own button; never override the guard.
  def acknowledge_notices():
   for _ in range(6):
    top=page.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal'],['criticalMismatchModal','btnCritModalClose']].filter(([id])=>{const e=document.getElementById(id);return e&&e.getClientRects().length&&(e.classList.contains('open')||id==='criticalMismatchModal'&&e.getAttribute('aria-hidden')==='false')}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
    if not top:break
    click(top[1]);page.locator("#"+top[0]).wait_for(state="hidden")
  acknowledge_notices()
  click("uxNav-lab")
  assert page.locator("#lcMagnitudeScaleCombined").count()==0
  assert page.locator("#lcMagnitudeScaleOwn").input_value()=="DIF"
  assert all(p["mag"]>0 for p in points("STD","combined",7,1)), "compact AAVSO must show only STD"
  assert page.locator("[data-other-magnitude-lab]").is_visible()
  points("DIF","own",10)
  shot("differential-mini.png")
  raw=page.evaluate("JSON.stringify({current:window.parseCurrentCsvPoints(),archive:window.getPastConvertedPointsExcludingCurrent('W UMa',[]),others:window._STATE_CURVES.aavsoOtherPoints})")
  points("STD","combined",7,1)
  assert all(p["mag"]>0 for p in points("STD","combined",7,1))
  assert page.locator("#lcMagnitudeScaleOwn").input_value()=="DIF","own mode must keep its independent choice"
  page.locator("[data-other-magnitude-lab]").click();page.locator("#fullPageLightCurveModal").wait_for(state="visible")
  assert page.locator("#fpMagnitudeScaleSelect").input_value()=="DIF"
  choose("fpMagnitudeScaleSelect","STD");points("STD","full",5,1) if page.locator("#fpBandFilterSelect").input_value()=="TG" else None
  choose("fpBandFilterSelect","TG");points("STD","full",5,1)
  shot("absolute-full.png")
  # Full page band filtering is still exact and one scale is shown.
  choose("fpBandFilterSelect","B");points("STD","full",2)
  choose("fpMagnitudeScaleSelect","UNKNOWN");points("UNKNOWN","full",0)
  assert page.locator("#lcMagnitudeScaleCombined").count()==0;points("STD","combined",7,1)
  choose("fpBandFilterSelect","TG");points("UNKNOWN","full",2)
  assert "Unknown" in page.locator("#fpMagnitudeScaleSelect").locator("option:checked").inner_text()
  assert page.locator("#fpMagnitudeScaleSelect").locator("xpath=../..").locator("small").is_visible()
  click("btnRunLightCurveAnalysis")
  page.wait_for_function("window._lastLcAnalysisAudit?.res?.selection?.magnitudeScale==='UNKNOWN'")
  audit=page.evaluate("window._lastLcAnalysisAudit.res.selection");assert audit["rawCount"]==2 and audit["filteredCount"]==2 and audit["hiddenScaleCount"]>0,audit
  choose("fpMagnitudeScaleSelect","DIF");points("DIF","full",11)
  click("btnRunLightCurveAnalysis");page.wait_for_function("window._lastLcAnalysisAudit?.res?.selection?.magnitudeScale==='DIF'")
  audit=page.evaluate("window._lastLcAnalysisAudit.res.selection");assert audit["rawCount"]==11 and audit["filteredCount"]==11 and audit["hiddenScaleCount"]>0,audit
  shot("differential-full.png")
  click("btnCloseFullPageLc")
  assert page.locator("#lcMagnitudeScaleCombined").count()==0;points("STD","combined",7,1)
  # Layers disabled independently, same scale, no hidden points in statistics.
  page.locator("#chkAavsoWidgetOthers").uncheck();points("STD","combined",3)
  page.locator("#chkAavsoWidgetUser").uncheck();page.wait_for_function("window._lastAavsoWidgetScreenPts?.length===0")
  assert not page.locator("[data-other-magnitude-lab]").is_visible()
  page.locator("#chkAavsoWidgetOthers").check();points("STD","combined",4,1)
  page.locator("#chkAavsoWidgetUser").check();points("STD","combined",7,1)
  assert page.evaluate("JSON.stringify({current:window.parseCurrentCsvPoints(),archive:window.getPastConvertedPointsExcludingCurrent('W UMa',[]),others:window._STATE_CURVES.aavsoOtherPoints})")==raw,"display selector altered underlying points"
  # A relative-only result never borrows a standard axis and still has a route to the Lab.
  page.locator("#chkAavsoWidgetOthers").uncheck();page.evaluate("window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:window.qaScale.archive.filter(p=>p.mtype!=='STD')});window.renderAavsoAndContributionWidget('W UMa',false)");page.wait_for_function("window._lastAavsoWidgetScreenPts?.length===0");assert page.locator("[data-other-magnitude-lab]").is_visible();page.locator("[data-other-magnitude-lab]").click();page.locator("#fullPageLightCurveModal").wait_for(state="visible");choose("fpMagnitudeScaleSelect","DIF");points("DIF","full",10);click("btnCloseFullPageLc")
  # Locale changes can legitimately re-run the altitude/calibration guard
  # for an active relative FITS session. Test translation rendering on a
  # second clean session with archive-only inputs instead of suppressing it.
  assert not errs,errs
  locale_ctx=b.new_context(viewport={"width":1600,"height":1000},reduced_motion="reduce")
  locale_ctx.route("https://**/*",lambda r:r.abort());locale_ctx.route("http://**/*",lambda r:r.abort())
  local=locale_ctx.new_page();local_errors=[];local.on("pageerror",lambda e:local_errors.append(str(e)));local.set_default_timeout(12000)
  local.goto((ROOT/"Source_and_Build/pwa_mobile_and_electron/index.html").as_uri()+"?lang=en",wait_until="domcontentloaded")
  local.wait_for_function("!!window.AstroLabMagnitudeScale && !!window.AstroLabUXShell")
  if local.locator("#btnCloseSplash").is_visible():local.locator("#btnCloseSplash").click()
  if local.locator("#uxgTourSkip").is_visible():local.locator("#uxgTourSkip").click()
  local.evaluate(r"""()=>{
    document.getElementById('starid').value='W UMa';
    const rows=['STD','DIF','UNKNOWN'].map((mtype,i)=>({star:'W UMa',jd:2461358+i*.1,mag:[7.8,-.4,5.2][i],band:'TG',mtype,merr:.03,time_scale:'JD_UTC',source:'fixture',obscode:'TEST'}));
    window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:rows});
    window.renderUserOnlyLightCurveCard();
  }""")
  local.wait_for_function("document.getElementById('lcMagnitudeScaleOwn')?.options.length===3")
  names=[]
  for lang in ("en","ru","es","de","fr","zh","cs","ber"):
   real_route(local,"settings");show_settings_control(local,"langSelect");local.locator("#langSelect").select_option(lang);local.wait_for_function("l=>document.documentElement.lang===l",arg=lang)
   real_route(local,"lab")
   options=local.locator("#lcMagnitudeScaleOwn option").all_text_contents()
   assert len(options)==3 and all(x.strip() for x in options),(lang,options)
   assert "Δm" in options[1] and "STD" in options[0],(lang,options)
   names.append(tuple(options))
   # In all locales, the compact graph has no scale selector; a notice is shown only when non-STD data exist.
   local.evaluate("window._STATE_CURVES.aavsoHasEnoughData=false;window._STATE_CURVES.aavsoOtherPoints=[];window._STATE_CURVES.aavsoLoadedForStar='';window.renderAavsoAndContributionWidget('W UMa',false)")
   local.wait_for_function("document.querySelector('[data-other-magnitude-lab]')?.getClientRects().length>0")
   assert local.locator('#lcMagnitudeScaleCombined').count()==0
   assert local.locator('[data-other-magnitude-lab]').inner_text().strip()
  assert len(set(names))==8,names
  local.evaluate("window.applyAstroLabJournalDb({version:'1.1.1 beta',sessions:[],points:[{star:'W UMa',jd:2461358,mag:7.8,band:'TG',mtype:'STD',merr:.03,time_scale:'JD_UTC',source:'fixture',obscode:'TEST'}]});window.renderAavsoAndContributionWidget('W UMa',false)")
  local.wait_for_function("window._lastAavsoWidgetScreenPts?.length===1 && !document.querySelector('[data-other-magnitude-lab]')?.getClientRects().length")
  assert local.locator('#lcMagnitudeScaleCombined').count()==0
  assert not local_errors,local_errors
  locale_ctx.close()
  print("MAGNITUDE_SCALE_UI_PASS: compact AAVSO STD only; Lab STD/DIF/UNKNOWN; own/current/archive/other; TG/B/limits, visible analysis, raw data unchanged, relative-only Lab access")
  ctx.close();b.close()
if __name__=="__main__":main()
