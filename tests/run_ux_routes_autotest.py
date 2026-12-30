#!/usr/bin/env python3
"""Actual packaged index.html, original scientific engine + UX shell + guidance.
All HTTP(S) requests blocked; no real user profile, credentials or uploads.
Every assertion is behavioral. Supplied fixture data are synthetic, not observations.
Run from installed source checkout: python tests/run_ux_routes_autotest.py.
"""
from pathlib import Path
import json
import os
import re
from playwright.sync_api import sync_playwright

INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
ROUTES=('home','radar','session','lab','fits','observations','learn','settings')
LANGS=('en','ru','es','de','fr','zh','cs','ber')


def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        browser=pw.chromium.launch(**opts)
        context=browser.new_context(viewport={'width':1500,'height':1000})
        external=[]
        def stop(route):
            external.append((route.request.method,route.request.url)); route.abort()
        context.route('https://**/*',stop);context.route('http://**/*',stop)
        context.add_init_script('''window.__uxQA={routes:[], events:[]};document.addEventListener('astrolab:routechange',e=>window.__uxQA.routes.push(e.detail));window.addEventListener('astrolab:routechange',e=>window.__uxQA.routes.push(e.detail));for(const type of ['click','change','input']) document.addEventListener(type,e=>{ const x=e.target.closest('button,input,select,summary,[role=button],a');if(x)window.__uxQA.events.push([type,x.id||x.dataset.uxRoute||x.className]); },true);''')
        p=context.new_page();p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded')
        p.wait_for_function("!!window.AstroLabUXShell && !!window.AstroLabUXSession && !!document.querySelector('#uxNav')")
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        assert p.locator('#uxNav-fits').is_visible()
        passed=[]
        def check(name):passed.append(name);print('UX_ROUTE_ASSERT_PASS',name,flush=True)
        def click(id):
            target=p.locator('#'+id)
            if not target.is_visible():
                # Open an actual closed disclosure if it contains the action.
                for d in target.locator('xpath=ancestor::details[not(@open)]').all():
                    if d.locator(':scope > summary').is_visible(): d.locator(':scope > summary').click()
            target.click()
        def goto(route):
            n=p.locator(f'#uxNav-{route}')
            assert n.count()==1,'one real nav button per route: '+route
            n.click()
            p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=route)
            assert n.get_attribute('aria-current')=='page',route
            # Some route landing sections are intentionally empty (radar actual
            # panel remains in original layout). Require the real usable content.
            panel={'home':'#uxHomeTasks','radar':'#v6RadarDock','session':'#uxSessionWorkspace','lab':'#uxLabExpand','fits':'#btnProSelectFitsFolder','observations':'#obsTrackerModal','learn':'#uxGuideStart','settings':'#langSelect'}[route]
            if route=='settings' and p.locator('#uxsSettingsTab-profile').count() and not p.locator('#langSelect').is_visible():
                p.locator('#uxsSettingsTab-profile').click()
            p.locator(panel).wait_for(state='visible')
            if route=='fits':
                assert p.locator('#uxFitsActivate').count()==0 and p.locator('#uxFitsSession').is_visible()
                assert p.evaluate("document.body.classList.contains('astrolab-pro-fits')")
            assert p.locator('#uxRoute-'+route).get_attribute('hidden') is None,route
        def mode(id):
            click(id);assert p.locator('#'+id).get_attribute('aria-selected')=='true',id
        # First visit must not accidentally import/export, and every actual view
        # remains reachable without creating duplicate science controls.
        for route in ROUTES:
            goto(route)
            assert p.evaluate('(r)=>[...document.querySelectorAll("[id^=uxRoute-]")].filter(e=>!e.hidden).map(e=>e.id).includes("uxRoute-"+r)',route)
        check('navigation/all routes')
        # Empty Home intentionally hides the current-observation shortcut until
        # a real local source is loaded, and the deleted PRO shortcut is absent.
        goto('home');assert not p.locator('#uxReviewSession').is_visible() and p.locator('#uxHome-pro').count()==0
        # Every visible Home action goes to correct destination, and Back returns.
        for id,route in [('uxPlanTaskButton','radar'),('uxProcessTaskButton','session'),('uxStudyTaskButton','lab'),('uxArchiveTaskButton','observations'),('uxLearnTaskButton','learn'),('uxSettingsTaskButton','settings')]:
            goto('home');click(id);p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=route)
            click('uxBack');p.wait_for_function("window.AstroLabUXShell.currentRoute==='home'")
        # Home now shows both weather and Moon directly instead of the old
        # shortcut. The original context opens through its own summary.
        assert p.locator('#uxWeatherOpen').count()==0
        assert p.locator('#uxWeatherCard').is_visible() and p.locator('#uxWeatherSkyValue').is_visible() and p.locator('#uxWeatherMoonValue').is_visible()
        if p.locator('#uxContextDetails').get_attribute('open') is not None:click('uxContextSummary')
        click('uxContextSummary');assert p.locator('#uxContextDetails').get_attribute('open') is not None
        assert not p.locator('#stickyHeaderContainer').is_visible(), 'Old app header must not reappear inside quick context'
        click('uxContextSummary');assert p.locator('#uxContextDetails').get_attribute('open') is None
        check('all Home shortcuts, context disclosure and back navigation')
        assert p.evaluate('''()=>{const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);return ids.length===new Set(ids).size}'''),'Duplicate IDs can route events to wrong original control'
        check('original single DOM instance')
        # Session settings survive view changes. Modes and export locks remain.
        goto('session');click('uxStep-0');p.locator('#starid').fill('W UMa');p.locator('#obscode').fill('QATEST')
        mode('btnModeLabOnly');mode('btnModeExportAavso')
        mode('btnModeProFits');p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'&&window.AstroLabUXSession.currentStep===0")
        click('uxStep-1');assert p.locator('#btnProSelectFitsFolder').is_visible()
        goto('fits')
        assert p.locator('#btnProSelectFitsFolder').is_visible(), 'Standalone FITS route remains available'
        # Original direct action is hidden until a result exists; hidden or disabled is unreachable.
        action=p.locator('#btnProDirectConvertAavso');assert not action.is_visible() or action.is_disabled()
        assert p.locator('#btnConvert').is_disabled()
        mode('btnModeExportAavso');p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
        assert p.locator('#btnConvert').is_disabled(), 'no-data export must stay unavailable'
        goto('radar');goto('session');click('uxStep-0')
        assert p.locator('#starid').input_value()=='W UMa' and p.locator('#obscode').input_value()=='QATEST'
        check('session states survive navigation / no data export lock')
        # New five-step workflow exposes originals without falsely claiming completion.
        for step,detail in [(0,'accObserverStar'),(1,'accFileSelect'),(2,'previewCard'),(4,'accConvertSection')]:
            click('uxStep-'+str(step));assert p.locator('#uxStep-'+str(step)).get_attribute('aria-current')=='step'
            assert p.locator('#'+detail).is_visible(),detail
            if detail.startswith('acc'):assert p.locator('#'+detail).get_attribute('open') is not None,detail
            assert p.locator('#btnConvert').is_disabled()
        click('uxStep-3');p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'&&window.AstroLabUXSession.currentStep===3")
        assert p.locator('#lightCurveCard').is_visible(), 'Graph stage displays live graph inline'
        assert not p.locator('#btnConvert').is_visible()
        click('uxSessionFullLab');p.wait_for_function("window.AstroLabUXShell.currentRoute==='lab'");goto('session')
        check('five-step navigation original sections and unchanged export lock')
        # Use actual settings & radar controls, synchronized by original engine.
        goto('radar')
        for scope in ('S30','S30PLUS','S30PRO','S50','S50PRO'):
            p.locator(f'[data-scope-tab="{scope}"]').click()
            assert p.locator('#headerScopeSelect').input_value()==scope
        p.locator('#v6BortleSelect').select_option('5');p.locator('#v6FwhmSelect').select_option('2.5')
        p.locator('#v6RadarLimitSelect').select_option('15')
        p.wait_for_function("document.querySelectorAll('#v6RadarListContainer .v6-target-card').length===15")
        p.locator('#v6RadarSearch').fill('SZ Lyn')
        p.wait_for_function("document.querySelectorAll('#v6RadarListContainer .v6-target-card').length>0 && document.querySelectorAll('#v6RadarListContainer .v6-target-card').length<15")
        assert 'SZ Lyn' in p.locator('#v6RadarListContainer').text_content()
        p.locator('#v6RadarSearch').fill('');p.locator('#v6RadarSortSelect').select_option('name')
        p.locator('#v6HemiOnlySelect').select_option('north');assert p.locator('#urgentHemiOnlySelect').input_value()=='north'
        p.locator('#v6HemiOnlySelect').select_option('all');p.locator('#v6HemisphereSelect').select_option('east')
        assert p.locator('#urgentHemisphereSelect').input_value()=='east'
        p.locator('#v6HemisphereSelect').select_option('all');p.locator('#v6ChkVisCity').uncheck();assert not p.locator('#urgentChkVisCity').is_checked()
        p.locator('#v6ChkVisNow').check();assert p.locator('#urgentChkVisNow').is_checked();p.locator('#v6ChkVisNow').uncheck()
        check('radar five scopes, size, search, filters, synchronized modal')
        # Native bridge: cancellation and error must not trigger browser directory
        # upload permission prompt or discard state. Stub only the native method.
        goto('session');click('uxStep-1');p.evaluate('''()=>{window.__folderFixture={calls:0, fallback:0,mode:'empty'};const f=window.__folderFixture;const old=window.pywebview?.api||{};window.pywebview={api:{...old,backend_choose_csv_folder:async()=>{f.calls++;if(f.mode==='cancel')return {ok:false,cancelled:true};return {ok:true,files:[],ignoredNonCsvCount:4}},save_store_item:async()=>true}};document.querySelector('#csvFolderInput').click=()=>{f.fallback++}}''')
        click('btnSelectPerFrameFolder');p.wait_for_function("window.__folderFixture.calls===1 && document.querySelector('#csvModePipelineBadge').textContent.includes('4')")
        before=p.locator('#csvModePipelineBadge').text_content()
        p.evaluate("window.__folderFixture.mode='cancel'");click('btnSelectPerFrameFolder');p.wait_for_function('window.__folderFixture.calls===2')
        assert p.locator('#csvModePipelineBadge').text_content()==before and p.evaluate('window.__folderFixture.fallback===0')
        check('native CSV folder button / cancellation / no misleading browser prompt')
        # Real original language/theme controls (new route does not change settings state).
        goto('settings')
        for lang in LANGS:
            p.locator('#langSelect').select_option(lang)
            p.wait_for_function('(l)=>document.documentElement.lang===l',arg=lang)
            assert p.locator('#langSelect').is_visible()
        p.locator('#langSelect').select_option('en')
        if p.locator('body').get_attribute('data-theme')=='light':click('uxThemeToggle')
        click('uxThemeToggle');assert p.locator('body').get_attribute('data-theme')=='light'
        click('uxThemeToggle');assert p.locator('body').get_attribute('data-theme')!='light'
        check('all eight languages and both themes in new route')
        # Actual route and its preserved state after arbitrary user journeys.
        goto('session');click('uxStep-0');assert p.locator('#starid').input_value()=='W UMa'
        assert p.locator('#btnConvert').is_disabled()
        check('export gate retained after cross-route controls')
        # Exercise the actual Continue review shortcut only after importing a
        # synthetic local source through the original file input; no eligibility.
        mode('btnModeLabOnly');click('uxStep-1')
        fixture='Name,Type,RA,DEC,Valid Reference Stars,Reference magnitude,Mag(obs),Mag(err),X Axis,Y Axis,EXP,EXP start,EXP start(JD),EXP start(MJD),EXP end,EXP end(JD),EXP end(MJD),Is Variable,SNR\nW UMa,Non-reference star,145.939,55.953,1,/,5.5,0.40,100,100,10s,2026.11.01 00:00:00,2461300.1,,2026.11.01 00:00:10,2461300.100115741,,true,20\n'
        p.locator('#csvFile').set_input_files({'name':'QA fixture.csv','mimeType':'text/csv','buffer':fixture.encode()})
        p.wait_for_function("['summary','seestar_per_frame'].includes(window.getAstroLabScientificDatasetState().source)")
        p.locator('#calibrationGuardModal').wait_for(state='visible');click('btnCloseCalibGuardModal')
        p.locator('#calibrationGuardModal').wait_for(state='hidden')
        assert p.evaluate('window.AstroLabCalibrationGuard.isLocked()') and p.locator('#btnConvert').is_disabled()
        # The real altitude warning depends on the observing date and site.
        # Acknowledge it only if displayed, without overriding calibration locks.
        if p.locator('#lowAltWarningModal').is_visible():
            click('btnAckLowAltModal');p.locator('#lowAltWarningModal').wait_for(state='hidden')
            assert p.evaluate('window.AstroLabCalibrationGuard.isLocked()') and p.locator('#btnConvert').is_disabled()
        goto('home');p.locator('#uxReviewSession').wait_for(state='visible');click('uxReviewSession')
        p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'");click('uxBack');p.wait_for_function("window.AstroLabUXShell.currentRoute==='home'")
        check('actual local-file session unlocks Continue review navigation, not scientific export')
        assert not errors,errors
        assert not any(m not in ('GET','HEAD','OPTIONS') and re.search(r'webobs|submit|upload',u,re.I) for m,u in external),'Blocked attempted observation POST detected'
        print('UX_ROUTES_PASS',json.dumps({'sections':passed,'events':p.evaluate('window.__uxQA.events'),'blocked_external_count':len(external)},ensure_ascii=False))
        browser.close()
if __name__=='__main__':main()
