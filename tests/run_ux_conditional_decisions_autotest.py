#!/usr/bin/env python3
"""Actual conditional CSV quality decisions, mismatch recovery and duplicate registry.
Synthetic local files only, no scientific export, no contact with AAVSO.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step, expose as prepare_control
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
HDR='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR'
def row(i=0,mag=9.0):
    jd=2461360.497465+i*0.0007;end=jd+20/86400
    return ','.join(map(str,['W Ursae Majoris','Non-reference star',145.939,55.953,12,'/',mag,.03,800,900,'20.0s','2026.11.16 02:56:21',f'{jd:.9f}',jd-2400000.5,'2026.11.16 02:56:41',f'{end:.9f}',end-2400000.5,'true',50]))
SUMMARY=HDR+'\n'+row()+'\n'
SERIES=HDR+'\n'+'\n'.join(row(i,12 if i==5 else 9+.01*(i%3)) for i in range(11))+'\n'
def main():
 with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000});ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(12000)
    p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:p.locator('#uxNav-session').click()
    def expose(id):
        q=p.locator('#'+id)
        q=prepare_control(q,'click')
        for d in q.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
            s=d.locator(':scope > summary')
            if s.is_visible():s.click()
        q.wait_for(state='visible');return q
    def click(id):expose(id).click()
    def choose(id,name,data):
        with p.expect_file_chooser() as fc:click(id)
        fc.value.set_files({'name':name,'mimeType':'text/csv','buffer':data.encode()})
    def acknowledge():
        for _ in range(3):
            top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
            if not top:break
            click(top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
    def target(name,ra,dec):
        p.evaluate("""x=>{const $=id=>document.getElementById(id);$('starid').value=x[0];$('obscode').value='TEST';$('ra').value=String(x[1]);$('dec').value=String(x[2]);Object.assign(window.STATE,{catalogStarName:x[0],catalogRa:x[1],catalogDec:x[2],simbadCatalogLoaded:true,isConversionBlockedByMismatch:false})}""",[name,ra,dec])
    # Original empty-state file choice must select a summary only in Lab mode.
    click('btnModeLabOnly');target('SZ Lyn',122.40188,44.47336)
    # Empty-state button sits in comparison chart column on UX lab route; use real navigation if parked.
    if ux and not p.locator('#btnEmptyStateSelectCsv').is_visible():p.locator('#uxNav-lab').click()
    choose('btnEmptyStateSelectCsv','Magnitude_09h 43m 46s +55° 57′ 14″.csv',SUMMARY)
    p.wait_for_function("window.STATE.isConversionBlockedByMismatch")
    # Critical mismatch is the intended top warning; if another warning is visually above it, close just that one.
    for _ in range(3):
        top=p.evaluate("""()=>[['criticalMismatchModal','btnCritModalOpenInputs'],['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.getClientRects().length&&getComputedStyle(e).display!=='none'&&(id==='criticalMismatchModal'||e.classList.contains('open'))}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
        if not top or top[0]=='criticalMismatchModal':break
        click(top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
    p.locator('#criticalMismatchModal').wait_for(state='visible')
    assert len(p.evaluate('window.STATE.lastMismatchReasons'))>=3
    click('btnCritModalOpenInputs');p.locator('#criticalMismatchModal').wait_for(state='hidden');acknowledge()
    if ux:p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
    assert p.locator('#accObserverStar').get_attribute('open') is not None and p.locator('#accFileSelect').get_attribute('open') is not None
    assert p.locator('#btnConvert').is_disabled() and p.evaluate('window.STATE.isConversionBlockedByMismatch')
    # Correct synthetic star and actual summary import still only allow research inspection.
    target('W UMa',145.939,55.953)
    choose('btnSelectCsvFile','qa_outlier_summary.csv',SERIES)
    p.wait_for_function("window.parseCurrentCsvPoints().length===11")
    acknowledge();assert not p.evaluate('window.STATE.isConversionBlockedByMismatch')
    # Export-specific choices are intentionally hidden in Lab mode. Switch through
    # the real control; the research summary remains loaded and scientific export
    # must stay locked. This is the user's actual path to the export controls.
    click('btnModeExportAavso');assert p.locator('#btnConvert').is_disabled()
    p.wait_for_function("window.parseCurrentCsvPoints().length===11 && !document.body.classList.contains('astrolab-lab-only')")
    # Real existing inspector on the loaded fixture (not fake warning markup).
    p.evaluate("window.AstroLabSiteProfiles.inspectRawCsv(window.__getLiveCurrentCsvText())")
    assert p.evaluate("window.detectRollingMad3SigmaOutliersJs(window.parseCurrentCsvPoints().map(p=>p.mag),9).count")>=1
    click('btnOutlierKeepAll');p.locator('#csvOutlierDetectBanner').wait_for(state='hidden');assert not p.locator('#chkExportClipOutliers3Sigma').is_checked()
    p.evaluate("window.AstroLabSiteProfiles.inspectRawCsv(window.__getLiveCurrentCsvText())")
    click('btnOutlierRemoveExport');p.locator('#csvOutlierDetectBanner').wait_for(state='hidden');assert p.locator('#chkExportClipOutliers3Sigma').is_checked()
    expose('chkExportClipOutliers3Sigma').uncheck();assert p.locator('#btnConvert').is_disabled()  # No test of scientific export clipping by a summary.
    click('btnExport3SigmaHelp');p.locator('#export3SigmaHelpModal').wait_for(state='visible');click('btnCloseExport3SigmaHelp');p.locator('#export3SigmaHelpModal').wait_for(state='hidden')
    # Synthetic pre-existing local record produces the real duplicate prompt.
    first=HDR+'\n'+row(0,9.0)+'\n';second=HDR+'\n'+row(1,9.01)+'\n'
    assert p.evaluate("s=>window.registerSentFileContentToDb(s,'qa_seed.csv')",first)==1
    p.evaluate("window.updateDuplicateFilterBannerUI(window.__getLiveCurrentCsvText().split('\\n'),'W UMa',false)")
    p.locator('#duplicateFilterWarningBanner').wait_for(state='visible')
    filtered=expose('chkAutoRemoveConvertedDuplicates');filtered.check()
    p.wait_for_function('window.parseCurrentCsvPoints().length===10')
    filtered.uncheck();p.wait_for_function('window.parseCurrentCsvPoints().length===11')
    choose('btnRegisterOldCsvAsSent','qa_second_previous.csv',second)
    p.wait_for_function('window.getAstroLabLocalConvertedHistory().points.length===2')
    choose('btnRegisterOldCsvAsSent','qa_second_previous.csv',second)
    p.wait_for_timeout(300);assert p.evaluate('window.getAstroLabLocalConvertedHistory().points.length')==2
    filtered.check();p.wait_for_function('window.parseCurrentCsvPoints().length===9')
    assert p.locator('#btnConvert').is_disabled(),'local old-record registration and filters cannot authorize summary export'
    print('UX_CONDITIONAL_DECISIONS_PASS real mismatch recovery, outlier keep/remove+manual reset, help X, duplicate registry file chooser+dedup+toggle, no export')
    b.close()
if __name__=='__main__':main()
