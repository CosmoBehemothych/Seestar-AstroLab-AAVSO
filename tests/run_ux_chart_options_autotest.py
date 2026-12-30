#!/usr/bin/env python3
"""Shared actual chart layer, zoom, range, axis, math-help and detected-period actions.
Synthetic historical and current observations; no external request or upload."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

def main():
 with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000})
    ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:assert p.locator('#uxNav-fits').is_visible();p.locator('#uxNav-session').click()
    p.locator('#btnModeProFits').click()
    p.evaluate('''async()=>{const jd0=2461360.0,period=.1205;const pts=Array.from({length:90},(_,i)=>{const t=jd0+i*.0072;return {jd:t,mag:9+.4*Math.sin(2*Math.PI*(t-jd0)/period),merr:.012,band:'TG',mtype:'STD',time_scale:'JD_UTC',source:'AAVSO_AID_DELIM',obscode:'OTHER'}});
       const frames=Array.from({length:5},(_,i)=>({filename:'q'+i+'.fit',jd_mid:2461359.1+i*.0072,mag:9.1+.05*i,merr:.02,filter:'TG',rejected:false}));
       const hdr='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
       const rows=frames.map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag,.02,100,100,'20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid,'TG','STD','NO','NO'].join(','));
       const history='#TYPE=EXTENDED\\n#OBSCODE=TEST\\n#DELIM=,\\n#DATE=JD\\n#OBSTYPE=CCD\\nW UMa,2461358.2,9.2,0.03,TG,NO,STD,ENSEMBLE,na,na,na,na,na,na,na\\n';
       const imported=await window.registerSentFileContentToDb(history,'qa-history.csv');if(imported!==1)throw Error('Synthetic local history fixture did not import exactly one observation');window.__chartQA={calls:[],copy:''};const q=window.__chartQA;Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{q.copy=s}}});
       window.pywebview={api:{backend_fetch_aavso_light_curve:async x=>{q.calls.push(x);return {ok:true,hasAavsoData:true,otherObserversPoints:pts,userAavsoPoints:[],networkStatus:'ok'}},save_store_item:async()=>true}};
       document.querySelector('#starid').value='W UMa';document.querySelector('#obscode').value='TEST';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});
       window.AstroLabProFits.renderResult({ok:true,meta:{object:'W UMa'},frames_read:5,frames_measured:5,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:hdr+'\\n'+rows.join('\\n')+'\\n',bin_minutes:0});window._STATE_CURVES.aavsoLoadedForStar='';window.renderUserOnlyLightCurveCard();await window.renderAavsoAndContributionWidget('W UMa',true)}''')
    # The fixture has current, local history and other observers, all synthetic.
    # Synthetic timestamps can create real low-altitude warning; acknowledge it
    # rather than bypassing pointer interception or granting scientific permission.
    for _ in range(3):
        top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
        if not top:break
        p.locator('#'+top[1]).click();p.locator('#'+top[0]).wait_for(state='hidden')
    if ux:p.locator('#uxNav-lab').click()
    p.wait_for_function("window._lastLightCurveScreenPts?.some(x=>x.layer==='history')&&window._lastLightCurveScreenPts?.some(x=>x.layer==='current')")
    p.locator('#chkLayerCurrentSession').uncheck();p.wait_for_function("!window._lastLightCurveScreenPts?.some(x=>x.layer==='current')&&window._lastLightCurveScreenPts?.some(x=>x.layer==='history')")
    p.locator('#chkLayerCurrentSession').check();p.locator('#chkLayerLocalHistory').uncheck();p.wait_for_function("window._lastLightCurveScreenPts?.some(x=>x.layer==='current')&&!window._lastLightCurveScreenPts?.some(x=>x.layer==='history')")
    p.locator('#chkLayerLocalHistory').check()
    p.wait_for_function("window._lastAavsoWidgetScreenPts?.some(x=>String(x.label).startsWith('AAVSO ('))")
    p.locator('#chkAavsoWidgetOthers').uncheck();p.wait_for_function("!window._lastAavsoWidgetScreenPts?.some(x=>String(x.label).startsWith('AAVSO ('))")
    p.locator('#chkAavsoWidgetOthers').check();p.locator('#chkAavsoWidgetUser').uncheck();p.wait_for_function("window._lastAavsoWidgetScreenPts?.length>0&&window._lastAavsoWidgetScreenPts.every(x=>String(x.label).startsWith('AAVSO ('))")
    p.locator('#chkAavsoWidgetUser').check()
    for canvas,reset in [('lightCurveCanvas','btnResetZoomUserLc'),('dssFallbackCanvas','btnResetZoomAavsoLc')]:
        p.locator('#'+canvas).hover();p.mouse.wheel(0,-120);p.wait_for_function('(c)=>window._CHART_ZOOM_STATE[c].scale>1',arg=canvas)
        p.locator('#'+reset).click();assert p.evaluate('(c)=>window._CHART_ZOOM_STATE[c].scale===1&&window._CHART_ZOOM_STATE[c].offsetX===0',canvas)
    # Actual combined modal and graph options; chart dimensions and pixels, not just selections.
    if ux:p.locator('#uxLabExpand').click()
    else:p.locator('#btnLabCtaPillMiniChart').click()
    p.locator('#fullPageLightCurveModal').wait_for(state='visible');p.wait_for_function('window._lastFullPageScreenPts?.length>10')
    p.locator('#fpDaysBackSelect').select_option('90');p.wait_for_function("window.__chartQA.calls.some(x=>x.daysBack===90)")
    canvas=p.locator('#fullPageLightCurveCanvas');before=canvas.evaluate('e=>e.toDataURL()');p.locator('#fpXAxisUnitSelect').select_option('jd');p.wait_for_function('(old)=>document.querySelector("#fullPageLightCurveCanvas").toDataURL()!==old',arg=before)
    w=canvas.evaluate('e=>e.width');p.locator('#fullPageZoomSelect').select_option('2');p.wait_for_function('(w)=>document.querySelector("#fullPageLightCurveCanvas").width>w',arg=w)
    p.locator('#fullPageHeightSelect').select_option('1200');p.wait_for_function('document.querySelector("#fullPageLightCurveCanvas").getBoundingClientRect().height>=1100')
    p.locator('#fullPageZoomSelect').select_option('1');p.locator('#fullPageHeightSelect').select_option('auto')
    p.locator('#fpBandFilterSelect').select_option('TG');p.locator('#chkFpSigmaClip').uncheck();p.locator('#btnRunLightCurveAnalysis').click()
    p.locator('#btnOpenMathAuditInline').wait_for(state='visible');p.locator('#btnOpenMathAuditInline').click();p.locator('#lcMathAuditModal').wait_for(state='visible');p.locator('#btnCopyMathAuditProtocol').click();p.wait_for_function('window.__chartQA.copy.length>30');p.locator('#btnAckLcMathAuditModal').click();p.locator('#lcMathAuditModal').wait_for(state='hidden')
    p.locator('#btnOpenMathAuditInline').click();p.locator('#lcMathAuditModal').wait_for(state='visible');p.locator('#btnCloseLcMathAuditModal').click();p.locator('#lcMathAuditModal').wait_for(state='hidden')
    p.locator('#btnCloseLcAnalysisPanel').click();assert not p.locator('#lcAnalysisResultPanel').is_visible()
    # Independent pure 0.1205-day AID fixture on another target. Do not assume
    # display-only checkboxes filter scientific analysis; current dataset is
    # cleared through the original real action and history belongs to W UMa.
    p.locator('#btnCloseFullPageLc').click()
    if ux:p.locator('#uxNav-session').click()
    p.locator('#btnModeExportAavso').click()
    if ux:real_step(p,4)
    if p.locator('#accConvertSection').get_attribute('open') is None:p.locator('#accConvertSection > summary').click()
    p.locator('#btnClearAll').click();p.wait_for_function("!window._STATE_CURVES.star && document.querySelector('#starid').value==='' && window.getAstroLabScientificDatasetState().source==='unknown'")
    # Clear's original handler schedules focus on starid after 120 ms in BOTH layouts.
    # Wait for the real user's expected autofocus before filling, rather than racing
    # Tab against the pending focus callback. No synthetic focus or weakened assertion.
    if ux:real_step(p,0)
    try:p.wait_for_function("document.querySelector('#starid')===document.activeElement")
    except Exception:
        print('CHART_CLEAR_FOCUS_DIAGNOSTIC',p.evaluate("()=>({active:document.activeElement?.id,star:document.querySelector('#starid').value,open:document.querySelector('#accObserverStar').open,route:window.AstroLabUXShell?.currentRoute,dialogs:[...document.querySelectorAll('.ios-modal-backdrop.open')].map(e=>e.id)})"));raise
    p.locator('#starid').fill('SZ Lyn');p.locator('#starid').press('Tab')
    # Let the original star change/reconciliation finish before injecting the isolated AID fixture.
    try:p.wait_for_function("document.querySelector('#starid').value==='SZ Lyn' && document.activeElement!==document.querySelector('#starid')")
    except Exception:
        print('CHART_STAR_COMMIT_DIAGNOSTIC',p.evaluate("()=>({active:document.activeElement?.id,star:document.querySelector('#starid').value,catalog:window.STATE.catalogStarName,route:window.AstroLabUXShell?.currentRoute,dialogs:[...document.querySelectorAll('.ios-modal-backdrop.open')].map(e=>e.id)})"));raise
    p.evaluate("""async()=>{Object.assign(window.STATE,{catalogStarName:'SZ Lyn',catalogRa:122.40188,catalogDec:44.47336,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});window._STATE_CURVES.aavsoLoadedForStar='';await window.renderAavsoAndContributionWidget('SZ Lyn',true)}""")
    p.wait_for_function("window._STATE_CURVES.star==='SZ Lyn' && window._STATE_CURVES.aavsoOtherPoints.length===90 && (window._lastAavsoWidgetScreenPts||[]).length===90")
    if ux:p.locator('#uxNav-lab').click();p.locator('#uxLabExpand').click()
    else:p.locator('#btnLabCtaPillMiniChart').click()
    try:p.locator('#fullPageLightCurveModal').wait_for(state='visible')
    except Exception:
        print('CHART_SECOND_OPEN_DIAGNOSTIC',p.evaluate("()=>({star:document.querySelector('#starid').value,catalog:window.STATE.catalogStarName,loaded:window._STATE_CURVES.aavsoLoadedForStar,points:window._STATE_CURVES.aavsoOtherPoints.length,active:document.activeElement?.id,modal:document.querySelector('#fullPageLightCurveModal').className,opener:document.querySelector('#btnLabCtaPillMiniChart').getClientRects().length,openDialogs:[...document.querySelectorAll('.ios-modal-backdrop.open')].map(e=>e.id)})"));raise
    p.locator('#fpBandFilterSelect').select_option('TG');p.locator('#chkFpSigmaClip').uncheck();p.locator('#btnRunLightCurveAnalysis').click()
    p.locator('#btnApplyDetectedPhaseFold').wait_for(state='visible');p.locator('#btnApplyDetectedPhaseFold').click();assert p.evaluate('window._fpPhaseModeActive===true');p.locator('#btnFpTogglePhaseMode').click()
    p.locator('#fpBandFilterSelect').select_option('ALL');p.locator('#btnRunLightCurveAnalysis').click();p.locator('#btnApplySmartSciClean').wait_for(state='visible');p.locator('#btnApplySmartSciClean').click();assert p.locator('#fpBandFilterSelect').input_value()=='TG' and p.locator('#chkFpSigmaClip').is_checked()
    p.locator('#fpBandFilterSelect').select_option('V');p.locator('#btnRunLightCurveAnalysis').click();p.locator('#btnSwitchBandToAll').wait_for(state='visible');p.locator('#btnSwitchBandToAll').click();assert p.locator('#fpBandFilterSelect').input_value()=='ALL'
    p.locator('#btnCloseFullPageLc').click();assert p.locator('#btnConvert').is_disabled()
    assert not errors,errors
    print('UX_CHART_OPTIONS_PASS layers, real wheel+reset, range, axis/zoom/height, math copy, detected phase, smart filter/no-band switch; no export')
    b.close()
if __name__=='__main__':main()
