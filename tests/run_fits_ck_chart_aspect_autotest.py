#!/usr/bin/env python3
"""Actual PRO FITS check-star chart: CSS/pixel aspect, resizing, theme, unchanged statistics/data."""
import argparse
import json
import math
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
DIFFS=[-.08, -.04, .01, .05, .025, .02, .10]
REJECTED=[False,False,False,False,False,False,True]
VALID=[v for v,r in zip(DIFFS,REJECTED) if not r]
MEAN=sum(VALID)/len(VALID)
RMS=math.sqrt(sum((v-MEAN)**2 for v in VALID)/len(VALID))
STATS=f'RMS = ±{RMS:.4f}m • N = {len(VALID)}'

def check(page, width, dpr, theme, *, baseline=False):
    page.wait_for_function("document.getElementById('proFitsCkCanvas').getBoundingClientRect().width>100")
    if not baseline:
        page.wait_for_function("""()=>{const c=document.getElementById('proFitsCkCanvas');const r=c.getBoundingClientRect();return Math.abs(c.width-r.width*devicePixelRatio)<=1&&Math.abs(c.height-r.height*devicePixelRatio)<=1;}""")
    snap=page.evaluate("""()=>{const c=document.getElementById('proFitsCkCanvas'),r=c.getBoundingClientRect();const ctx=c.getContext('2d');const t=ctx.getTransform();return {w:r.width,h:r.height,pw:c.width,ph:c.height,sx:t.a,sy:t.d,background:Array.from(ctx.getImageData(1,1,1,1).data),stats:document.getElementById('proFitsCkStats').textContent,series:window.ckFixture.ck_series,renderCalls:window.ckRenderCalls.slice(),labels:window.ckLabelCalls.slice(),title:document.querySelector('#proFitsCkBox strong').textContent}}""")
    assert snap['stats']==STATS,snap
    assert snap['series']==[dict(ck_diff=v,rejected=r) for v,r in zip(DIFFS, REJECTED)],snap
    if not baseline:
        assert abs(snap['pw']/snap['w']-snap['ph']/snap['h'])<.015,snap
        assert abs(snap['sx']-snap['sy'])<.015,snap
        assert 165<=snap['h']<=231,(width,snap)
        assert snap['w']<=width+1,snap
        assert len(snap['renderCalls'])==len(DIFFS),snap
        assert snap['labels'][1]=='0.00',snap
        pts=snap['renderCalls'];x0,y0,r0=pts[0];x1,y1,r1=pts[-1]
        # Every point is mapped linearly exactly as before; no changed value or rejection.
        for i,(x,y,r) in enumerate(pts):
            assert abs(x-(x0+(x1-x0)*i/(len(pts)-1)))<1e-6,snap
            assert abs(y-(y0+(y1-y0)*(DIFFS[i]-DIFFS[0])/(DIFFS[-1]-DIFFS[0])))<1e-6,snap
            assert r==(3.2 if REJECTED[i] else 2.8),snap
        assert (snap['background'][0]>200)==(theme=='light'),snap
    return {k:v for k,v in snap.items() if k not in ('series','renderCalls')}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--screenshots',type=Path);p.add_argument('--baseline',action='store_true');p.add_argument('--report',type=Path);a=p.parse_args();results=[]
    if a.screenshots:a.screenshots.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE') or None,args=['--no-sandbox','--disable-dev-shm-usage'])
        for dpr in (1,2):
            context=browser.new_context(viewport={'width':1920,'height':1080},device_scale_factor=dpr,reduced_motion='reduce')
            context.route('https://**/*',lambda route:route.abort());context.route('http://**/*',lambda route:route.abort())
            page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((ROOT/'Source_and_Build/pwa_mobile_and_electron/index.html').as_uri()+'?lang=ru',wait_until='domcontentloaded');page.wait_for_function('!!window.AstroLabUXShell')
            if page.locator('#btnCloseSplash').is_visible():page.locator('#btnCloseSplash').click()
            if page.locator('#uxgTourSkip').is_visible():page.locator('#uxgTourSkip').click()
            page.locator('#uxNav-fits').click();page.wait_for_function("window.AstroLabUXShell.currentRoute==='fits'")
            if page.locator('#uxFitsActivate').is_visible():page.locator('#uxFitsActivate').click()
            elif page.locator('#btnModeProFits').is_visible() and page.locator('#btnModeProFits').get_attribute('aria-selected')!='true':page.locator('#btnModeProFits').click()
            page.evaluate("""({diffs,rejected})=>{const c=document.getElementById('proFitsCkCanvas');const ctx=c.getContext('2d');let calls=[],labels=[];window.ckRenderCalls=calls;window.ckLabelCalls=labels;const fill=ctx.fillText.bind(ctx);ctx.fillText=(text,...rest)=>{labels.push(text);return fill(text,...rest)};const arc=ctx.arc.bind(ctx);const clear=ctx.clearRect.bind(ctx);ctx.arc=(x,y,r,...rest)=>{calls.push([x,y,r]);return arc(x,y,r,...rest)};ctx.clearRect=(...args)=>{calls.length=0;labels.length=0;return clear(...args)};const ck_series=diffs.map((ck_diff,i)=>({ck_diff,rejected:rejected[i]}));const res={ok:true,meta:{object:'C-K synthetic'},frames_read:7,frames_measured:6,exportable_count:0,aavso_eligible:false,rejection_summary:{},frames:[],ck_series};window.ckFixture=res;window.AstroLabProFits.renderResult(res);} """,{'diffs':DIFFS,'rejected':REJECTED})
            page.locator('#proFitsCkBox').scroll_into_view_if_needed();page.wait_for_timeout(150)
            if a.baseline:
                results.append({'width':1920,'dpr':dpr,'theme':'dark',**check(page,1920,dpr,'dark',baseline=True)})
                if a.screenshots:page.locator('#proFitsCkBox').screenshot(path=a.screenshots/f'before-{dpr}.png')
                context.close();continue
            for width,height in ((1920,1080),(1366,768),(1200,768),(390,844),(1920,1080)):
                page.set_viewport_size({'width':width,'height':height});page.wait_for_timeout(160)
                snap=check(page,width,dpr,'dark');results.append({'width':width,'dpr':dpr,'theme':'dark',**snap})
                if a.screenshots and width in (1920,1366,390):page.locator('#proFitsCkBox').screenshot(path=a.screenshots/f'dark-{width}-{dpr}.png')
            page.evaluate("document.getElementById('btnThemeLight').click()");page.wait_for_timeout(160)
            results.append({'width':1920,'dpr':dpr,'theme':'light',**check(page,1920,dpr,'light')})
            if a.screenshots:page.locator('#proFitsCkBox').screenshot(path=a.screenshots/f'light-1920-{dpr}.png')
            # Navigate away / return without recomputing science.
            page.locator('#uxNav-home').click();page.locator('#uxNav-fits').click();page.wait_for_timeout(160);check(page,1920,dpr,'light')
            page.evaluate("window.AstroLabProFits.renderResult({ok:true,meta:{},frames:[],ck_series:[{ck_diff:0,rejected:false}],rejection_summary:{}})")
            assert not page.locator('#proFitsCkBox').is_visible()
            page.set_viewport_size({'width':1366,'height':768});page.wait_for_timeout(150);assert not page.locator('#proFitsCkBox').is_visible()
            page.evaluate('window.AstroLabProFits.renderResult(window.ckFixture)');page.wait_for_timeout(150);assert page.locator('#proFitsCkBox').is_visible()
            page.evaluate("window.AstroLabProFits.renderResult({ok:false,error:'Synthetic failure'})");page.wait_for_timeout(100);assert not page.locator('#proFitsCkBox').is_visible()
            assert not errors,errors
            context.close()
        browser.close()
    if a.report:a.report.write_text(json.dumps(results,indent=2,ensure_ascii=False))
    print('FITS_CK_CHART_ASPECT_PASS',json.dumps(results,ensure_ascii=False))

if __name__=='__main__':main()
