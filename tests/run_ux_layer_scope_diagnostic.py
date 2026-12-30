#!/usr/bin/env python3
"""Read-only hypothesis check: actual display filter vs actual Auto-Analyze numeric scope.
Synthetic 10 user FITS diagnostic points and 20 foreign TG points, no actual AAVSO access.
Report both counts; no unapproved decision about what the UX ought to do."""
from pathlib import Path
import json,os
from playwright.sync_api import sync_playwright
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
    if ux:assert p.locator('#uxNav-fits').is_visible();p.locator('#uxNav-session').click()
    p.locator('#btnModeProFits').click()
    p.evaluate('''async()=>{const frames=Array.from({length:10},(_,i)=>({filename:'q'+i+'.fit',jd_mid:2461359.1+i*.0072,mag:9.1+.05*i,merr:.02,filter:'TG',rejected:false}));
       const hdr='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
       const rows=frames.map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag,.02,100,100,'20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid,'TG','STD','NO','NO'].join(','));
       const other=Array.from({length:20},(_,i)=>({jd:2461358.2+i*.012,mag:10+.06*Math.sin(i),merr:.05,band:'TG',mtype:'STD',time_scale:'JD_UTC',source:'AAVSO_AID_DELIM',obscode:'SYNTHETIC'}));
       window.pywebview={api:{backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:true,otherObserversPoints:other,userAavsoPoints:[],networkStatus:'ok'})}};
       document.querySelector('#starid').value='W UMa';document.querySelector('#obscode').value='TEST';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false});
       window.AstroLabProFits.renderResult({ok:true,meta:{object:'W UMa'},frames_read:10,frames_measured:10,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:hdr+'\\n'+rows.join('\\n')+'\\n',bin_minutes:0});window._STATE_CURVES.aavsoLoadedForStar='';await window.renderAavsoAndContributionWidget('W UMa',true)}''')
    for _ in range(3):
        top=p.evaluate("""()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{const e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null""")
        if not top:break
        p.locator('#'+top[1]).click();p.locator('#'+top[0]).wait_for(state='hidden')
    if ux:p.locator('#uxNav-lab').click()
    def analyze():
        if ux:p.locator('#uxLabExpand').click()
        else:p.locator('#btnLabCtaPillMiniChart').click()
        p.locator('#fullPageLightCurveModal').wait_for(state='visible');p.locator('#fpBandFilterSelect').select_option('TG');p.locator('#fpBinningSelect').select_option('0');p.locator('#chkFpSigmaClip').uncheck();p.locator('#btnRunLightCurveAnalysis').click()
        p.locator('#lcAnalysisResultPanel .lc-metric-pill').first.wait_for();p.wait_for_function('!!window._lastLcAnalysisAudit?.res')
        r=p.evaluate('()=>({rawCount:window._lastLcAnalysisAudit.rawCount,count:window._lastLcAnalysisAudit.res.count,amplitude:window._lastLcAnalysisAudit.res.stats?.amplitudeMag??null,visibleCount:window._lastFullPageScreenPts?.length??null})')
        p.locator('#btnCloseFullPageLc').click();return r
    p.locator('#chkAavsoWidgetOthers').check();p.locator('#chkAavsoWidgetUser').check();p.wait_for_function("window._lastAavsoWidgetScreenPts?.some(x=>String(x.label).startsWith('AAVSO ('))")
    before=analyze();p.locator('#chkAavsoWidgetOthers').uncheck();p.wait_for_function("window._lastAavsoWidgetScreenPts?.length>0&&!window._lastAavsoWidgetScreenPts.some(x=>String(x.label).startsWith('AAVSO ('))")
    after=analyze();assert before['count']>0 and after['count']>0 and before['visibleCount']>after['visibleCount'],(before,after)
    print('LAYER_SCOPE_DIAGNOSTIC',json.dumps({'all_layers':before,'foreign_hidden':after,'analysis_changed':before['count']!=after['count'],'interpretation':'display-only' if before['count']==after['count'] else 'analysis scope follows selection'},ensure_ascii=False))
    b.close()
if __name__=='__main__':main()
