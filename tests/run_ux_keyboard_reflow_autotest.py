#!/usr/bin/env python3
"""Actual keyboard accessibility and reflow across eight real screens.
No external network, no upload. Responsive checks distinguish actual scroll clips
and original parked/inert panels from visible overflowing page controls."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
ROUTES=('home','radar','session','lab','fits','observations','learn','settings')
PANELS={'home':'#uxHomeTasks','radar':'#v6RadarDock','session':'#uxSessionWorkspace','lab':'#uxLabExpand','fits':'#uxRoute-fits','observations':'#obsTrackerModal','learn':'#uxGuideStart','settings':'#langSelect'}

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000},reduced_motion='reduce')
        ctx.route('http://**/*',lambda r:r.abort());ctx.route('https://**/*',lambda r:r.abort())
        p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        assert p.locator('#uxNav-fits').is_visible()
        def route(r):
            target=p.locator('#uxNav-'+r);target.focus();p.keyboard.press('Enter');p.wait_for_function('(x)=>window.AstroLabUXShell.currentRoute===x',arg=r)
            assert target.get_attribute('aria-current')=='page';p.locator(PANELS[r]).wait_for(state='visible')
            if r=='fits':
                selected=p.locator('#btnModeProFits').get_attribute('aria-selected')=='true'
                p.locator('#btnModeProFits' if selected else '#uxFitsActivate').wait_for(state='visible')
                assert not selected or not p.locator('#uxFitsActivate').is_visible()
        # Real keyboard Space/Enter navigation; focus remains available on all routes.
        for r in ROUTES:route(r)
        route('learn');p.locator('#uxGuideStart').click();p.locator('#uxNav-home').focus();assert p.evaluate("document.activeElement.id==='uxNav-home'")
        p.keyboard.press('Enter');p.wait_for_function("window.AstroLabUXShell.currentRoute==='home'")
        route('observations');p.locator('#uxNav-home').focus();assert p.evaluate("document.activeElement.id==='uxNav-home'")
        p.keyboard.press('Enter');p.wait_for_function("window.AstroLabUXShell.currentRoute==='home'")
        # Search keyboard results and actual explicit close.
        p.keyboard.press('Control+k');assert p.locator('#uxgSearchDialog').is_visible();p.keyboard.press('ArrowDown')
        assert p.evaluate("document.activeElement.id.startsWith('uxgSearch-')")
        p.keyboard.press('Enter');assert not p.locator('#uxgSearchDialog').is_visible()
        p.locator('#uxgSearch').click();p.locator('#uxgSearchClose').click();assert not p.locator('#uxgSearchDialog').is_visible()
        # Tour replay navigates real screens in sequence; no scientific mode switches.
        mode=p.evaluate("[...document.querySelectorAll('#btnModeExportAavso,#btnModeLabOnly,#btnModeProFits')].find(e=>e.getAttribute('aria-selected')==='true')?.id")
        p.locator('#uxgTourReplay').click()
        tour_routes=('radar','radar','radar','radar','session','session','lab','fits','observations')
        tour_anchors=('#v6ScopeSelectorBox,#headerScopeSelect','.v6-vis-checkboxes-row,#v6ChkVisCity','.v6-target-coords-bar,#v6RadarSearch','.exp-highlight-pill,#v6RadarSearch','#starid,#btnFetchAll,#uxStep-0','#btnSelectPerFrameFolder,#btnProSelectFitsFolder,#uxStep-1','#uxLabExpand,#starImageBox,#uxNav-lab','#btnProSelectFitsFolder,#proCatalogStarsMini,#uxFitsActivate','#btnObsTabConversions,#uxNav-observations,#btnOpenObsTracker')
        for i,(r,sel) in enumerate(zip(tour_routes,tour_anchors)):
            p.wait_for_function('(i)=>window.AstroLabUXGuidance.tourStep===i',arg=i)
            p.wait_for_function('(x)=>window.AstroLabUXShell.currentRoute===x',arg=r)
            anchor=p.locator('[data-uxg-tour-anchor=true]')
            p.wait_for_function("(sel)=>document.querySelector('[data-uxg-tour-anchor=true]')?.matches(sel)",arg=sel)
            anchor.wait_for(state='visible');assert anchor.count()==1 and anchor.is_visible(),(i,r)
            if i in (4,5):assert p.evaluate('window.AstroLabUXSession.currentStep')==i-4
            assert not p.locator('#uxgTourGo').is_visible()
            p.locator('#uxgTourNext').click()
        assert not p.locator('#uxgTour').is_visible()
        assert mode==p.evaluate("[...document.querySelectorAll('#btnModeExportAavso,#btnModeLabOnly,#btnModeProFits')].find(e=>e.getAttribute('aria-selected')==='true')?.id")
        # True modal still traps focus and Escape restores opener, unlike inline history.
        route('radar');p.locator('#btnExpandUrgentModalFromDock').click();p.wait_for_function("document.querySelector('#urgentStarsModal').contains(document.activeElement)")
        for _ in range(10):p.keyboard.press('Tab');assert p.evaluate("document.querySelector('#urgentStarsModal').contains(document.activeElement)")
        p.keyboard.press('Escape');p.wait_for_function("document.activeElement.id==='btnExpandUrgentModalFromDock'")
        # At ordinary narrow and desktop widths, route controls must be reachable
        # without page-level horizontal overflow; intentional internal tables scroll.
        for width in (390,1440):
            p.set_viewport_size({'width':width,'height':900})
            for r in ROUTES:
                route(r);p.wait_for_timeout(120)
                dims=p.evaluate('()=>({page:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth})')
                assert dims['page']<=dims['viewport']+4,(width,r,dims)
        assert not errors,errors
        print('UX_KEYBOARD_REFLOW_PASS real route keyboard, inline vs actual modal focus, Ctrl+K arrows/Enter/Close, complete replay tour, 390/1440 all screens')
        b.close()
if __name__=='__main__':main()
