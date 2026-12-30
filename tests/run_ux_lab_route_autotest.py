#!/usr/bin/env python3
"""Actual redesigned Lab with known synthetic period; tests real controls and pixels."""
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
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000})
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        p.locator('#uxNav-lab').click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='lab'")
        # Same known sine fixture as original independent numerical test. No remote request.
        p.evaluate('''async()=>{const jd0=2461360.0,trueP=.1205;const pulsPts=Array.from({length:90},(_,i)=>{const t=jd0+i*.0072;return {jd:t,mag:9+.4*Math.sin(2*Math.PI*(t-jd0)/trueP),merr:.012,band:'TG',mtype:'STD',time_scale:'JD_UTC',source:'AAVSO_AID_DELIM',obscode:'OBS1'}});window.__labFixture=pulsPts;document.querySelector('#starid').value='SZ Lyn';window._STATE_CURVES.star='SZ Lyn';window._STATE_CURVES.aavsoLoadedForStar='';window.pywebview={api:{backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:true,otherObserversPoints:pulsPts,userAavsoPoints:[],networkStatus:'ok'})}};window._STATE_CURVES.aavsoOtherPoints=pulsPts;window._STATE_CURVES.aavsoHasEnoughData=true;await window.renderAavsoAndContributionWidget('SZ Lyn',true)}''')
        p.locator('#uxLabExpand').click();p.locator('#fullPageLightCurveModal').wait_for(state='visible')
        p.wait_for_function('window._lastFullPageScreenPts?.length>10')
        canvas=p.locator('#fullPageLightCurveCanvas');before=canvas.evaluate('e=>e.toDataURL()')
        assert p.evaluate('window.AstroLabUXGuidance.expert===true')
        assert not p.locator('#uxgChartAdvanced').is_visible()
        for control in ('fpXAxisUnitSelect','fpBandFilterSelect','fpBinningSelect','chkFpSigmaClip','btnFpTogglePhaseMode','btnRunLightCurveAnalysis'):
            assert p.locator('#'+control).is_visible(),control
        p.locator('#btnRunLightCurveAnalysis').click();p.locator('#lcAnalysisResultPanel .lc-metric-pill').first.wait_for()
        panel=p.locator('#lcAnalysisResultPanel');assert panel.is_visible();assert any(x in panel.inner_text() for x in ('2.8','2.9','0.12'))
        assert panel.evaluate('e=>getComputedStyle(e).maxHeight')=='none' and panel.evaluate('e=>getComputedStyle(e).overflowY')=='visible'
        phase=p.locator('#btnFpTogglePhaseMode');label=phase.inner_text();phase.click();p.wait_for_function('window._fpPhaseModeActive===true')
        assert label!=phase.inner_text();assert canvas.evaluate('e=>e.toDataURL()')!=before
        p.locator('#btnFpDoublePeriod').click();assert p.evaluate('window._fpPhaseModeActive===true')
        phase.click();p.wait_for_function('window._fpPhaseModeActive===false');assert phase.inner_text()==label
        p.locator('#fpBandFilterSelect').select_option('TG');p.locator('#fpBinningSelect').select_option('30');p.locator('#chkFpSigmaClip').check()
        p.wait_for_function('(img)=>document.querySelector("#fullPageLightCurveCanvas").toDataURL()!==img',arg=before)
        p.locator('#fpBinningSelect').select_option('0');p.locator('#chkFpSigmaClip').uncheck()
        # The approved magnitude scales isolate relative and standard measurements before UI analysis.
        n=p.evaluate('window.__labFixture.length')
        raw_mixed=p.evaluate("""()=>window.AstroLabLightCurveLab.analyze([...window.__labFixture,...window.__labFixture.map(p=>({...p,mtype:'DIF'}))],{band:'TG',requireCompatibleInput:true})""")
        assert raw_mixed['count']==2*n and raw_mixed['triggers'][0]['code']=='MIXED_SERIES' and not raw_mixed['ok'],raw_mixed
        p.evaluate("window._STATE_CURVES.aavsoOtherPoints=[...window.__labFixture,...window.__labFixture.map(p=>({...p,mtype:'DIF'}))]")
        separated=p.evaluate('window.runFullPageLightCurveAnalysis()')
        assert separated['selection']['magnitudeScale']=='STD' and separated['selection']['hiddenScaleCount']==n and separated['count']==n and not separated['selection']['incompatible'],separated
        phase.click();p.wait_for_function('window._fpPhaseModeActive===true')
        phase.click();p.wait_for_function('window._fpPhaseModeActive===false')
        # Within the same selected scale, incompatible time standards still block analysis and phase.
        p.evaluate("window._STATE_CURVES.aavsoOtherPoints=[...window.__labFixture,...window.__labFixture.map(p=>({...p,time_scale:'HJD_TT'}))]")
        mixed=p.evaluate('window.runFullPageLightCurveAnalysis()');assert mixed['triggers'][0]['code']=='MIXED_SERIES' and mixed['count']==2*n and mixed['selection']['usedCount']==0,mixed
        phase.click();assert not p.evaluate('window._fpPhaseModeActive') and p.locator('#fpPhaseStatus').is_visible()
        p.locator('#btnOpenLcHelpModal').click();assert p.locator('#lcLabHelpModal').is_visible();p.locator('#btnAckLcLabHelpModal').click();p.locator('#lcLabHelpModal').wait_for(state='hidden')
        p.locator('#btnOpenLcHelpModal').click();p.locator('#lcLabHelpModal').wait_for(state='visible');p.locator('#btnCloseLcLabHelpModal').click();p.locator('#lcLabHelpModal').wait_for(state='hidden')
        p.locator('#btnCloseFullPageLc').click();assert not p.locator('#fullPageLightCurveModal').is_visible()
        assert p.evaluate("window.AstroLabUXShell.currentRoute==='lab'")
        assert not errors,errors
        print('UX_LAB_ROUTE_PASS known period, actual phase/time, double period, filters change pixels, mixed series gate, help, close')
        b.close()
if __name__=='__main__':main()
