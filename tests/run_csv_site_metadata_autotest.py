#!/usr/bin/env python3
"""Actual Classic + UX UI regression: synthetic metadata only, no export or external network."""
from pathlib import Path
import os,tempfile
from datetime import datetime,timezone
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step, expose as prepare_control
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
LANGS=('en','ru','es','de','fr','cs','zh','ber')

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000});ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(12000)
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        def locale(code):
            if ux:p.locator('#uxNav-settings').click()
            elif not p.locator('#settingsPopoverMenu').is_visible():p.locator('#btnSettingsGear').click()
            p.locator('#langSelect').select_option(code);p.wait_for_function('(code)=>window.AstroLabUX.lang()===code',arg=code)
            if ux:p.locator('#uxNav-session').click()
            elif p.locator('#settingsPopoverMenu').is_visible():p.locator('#btnSettingsGear').click()
        def expose(id):
            q=p.locator('#'+id)
            q=prepare_control(q,'click')
            for d in q.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
                summary=d.locator(':scope > summary')
                if summary.is_visible():summary.click()
            q.wait_for(state='visible');return q
        def inspect(raw):p.evaluate('raw=>window.AstroLabSiteProfiles.inspectRawCsv(raw)',raw)
        def active():return p.evaluate('window.AstroLabSiteProfiles.getActiveSite()')
        def click(id):expose(id).click()
        def acknowledge_load_warnings():
            # Scientific quality warnings remain real; acknowledge a displayed incidental warning,
            # never confirm calibration or bypass the export lock.
            for _ in range(3):
                top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
                if not top:break
                click(top[1]);p.locator('#'+top[0]).wait_for(state='hidden')
        banner=p.locator('#csvSiteCoordsDetectBanner');accept=p.locator('#btnAcceptCsvSiteCoords');decline=p.locator('#btnDeclineCsvSiteCoords')
        locale('en');chk=expose('chkCalcAirmass');chk.uncheck();before=active()
        # Invalid data cannot activate AMASS (even if stale programmatic clicks are attempted).
        for raw in ('SITELAT=91\nSITELONG=181','SITELAT=0\nSITELONG=180.001','SITELAT=0','SITELONG=0','SITELAT=12abc\nSITELONG=34','SITELAT=12,5\nSITELONG=34','SITELAT=1e309\nSITELONG=0','SITELAT=10\nSITELONG=20\nOBS_LAT=11','SITELAT=0\nSITELONG='):
            inspect(raw);expose('csvSiteCoordsDetectText');assert banner.is_visible() and not accept.is_visible() and accept.is_disabled(),raw
            prompt=p.locator('#csvSiteCoordsDetectText').inner_text();assert 'will not be used' in prompt and 'manually' in prompt,prompt
            p.evaluate("document.querySelector('#btnAcceptCsvSiteCoords').click()")
            assert active()==before and not chk.is_checked(),raw
        click('btnDeclineCsvSiteCoords');p.locator('#shootingSiteModal').wait_for(state='visible');assert active()==before and not chk.is_checked();click('btnCloseShootingSiteModal');p.locator('#shootingSiteModal').wait_for(state='hidden')
        # Choose a valid manual site through the actual native UI controls; malformed CSVs must leave it untouched.
        chk.check();click('btnOpenShootingSiteModal');p.locator('#shootingSiteModal').wait_for(state='visible')
        expose('siteManualName').fill('QA manual site');expose('siteManualLat').fill('48.5');expose('siteManualLon').fill('-12.25');click('btnApplyShootingSite');p.locator('#shootingSiteModal').wait_for(state='hidden')
        manual=active();assert manual=={'name':'QA manual site','lat':48.5,'lon':-12.25} and chk.is_checked(),manual
        inspect('SITELAT=91\nSITELONG=181');assert banner.is_visible() and not accept.is_visible() and accept.is_disabled();assert active()==manual and chk.is_checked()
        chk.uncheck();inspect('SITELAT=10\nSITELONG=20');assert accept.is_enabled();p.evaluate("document.querySelector('#btnAcceptCsvSiteCoords').click()")
        assert active()==manual and not chk.is_checked(),'programmatic click must not substitute for user confirmation'
        inspect('SITELAT=0');assert accept.is_disabled() and not accept.is_visible();p.evaluate("document.querySelector('#btnAcceptCsvSiteCoords').click()")
        assert active()==manual and not chk.is_checked(),'stale pending site was used'
        # Real CSV file chooser and dataset replacement, not a fictional rawCsv textarea.
        p.evaluate("window.setAstrolabWorkflowMode('lab')")
        HEADER='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR'
        def row(name,role,refmag,mag,jd):
            end=jd+10/86400
            utc=lambda value:datetime.fromtimestamp((value-2440587.5)*86400,timezone.utc).strftime('%Y.%m.%d %H:%M:%S')
            return f'{name},{role},123.0,45.0,3,{refmag},{mag},0.03,100,100,10.0s,{utc(jd)},{jd:.8f},{jd-2400000.5:.8f},{utc(end)},{end:.8f},{end-2400000.5:.8f},true,40'
        def summary(metadata):return HEADER+'\n'+row('W UMa','Non-reference star','/',10.1,2461360.723456)+'\n'+metadata+'\n'
        def frame(metadata,jd):
            refs=[row('REF'+str(i),'Reference star',10+i,10+i+.01,jd) for i in range(3)]
            return '\n'.join([HEADER,row('W UMa','Non-reference star','/',10.1,jd),*refs,metadata])+ '\n'
        def select_summary(name,text):p.locator('#csvFile').set_input_files({'name':name,'mimeType':'text/csv','buffer':text.encode()})
        select_summary('qa_valid_site.csv',summary('SITELAT=10\nSITELONG=20'));p.wait_for_function("document.querySelector('#csvSiteCoordsDetectBanner').style.display==='block' && !document.querySelector('#btnAcceptCsvSiteCoords').disabled")
        assert active()==manual and not chk.is_checked();assert '10.0000' in p.locator('#csvSiteCoordsDetectText').text_content()
        # Lab-only deliberately hides the existing export-quality/AMASS parent. A real user
        # mode switch exposes the pending summary metadata, but summary export stays locked.
        assert not p.locator('#hotfix7ExportQualityBox').is_visible() and not banner.is_visible()
        acknowledge_load_warnings();click('btnModeExportAavso');assert '10.0000' in expose('csvSiteCoordsDetectText').inner_text();assert accept.is_enabled() and p.locator('#btnConvert').is_disabled()
        click('btnModeLabOnly')
        select_summary('qa_invalid_replacement.csv',summary('SITELAT=0'));p.wait_for_function("document.querySelector('#csvSiteCoordsDetectBanner').style.display==='block' && document.querySelector('#btnAcceptCsvSiteCoords').disabled")
        assert 'will not be used' in p.locator('#csvSiteCoordsDetectText').text_content() and not accept.is_visible() and active()==manual and not chk.is_checked()
        assert not p.locator('#hotfix7ExportQualityBox').is_visible()
        acknowledge_load_warnings();click('btnModeExportAavso');assert 'will not be used' in expose('csvSiteCoordsDetectText').inner_text();assert not accept.is_visible() and accept.is_disabled() and p.locator('#btnConvert').is_disabled()
        # Folder selection must inspect original frames, not recalibrated CSV that drops headers.
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'valid';folder.mkdir()
            (folder/'qa01.csv').write_text(frame('SITELAT=5\nSITELONG=6',2461360.723456),encoding='utf-8')
            (folder/'qa02.csv').write_text(frame('SITELAT=5\nSITELONG=6',2461360.723800),encoding='utf-8')
            p.locator('#csvFolderInput').set_input_files(str(folder));p.wait_for_function("document.querySelector('#csvSiteCoordsDetectBanner').style.display==='block' && !document.querySelector('#btnAcceptCsvSiteCoords').disabled")
            acknowledge_load_warnings();assert '5.0000' in expose('csvSiteCoordsDetectText').inner_text() and active()==manual and not chk.is_checked()
            invalid_folder=Path(td)/'conflicting';invalid_folder.mkdir()
            (invalid_folder/'qa01.csv').write_text(frame('SITELAT=5\nSITELONG=6',2461360.723456),encoding='utf-8')
            (invalid_folder/'qa02.csv').write_text(frame('SITELAT=7\nSITELONG=6',2461360.723800),encoding='utf-8')
            p.locator('#csvFolderInput').set_input_files(str(invalid_folder));p.wait_for_function("document.querySelector('#csvSiteCoordsDetectBanner').style.display==='block' && document.querySelector('#btnAcceptCsvSiteCoords').disabled")
            acknowledge_load_warnings();assert not accept.is_visible() and active()==manual and not chk.is_checked()
        # Restore empty test state; the pending site prompt must be cleared with the dataset.
        p.evaluate('window.clearAstroLabScientificDataset()');assert not banner.is_visible();assert active()==manual
        assert p.evaluate("window.getAstroLabScientificDatasetState().source==='unknown'")
        # All eight locales: invalid warning and manual instruction, valid prompt and accepted name.
        warnings=set();prompts=set();names=set();manual_buttons=set()
        for code in LANGS:
            locale(code);chk=expose('chkCalcAirmass');chk.uncheck();previous=active()
            inspect('SITELAT=0\nSITELONG=181');warnings.add(expose('csvSiteCoordsDetectText').inner_text());manual_buttons.add(decline.inner_text());assert accept.is_disabled() and not accept.is_visible();assert active()==previous and not chk.is_checked()
            inspect('SITELAT=0\nSITELONG=0');prompts.add(expose('csvSiteCoordsDetectText').inner_text());assert accept.is_enabled() and accept.is_visible();click('btnDeclineCsvSiteCoords');banner.wait_for(state='hidden');assert active()==previous and not chk.is_checked()
            inspect('SITELAT=0\nSITELONG=0');click('btnAcceptCsvSiteCoords');banner.wait_for(state='hidden');site=active();assert site['lat']==site['lon']==0 and chk.is_checked(),site;names.add(site['name'])
        assert len(warnings)==len(prompts)==len(names)==len(manual_buttons)==8,(warnings,prompts,names,manual_buttons)
        # Boundaries accepted by real user click; no exportable observation source is generated.
        locale('en');chk=expose('chkCalcAirmass');chk.uncheck();inspect('SITELAT=-90\nSITELONG=180');click('btnAcceptCsvSiteCoords');assert active()=={'name':'From CSV file','lat':-90,'lon':180}
        assert p.locator('#btnConvert').is_disabled() and p.evaluate("window.getAstroLabScientificDatasetState().source==='unknown'")
        b.close();print('CSV_SITE_METADATA_BROWSER_PASS (Classic/UX actual controls, invalid/partial/finite/bounds/zero, manual preservation, true consent, 8 languages, no export)')

if __name__=='__main__':main()
