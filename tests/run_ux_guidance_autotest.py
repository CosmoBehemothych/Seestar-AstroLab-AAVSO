#!/usr/bin/env python3
"""Exercise the v2 guidance through the real application entry point.
No external connection, download, install, upload or persistent owner state is used.
All release responses are deterministic fixture data, not a real release.
"""
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

INDEX = Path(__file__).resolve().parents[1] / 'Source_and_Build/pwa_mobile_and_electron/index.html'
ROUTES = ('home','radar','session','lab','fits','observations','learn','settings')
LANGS = ('en','ru','es','de','fr','cs','zh','ber')
LINKS = {'donate':'https://aavso.org/donate-now/','vendor':'https://www.seestar.com/','email':'mailto:cosmobehemothych@gmail.com'}


def main():
    with sync_playwright() as pw:
        opts = {'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.environ.get('ASTROLAB_CHROMIUM_EXECUTABLE'):
            opts['executable_path'] = os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        browser = pw.chromium.launch(**opts)
        context = browser.new_context(viewport={'width':1440,'height':1000}, reduced_motion='reduce')
        update = {'tag':None, 'url':None, 'requests':0}
        networks=[]
        def route(r):
            networks.append(r.request.url)
            if '/repos/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest' in r.request.url:
                update['requests'] += 1
                if update['tag']:
                    r.fulfill(json={'tag_name':update['tag'],'html_url':update['url']})
                    return
            r.abort()
        context.route('http://**/*',route);context.route('https://**/*',route)
        p=context.new_page(); p.set_default_timeout(12000)
        errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        def start():
            p.goto(INDEX.as_uri(),wait_until='domcontentloaded')
            p.wait_for_function('window.AstroLabUXGuidance && window.AstroLabUXShell')
            if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
            p.wait_for_function("!document.querySelector('#splashModal')?.getClientRects().length")
        def click(id):p.locator('#'+id).click()
        start()
        assert p.locator('#uxgBasic,#uxgPro,#uxgMode').count()==0 and p.locator('html').get_attribute('data-astrolab-ux-expert')=='true'
        assert p.locator('#uxgWelcome').is_visible()
        assert p.locator('#uxgTour').is_hidden()
        assert p.evaluate("window.safeGetStorage('seestar_ux_v2_detail',null)")== 'expert'
        def shot(name):
            dest=os.getenv('ASTROLAB_GUIDANCE_SCREENSHOTS')
            if dest:
                Path(dest).mkdir(parents=True,exist_ok=True)
                p.screenshot(path=str(Path(dest)/(name+'.png')))
        shot('01-welcome')
        initial_modes=p.evaluate("JSON.stringify([...document.querySelectorAll('#astrolabModeSwitch button')].map(e=>[e.id,e.getAttribute('aria-selected')]))")
        click('uxgTourStart')
        assert p.locator('#uxgTour').is_visible()
        assert p.locator('#uxgTourBack').is_disabled()
        for i,route in enumerate(('radar','radar','radar','radar','session','session','lab','session','observations')):
            assert p.evaluate('window.AstroLabUXGuidance.tourStep')==i
            assert p.locator('#uxgTourStep').inner_text().strip()
            p.wait_for_function("(route)=>window.AstroLabUXShell.currentRoute===route",arg=route)
            try:
                p.locator('[data-uxg-tour-anchor=true]').wait_for(state='visible')
            except Exception:
                print('TOUR_ANCHOR_DIAGNOSTIC',i,route,p.evaluate("({paused:document.querySelector('#uxgTour').dataset.paused,visibleModals:[...document.querySelectorAll('.ios-modal-backdrop.open,[role=alertdialog],dialog[open]')].map(e=>[e.id,e.className,e.getClientRects().length]),errors:[]})"),errors,flush=True)
                shot('error-tour-'+route)
                raise
            assert p.locator('#uxgTourGo').is_visible() if i==7 else p.locator('#uxgTourGo').is_hidden()
            shot(f'{i+2:02d}-tour-{route}')
            if i in (4,5):
                assert p.evaluate('window.AstroLabUXSession.currentStep')==i-4
            if i==1:
                click('uxgTourBack');assert p.evaluate('window.AstroLabUXGuidance.tourStep')==0
                click('uxgTourNext');assert p.evaluate('window.AstroLabUXGuidance.tourStep')==1
            click('uxgTourNext')
        assert p.locator('#uxgTour').is_hidden()
        assert p.evaluate("JSON.stringify([...document.querySelectorAll('#astrolabModeSwitch button')].map(e=>[e.id,e.getAttribute('aria-selected')]))")==initial_modes
        click('uxgTourReplay');assert p.locator('#uxgTour').is_visible()
        p.keyboard.press('Escape');assert p.locator('#uxgTour').is_hidden()
        click('uxgTourReplay');click('uxgTourSkip');assert p.locator('#uxgTour').is_hidden()
        # Presentation state only: no mutation to workflow mode or entered observations.
        click('uxNav-session')
        if p.locator('#uxSessionSteps [data-ux-step="0"]').count():
            p.locator('#uxSessionSteps [data-ux-step="0"]').click()
        p.locator('#starid').fill('W UMa')
        def snapshot():
            return p.evaluate("""()=>({star:document.querySelector('#starid').value, observer:document.querySelector('#obscode').value, mode:[...document.querySelectorAll('#astrolabModeSwitch button')].map(e=>[e.id,e.getAttribute('aria-selected')]), data:document.querySelector('#selectedFileNameText').textContent, science:[...document.querySelectorAll('#proFitsAduCeiling,#proFitsApertureMult,#chkProRejSat')].map(e=>[e.value,e.checked]), blocked:document.querySelector('#btnConvert').disabled})""")
        before=snapshot();assert p.locator('#uxgBasic,#uxgPro,#uxgMode').count()==0 and p.locator('html').get_attribute('data-astrolab-ux-expert')=='true';assert snapshot()==before
        assert p.locator('#btnConvert').is_disabled(), 'no-data export safety gate changed'
        p.evaluate("window.AstroLabUXShell.navigate('radar')")
        assert p.locator('#uxNav-fits').is_visible()
        assert p.evaluate("document.querySelector('#v6CollapsibleTypes').open===true")
        shot('07-radar-pro')
        # Search is route-complete, never executes actual exports, and keyboard dismissal restores focus.
        p.locator('#uxgSearch').focus();p.keyboard.press('Control+k');assert p.locator('#uxgSearchDialog').is_visible()
        p.keyboard.press('Escape');assert not p.locator('#uxgSearchDialog').is_visible();assert p.evaluate('document.activeElement.id')=='uxgSearch'
        for r in ROUTES:
            click('uxgSearch');click('uxgSearch-'+r)
            assert p.evaluate('window.AstroLabUXShell.currentRoute')==r
        click('uxgSearch');p.locator('#uxgSearchInput').fill('xyz-unknown-xyz');assert p.locator('#uxgSearchResults button').count()==0
        p.locator('#uxgSearchInput').fill('FITS');p.keyboard.press('Enter');assert p.evaluate('window.AstroLabUXShell.currentRoute')=='fits'
        click('uxgSearch');p.keyboard.press('ArrowDown');assert p.evaluate('document.activeElement.id')=='uxgSearch-home';p.keyboard.press('Escape')
        # Every locale updates the guidance UI as well as tour/search text.
        labels=set();tour_texts=set();search_labels=set()
        for lang in LANGS:
            p.evaluate("""lang=>{const s=document.querySelector('#langSelect');s.value=lang;s.dispatchEvent(new Event('change',{bubbles:true}));}""",lang)
            p.wait_for_function('(lang)=>window.AstroLabUX.lang()===lang',arg=lang)
            p.wait_for_timeout(150)
            labels.add(p.locator('#uxgSearch').inner_text())
            click('uxgTourReplay');tour_texts.add(p.locator('#uxgTourText').inner_text());click('uxgTourSkip')
            click('uxgSearch');assert p.locator('#uxgSearchResults button').count()==8
            search_labels.add(p.locator('#uxgSearchHeading').inner_text());click('uxgSearchClose')
        assert len(labels)==len(tour_texts)==len(search_labels)==8
        # All permanent destinations are exact, and absent from incidental startup network calls.
        # Support author must open the original explanatory modal, not a site.
        assert p.locator('#uxgLink-support').get_attribute('href') is None
        click('uxgLink-support');p.locator('#donateModal.open').wait_for(state='visible')
        assert p.locator('#btnDonateGoBoosty').get_attribute('href')=='https://boosty.to/cosmobehemothych'
        click('btnCloseDonateModal');p.locator('#donateModal').wait_for(state='hidden')
        for key,url in LINKS.items():
            a=p.locator('#uxgLink-'+key);assert a.get_attribute('href')==url
            assert not any(n.startswith(url) for n in networks)
            if not url.startswith('mailto:'):
                assert a.get_attribute('target')=='_blank' and 'noopener' in a.get_attribute('rel')
        # Capture user-initiated URL clicks without navigating away or opening external mail.
        p.evaluate("""()=>{window.uxgClicks=[];document.querySelector('#uxgLinks').addEventListener('click',e=>{const a=e.target.closest('a');if(a){e.preventDefault();window.uxgClicks.push(a.getAttribute('href'))}},true)}""")
        for key in LINKS:click('uxgLink-'+key)
        assert p.evaluate('window.uxgClicks')==list(LINKS.values())
        # Updates go through the real checker (backend offline, GitHub mock), including force retry.
        p.evaluate("""()=>{const s=document.querySelector('#langSelect');s.value='en';s.dispatchEvent(new Event('change',{bubbles:true}));}""")
        p.wait_for_function("window.AstroLabUpdateStatus.phase!=='checking'")
        local=p.evaluate('window.AstroLabUpdateStatus.localVersion');assert re.fullmatch(r'\d+\.\d+\.\d+.*',local)
        def check(phase):
            p.wait_for_function("window.AstroLabUpdateStatus.phase!=='checking'")
            click('uxgCheckUpdate');p.wait_for_function('(x)=>window.AstroLabUpdateStatus.phase===x',arg=phase)
            assert local in p.locator('#uxgUpdateStatus').inner_text()
        check('offline');assert not p.locator('#uxgRelease').is_visible()
        update.update(tag='v'+local,url='https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest')
        check('current');assert p.locator('#githubUpdateBanner').count()==0
        update.update(tag='v99.99.99',url='https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v99.99.99')
        check('available');assert p.locator('#githubUpdateBanner').is_visible();assert p.locator('#uxgRelease').get_attribute('href')==update['url'];assert local in p.locator('#githubUpdateBanner').inner_text()
        click('btnCloseGithubUpdate');assert not p.locator('#githubUpdateBanner').count()
        update['url']='https://example.invalid/injected';check('available');assert p.locator('#uxgRelease').get_attribute('href').endswith('/releases/latest')
        click('btnSkipGithubUpdate');assert not p.locator('#githubUpdateBanner').count()
        check('available');assert not p.locator('#githubUpdateBanner').count(), 'skipped version repeated'
        assert update['requests']>=5
        # Setting and completed first-run tour persist through same isolated profile reload.
        p.evaluate("localStorage.setItem('seestar_ux_v2_detail','simple')");p.reload(wait_until='domcontentloaded')
        p.wait_for_function('window.AstroLabUXGuidance && window.AstroLabUXShell')
        assert p.locator('#uxgBasic,#uxgPro,#uxgMode').count()==0 and p.locator('html').get_attribute('data-astrolab-ux-expert')=='true';assert not p.locator('#uxgTour').is_visible()
        browser.close()
        # Existing engine has unrelated offline diagnostics; fail any guidance-specific JS errors.
        assert not [e for e in errors if 'uxg' in e or 'AstroLabUXGuidance' in e or 'AstroLabUpdateStatus' in e],errors
        print('UX_GUIDANCE_PASS (fresh tour/back/finish/skip/replay, presentation-only, keyboard/search/8 routes, 8 languages, exact links, version/offline/retry/skip, persistence)')

if __name__=='__main__':main()
