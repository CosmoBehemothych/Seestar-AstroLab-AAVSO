#!/usr/bin/env python3
"""Actual Classic/v2 entrypoint: AAVSO fainter-than threshold is a distinct marker,
not a detection. Local mocked bridge only, no real external access or submission."""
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
        if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1440,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
        p=ctx.new_page();p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('window.AstroLabUpperLimits && window.AstroLabLightCurveLab')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        p.evaluate('''()=>{
            window.AstroLabUXShell?.navigate?.('lab');
            const base=2461360.0, period=.1205;
            const measured=Array.from({length:90},(_,i)=>({jd:base+i*.0072,mag:9+.4*Math.sin(2*Math.PI*i*.0072/period),merr:.012,band:'TG',mtype:'STD',time_scale:'JD_UTC',source:'AAVSO_AID_DELIM',obscode:'OBS1'}));
            const lt=[{...measured[27],mag:12.3,merr:null,upper_limit:true,fainterThan:true},{...measured[58],mag:12.8,band:'V',merr:null,upper_limit:true,fainterThan:true}];
            const own=[{...lt[0],mag:11.5,obscode:'TEST'}];
            window.upperFixture={measured,lt,own};
            window.pywebview={api:{backend_fetch_aavso_light_curve:async()=>({ok:true,otherObserversPoints:window.upperFixture.measured,userAavsoPoints:[],otherObserversUpperLimits:lt,userAavsoUpperLimits:own,networkStatus:'ok'})}};
            document.querySelector('#starid').value='SZ Lyn';window._STATE_CURVES.star='SZ Lyn';window._STATE_CURVES.aavsoLoadedForStar='';
            document.querySelector('#chkAavsoWidgetOthers').checked=true;document.querySelector('#chkAavsoWidgetUser').checked=true;
        }''')
        p.evaluate("async()=>await window.renderAavsoAndContributionWidget('SZ Lyn',true)")
        p.wait_for_function('(window._lastAavsoWidgetScreenPts||[]).filter(p=>p.upper_limit).length===3')
        assert p.evaluate('window._STATE_CURVES.aavsoOtherPoints.length')==90
        assert p.evaluate('(window._lastAavsoWidgetScreenPts||[]).filter(p=>p.upper_limit).every(p=>p.merr===null)')
        assert 'Fainter-than limits' in p.locator('#starImageCaption').inner_text() or p.evaluate('window.AstroLabUpperLimits.label()') in p.locator('#starImageCaption').inner_text()
        # Exercise the actual hover event: threshold wording, no uncertainty or mistaken detection.
        hover=p.evaluate('''()=>{const cv=document.querySelector('#dssFallbackCanvas'),pt=window._lastAavsoWidgetScreenPts.find(p=>p.upper_limit),r=cv.getBoundingClientRect();cv.dispatchEvent(new MouseEvent('mousemove',{bubbles:true,clientX:r.left+pt.x,clientY:r.top+pt.y}));return {expected:window.AstroLabUpperLimits.label(pt.mag),text:document.querySelector('#aavsoWidgetHoverTooltip').textContent}}''')
        assert hover['expected'] in hover['text'] and '±' not in hover['text'],hover
        p.evaluate("document.querySelector('#fpBandFilterSelect').value='TG';window.openFullPageLightCurveModal('aavso_combined')")
        p.wait_for_function('(window._lastFullPageScreenPts||[]).filter(p=>p.upper_limit).length===2')
        # Advanced display is always enabled in the redesigned UI; the original
        # analysis controls must be reachable directly. Classic has no UX switch.
        def disclose_advanced():
            if p.evaluate('!!window.AstroLabUXGuidance'):
                assert p.evaluate('window.AstroLabUXGuidance.expert===true')
                assert not p.locator('#uxgChartAdvanced').is_visible()
            controls=['fpXAxisUnitSelect','fpBandFilterSelect','fpBinningSelect','chkFpSigmaClip','btnFpTogglePhaseMode','btnFpDoublePeriod','btnRunLightCurveAnalysis']
            for id in controls:
                assert p.locator('#'+id).is_visible(), f'Chart tool {id} unreachable'
        disclose_advanced()
        # Actual select/change controls filter limits by band without sigma clipping or binning.
        p.locator('#fpBandFilterSelect').select_option('V');p.wait_for_function('(window._lastFullPageScreenPts||[]).filter(p=>p.upper_limit).length===1')
        p.locator('#fpBandFilterSelect').select_option('TG');p.wait_for_function('(window._lastFullPageScreenPts||[]).filter(p=>p.upper_limit).length===2')
        p.locator('#fpBinningSelect').select_option('30');p.wait_for_function('(window._lastFullPageScreenPts||[]).filter(p=>p.upper_limit).length===2')
        p.locator('#chkFpSigmaClip').check();p.wait_for_function('(window._lastFullPageScreenPts||[]).filter(p=>p.upper_limit).length===2')
        p.locator('#fpBinningSelect').select_option('0');p.locator('#chkFpSigmaClip').uncheck()
        before=p.evaluate('window.runFullPageLightCurveAnalysis()')
        assert before['count']==90 and before['ls']['significant']
        p.locator('#btnFpTogglePhaseMode').click();p.wait_for_function('window._fpPhaseModeActive')
        assert p.evaluate('(window._lastFullPageScreenPts||[]).filter(p=>p.upper_limit).length')==4
        assert p.evaluate('window.runFullPageLightCurveAnalysis()')==before
        p.locator('#btnFpTogglePhaseMode').click();p.wait_for_function('!window._fpPhaseModeActive')
        p.locator('#btnCloseFullPageLc').click()
        # A limit-only result stays visible and reports zero calculated detections.
        p.evaluate("window.upperFixture.measured=[]")
        p.evaluate("async()=>await window.renderAavsoAndContributionWidget('SZ Lyn',true)")
        p.wait_for_function('(window._lastAavsoWidgetScreenPts||[]).filter(p=>p.upper_limit).length===3')
        assert p.evaluate('window._STATE_CURVES.aavsoOtherPoints.length')==0
        assert p.evaluate('window._STATE_CURVES.aavsoHasEnoughData')
        assert p.evaluate('window.runFullPageLightCurveAnalysis().count')==0
        p.evaluate("window.openFullPageLightCurveModal('aavso_combined')")
        disclose_advanced()
        p.locator('#btnFpTogglePhaseMode').click();p.wait_for_function('!window._fpPhaseModeActive')
        assert p.locator('#fpPhaseStatus').is_visible()
        p.locator('#btnCloseFullPageLc').click()
        p.evaluate('window.resetAllCurvesOnClear()')
        assert p.evaluate('window._STATE_CURVES.aavsoOtherUpperLimits.length===0 && window._STATE_CURVES.aavsoUserUpperLimits.length===0')
        b.close();print('AAVSO_UPPER_LIMITS_FRONTEND_PASS (actual time and phase canvas, threshold tooltip, measured count and period, filters, limits-only, reset)')

if __name__=='__main__':main()
