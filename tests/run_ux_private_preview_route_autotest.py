#!/usr/bin/env python3
"""Actual redesigned index: production has no private WebObs preview or test CSV controls.
Synthetic saturated fixture, controlled native bridge, no WebObs submission.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
from run_private_webobs_preview_autotest import fixture
from catalog_identity_fixture import verify_ui
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
        p=ctx.new_page();p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        assert p.locator('#uxNav-fits').is_visible();p.locator('#uxNav-fits').click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'")
        if p.locator('#uxFitsActivate').is_visible():p.locator('#uxFitsActivate').click()
        else:p.locator('#btnModeProFits').click()
        assert p.locator('#btnModeProFits').get_attribute('aria-selected')=='true'
        p.evaluate('''f=>{const $=id=>document.getElementById(id);window.previewQA={captured:null,privateCalls:0,convert:0,archive:0,open:0};const q=window.previewQA;
          window.pywebview={api:{backend_private_test_report_enabled:async()=>{q.privateCalls++;return true},backend_save_private_test_report:async()=>{q.privateCalls++;return {ok:true}},backend_save_private_webobs_preview:async payload=>{q.captured=payload;return {ok:true,count:1,skipped:0,fileName:'WEBOBS_PREVIEW_ONLY_test.csv'}},backend_convert_csv:async()=>{q.convert++;return {ok:false}},backend_save_converted_session:async()=>{q.archive++;return {ok:false}},backend_open_webobs:async()=>{q.open++;return {ok:false}}}};
          window.dispatchEvent(new Event('pywebviewready'));$('starid').value='W UMa';$('obscode').value='TEST';$('ra').value='145.939';$('dec').value='55.953';
        }''',fixture())
        verify_ui(p,'W UMa',145.939,55.953)
        p.evaluate("""f=>window.AstroLabProFits.renderResult({ok:true,meta:{object:'W UMa'},frames_read:1,frames_measured:1,exportable_count:0,aavso_eligible:false,rejection_summary:{SAT_TARGET:1},frames:[{filename:'a.fit',...f}]})""",fixture())
        p.wait_for_timeout(250)
        assert p.locator('#btnProDirectConvertAavso').is_disabled() and p.locator('#btnConvert').is_disabled()
        for id in ('btnProPrivateWebObsPreview','btnProPrivateTestCsv','btnPrivateTestCsv','btnProPrivateWebObsPreviewNote','btnProPrivateTestCsvNote','btnPrivateTestCsvNote'):
            assert p.locator('#'+id).count()==0,id
        q=p.evaluate('window.previewQA');assert not q['captured'] and not q['privateCalls'] and not q['convert'] and not q['archive'] and not q['open']
        assert p.evaluate('window.getAstroLabLocalConvertedHistory().sessions.length')==0
        assert p.locator('#btnProDirectConvertAavso').is_disabled()
        assert not errors,errors
        print('UX_PUBLIC_PRIVATE_PREVIEW_ABSENCE_PASS saturated gate preserved; no private API call/archive/browser')
        b.close()
if __name__=='__main__':main()
