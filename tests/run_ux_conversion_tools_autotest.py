#!/usr/bin/env python3
"""Actual session verification, CSV file chooser, help and local-only operations.
No external data/credentials/observations; all files are synthetic in-memory fixtures."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
from run_webobs_autotest import fixture
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
HDR='#TYPE=EXTENDED\n#OBSCODE=TEST\n#DELIM=,\n#DATE=JD\n#OBSTYPE=CCD\n'
ROW='W UMa,2461300.100058,8.2,0.03,TG,NO,STD,ENSEMBLE,na,na,na,na,na,na,na\n'
RAW_HEADER='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR\n'
SUMMARY=RAW_HEADER+'W Ursae Majoris,Non-reference star,145.939,55.953,12,/,8.2,0.03,800,900,20.0s,2026.11.16 02:56:21,2461360.497465,61359.997465,2026.11.16 02:56:41,2461360.497697,61359.997697,true,22.0\n'

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
        p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');redesigned=p.evaluate('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        if redesigned:p.locator('#uxNav-session').click()
        def click(id):
            target=p.locator('#'+id)
            if redesigned:target.click();return  # actual stage/details adapter handles this before the requested action
            if not target.is_visible():
                for d in target.locator('xpath=ancestor::details[not(@open)]').all():
                    if d.locator(':scope > summary').is_visible():d.locator(':scope > summary').click()
            target.click()
        def choose(id,name,data):
            with p.expect_file_chooser() as fc:click(id)
            fc.value.set_files({'name':name,'mimeType':'text/csv','buffer':data.encode()})
        def acknowledge_warnings():
            for _ in range(3):
                top=p.evaluate('''()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null''')
                if not top:break
                click(top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
        # Real validation path chooses a user file, parses all rows, never sends data.
        choose('btnVerifyConvertedFile','qa-good.csv',HDR+ROW)
        p.wait_for_function("document.querySelector('#verifyConvertedResult').textContent.includes('qa-good.csv')")
        assert 'warn' not in p.locator('#verifyConvertedResult').get_attribute('class')
        choose('btnVerifyConvertedFile','qa-bad.csv',HDR+ROW+'bad,second,row\n')
        p.wait_for_function("document.querySelector('#verifyConvertedResult').textContent.includes('qa-bad.csv')")
        assert 'warn' in p.locator('#verifyConvertedResult').get_attribute('class')
        choose('btnVerifyConvertedFile','WEBOBS_PREVIEW_ONLY_test.csv',HDR+ROW.replace(',na\n',',WEBOBS_PREVIEW_ONLY\n'))
        p.wait_for_function("document.querySelector('#verifyConvertedResult').textContent.includes('WEBOBS_PREVIEW_ONLY_test.csv')")
        assert 'warn' in p.locator('#verifyConvertedResult').get_attribute('class')
        assert p.evaluate('window.getAstroLabLocalConvertedHistory().points.length===0')
        # Airmass shows only when requested; explicit scientist guidance is accessible.
        if redesigned:real_step(p,2)
        if p.locator('#accConvertSection').get_attribute('open') is None:p.locator('#accConvertSection > summary').click()
        assert not p.locator('#chkExportClipOutliers3Sigma').is_checked()
        click('btnExport3SigmaHelp');assert p.locator('#export3SigmaHelpModal').is_visible()
        click('btnAckExport3SigmaHelp');assert not p.locator('#export3SigmaHelpModal').is_visible()
        p.locator('#chkCalcAirmass').check();assert p.locator('#amassActiveSiteRow').is_visible()
        p.locator('#chkCalcAirmass').uncheck();assert not p.locator('#amassActiveSiteRow').is_visible()
        # Laboratory summary local import via actual file chooser, aliases match.
        click('btnModeLabOnly')
        p.evaluate('''()=>{const $=id=>document.getElementById(id);$('starid').value='W UMa';$('obscode').value='TEST';$('ra').value='145.939';$('dec').value='55.953';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false})}''')
        choose('btnSelectCsvFile','Magnitude_09h 43m 46s +55° 57′ 14″.csv',SUMMARY)
        p.wait_for_function('window.parseCurrentCsvPoints().length===1');acknowledge_warnings()
        assert p.locator('#btnConvert').is_disabled() and not p.evaluate('window.STATE.isConversionBlockedByMismatch')
        click('btnAnalyzeInLabOnly');p.locator('#fullPageLightCurveModal').wait_for(state='visible')
        assert p.evaluate("window.getObsTrackerRecords().some(r=>r.status==='lab_unsubmitted' && r.star==='W UMa')")
        click('btnCloseFullPageLc')
        click('btnModeExportAavso');assert p.locator('#btnConvert').is_disabled(),'summary cannot become raw export by switching modes'
        if p.locator('#criticalMismatchModal').is_visible():
            click('btnCritModalClose');p.locator('#criticalMismatchModal').wait_for(state='hidden')
            assert p.locator('#btnConvert').is_disabled()
        click('btnClearAll');assert p.locator('#starid').input_value()=='' and p.evaluate('window.parseCurrentCsvPoints().length===0')
        assert p.locator('#btnConvert').is_disabled()
        assert p.evaluate('window.getAstroLabLocalConvertedHistory().points.length===0')
        assert not errors,errors
        print('UX_CONVERSION_TOOLS_PASS actual file validation good/bad/preview, scientific help and AMASS toggle, summary chooser, lab history, clear, no export')
        b.close()
if __name__=='__main__':main()
