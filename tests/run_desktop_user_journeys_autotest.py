#!/usr/bin/env python3
"""Exercise real user controls in Chromium (not calls to their event handlers).
No actual credentials, AAVSO upload, or real history are used. Synthetic fixture
records are created in a fresh browser context; every external request is blocked.
The specialized suites cover FITS, conversion, science and plot math separately.
"""
import json
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()

INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'


def main():
    print('DESKTOP_JOURNEY_STAGE playwright_start',flush=True)
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
        if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        print('DESKTOP_JOURNEY_STAGE chromium_launched',flush=True)
        context=b.new_context(viewport={'width':1440,'height':1000})
        context.route('https://**/*',lambda r:r.abort());context.route('http://**/*',lambda r:r.abort())
        context.add_init_script('''window.__qaEvents=[]; for(const type of ['click','change','input']) document.addEventListener(type,e=>{ const x=e.target.closest('button,input,select,summary,[role=button]');if(x)window.__qaEvents.push([type,x.id||x.dataset.scopeTab||x.className]); },true);''')
        p=context.new_page(); p.set_default_timeout(5000); errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded')
        print('DESKTOP_JOURNEY_STAGE index_loaded',flush=True)
        p.locator('#btnCloseSplash').click();p.wait_for_function("!document.querySelector('#splashModal').getClientRects().length")
        print('DESKTOP_JOURNEY_STAGE splash_closed',flush=True)
        redesigned=p.evaluate('!!window.AstroLabUXShell')
        def goto(route):
            if redesigned:
                p.locator('#uxNav-'+route).click();p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=route)
        def context_open():
            if redesigned and p.locator('#uxContextDetails').get_attribute('open') is None:p.locator('#uxContextSummary').click()
        def click(id):
            if redesigned and id in ('btnOpenBeginnerGuideTop','btnOpenGraphGuideTop','btnOpenUrgentModal','btnOpenObsTracker'):
                # The old hidden header shortcuts were replaced by real route/section actions.
                actual={'btnOpenBeginnerGuideTop':('learn','uxGuideStart'),'btnOpenGraphGuideTop':('learn','uxGuideGraphs'),'btnOpenUrgentModal':('radar','btnExpandUrgentModalFromDock'),'btnOpenObsTracker':('observations',None)}
                route,control=actual[id];goto(route)
                if control:p.locator('#'+control).click()
                elif not p.locator('#obsTrackerModal').is_visible():p.locator('#uxObsOpen').click()
                return
            target=p.locator('#'+id)
            if redesigned and not target.is_visible():
                for d in target.locator('xpath=ancestor::details[not(@open)]').all():
                    if d.locator(':scope > summary').is_visible():d.locator(':scope > summary').click()
            target.click()
        if redesigned:
            if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
            assert p.locator('#uxNav-fits').is_visible() and p.locator('#uxgBasic').count()==0
            goto('session')
        def active(id):return p.locator('#'+id).get_attribute('aria-selected')=='true'
        def isopen(id):return p.locator('#'+id).evaluate("el=>el.classList.contains('open')")
        def open_close(op,modal,cl):
            click(op); assert isopen(modal),modal; click(cl);assert not isopen(modal),modal
        # All top-level scientific modes, theme buttons, five telescope models and
        # persisted synchronization of toolbar and scope tabs.
        for id in ('btnModeProFits','btnModeLabOnly','btnModeExportAavso'):
            click(id);assert active(id),id
        assert p.locator('#btnConvert').is_disabled(), 'no-data export must stay unavailable'
        print('DESKTOP_JOURNEY_STAGE scientific_modes_pass',flush=True)
        goto('settings');click('btnThemeLight');assert p.locator('body').get_attribute('data-theme')=='light'
        click('btnThemeDark');assert p.locator('body').get_attribute('data-theme')!='light'
        goto('radar')
        for scope in ('S30','S30PLUS','S30PRO','S50','S50PRO'):
            p.locator(f'[data-scope-tab="{scope}"]').click()
            assert p.locator('#headerScopeSelect').input_value()==scope
        context_open();p.locator('#headerScopeSelect').select_option('S50')
        assert 'active' in p.locator('[data-scope-tab="S50"]').get_attribute('class')
        if redesigned and p.locator('#uxContextDetails').get_attribute('open') is not None:p.locator('#uxContextSummary').click()
        click('btnCollapseRadarDock');assert p.locator('#btnCollapseRadarDock').get_attribute('aria-expanded')=='false'
        click('btnCollapseRadarDock');assert p.locator('#btnCollapseRadarDock').get_attribute('aria-expanded')=='true'
        print('DESKTOP_JOURNEY_STAGE telescope_controls_pass',flush=True)
        # Real radar selectors/filtering. Check card count and synchronized modal state.
        p.locator('#v6BortleSelect').select_option('5')
        p.locator('#v6FwhmSelect').select_option('2.5')
        assert p.locator('#v6BortleSelect').input_value()=='5' and p.locator('#v6FwhmSelect').input_value()=='2.5'
        p.locator('#v6RadarLimitSelect').select_option('15')
        p.wait_for_function("document.querySelectorAll('#v6RadarListContainer .v6-target-card').length===15")
        p.locator('#v6RadarLimitSelect').select_option('0')
        p.locator('#v6RadarSortSelect').select_option('name')
        assert p.locator('#v6RadarSortSelect').input_value()=='name'
        p.locator('#v6HemiOnlySelect').select_option('north');assert p.locator('#urgentHemiOnlySelect').input_value()=='north'
        p.locator('#v6HemiOnlySelect').select_option('all')
        p.locator('#v6HemisphereSelect').select_option('east');assert p.locator('#urgentHemisphereSelect').input_value()=='east'
        p.locator('#v6HemisphereSelect').select_option('all')
        p.locator('#v6ChkVisCity').uncheck();assert not p.locator('#urgentChkVisCity').is_checked()
        p.locator('#v6ChkVisNow').check();assert p.locator('#urgentChkVisNow').is_checked()
        p.locator('#v6ChkVisNow').uncheck()
        p.locator('#v6RadarSearch').fill('SZ Lyn')
        p.wait_for_function("document.querySelectorAll('#v6RadarListContainer .v6-target-card').length>0 && document.querySelectorAll('#v6RadarListContainer .v6-target-card').length<15")
        assert 'SZ Lyn' in p.locator('#v6RadarListContainer').text_content()
        p.locator('#v6RadarSearch').fill('');p.locator('#v6RadarSortSelect').select_option('date')
        p.locator('#v6ChkVisCity').check()
        if redesigned and p.locator('#uxContextDetails').get_attribute('open') is not None:p.locator('#uxContextSummary').click()
        print('DESKTOP_JOURNEY_STAGE radar_filters_pass',flush=True)
        # Guides: click every slide tab including all 21 beginner + 8 graph slides;
        # test the real Prev/Next buttons, not just direct render functions.
        for trigger,modal,tabs,counter,prev,next_,close,total in (
            ('btnOpenBeginnerGuideTop','beginnerGuidePresentationModal','.beginner-slide-tab','beginnerGuideCounterBadge','btnBeginnerPrevSlide','btnBeginnerNextSlide','btnCloseBeginnerGuideModal',21),
            ('btnOpenGraphGuideTop','graphGuideModal','.beginner-slide-tab','graphGuideCounterBadge','btnGraphGuidePrev','btnGraphGuideNext','btnAckGraphGuide',8)):
            click(trigger);assert isopen(modal)
            tablist=p.locator('#'+modal).locator(tabs);assert tablist.count()==total
            for i in range(total):
                tablist.nth(i).click();assert 'active' in (tablist.nth(i).get_attribute('class') or ''), (modal,i)
            click(prev);assert 'active' in tablist.nth(total-2).get_attribute('class')
            click(next_);assert 'active' in tablist.nth(total-1).get_attribute('class')
            click(close);assert not isopen(modal)
        print('DESKTOP_JOURNEY_STAGE guides_pass',flush=True)
        open_close('btnOpenUrgentModal','urgentStarsModal','btnCloseUrgentModal')
        open_close('btnOpenObsTracker','obsTrackerModal','btnAckObsTracker')
        print('DESKTOP_JOURNEY_STAGE modal_navigation_pass',flush=True)
        # Seed isolated observation history including aliases and another target.
        p.evaluate('''()=>{window.addObsTrackerRecord('W Ursae Majoris','2026-11-16',30,30,'S50');window.addObsTrackerRecord('W UMa','2026-11-17',45,50,'S50');window.addObsTrackerRecord('SZ Lyn','2026-11-24',60,40,'S30');}''')
        click('btnOpenObsTracker')
        badges=p.locator('#obsTrackerTableBody .obs-qg-badge.converted')
        assert badges.count()==3 and all('локально' in label or 'locally' in label for label in badges.all_text_contents()),'Prepared history must not imply AAVSO receipt'
        p.locator('#obsFilterStar').fill('W UMa')
        p.wait_for_function("document.querySelector('#obsTrackerTableBody').children.length===2")
        assert 'SZ Lyn' not in p.locator('#obsTrackerTableBody').text_content()
        click('btnObsResetFilters');p.wait_for_function("document.querySelector('#obsTrackerTableBody').children.length===3")
        p.locator('#obsFilterDate').fill('16.11.2026');p.locator('#obsFilterDate').press('Tab')
        p.wait_for_function("document.querySelector('#obsTrackerTableBody').children.length===1")
        assert 'W Ursae Majoris' in p.locator('#obsTrackerTableBody').text_content()
        click('btnObsResetFilters');p.locator('#obsFilterScope').select_option('S30')
        p.wait_for_function("document.querySelector('#obsTrackerTableBody').children.length===1")
        assert 'SZ Lyn' in p.locator('#obsTrackerTableBody').text_content()
        click('btnObsResetFilters');click('btnObsTabByStar')
        rows=p.locator('#obsByStarTableBody tr[data-star-name]');assert rows.count()==2,'Aliases must be grouped'
        w=p.locator('#obsByStarTableBody tr[data-star-name="W UMa"]');assert w.count()==1
        assert w.locator('td').nth(1).text_content().strip()=='2'
        cell=w.locator('td').first;before=cell.evaluate('el=>getComputedStyle(el).backgroundColor+"/"+getComputedStyle(el.parentElement).backgroundColor')
        cell.hover();p.wait_for_timeout(350)
        after=cell.evaluate('el=>getComputedStyle(el).backgroundColor+"/"+getComputedStyle(el.parentElement).backgroundColor')
        assert before!=after,'hover should visually distinguish the selected row'
        click('btnObsTabSessions')
        # Delete confirmation must cancel without destructive changes, accept only
        # inside isolated fake history. A missing dialog is a regression.
        dialogs=[]
        def dismiss(d):dialogs.append(d.type);d.dismiss()
        p.once('dialog',dismiss);click('btnObsDeleteAll');assert dialogs==['confirm']
        assert p.evaluate('window.getObsTrackerRecords().length')==3
        p.once('dialog',lambda d:d.accept());click('btnObsDeleteAll')
        assert p.evaluate('window.getObsTrackerRecords().length')==0
        click('btnAckObsTracker')
        print('DESKTOP_JOURNEY_STAGE isolated_history_pass',flush=True)
        # Settings toggles and credential help: never provide a real credential.
        if redesigned:
            goto('settings');p.locator('#langSelect').wait_for(state='visible')
        else:click('btnSettingsGear')
        p.locator('#langSelect').select_option('ru');assert p.locator('html').get_attribute('lang')=='ru'
        p.locator('#langSelect').select_option('en');assert p.locator('html').get_attribute('lang')=='en'
        initially=p.locator('#settingsAavsoApiKeyInput').get_attribute('type');click('btnToggleApiKeyVis')
        assert p.locator('#settingsAavsoApiKeyInput').get_attribute('type')!=initially
        click('btnToggleApiKeyVis');assert p.locator('#settingsAavsoApiKeyInput').get_attribute('type')==initially
        click('btnOpenApiKeyGuideModal');assert isopen('aavsoApiKeyGuideModal');click('btnApiKeyModalOk')
        print('DESKTOP_JOURNEY_STAGE credential_help_pass',flush=True)
        # A separate new page isolates possible popover focus changes from later tests.
        events=p.evaluate('window.__qaEvents');unique=sorted({str(ev[1]) for ev in events if ev[1]})
        assert not errors,errors
        print('DESKTOP_USER_JOURNEYS_PASS',json.dumps({'distinct_interaction_targets':len(unique),'events':len(events),'targets':unique},ensure_ascii=False))
        b.close()
if __name__=='__main__':main()
