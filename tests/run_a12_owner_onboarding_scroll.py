#!/usr/bin/env python3
"""Actual Chromium #14/16/17/19 user feedback checks, offline, eight locales."""
from pathlib import Path
import os,json
from playwright.sync_api import sync_playwright
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
LANGS=('ru','en','es','de','fr','cs','zh','ber')
ROUTES=('radar','radar','radar','radar','session','session','lab','session','observations')
ANCHORS=('#v6ScopeSelectorBox,#headerScopeSelect','.v6-vis-checkboxes-row,#v6ChkVisCity','.v6-target-coords-bar,#v6RadarSearch','.exp-highlight-pill,#v6RadarSearch','#starid,#btnFetchAll,#uxStep-0','#btnSelectPerFrameFolder,#btnProSelectFitsFolder,#uxStep-1','#uxLabExpand,#starImageBox,#uxNav-lab','#btnProSelectFitsFolder,#proCatalogStarsMini,#uxSessionChooseFitsFolder,#uxNav-fits','#btnObsTabConversions,#uxNav-observations,#btnOpenObsTracker')
with sync_playwright() as pw:
    opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
    browser=pw.chromium.launch(**opts)
    result=[]
    for lang in LANGS:
        ctx=browser.new_context(viewport={'width':1366,'height':768},reduced_motion='reduce')
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
        p=ctx.new_page();p.set_default_timeout(12000)
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded')
        p.wait_for_function('window.AstroLabUXGuidance && window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        p.locator('#splashModal').wait_for(state='hidden')
        p.evaluate("""lang=>{const s=document.querySelector('#langSelect');s.value=lang;s.dispatchEvent(new Event('change',{bubbles:true}));}""",lang)
        p.wait_for_function('(lang)=>window.AstroLabUX.lang()===lang',arg=lang)
        assert p.locator('#uxgBasic,#uxgPro,#uxgMode').count()==0 and p.locator('html').get_attribute('data-astrolab-ux-expert')=='true'
        assert p.locator('#uxNav-fits').is_visible()
        mode=lambda:p.evaluate("[...document.querySelectorAll('#astrolabModeSwitch button')].map(e=>[e.id,e.getAttribute('aria-selected')])")
        before=mode()
        p.locator('#uxgTourStart').click()
        for i,(route,sel) in enumerate(zip(ROUTES,ANCHORS)):
            p.wait_for_function("(x)=>window.AstroLabUXGuidance.tourStep===x",arg=i)
            assert p.evaluate('window.AstroLabUXShell.currentRoute')==route
            try:
                p.wait_for_function("(sel)=>document.querySelector('[data-uxg-tour-anchor=true]')?.matches(sel)",arg=sel)
            except Exception:
                print('ANCHOR FAILURE',lang,i,route,sel,p.evaluate("document.querySelector('[data-uxg-tour-anchor=true]')?.outerHTML?.slice(0,200)"),flush=True);raise
            assert p.locator('#uxgTourText').inner_text().strip()
            if i in (4,5):assert p.evaluate('window.AstroLabUXSession.currentStep')==i-4
            if lang=='ru' and i==1:
                assert '20°' in p.locator('#uxgTourText').inner_text() and '15°' in p.locator('#uxgTourText').inner_text()
            p.locator('#uxgTourNext').click()
        assert mode()==before and p.locator('#uxgTour').is_hidden()
        p.locator('#uxNav-home').click();p.locator('#uxgTourReplay').click()
        p.wait_for_function('window.AstroLabUXGuidance.tourStep===0')
        p.keyboard.press('Escape');assert p.locator('#uxgTour').is_hidden()
        # Real guides, unmodified lesson materials. Find naturally overflowing slides at desktop 1366x768.
        p.locator('#uxNav-learn').click()
        scrolled=[]
        for opener,modal,n,tab in [('uxGuideStart','beginnerGuidePresentationModal',21,'.beginner-slide-tab'),('uxGuideGraphs','graphGuideModal',8,'.beginner-slide-tab')]:
            p.locator('#'+opener).click()
            m=p.locator('#'+modal);m.wait_for(state='visible')
            body=m.locator('.beginner-guide-body')
            assert body.evaluate("e=>['auto','scroll'].includes(getComputedStyle(e).overflowY)")
            for i in range(min(n,m.locator(tab).count())):
                m.locator(tab).nth(i).click();p.wait_for_timeout(120)
                if body.evaluate('e=>e.scrollHeight>e.clientHeight+10'):
                    body.evaluate('e=>e.scrollTop=0');body.hover();p.mouse.wheel(0,480)
                    p.wait_for_function("(sel)=>document.querySelector(sel).scrollTop>0",arg='#'+modal+' .beginner-guide-body')
                    scrolled.append([modal,i]);break
            # Close via real control in header.
            m.locator('.ios-modal-header button').first.click()
        assert scrolled,('no overflowing lesson at 1366x768',lang)
        p.evaluate("localStorage.setItem('seestar_ux_v2_detail','simple')")
        p.reload(wait_until='domcontentloaded');p.wait_for_function('window.AstroLabUXGuidance && window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        assert p.locator('#uxNav-fits').is_visible() and p.locator('#uxgBasic,#uxgPro,#uxgMode').count()==0
        assert p.locator('#uxgWelcome').is_hidden()
        result.append({'locale':lang,'tour':len(ROUTES),'scroll':scrolled,'science_mode_preserved':True});print(result[-1],flush=True)
        ctx.close()
    browser.close()
    print('OWNER_ONBOARDING_SCROLL_PASS',json.dumps(result,ensure_ascii=False))
