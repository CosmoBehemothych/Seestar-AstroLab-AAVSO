#!/usr/bin/env python3
"""Route-aware repeat of educational and observation user journeys.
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
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage','--mute-audio']}
        if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts)
        context=b.new_context(viewport={'width':1440,'height':1000})
        context.route('https://**/*',lambda r:r.abort());context.route('http://**/*',lambda r:r.abort())
        context.add_init_script('''window.__qaEvents=[]; for(const type of ['click','change','input']) document.addEventListener(type,e=>{ const x=e.target.closest('button,input,select,summary,[role=button]');if(x)window.__qaEvents.push([type,x.id||x.dataset.scopeTab||x.className]); },true);''')
        p=context.new_page(); p.set_default_timeout(5000); errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded')
        p.wait_for_function('!!window.AstroLabUXShell')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        if p.locator('#uxgTourSkip').is_visible():p.locator('#uxgTourSkip').click()
        def goto(route):
            p.locator('#uxNav-'+route).click();p.wait_for_function('(r)=>window.AstroLabUXShell.currentRoute===r',arg=route)
        def click(id):p.locator('#'+id).click()
        def active(id):return p.locator('#'+id).get_attribute('aria-selected')=='true'
        def isopen(id):return p.locator('#'+id).evaluate("el=>el.classList.contains('open')")
        def open_close(op,modal,cl):
            click(op); assert isopen(modal),modal; click(cl);assert not isopen(modal),modal
        goto('learn')
        # Guides: click every slide tab including all 21 beginner + 8 graph slides;
        # test the real Prev/Next buttons, not just direct render functions.
        for trigger,modal,tabs,counter,prev,next_,close,total in (
            ('uxGuideStart','beginnerGuidePresentationModal','.beginner-slide-tab','beginnerGuideCounterBadge','btnBeginnerPrevSlide','btnBeginnerNextSlide','btnCloseBeginnerGuideModal',21),
            ('uxGuideGraphs','graphGuideModal','.beginner-slide-tab','graphGuideCounterBadge','btnGraphGuidePrev','btnGraphGuideNext','btnAckGraphGuide',8)):
            click(trigger);assert isopen(modal)
            # Inline guide is a region, not a blocking modal. Keyboard focus can
            # enter real navigation; original actual modal trap remains separate.
            p.locator('#uxNav-home').focus();assert p.evaluate("document.activeElement.id==='uxNav-home'"), 'Inline guide traps navigation focus'
            p.keyboard.press('Tab');assert not p.evaluate(f"document.getElementById('{modal}').contains(document.activeElement)"), 'Inline guide Tab leaked back into modal trap' 
            tablist=p.locator('#'+modal).locator(tabs);assert tablist.count()==total
            for i in range(total):
                tablist.nth(i).click();assert 'active' in (tablist.nth(i).get_attribute('class') or ''), (modal,i)
            click(prev);assert 'active' in tablist.nth(total-2).get_attribute('class')
            click(next_);assert 'active' in tablist.nth(total-1).get_attribute('class')
            click(close);assert not isopen(modal)

        # Seed isolated observation history including aliases and another target.
        p.evaluate('''()=>{window.addObsTrackerRecord('W Ursae Majoris','2026-11-16',30,30,'S50');window.addObsTrackerRecord('W UMa','2026-11-17',45,50,'S50');window.addObsTrackerRecord('SZ Lyn','2026-11-24',60,40,'S30');}''')
        goto('observations')
        p.locator('#uxNav-home').focus();assert p.evaluate("document.activeElement.id==='uxNav-home'"), 'Inline observations trap navigation focus'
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
        # Notification may still be visible: ordinary Close must remain usable.
        for toast in p.locator('#toastContainer .ios-toast').all():
            if toast.is_visible():
                assert toast.evaluate('e=>getComputedStyle(e).pointerEvents')=='none'
                assert toast.locator('.ios-toast-close').evaluate('e=>getComputedStyle(e).pointerEvents')=='auto'
        click('btnAckObsTracker')
        goto('observations')
        # Synthetic eligible Lab history item. Clicking Prepare is a route-transfer
        # only; it must not make an unverified dataset scientifically exportable.
        p.evaluate("""()=>{const r=window.addObsTrackerRecord('SZ Lyn','2026-11-25',10,10,'S30');if(!r)throw Error('Synthetic conversion history fixture rejected');Object.assign(r,{status:'lab_unsubmitted',aavsoEligible:true,aavsoPoints:[[2461370.1,10.2,.03]]});window.renderObsTrackerModal()}""")
        p.locator('.btn-obs-prep-aavso').click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='session'")
        assert p.locator('#starid').input_value()=='SZ Lyn' and p.locator('#btnConvert').is_disabled()
        goto('learn')
        # A separate new page isolates possible popover focus changes from later tests.
        events=p.evaluate('window.__qaEvents');unique=sorted({str(ev[1]) for ev in events if ev[1]})
        assert not errors,errors
        print('UX_LEARN_OBSERVATIONS_PASS',json.dumps({'distinct_interaction_targets':len(unique),'events':len(events),'targets':unique},ensure_ascii=False))
        b.close()
if __name__=='__main__':main()
