#!/usr/bin/env python3
"""Actual Classic/UX regression for owner-approved selected-layer scientific scope.
Synthetic measurements only; no external connections, no AAVSO submission.
Real layer toggles and analysis/phase clicks, no forced click through a modal.
"""
from pathlib import Path
import math,json,os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'

def main():
 with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000})
    ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(12000)
    p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:
        # Route/step changes render asynchronously. Use the genuine navigation,
        # then wait for the real, permanently available FITS control rather
        # than sampling its visibility in the middle of the transition.
        p.locator('#uxNav-fits').wait_for(state='visible')
        real_route(p,'session')
        real_step(p,0)
    p.locator('#btnModeProFits').wait_for(state='visible',timeout=12000)
    p.locator('#btnModeProFits').click()
    p.wait_for_function("document.querySelector('#btnModeProFits').getAttribute('aria-selected')==='true'")
    p.evaluate('''async()=>{const frames=Array.from({length:10},(_,i)=>({filename:'q'+i+'.fit',jd_mid:2461359.1+i*.0072,mag:9.1+.05*i,merr:.02,filter:'TG',rejected:false}));
       const hdr='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
       const rows=frames.map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag,.02,100,100,'20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_VSP',f.jd_mid,'TG','STD','NO','NO'].join(','));
       const other=Array.from({length:20},(_,i)=>({jd:2461358.2+i*.012,mag:10+.06*Math.sin(i),merr:.05,band:'TG',mtype:'STD',time_scale:'JD_UTC',source:'AAVSO_AID_DELIM',obscode:'SYNTHETIC'}));
       const hiddenOwn=Array.from({length:4},(_,i)=>({...other[i],jd:2461350+i*.01,mag:20+i,obscode:'TEST'}));
       const limit=(pt,mag)=>({...pt,mag,merr:null,upper_limit:true,fainterThan:true});
       const data={other,hiddenOwn,otherLimits:[limit(other[0],14.5)],ownLimits:[limit(hiddenOwn[0],15.5)]};
       window.scopeQA=data;
       window.pywebview={api:{backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:true,otherObserversPoints:data.other,userAavsoPoints:data.hiddenOwn,otherObserversUpperLimits:data.otherLimits,userAavsoUpperLimits:data.ownLimits,networkStatus:'ok'})}};
       document.querySelector('#starid').value='W UMa';document.querySelector('#obscode').value='TEST';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});
       const fixture={ok:true,meta:{object:'W UMa'},frames_read:10,frames_measured:10,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:hdr+'\\n'+rows.join('\\n')+'\\n',bin_minutes:0};
       data.currentFixture=fixture;window.AstroLabProFits.renderResult(fixture);window._STATE_CURVES.aavsoLoadedForStar='';await window.renderAavsoAndContributionWidget('W UMa',true)}''')
    def ack():
        for _ in range(3):
            top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
            if not top:break
            p.locator('#'+top[1]).click();p.locator('#'+top[0]).wait_for(state='hidden')
    ack()
    if ux:p.locator('#uxNav-lab').click()
    opener='#uxLabExpand' if ux else '#btnLabCtaPillMiniChart'
    def close():
        p.locator('#btnCloseFullPageLc').click();p.locator('#fullPageLightCurveModal').wait_for(state='hidden')
    def toggle(id,value):
        q=p.locator('#'+id);q.check() if value else q.uncheck()
    def open_lab():
        p.locator(opener).click();p.locator('#fullPageLightCurveModal').wait_for(state='visible')
        p.locator('#fpBandFilterSelect').select_option('TG');p.locator('#fpBinningSelect').select_option('0');p.locator('#chkFpSigmaClip').uncheck()
    def analyze(n,band='TG',limits=None,mixed=False,range_=None):
        p.locator('#fpBandFilterSelect').select_option(band)
        p.locator('#btnRunLightCurveAnalysis').click()
        p.wait_for_function("""n=>{const a=window._lastLcAnalysisAudit;return a?.res?.selection && a.rawCount!=null && a.res.selection.filteredCount===n && !!document.querySelector('#lcAnalysisLayerScope')?.textContent}""",arg=n)
        # The audit is assigned synchronously, while the actual canvas may render
        # on a later animation frame or refresh callback. Await the exact new
        # marker counts, never accept the previous plot after a scope change.
        try:
            p.wait_for_function("""x=>{const a=window._lastFullPageScreenPts||[];return a.filter(v=>!v.upper_limit).length===x[0]&&(x[1]===null||a.filter(v=>v.upper_limit).length===x[1])}""",arg=[n,limits])
        except Exception:
            print('LAYER_CANVAS_SETTLE_FAILED',p.evaluate("""()=>({audit:window._lastLcAnalysisAudit?.res?.selection,points:(window._lastFullPageScreenPts||[]).length,limits:(window._lastFullPageScreenPts||[]).filter(v=>v.upper_limit).length,mode:window._STATE_CURVES.fullPageMode,others:document.querySelector('#chkAavsoWidgetOthers').checked,own:document.querySelector('#chkAavsoWidgetUser').checked})"""));raise
        r=p.evaluate("""()=>{const a=window._lastLcAnalysisAudit;return {rawCount:a.rawCount,count:a.res.count,selection:a.res.selection,stats:a.res.stats,period:a.res.ls,triggers:a.res.triggers||[],visible:(window._lastFullPageScreenPts||[]).filter(x=>!x.upper_limit).length,limits:(window._lastFullPageScreenPts||[]).filter(x=>x.upper_limit).length,notice:document.querySelector('#lcAnalysisLayerScope').textContent}}""")
        assert r['selection']['filteredCount']==n and r['rawCount']==r['selection']['rawCount'],r
        assert r['selection']['usedCount']==(0 if mixed else n),r
        assert r['visible']==n,(n,r)
        if limits is not None:assert r['limits']==limits,r
        assert r['notice'].strip() and r['selection']['summary'].strip(),r
        if mixed:
            assert r['stats'] is None and not r['period']['significant'] and any(t['code']=='MIXED_SERIES' for t in r['triggers']),r
            assert not r['period']['bestPeriodDays'],r
        elif n:
            assert r['count']==n and r['stats'] is not None,r
            assert str(n) in r['notice'],r
        else:
            assert r['count']==0 and r['stats'] is None and not r['period']['significant'],r
        if range_ is not None:
            assert math.isclose(r['selection']['jdMin'],range_[0],rel_tol=0,abs_tol=1e-6) and math.isclose(r['selection']['jdMax'],range_[1],rel_tol=0,abs_tol=1e-6),r
        return r
    def stale_gone(old_count):
        # A previous result must not remain as if applicable after changing scope.
        p.wait_for_function("""n=>{const a=window._lastLcAnalysisAudit;return !a?.res || a.res.selection?.usedCount!==n}""",arg=old_count)
        assert not p.evaluate('window._fpDetectedPeriodDays>0 && !window._lastLcAnalysisAudit'), 'stale period after invalidated analysis'
    def reload_data(js):
        p.evaluate(js)
        p.locator('#btnReloadAavsoCurve').click()
        p.wait_for_function("""()=>{const a=window._STATE_CURVES.aavsoOtherPoints,b=window.scopeQA.other;const k=x=>[x.jd,x.mag,x.band,x.mtype,x.time_scale].join('|');return a.length===b.length&&a.map(k).sort().join(';')===b.map(k).sort().join(';')}""")
        ack()
    # Full-page controls inherit real miniature-layer selection, no forced clicks.
    toggle('chkAavsoWidgetOthers',True);toggle('chkAavsoWidgetUser',True)
    p.wait_for_function("(window._lastAavsoWidgetScreenPts||[]).filter(x=>!x.upper_limit).length===30")
    open_lab();both=analyze(30,limits=2,range_=(2461358.2,2461359.1648));close()
    toggle('chkAavsoWidgetOthers',False);stale_gone(30)
    open_lab();own=analyze(10,limits=1,range_=(2461359.1,2461359.1648));close()
    toggle('chkAavsoWidgetUser',False);stale_gone(10)
    # Classic's chart opener may correctly be hidden when both layers are off.
    # Actual unchecked controls must clear plot/audit; direct analysis is separate supplementary engine assertion.
    p.wait_for_function("(window._lastAavsoWidgetScreenPts||[]).length===0")
    if p.locator(opener).is_visible():
        open_lab();none=analyze(0,limits=0);close()
    else:
        none=p.evaluate("window.runFullPageLightCurveAnalysis()");assert none['count']==0 and none['stats'] is None and not none['ls']['significant'] and none['selection']['usedCount']==0,none
    toggle('chkAavsoWidgetOthers',True)
    open_lab();foreign=analyze(20,limits=1,range_=(2461358.2,2461358.428));close()
    assert both['stats']['amplitudeMag']>own['stats']['amplitudeMag']>foreign['stats']['amplitudeMag'],(both,own,foreign)
    assert foreign['selection']['jdMin']>2461350,'hidden remote own sentinel must not enter the analysis'
    toggle('chkAavsoWidgetUser',True);stale_gone(20)
    # Change mocked backend response, trigger the original real AID reload; preserve exact data provenance.
    reload_data("""()=>{const d=window.scopeQA;d.baseOther=d.other.slice();d.other=[...d.baseOther,{...d.baseOther[0],jd:2461358.6,band:'V',mag:17}]}""")
    open_lab();tg=analyze(30,limits=2);assert tg['selection']['rawCount']==31,tg
    mixed=analyze(31,band='ALL',limits=2,mixed=True);close()
    reload_data("""()=>{const d=window.scopeQA;d.other=[...d.baseOther,{...d.baseOther[0],jd:2461358.6,mtype:'DIF',mag:17}]}""")
    open_lab();std=analyze(30,limits=2);assert std['selection']['magnitudeScale']=='STD' and std['selection']['hiddenScaleCount']==1,std
    p.locator('#fpMagnitudeScaleSelect').select_option('DIF')
    p.wait_for_function("window._lastFullPageScreenPts?.length===1 && window._lastFullPageScreenPts[0].seriesKey.split('|')[1]==='DIF'")
    p.locator('#btnRunLightCurveAnalysis').click()
    p.wait_for_function("window._lastLcAnalysisAudit?.res?.selection?.magnitudeScale==='DIF'")
    dif=p.evaluate("window._lastLcAnalysisAudit.res");assert dif['selection']['rawCount']==1 and dif['selection']['filteredCount']==1 and not dif['ls']['significant'],dif
    p.locator('#fpMagnitudeScaleSelect').select_option('STD');close()
    reload_data("""()=>{const d=window.scopeQA;d.other=[...d.baseOther,{...d.baseOther[0],jd:2461358.6,time_scale:'HJD_UTC',mag:17}]}""")
    open_lab();analyze(31,limits=2,mixed=True);close()
    # A strong independent period on the foreign layer must disappear when hidden;
    # phase analysis must not silently use previously cached period.
    reload_data("""()=>{const d=window.scopeQA,b=2461358.2;d.other=Array.from({length:90},(_,i)=>({...d.baseOther[0],jd:b+i*.0072,mag:10+.4*Math.sin(2*Math.PI*i*.0072/.1205)}))}""")
    toggle('chkAavsoWidgetUser',False)
    open_lab();res=analyze(90,limits=1);assert res['period']['significant'],res
    p.locator('#btnFpTogglePhaseMode').click();p.wait_for_function('window._fpPhaseModeActive');close()
    toggle('chkAavsoWidgetOthers',False);toggle('chkAavsoWidgetUser',True);stale_gone(90)
    open_lab();own_again=analyze(10,limits=1)
    assert not own_again['period']['significant'],own_again
    p.locator('#btnFpTogglePhaseMode').click();p.wait_for_function('!window._fpPhaseModeActive && !(window._fpDetectedPeriodDays>0)')
    assert p.locator('#fpPhaseStatus').is_visible();close()
    # Real own-only chart: local history and current controls work independently.
    p.evaluate("""()=>{const points=Array.from({length:9},(_,i)=>({star:'W UMa',jd:2461357.1+i*.012,mag:11+.02*i,merr:.03,band:'TG',mtype:'STD',time_scale:'JD_UTC',obscode:'TEST',source:'existing_extended'}));window.applyAstroLabJournalDb({sessions:[],points});window.renderUserOnlyLightCurveCard();}""")
    toggle('chkLayerCurrentSession',True);toggle('chkLayerLocalHistory',True)
    user_open=p.locator('#btnLabCtaPillUserChart');user_open.click();p.wait_for_function("window._STATE_CURVES.fullPageMode==='user_only'")
    user_all=analyze(19,limits=0);close()
    toggle('chkLayerCurrentSession',False);stale_gone(19);user_open.click();user_history=analyze(9,limits=0);close()
    toggle('chkLayerCurrentSession',True);toggle('chkLayerLocalHistory',False);stale_gone(9);user_open.click();user_current=analyze(10,limits=0);close()
    assert p.locator('#btnConvert').is_disabled()
    print('SELECTED_LAYER_SCOPE_PASS',json.dumps({'combined':[both['selection'],own['selection'],foreign['selection']], 'none':none.get('selection'), 'local_only':[user_all['selection'],user_history['selection'],user_current['selection']], 'incompatible_rejected':True,'upper_limits_excluded':True,'stale_period_cleared':True},ensure_ascii=False))
    b.close()
if __name__=='__main__':main()
