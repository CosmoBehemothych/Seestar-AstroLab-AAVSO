#!/usr/bin/env python3
"""Read-only actual browser diagnosis, synthetic malformed metadata not real observations.
D17 regression: invalid metadata must be rejected. No export button or external transfer.
Backend isolation evaluates an already-valid synthetic FITS export payload and reads AMASS.
"""
from pathlib import Path
import csv,json,os,tempfile
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import real_step
from run_export_contract_autotest import valid_payload
from desktop_launcher import AstroLabDiskBridge
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

def main():
 with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000});ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(12000)
    p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:p.locator('#uxNav-settings').click()
    else:p.locator('#btnSettingsGear').click()
    lang=p.locator('#langSelect');lang.wait_for(state='visible');lang.select_option('en');assert lang.input_value()=='en'
    if ux:p.locator('#uxNav-session').click()
    elif p.locator('#settingsPopoverMenu').is_visible():p.locator('#btnSettingsGear').click()
    def expose(id):
        q=p.locator('#'+id)
        if ux:real_step(p,2)
        for d in q.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
            summary=d.locator(':scope > summary')
            if summary.is_visible():summary.click()
        q.wait_for(state='visible');return q
    chk=expose('chkCalcAirmass');chk.uncheck()
    p.evaluate("window.AstroLabSiteProfiles.inspectRawCsv('SITELAT=91\\nSITELONG=181')")
    # Inspect the actual banner after opening any closed ancestor.
    banner=p.locator('#csvSiteCoordsDetectBanner')
    for d in banner.locator('xpath=ancestor::details[not(@open)]').all()[::-1]:
        summary=d.locator(':scope > summary')
        if summary.is_visible():summary.click()
    visible=banner.is_visible();before=p.evaluate('window.AstroLabSiteProfiles.getActiveSite()');prompt=None
    if visible:
        prompt=expose('csvSiteCoordsDetectText').inner_text()
        assert 'will not be used' in prompt and 'manually' in prompt,prompt
        accept=p.locator('#btnAcceptCsvSiteCoords');assert not accept.is_visible() and accept.is_disabled()
        p.evaluate("document.querySelector('#btnAcceptCsvSiteCoords').click()")
    actual=p.evaluate('window.AstroLabSiteProfiles.getActiveSite()');checked=chk.is_checked();assert visible and actual==before and not checked;assert p.locator('#btnConvert').is_disabled()
    b.close()
 with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'ASTROLAB_STORAGE_DIR':td,'ASTROLAB_LOG_DIR':td}):
    q=valid_payload();q.update(calcAmass=True,siteLat=91,siteLon=181)
    r=AstroLabDiskBridge.backend_convert_csv(None,q)
    rows=[list(csv.reader([line]))[0] for line in r.get('content','').splitlines() if line and not line.startswith('#')]
    result={'invalid_metadata_prompt':visible,'prompt_when_english':prompt,'previous_site':before,'site_after_invalid_metadata':actual,'calc_amass_checkbox':checked,'backend_valid_payload_with_invalid_site_ok':r.get('ok'),'backend_amass':[x[11] for x in rows]}
    print('SITE_METADATA_DIAGNOSTIC',json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
