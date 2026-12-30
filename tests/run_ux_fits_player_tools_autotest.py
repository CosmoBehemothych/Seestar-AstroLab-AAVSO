#!/usr/bin/env python3
"""Shared Classic/UX actual FITS manual roles, Mini/Fullscreen frame and track tool controls.
Synthetic 5-frame preview and native analysis bridge. Never exports an observation."""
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
    b=pw.chromium.launch(**opts);ctx=b.new_context(viewport={'width':1500,'height':1000})
    ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort());p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(INDEX.as_uri(),wait_until='domcontentloaded');ux=p.evaluate('!!window.AstroLabUXShell')
    if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
    if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
    if ux:
        assert p.locator('#uxNav-fits').is_visible();p.locator('#uxNav-fits').click()
        p.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'")
        if p.locator('#uxFitsActivate').is_visible():p.locator('#uxFitsActivate').click()
        else:p.locator('#btnModeProFits').click()
    else:p.locator('#btnModeProFits').click()
    assert p.locator('#btnModeProFits').get_attribute('aria-selected')=='true'
    p.evaluate('''()=>{const preview=document.createElement('canvas');preview.width=400;preview.height=600;const g=preview.getContext('2d');g.fillStyle='#111';g.fillRect(0,0,400,600);g.fillStyle='#fff';const marks=[[.2,.3],[.6,.7],[.7,.2],[.33,.6]];for(const [x,y] of marks){g.beginPath();g.arc(x*400,y*600,3,0,Math.PI*2);g.fill()}
       const frames=Array.from({length:5},(_,i)=>({filename:'qa'+i+'.fit',jd_mid:2461360.493+i*.01,mag:7.8+i*.1,merr:.02,filter:'TG',preview_jpeg:preview.toDataURL(),registration_reference:'qa0.fit',frame_shape:[600,400],r_ap_px:4,peak_adu:3000,rejected:false,overlay_stars:[],detected_stars:marks.map(([nx,ny])=>({nx,ny})),registration:{matrix:[1,0,0,1,0,0]}}));
       const hdr='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR,Source,JD Mid,Band,MTYPE,TRANS,Export Eligible';
       const rows=frames.map(f=>['W UMa','Non-reference star','145.939','55.953','3','/',f.mag,.02,100,100,'20s','2026.11.15 23:50:00',f.jd_mid-.000115741,'','2026.11.15 23:50:20',f.jd_mid+.000115741,'','true','20','FITS_RELATIVE',f.jd_mid,'TG','STD','NO','NO'].join(','));
       const res={ok:true,meta:{object:'W UMa',full_shape:[600,400],pixel_scale_arcsec:2},frames_read:5,frames_measured:5,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames,csv_text:hdr+'\\n'+rows.join('\\n')+'\\n',bin_minutes:0};
       const q=window.__fitPlayerQA={payloads:[],res};window.pywebview={api:{backend_choose_fits_folder:async()=>({ok:true,folder:'QA-folder/frames'}),backend_analyze_fits_folder:async x=>{q.payloads.push(x);return q.res},backend_fetch_aavso_light_curve:async()=>({ok:true,hasAavsoData:false,otherObserversPoints:[],userAavsoPoints:[]}),save_store_item:async()=>true}};
       document.querySelector('#starid').value='W UMa';document.querySelector('#obscode').value='TEST';document.querySelector('#chart').value='QA';Object.assign(window.STATE,{catalogStarName:'W UMa',catalogRa:145.939,catalogDec:55.953,simbadCatalogLoaded:true,isConversionBlockedByMismatch:false})}''')
    p.locator('#btnProSelectFitsFolder').click();p.wait_for_function('window.__fitPlayerQA.payloads.length===1&&window.AstroLabProFits._getState().previewFrames.length===5')
    def state(expr):return p.evaluate('()=>{const s=window.AstroLabProFits._getState();return '+expr+'}')
    def ack():
        for i in range(3):
            el=p.evaluate('''()=>[['calibrationGuardModal','btnAckCalibGuardModal'],['lowAltWarningModal','btnAckLowAltModal']].filter(([id])=>{let e=document.getElementById(id);return e?.classList.contains('open')&&e.getClientRects().length}).sort((a,b)=>(parseInt(getComputedStyle(document.getElementById(b[0])).zIndex)||0)-(parseInt(getComputedStyle(document.getElementById(a[0])).zIndex)||0))[0]||null''')
            if not el:break
            p.locator('#'+el[1]).click();p.locator('#'+el[0]).wait_for(state='hidden')
    ack();canvas=p.locator('#proFitsCanvas');canvas.wait_for(state='visible')
    def star(nx,ny):
        pos=canvas.evaluate('(e,p)=>{const r=e.getBoundingClientRect(),s=Math.min(r.width/e.width,r.height/e.height);return {x:(r.width-e.width*s)/2+p[0]*e.width*s,y:(r.height-e.height*s)/2+p[1]*e.height*s}}',[nx,ny]);canvas.click(position=pos)
    role=p.locator('#proFitsClickRole')
    role.select_option('target');star(.2,.3);assert state('s.customStars.target!=null && !s.customStars.target.identity_verified')
    assert p.locator('#btnProApplyCustomStars').is_disabled()
    role.select_option('comp');star(.6,.7);assert state('s.customStars.comps.length===1')
    role.select_option('check');star(.7,.2);assert state('s.customStars.check!=null')
    role.select_option('exclude');star(.33,.6);assert state('s.customStars.excluded.length===1')
    assert p.locator('#btnProDirectConvertAavso').is_disabled(),'manual selections never confer export eligibility'
    p.locator('#btnProApplyCustomStars').click();p.wait_for_function('window.__fitPlayerQA.payloads.length===2');x=p.evaluate('window.__fitPlayerQA.payloads[1].customStars');assert x['target'] and len(x['comps'])==1 and x['check'] and len(x['excluded'])==1;ack()
    p.locator('#btnProRemoveStar').click();assert role.input_value()=='remove';star(.2,.3);assert state('s.customStars.target===null') and p.locator('#btnProApplyCustomStars').is_disabled()
    p.locator('#btnProClearSelections').click();assert state('!s.customStars.target&&!s.customStars.check&&!s.customStars.comps.length&&!s.customStars.excluded.length')
    p.locator('#btnProResetCustomStars').click();p.wait_for_function('window.__fitPlayerQA.payloads.length===3');assert p.evaluate('window.__fitPlayerQA.payloads[2].customStars===null');ack()
    p.locator('#chkProMiniInvert').check();assert p.locator('#chkProLbInvert').is_checked();p.locator('#chkProMiniInvert').uncheck();assert not p.locator('#chkProLbInvert').is_checked()
    p.locator('#chkProMiniTrail').check();assert p.locator('#chkProLbTrail').is_checked();p.locator('#chkProMiniTrail').uncheck();assert not p.locator('#chkProLbTrail').is_checked()
    p.locator('#chkProShowApertures').uncheck();assert not p.locator('#chkProLbShowApertures').is_checked();p.locator('#chkProShowApertures').check()
    p.locator('#chkProStabilizeAnim').uncheck();assert not p.locator('#chkProLbStabilizeAnim').is_checked();p.locator('#chkProStabilizeAnim').check()
    p.locator('#proFitsFrameSlider').fill('0');p.locator('#btnProMiniTrack').click();assert state('s.lbCometMode')
    star(.2,.3);assert state('s.lbCometPts.length===1')
    p.locator('#proFitsFrameSlider').fill('1');star(.6,.7);assert state('s.lbCometPts.length===2')
    p.locator('#btnProMiniTrackClear').click();assert state('!s.lbCometMode&&!s.lbCometPts.length')
    p.locator('#btnProFullscreenViewer').click();p.locator('#proFitsLightboxModal').wait_for(state='visible')
    p.locator('#proFitsLbSlider').fill('2');assert state('s.frameIdx===2')
    p.locator('#btnProLbNext').click();assert state('s.frameIdx===3');p.locator('#btnProLbPrev').click();assert state('s.frameIdx===2')
    p.locator('#proFitsLbAnimFps').select_option('8');p.locator('#btnProLbPlayPause').click();p.wait_for_function('window.AstroLabProFits._getState().playing && window.AstroLabProFits._getState().frameIdx!==2')
    p.locator('#btnProLbPlayPause').click();held=state('s.frameIdx');p.wait_for_timeout(300);assert not state('s.playing') and held==state('s.frameIdx')
    p.locator('#btnCloseProLightboxBottom').click();p.locator('#proFitsLightboxModal').wait_for(state='hidden')
    p.locator('#btnProSendToLabAndAavso').click();p.locator('#fullPageLightCurveModal').wait_for(state='visible');assert p.locator('#btnProDirectConvertAavso').is_disabled();p.locator('#btnCloseFullPageLc').click()
    assert not errors,errors
    print('UX_FITS_PLAYER_TOOLS_PASS 4 roles, apply/recalc/clear/reset, mini/full sync, two-click track+clear, full player controls, Lab transfer remains nonexportable')
    b.close()
if __name__=='__main__':main()
