#!/usr/bin/env python3
"""Shared real quality decisions, synthetic input only. Never converts/uploads data.
Warning fixtures use original engine entry points; every user decision is a real Locator action.
Soft confirmation must not change scientific provenance or grant export with absent verified source.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step, expose as prepare_control
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
HDR='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR'
ROW='Synthetic,Non-reference star,145.939,55.953,1,/,5.5,0.40,100,100,10s,2026.11.01 00:00:00,2461300.1,,2026.11.01 00:00:10,2461300.100115741,,true,20'
CSV=HDR+'\n'+ROW+'\n'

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
            summary=d.locator(':scope > summary')
            if summary.is_visible():summary.click()
        q.wait_for(state='visible');return q
    def click(id):expose(id).click()
    assert p.locator('#btnConvert').is_disabled()
    p.evaluate('s=>window.AstroLabCalibrationGuard.evaluateFromCsvText(s,"QA fixture.csv")',CSV)
    modal=p.locator('#calibrationGuardModal');modal.wait_for(state='visible')
    assert p.evaluate('window.AstroLabCalibrationGuard.isLocked()')
    click('btnCloseCalibGuardModal');modal.wait_for(state='hidden')
    click('btnCalibGuardInlineDetails');modal.wait_for(state='visible')
    p.locator('#chkCalibrationGuardModalConfirm').check();assert p.locator('#chkCalibrationGuardInlineConfirm').is_checked()
    assert not p.evaluate('window.AstroLabCalibrationGuard.isLocked()') and p.locator('#btnConvert').is_disabled()
    click('btnAckCalibGuardModal');modal.wait_for(state='hidden')
    expose('chkCalibrationGuardInlineConfirm').uncheck();assert not p.locator('#chkCalibrationGuardModalConfirm').is_checked()
    assert p.evaluate('window.AstroLabCalibrationGuard.isLocked()') and p.locator('#btnConvert').is_disabled()
    click('btnCalibGuardInlineDetails');click('btnCalibGuardOpenLabModal');modal.wait_for(state='hidden');p.locator('#fullPageLightCurveModal').wait_for(state='visible');click('btnCloseFullPageLc')
    click('btnCalibGuardInlineOpenLab');p.locator('#fullPageLightCurveModal').wait_for(state='visible');click('btnCloseFullPageLc')
    p.evaluate('window.AstroLabCalibrationGuard.reset()')
    p.evaluate("window.openLowAltWarningModal('QA synthetic altitude','QA','Synthetic warning, not sky data',true)")
    p.locator('#lowAltWarningModal').wait_for(state='visible');p.locator('#chkExcludeLowAltFramesModal').check();assert p.locator('#chkExcludeLowAltFrames').is_checked()
    p.locator('#chkExcludeLowAltFramesModal').uncheck();assert not p.locator('#chkExcludeLowAltFrames').is_checked()
    click('btnCloseLowAltModal');p.locator('#lowAltWarningModal').wait_for(state='hidden')
    p.evaluate("s=>window.updateMerrQualityBannerUI(s.split('\\n'))",CSV)
    assert p.evaluate("s=>window.analyzeCsvMerrQuality(s.split('\\n')).noisyCount",CSV)==1
    expose('chkExcludeNoisyMerrFrames').check();assert p.locator('#chkExcludeNoisyMerrFrames').is_checked();expose('chkExcludeNoisyMerrFrames').uncheck()
    if expose('chkCalcAirmass').is_checked():expose('chkCalcAirmass').uncheck()
    initial=p.evaluate('window.AstroLabSiteProfiles.getActiveSite()')
    p.evaluate("window.AstroLabSiteProfiles.inspectRawCsv('SITELAT=0\\nSITELONG=0')")
    click('btnDeclineCsvSiteCoords');p.locator('#csvSiteCoordsDetectBanner').wait_for(state='hidden')
    assert p.evaluate('window.AstroLabSiteProfiles.getActiveSite()')==initial and not p.locator('#chkCalcAirmass').is_checked()
    p.evaluate("window.AstroLabSiteProfiles.inspectRawCsv('SITELAT=0\\nSITELONG=0')")
    click('btnAcceptCsvSiteCoords');p.locator('#csvSiteCoordsDetectBanner').wait_for(state='hidden')
    site=p.evaluate('window.AstroLabSiteProfiles.getActiveSite()');assert site['lat']==site['lon']==0 and p.locator('#chkCalcAirmass').is_checked(),site
    assert p.locator('#btnConvert').is_disabled() and p.evaluate("window.getAstroLabScientificDatasetState().source==='unknown'")
    print('UX_QUALITY_DIALOG_ACTIONS_PASS real guard details close/confirm/revoke/modal+inline Lab, altitude sync, MERR option, CSV site accept/decline; absent source never exportable')
    b.close()
if __name__=='__main__':main()
