#!/usr/bin/env python3
"""Settings real controls on redesigned index, synthetic diagnostics and isolated profile."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

FAKE=r'''window.__settingsQA={enabled:false,sets:[],calls:[],dir:'QA-folder/initial',cancel:false,report:null};
const q=window.__settingsQA;window.pywebview={api:{
backend_get_diagnostic_logging_enabled:async()=>({ok:true,enabled:q.enabled,exportDir:q.dir}),
backend_set_diagnostic_logging_enabled:async p=>{q.enabled=!!p.enabled;q.sets.push(q.enabled);return {ok:true,exportDir:q.dir}},
backend_choose_diagnostic_log_dir:async()=>{q.calls.push('choose');if(q.cancel)return {ok:true,cancelled:true,exportDir:q.dir};q.dir='QA-folder/selected';return {ok:true,exportDir:q.dir}},
backend_export_diagnostic_report:async p=>{q.calls.push('export');q.report=p;return {ok:true,path:q.dir+'/qa.txt'}},
backend_clear_diagnostic_log:async()=>{q.calls.push('clear');return {ok:true,deletedCount:1}},
backend_reset_all_user_data:async()=>{q.calls.push('RESET');return {ok:false}},
get_all_store:async()=>({}),save_store_item:async()=>true
}};'''

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());ctx.add_init_script(FAKE)
        p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');redesigned=p.evaluate('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        if redesigned:p.locator('#uxNav-settings').click()
        else:p.locator('#btnSettingsGear').click()
        p.locator('#langSelect').wait_for(state='visible')
        def click(id):
            target=p.locator('#'+id)
            if not target.is_visible():
                for d in target.locator('xpath=ancestor::details[not(@open)]').all():
                    if d.locator(':scope > summary').is_visible():d.locator(':scope > summary').click()
            target.click()
        p.locator('#chkEnableDiagnosticLogging').check();p.wait_for_function('window.__settingsQA.sets.at(-1)===true')
        assert p.evaluate("window._ASTROLAB_DIAG_LOGGING_ENABLED===true && localStorage.getItem('astrolab_diag_log_enabled_v1')==='1'")
        p.locator('#chkEnableDiagnosticLogging').uncheck();p.wait_for_function('window.__settingsQA.sets.at(-1)===false')
        assert p.evaluate('window._ASTROLAB_DIAG_LOGGING_ENABLED===false')
        click('btnChooseDiagLogDir');p.wait_for_function("document.querySelector('#diagLogExportDirLabel').textContent.includes('QA-folder/selected')")
        before=p.locator('#diagLogExportDirLabel').inner_text();p.evaluate('window.__settingsQA.cancel=true')
        click('btnChooseDiagLogDir');p.wait_for_function("window.__settingsQA.calls.filter(x=>x==='choose').length===2")
        assert p.locator('#diagLogExportDirLabel').inner_text()==before
        click('btnExportDiagnosticLog');p.wait_for_function('!!window.__settingsQA.report')
        r=p.evaluate('window.__settingsQA.report');assert r['hasPyWebView'] and r['lang'] in ('en','ru','es','de','fr','zh','cs','ber') and 'recentFrontendEvents' in r
        click('btnClearDiagnosticLog');p.wait_for_function("window.__settingsQA.calls.includes('clear')")
        # Global notifications preference changes both real switches and hides existing toasts.
        p.locator('#chkGlobalToastsEnabled').uncheck();assert not p.evaluate('window.isGlobalToastsEnabled()')
        assert p.locator('#toastContainer .ios-toast').count()==0
        p.locator('#chkGlobalToastsEnabled').check();assert p.evaluate('window.isGlobalToastsEnabled()')
        # Technical status disclosure in actual settings menu.
        click('btnToggleNetLog');assert p.locator('#statusWrapper').is_visible()
        click('btnToggleNetLog');assert not p.locator('#statusWrapper').is_visible()
        before=p.locator('#settingsAavsoApiKeyInput').get_attribute('type');click('btnToggleApiKeyVis')
        assert before!=p.locator('#settingsAavsoApiKeyInput').get_attribute('type')
        click('btnToggleApiKeyVis');assert before==p.locator('#settingsAavsoApiKeyInput').get_attribute('type')
        click('btnOpenApiKeyGuideModal');assert p.locator('#aavsoApiKeyGuideModal').is_visible()
        click('btnApiKeyModalOk');assert not p.locator('#aavsoApiKeyGuideModal').is_visible()
        # Full reset cancellation: no native destructive action or loss of synthetic tracker record.
        p.evaluate("window.addObsTrackerRecord('SZ Lyn','2026-11-25',10,10,'S30')")
        seen=[];p.once('dialog',lambda d:(seen.append(d.type),d.dismiss()));click('btnFullResetUserData')
        assert seen==['confirm'] and p.evaluate("!window.__settingsQA.calls.includes('RESET') && window.getObsTrackerRecords().length===1")
        # Original donor modals reachable from actual persistent context, no payment/network click.
        if redesigned:
            p.locator('#uxNav-home').click()
            if p.locator('#uxContextDetails').get_attribute('open') is None:p.locator('#uxContextSummary').click()
        elif p.locator('#settingsPopoverMenu').is_visible():p.locator('#btnSettingsGear').click()
        click('btnOpenDonateModal');assert p.locator('#donateModal').is_visible()
        assert 'boosty.to/' in p.locator('#linkBoostyDirect').get_attribute('href');click('btnCloseDonateModal');p.locator('#donateModal').wait_for(state='hidden');assert 'open' not in p.locator('#donateModal').get_attribute('class').split()
        click('btnOpenAavsoDonateHeader');assert p.locator('#aavsoDonateModal').is_visible()
        assert 'aavso.org' in p.locator('#btnAavsoDonatePrimaryCta').get_attribute('href');click('btnAckAavsoDonateModal');p.locator('#aavsoDonateModal').wait_for(state='hidden');assert 'open' not in p.locator('#aavsoDonateModal').get_attribute('class').split()
        assert not errors,errors
        print('UX_SETTINGS_TOOLS_PASS diagnostic toggle, folder cancel, export snapshot, cleanup, notification sync, network log, key visibility/help, reset cancellation, donation modals')
        b.close()
if __name__=='__main__':main()
