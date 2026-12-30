#!/usr/bin/env python3
"""User journeys for new guidance only, actual index (isolated offline profile)."""
from pathlib import Path
import os
import re
from playwright.sync_api import sync_playwright
from ux_stage_test_helpers import install_navigation, real_route, real_step
from ux_secondary_navigation import show_settings_control
install_navigation()
INDEX=Path(__file__).resolve().parents[1]/'Source_and_Build/pwa_mobile_and_electron/index.html'
ROUTES=('home','radar','session','lab','fits','observations','learn','settings')
LANGS=('en','ru','es','de','fr','zh','cs','ber')

def main():
    with sync_playwright() as pw:
        opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.getenv('ASTROLAB_CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['ASTROLAB_CHROMIUM_EXECUTABLE']
        b=pw.chromium.launch(**opts); ctx=b.new_context(viewport={'width':1500,'height':1000},reduced_motion='reduce')
        requests=[]
        def stop(r):
            requests.append((r.request.method,r.request.url));r.abort()
        ctx.route('http://**/*',stop);ctx.route('https://**/*',stop)
        p=ctx.new_page();p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto(INDEX.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXGuidance && window.AstroLabUXGuidance.expert===true')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        p.locator('#splashModal').wait_for(state='hidden')
        if p.locator('#uxgWelcome').count():
            assert p.locator('#uxgWelcome').is_visible()
            p.locator('#uxgTourStart').click()
            assert p.locator('[data-uxg-tour-anchor=true]').is_visible()
        if p.locator('#uxgTour').is_visible():
            first=p.locator('#uxgTourStep').inner_text();p.locator('#uxgTourNext').click()
            assert first!=p.locator('#uxgTourStep').inner_text();p.locator('#uxgTourBack').click()
            assert first==p.locator('#uxgTourStep').inner_text();p.locator('#uxgTourSkip').click()
        else: raise AssertionError('New isolated profile did not show onboarding')
        assert not p.locator('#uxgTour').is_visible()
        # Inspect actual scientific mode, not only accessibility metadata.
        mode=lambda:p.evaluate("[...document.querySelectorAll('#btnModeExportAavso,#btnModeLabOnly,#btnModeProFits')].find(e=>e.getAttribute('aria-selected')==='true')?.id")
        before=mode();assert p.locator('#uxgBasic,#uxgPro,#uxgMode').count()==0 and p.locator('html').get_attribute('data-astrolab-ux-expert')=='true' and p.locator('#uxNav-fits').is_visible();assert mode()==before
        p.keyboard.press('Control+k');assert p.locator('#uxgSearchDialog').is_visible();p.locator('#uxgSearchInput').fill('zzzzblablablanoresults')
        assert not p.locator('#uxgSearch-radar').is_visible();p.locator('#uxgSearchInput').fill('')
        p.locator('#uxgSearch-radar').click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='radar'");assert not p.locator('#uxgSearchDialog').is_visible()
        p.locator('#uxgSearch').click();p.keyboard.press('Escape');assert not p.locator('#uxgSearchDialog').is_visible()
        # No side-effectful visiting of links; validate actual rendered hrefs.
        assert p.locator('#uxgLink-support').get_attribute('href') is None
        p.locator('#uxgLink-support').click();p.locator('#donateModal.open').wait_for(state='visible')
        assert p.locator('#btnDonateGoBoosty').get_attribute('href')=='https://boosty.to/cosmobehemothych'
        p.locator('#btnCloseDonateModal').click();p.locator('#donateModal').wait_for(state='hidden')
        for id,pattern in [('donate',r'https://[^/]*aavso\.org/'),('vendor',r'https://[^/]*(seestar|zwoptical)\.[^/]+'),('email',r'mailto:cosmobehemothych@gmail\.com')]:
            href=p.locator('#uxgLink-'+id).get_attribute('href');assert re.match(pattern,href or '',re.I),(id,href)
        p.locator('#uxNav-settings').click();p.wait_for_function("window.AstroLabUXShell.currentRoute==='settings'")
        for lang in LANGS:
            p.locator('#langSelect').select_option(lang);p.wait_for_function('(x)=>document.documentElement.lang===x',arg=lang)
            assert p.locator('#uxgSearch').inner_text().strip() and p.locator('#uxgPro,#uxgBasic,#uxgMode').count()==0 and p.locator('html').get_attribute('data-astrolab-ux-expert')=='true',lang
        p.locator('#langSelect').select_option('en')
        # Update button uses real checker and reports offline instead of inventing version.
        p.locator('#uxgCheckUpdate').click();p.wait_for_function("window.AstroLabUpdateStatus && window.AstroLabUpdateStatus.phase==='offline'")
        assert not p.locator('#uxgRelease').is_visible(),'offline no demonstrated release link'
        # Deterministic GitHub response is synthetic, never release discovery.
        endpoint='https://api.github.com/repos/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest'
        rel='https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v999.0.0'
        ctx.route(endpoint,lambda r:r.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*'},json={'tag_name':'v999.0.0','html_url':rel}))
        p.locator('#uxgCheckUpdate').click();p.wait_for_function("window.AstroLabUpdateStatus.phase==='available'")
        assert p.locator('#uxgRelease').is_visible() and p.locator('#uxgRelease').get_attribute('href')==rel
        assert p.locator('#githubUpdateBanner').is_visible()
        p.locator('#btnSkipGithubUpdate').click();assert not p.locator('#githubUpdateBanner').is_visible()
        ctx.unroute(endpoint)
        assert mode()==before
        p.reload(wait_until='domcontentloaded');p.wait_for_function('!!window.AstroLabUXGuidance && window.AstroLabUXGuidance.expert===true')
        if p.locator('#btnCloseSplash').is_visible():p.locator('#btnCloseSplash').click()
        p.locator('#splashModal').wait_for(state='hidden')
        assert not p.locator('#uxgWelcome').is_visible()
        assert not p.locator('#uxgTour').is_visible(),'skip must persist in same profile'
        assert p.locator('html').get_attribute('data-astrolab-ux-expert')=='true','presentation preference persists'
        assert not errors,errors
        assert not any(m not in ('GET','HEAD','OPTIONS') and re.search(r'webobs|submit|upload',u,re.I) for m,u in requests)
        print('UX_GUIDANCE_PASS onboarding, preference, keyboard search, links, 8 languages, update offline/available/skip, reload, no submit')
        b.close()
if __name__=='__main__':main()
