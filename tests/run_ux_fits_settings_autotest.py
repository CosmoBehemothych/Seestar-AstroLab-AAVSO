#!/usr/bin/env python3
"""Actual PRO controls: native folder & Dark/Flat dialogs, exact parameter transfer,
settings invalidation and no scientific export when saturated. Mock native paths/results only;
never alters files or runs a real conversion / upload."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
from run_private_webobs_preview_autotest import fixture
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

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
        if redesigned:
            assert p.locator('#uxNav-fits').is_visible();p.locator('#uxNav-fits').click()
            if p.locator('#uxFitsActivate').is_visible():p.locator('#uxFitsActivate').click()
            else:p.locator('#btnModeProFits').click()
        else:p.locator('#btnModeProFits').click()
        p.evaluate('''f=>{const c=document.createElement('canvas');c.width=128;c.height=192;
        const q=window.__fitsSettingsQA={mode:'cancel',folderCalls:0,payloads:[],calibration:[],result:{ok:true,meta:{object:'W UMa'},frames_read:1,frames_measured:1,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:1},frames:[{filename:'a.fit',preview_jpeg:c.toDataURL(),...f}]}};
        window.pywebview={api:{backend_choose_fits_folder:async()=>{q.folderCalls++;return q.mode==='cancel'?{ok:false,cancelled:true}:q.mode==='error'?{ok:false,error:'Folder not found'}:{ok:true,folder:'QA-folder/frames'}},backend_analyze_fits_folder:async x=>{q.payloads.push(x);return q.result},backend_choose_calibration_path:async(kind,recursive)=>{q.calibration.push([kind,recursive]);return {ok:true,path:'QA-folder/'+kind+'.fit'}},save_store_item:async()=>true}};
        document.querySelector('#starid').value='W UMa';document.querySelector('#obscode').value='TEST';}''',fixture())
        before=p.evaluate('window.getAstroLabScientificDatasetState()')
        p.locator('#btnProSelectFitsFolder').click();p.wait_for_function('window.__fitsSettingsQA.folderCalls===1 && !window.AstroLabProFits.isChoosing()')
        assert p.evaluate('window.__fitsSettingsQA.payloads.length===0')
        assert p.evaluate('window.getAstroLabScientificDatasetState()')==before
        p.evaluate("window.__fitsSettingsQA.mode='error'");p.locator('#btnProSelectFitsFolder').click()
        # The picker error is a warning, not a failed photometric result:
        # it must not clear an already loaded source or overwrite its result.
        p.locator('.ios-toast-msg',has_text='Folder not found').wait_for(state='visible')
        p.wait_for_function('window.__fitsSettingsQA.folderCalls===2 && !window.AstroLabProFits.isChoosing()')
        assert p.evaluate('window.__fitsSettingsQA.payloads.length===0')
        assert p.evaluate('window.getAstroLabScientificDatasetState()')==before
        assert p.locator('#btnConvert').is_disabled()
        p.locator('#proFitsAduCeiling').select_option('35000');p.locator('#proFitsApertureMult').select_option('2.0');p.locator('#proFitsBinMinutes').select_option('5')
        p.locator('#chkProIgnoreCsv').check();p.locator('#chkProUseVspWcs').uncheck()
        if p.locator('#proFitsProToolsDetails').get_attribute('open') is None:p.locator('#proFitsProToolsDetails > summary').click()
        p.locator('#chkProRejCloud').uncheck();p.locator('#chkProRejWind').check();p.locator('#chkProRejFwhm').check();p.locator('#chkProRejSat').check()
        p.locator('#proFitsMeasuredGain').fill('0.8');p.locator('#proFitsMeasuredGain').press('Tab')
        # Approved temporary scientific restriction: no uncontrolled TG->V transformation.
        assert p.locator('#proFitsColorCoeff').is_disabled() and p.locator('#proFitsTargetBv').is_disabled() and p.locator('#chkProColorValidated').is_disabled()
        p.locator('#btnProPickDark').click();p.wait_for_function("window.AstroLabProFits._getState().darkPath==='QA-folder/dark.fit'")
        p.locator('#btnProPickFlat').click();p.wait_for_function("window.AstroLabProFits._getState().flatPath==='QA-folder/flat.fit'")
        assert 'dark.fit' in p.locator('#lblProDarkStatus').inner_text() and 'flat.fit' in p.locator('#lblProFlatStatus').inner_text()
        p.evaluate("window.__fitsSettingsQA.mode='ok'");p.locator('#btnProSelectFitsFolder').click()
        p.wait_for_function('window.__fitsSettingsQA.payloads.length===1 && window.AstroLabProFits._getState().result?.ok===true')
        x=p.evaluate('window.__fitsSettingsQA.payloads[0]');assert x['folder']=='QA-folder/frames' and x['aduCeiling']==35000 and x['apertureMult']==2 and x['binMinutes']==5
        assert x['ignoreCsv'] and not x['useVspWcs'] and x['darkPath']=='QA-folder/dark.fit' and x['flatPath']=='QA-folder/flat.fit' and x['gainEPerAdu']==.8
        assert x['rejectCfg']=={'maxDzpMag':0,'maxEllipticity':.38,'maxFwhmMult':1.6,'rejectSatTarget':True}
        assert not x['colorCalibrationVerified'] and x['colorCoeffTg']==0 and x['targetBv'] is None
        assert p.locator('#btnProDirectConvertAavso').is_disabled(),'saturated preview is not science export'
        p.locator('#btnProClearDark').click();p.locator('#btnProClearFlat').click()
        assert p.evaluate("window.AstroLabProFits._getState().darkPath==='' && window.AstroLabProFits._getState().flatPath==='' ")
        p.locator('#chkProRejSat').uncheck();p.locator('#proFitsBinMinutes').select_option('0')
        assert p.locator('#btnProDirectConvertAavso').is_disabled()
        p.locator('#btnProReanalyzeFits').click();p.wait_for_function('window.__fitsSettingsQA.payloads.length===2')
        x=p.evaluate('window.__fitsSettingsQA.payloads[1]');assert not x['rejectCfg']['rejectSatTarget'] and x['binMinutes']==0 and x['darkPath']=='' and x['flatPath']==''
        assert p.locator('#btnProDirectConvertAavso').is_disabled(),'turning off optional SAT rejection must NOT authorize saturated export'
        assert not errors,errors
        print('UX_FITS_SETTINGS_PASS native folder cancel/error/success, Dark/Flat pick/clear, exact all parameter transfer, stale recalc and SAT/V scientific lock')
        b.close()
if __name__=='__main__':main()
