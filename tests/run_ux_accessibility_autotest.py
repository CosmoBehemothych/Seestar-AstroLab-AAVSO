#!/usr/bin/env python3
"""Deterministic UI regression: no external requests are allowed.

Run: python tests/run_ux_accessibility_autotest.py
Optional: ASTROLAB_CHROMIUM_EXECUTABLE=/path/to/chromium
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()

INDEX = Path(__file__).resolve().parents[1] / "Source_and_Build/pwa_mobile_and_electron/index.html"

def main():
    allowed_weather = False
    with sync_playwright() as pw:
        launch={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--disable-gpu","--no-zygote"]}
        executable=os.environ.get("ASTROLAB_CHROMIUM_EXECUTABLE")
        if executable: launch["executable_path"]=executable
        browser=pw.chromium.launch(**launch)
        try:
            ctx=browser.new_context(viewport={"width":1440,"height":900})
            def route(r):
                if allowed_weather and "api.open-meteo.com/v1/forecast?" in r.request.url:
                    r.fulfill(json={"current":{"cloud_cover":43,"cloud_cover_low":15,"temperature_2m":7.5}})
                else: r.abort()
            ctx.route("https://**/*",route)
            ctx.route("http://**/*",route)
            page=ctx.new_page()
            page.goto(INDEX.as_uri(),wait_until="domcontentloaded")
            page.locator("#btnCloseSplash").click()
            page.wait_for_function("!document.querySelector('#splashModal').getClientRects().length",timeout=6000)
            if page.evaluate('!!window.AstroLabUXShell'):
                if page.locator('#uxgTourSkip').is_visible():page.locator('#uxgTourSkip').click()
                real_route(page,'settings');show_settings_control(page,'btnHeaderSkyClarity')
            # Initial state can be unavailable before the first render. Inspect the
            # actual exposed weather widget and perform a real refresh while the
            # route blocks every network request. Require the exact unavailable UI.
            page.locator('#btnHeaderSkyClarity').wait_for(state='visible')
            page.locator('#btnHeaderSkyClarity').click()
            page.wait_for_function("window._OBSERVER_GEO_STATE?.weatherStatus === 'unavailable' && document.querySelector('#headerSkySyncBadge').textContent.trim()==='—'", timeout=15000)
            assert page.evaluate("window._OBSERVER_GEO_STATE.skyClarityPct === null")
            assert "88%" not in page.locator("#headerSkyClarityText").inner_text()
            assert page.locator('#headerSkySyncBadge').is_visible()
            assert page.locator("#headerSkySyncBadge").inner_text().strip()=="—"
            # AAVSO CMOS metadata and all-row (not first-row only) structure verification.
            header="#TYPE=EXTENDED\n#OBSCODE=TEST\n#DELIM=,\n#DATE=JD\n#OBSTYPE=CCD\n"
            valid=header+"SZ Lyn,2461001.1,10.1,0.02,TG,NO,STD,ENSEMBLE,na,na,na,na,na,na,na\n"
            assert page.evaluate("(x)=>window.verifyAstroLabExtendedStructure(x).valid",valid)
            assert not page.evaluate("(x)=>window.verifyAstroLabExtendedStructure(x).valid",valid+"invalid,second,row\n")
            assert not page.evaluate("(x)=>window.verifyAstroLabExtendedStructure(x).valid",valid.replace("CCD","DSLR"))
            # Forecast success has actual values and no fabricated missing layers.
            allowed_weather=True
            page.evaluate("async()=>{await window.fetchCitySkyClarityAndMoonNow(true)}")
            assert page.evaluate("window._OBSERVER_GEO_STATE.weatherStatus === 'fresh' && window._OBSERVER_GEO_STATE.skyClarityPct === 57 && window._OBSERVER_GEO_STATE.cloudHigh === null")
            stamp=page.evaluate("window._OBSERVER_GEO_STATE.lastSkySyncStr")
            allowed_weather=False
            page.evaluate("async()=>{await window.fetchCitySkyClarityAndMoonNow(true)}")
            assert page.evaluate("window._OBSERVER_GEO_STATE.weatherStatus === 'cached' && window._OBSERVER_GEO_STATE.skyClarityPct === 57")
            assert page.evaluate("window._OBSERVER_GEO_STATE.lastSkySyncStr")==stamp
            page.evaluate("async()=>{window._OBSERVER_GEO_STATE.lat+=10;await window.fetchCitySkyClarityAndMoonNow(true)}")
            assert page.evaluate("window._OBSERVER_GEO_STATE.weatherStatus === 'unavailable' && window._OBSERVER_GEO_STATE.cloudCoverPct === null")
            if page.evaluate('!!window.AstroLabUXShell'):
                if page.locator('#uxgTourSkip').is_visible():page.locator('#uxgTourSkip').click()
                page.locator('#uxNav-session').click();real_step(page,0)
                if page.locator('#uxContextDetails').get_attribute('open') is not None:page.locator('#uxContextSummary').click()
            # Keyboard: mode arrow, modal initial focus, focus cycle, trigger restoration.
            # Check the real target receives focus and report exact state on a
            # failed visible-control action (not just one stale attribute sample).
            def focus_diagnostic():
                return page.evaluate("""()=>({route:window.AstroLabUXShell?.currentRoute,active:document.activeElement?.id,mode:[...document.querySelectorAll('#astrolabModeSwitch [role=tab]')].map(e=>[e.id,e.getAttribute('aria-selected'),e.tabIndex,e.getBoundingClientRect().width]),modals:[...document.querySelectorAll('.ios-modal-backdrop.open,[role=alertdialog][aria-hidden=false]')].map(e=>e.id)})""")
            page.locator("#btnModeExportAavso").wait_for(state='visible')
            page.locator("#btnModeExportAavso").focus()
            try:
                assert page.evaluate("[...document.querySelectorAll('#astrolabModeSwitch [role=tab]')].map(e=>e.id)")==["btnModeProFits","btnModeExportAavso","btnModeLabOnly"]
                page.wait_for_function("document.activeElement.id==='btnModeExportAavso'",timeout=5000)
                # The approved v1.6.1 visual order is FITS, CSV, Laboratory.
                # From default CSV, Left reaches FITS; Right returns to CSV.
                page.keyboard.press("ArrowLeft")
                page.wait_for_function("document.querySelector('#btnModeProFits').getAttribute('aria-selected')==='true'",timeout=5000)
                page.wait_for_function("document.activeElement.id==='btnModeProFits'",timeout=5000)
                page.keyboard.press("ArrowRight")
                page.wait_for_function("document.querySelector('#btnModeExportAavso').getAttribute('aria-selected')==='true'",timeout=5000)
                page.wait_for_function("document.activeElement.id==='btnModeExportAavso'",timeout=5000)
                page.keyboard.press("ArrowRight")
                page.wait_for_function("document.querySelector('#btnModeLabOnly').getAttribute('aria-selected')==='true'",timeout=5000)
                page.wait_for_function("document.activeElement.id==='btnModeLabOnly'",timeout=5000)
            except Exception as err:
                raise AssertionError(f'Actual mode keyboard/focus failed: {focus_diagnostic()}') from err
            assert page.locator("#btnModeLabOnly").get_attribute("aria-selected")=="true"
            if page.evaluate('!!window.AstroLabUXSession'):
                real_route(page,'radar'); opener='btnExpandUrgentModalFromDock'
            else:opener='btnOpenUrgentModal'
            page.locator('#'+opener).click()
            page.wait_for_function("document.querySelector('#urgentStarsModal').contains(document.activeElement)")
            for _ in range(12):
                page.keyboard.press("Tab")
                assert page.evaluate("document.querySelector('#urgentStarsModal').contains(document.activeElement)")
            page.keyboard.press("Escape")
            page.wait_for_function("(id)=>document.activeElement.id===id",arg=opener)
            # Reflow: visible focusable controls do not leave viewport.
            for width in (320,390,1440):
                page.set_viewport_size({"width":width,"height":900})
                for language in ("en","ru","de","fr","es","zh","cs","ber"):
                    page.evaluate("(lang)=>{const s=document.querySelector('#langSelect');s.value=lang;s.dispatchEvent(new Event('change',{bubbles:true}));}",language)
                    page.wait_for_timeout(180)
                    # The new mobile navigation intentionally scrolls sideways,
                    # not the whole page. Verify every actual tab can be scrolled
                    # fully into its own clipping viewport (all 8 languages).
                    is_ux=page.evaluate('!!window.AstroLabUXShell')
                    nav_scrolling=is_ux and width<=700 and page.locator('#uxNav').evaluate("e=>['auto','scroll'].includes(getComputedStyle(e).overflowX)&&e.scrollWidth>e.clientWidth")
                    if nav_scrolling:
                        for nav in page.locator('#uxNav button').all():
                            if not nav.is_visible():continue
                            nav.scroll_into_view_if_needed()
                            contained=nav.evaluate("""e=>{const r=e.getBoundingClientRect(),n=e.closest('#uxNav').getBoundingClientRect();return r.left>=Math.max(0,n.left)-2 && r.right<=Math.min(innerWidth,n.right)+2}""")
                            assert contained,(width,language,nav.get_attribute('id'),'cannot scroll actual navigation tab fully into view')
                        assert page.evaluate('document.documentElement.scrollWidth<=document.documentElement.clientWidth+4'),(width,language,'page itself overflows')
                    bad=page.evaluate("""scrolling=>Array.from(document.querySelectorAll('button,a,input,select')).filter(e=>{
                      const r=e.getBoundingClientRect();
                      return r.width>0&&r.height>0&&r.right>innerWidth+2&&getComputedStyle(e).visibility==='visible'&&!e.closest('[inert], [hidden], details:not([open]) > :not(summary)')&&!(scrolling&&e.closest('#uxNav'));
                    }).map(e=>e.id||e.className)""",nav_scrolling)
                    assert not bad, f"{width}px {language}: {bad[:8]}"
            print("UX_ACCESSIBILITY_PASS (offline/fresh/stale/location, keyboard, dialogs, reflow)")
        finally:
            browser.close()

if __name__=="__main__":
    main()
